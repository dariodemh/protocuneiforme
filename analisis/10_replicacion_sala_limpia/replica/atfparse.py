"""Clean-room ATF parser for proto-cuneiform tablets (replication of P01).

Only reads data/raw/cdli_api/cdli_uruk_raw.atf. See DECISIONES.md for every
interpretive choice; the decision ids (D##) are referenced in comments.
"""
import re
from dataclasses import dataclass, field

NUM_RE = re.compile(r'^(\d+|n)\(([^()\s]+)\)(.*)$')   # 3(N14)#? etc.
LABEL_RE = re.compile(r"^(\S+?)\.\s+(.*)$|^(\S+?)\.$")


@dataclass
class Numeral:
    count: str          # digits or 'n'
    sign: str           # e.g. N14, N39~a, N01@f
    flags: str          # trailing flags like '#', '?', '!', '*'
    bracketed: bool     # inside [ ] (restored / broken)
    inserted: bool      # inside < > (editorial insertion)
    raw: str


@dataclass
class Line:
    surface: str
    column: int
    label: str
    label_parts: list
    body: str
    qfield: str                 # quantity field text (D05)
    qfield_index: int           # which comma field was used
    numerals: list = field(default_factory=list)   # numerals in quantity field
    unknown_tokens: list = field(default_factory=list)  # [...], N, X, ... inside quantity field
    sign_text: str = ''          # everything else


@dataclass
class Tablet:
    p: str
    header: str
    lines: list = field(default_factory=list)
    dollar: list = field(default_factory=list)   # (surface, text)
    has_Q: bool = False
    raw: list = field(default_factory=list)
    surfaces_seen: list = field(default_factory=list)


def split_label(label):
    """'1.b1.b02' -> ['1', 'b1', 'b02'] ; primes kept."""
    return [x for x in label.split('.') if x != '']


def strip_compounds(text):
    """Remove |...| compound graphemes (D04): numerals inside compounds
    (|U4x1(N57)|) are part of a sign, not quantities."""
    return re.sub(r'\|[^|]*\|', ' <CMP> ', text)


def strip_groups(text):
    """Remove '( ... )a' name groupings (D04)."""
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r'\((?:[^()]|\([^()\s]*\))*\)[a-z]\b', ' <GRP> ', text)
    return text


def tokenize_field(text):
    """Tokenize one comma field. Tracks [ ] and < > state across tokens.
    Returns list of (token, bracketed, inserted)."""
    text = strip_groups(strip_compounds(text))
    out = []
    depth_sq = 0
    depth_ang = 0
    for tok in text.split():
        opened_sq = tok.count('[')
        closed_sq = tok.count(']')
        opened_ang = tok.count('<') - tok.count('<CMP>') - tok.count('<GRP>')
        closed_ang = tok.count('>') - tok.count('<CMP>') - tok.count('<GRP>')
        br = depth_sq > 0 or opened_sq > 0 or closed_sq > 0
        ins = depth_ang > 0 or opened_ang > 0 or closed_ang > 0
        depth_sq += opened_sq - closed_sq
        depth_ang += opened_ang - closed_ang
        clean = tok.replace('[', '').replace(']', '')
        if tok not in ('<CMP>', '<GRP>'):
            clean = clean.replace('<', '').replace('>', '')
        out.append((clean, br, ins, tok))
    return out


def is_numeral_tok(clean):
    return NUM_RE.match(clean) is not None


def parse_quantity(body):
    """D05: quantity field = first comma field containing a numeral token
    (outside compounds/groups) whose sign is not a non-metrological count.
    If no comma: the leading run of numeral-like tokens."""
    from rules import NONMETRO
    fields = body.split(',')
    if len(fields) == 1:
        toks = tokenize_field(body)
        lead = []
        for t in toks:
            c = t[0]
            if is_numeral_tok(c) or c in ('...', 'N', 'X') or re.fullmatch(r'N[#?!*]*', c) \
                    or re.fullmatch(r'X[#?!*]*', c) or c == '':
                lead.append(t)
            else:
                break
        return body if lead else '', 0 if lead else -1, lead
    # D05: the first comma field is the quantity field.  Only exception: the
    # first field is non-empty, contains no numeral and no damage/lacuna
    # marker (i.e. it is a plain sign like 'ZATU773~a'), and the second
    # field STARTS with a numeral -> the second field is the quantity field.
    t0 = tokenize_field(fields[0])
    real0 = [t for t in t0 if t[0] not in ('<CMP>', '<GRP>')]
    has_num0 = any(NUM_RE.match(t[0]) and NUM_RE.match(t[0]).group(2) not in NONMETRO for t in real0)
    damaged0 = any(t[1] or t[2] or '...' in t[3] or re.sub(r'[#?!*]', '', t[0]) in ('N', 'X', '')
                   for t in real0)
    if real0 and not has_num0 and not damaged0 and len(fields) > 1:
        t1 = tokenize_field(fields[1])
        real1 = [t for t in t1 if t[0] not in ('<CMP>', '<GRP>')]
        if real1 and NUM_RE.match(real1[0][0]) and NUM_RE.match(real1[0][0]).group(2) not in NONMETRO:
            return fields[1], 1, t1
    return fields[0], 0, t0


def classify_qtokens(toks):
    numerals, unknown = [], []
    for clean, br, ins, raw in toks:
        if clean in ('<CMP>', '<GRP>'):
            continue
        m = NUM_RE.match(clean)
        if m:
            numerals.append(Numeral(m.group(1), m.group(2), m.group(3), br, ins, raw))
        else:
            base = re.sub(r'[#?!*]', '', clean)
            if base in ('...', 'N', 'X', '') or '...' in clean:
                unknown.append((clean, br, ins, raw))
            elif br or ins:
                # a bracketed/inserted non-numeral sign inside the quantity field
                unknown.append((clean, br, ins, raw))
    return numerals, unknown


def parse_atf(path):
    tablets = []
    cur = None
    surface = None
    column = 0
    in_tablet_obj = False
    with open(path, encoding='utf-8') as fh:
        for rawline in fh:
            line = rawline.rstrip('\n').rstrip()
            if line.startswith('&'):
                m = re.match(r'^&(P\d{6})\s*=?\s*(.*)$', line)
                cur = Tablet(p=m.group(1), header=m.group(2))
                tablets.append(cur)
                surface = None
                column = 0
                in_tablet_obj = False
                continue
            if cur is None:
                continue
            cur.raw.append(line)
            s = line.strip()
            if not s:
                continue
            if s.startswith('>>Q') or s.startswith('#>>Q') or '>>Q' in s:
                cur.has_Q = True
                continue
            if s.startswith('#'):
                continue
            if s.startswith('@'):
                d = s[1:].split()
                kw = d[0] if d else ''
                if kw == 'tablet':
                    in_tablet_obj = True
                    surface = None
                elif kw in ('object', 'fragment'):
                    in_tablet_obj = (kw == 'fragment' and in_tablet_obj)
                    surface = None
                elif kw in ('obverse', 'reverse', 'left', 'right', 'top', 'bottom', 'edge', 'surface', 'seal', 'face'):
                    surface = kw if (in_tablet_obj or kw in ('obverse', 'reverse')) else kw
                    column = 0
                    cur.surfaces_seen.append(kw)
                elif kw == 'column':
                    try:
                        column = int(re.sub(r'\D', '', d[1]))
                    except Exception:
                        column += 1
                continue
            if s.startswith('$'):
                cur.dollar.append((surface, s[1:].strip(), column))
                continue
            m = LABEL_RE.match(s)
            if not m:
                continue
            label = m.group(1) or m.group(3)
            body = m.group(2) or ''
            qtext, qi, toks = parse_quantity(body)
            nums, unk = classify_qtokens(toks)
            ln = Line(surface=surface, column=column, label=label, label_parts=split_label(label),
                      body=body, qfield=qtext, qfield_index=qi, numerals=nums, unknown_tokens=unk,
                      sign_text=body)
            cur.lines.append(ln)
    return tablets
