"""Ronda 1 — Verificación empírica de la metrología proto-cuneiforme (Damerow & Englund).

Solo LEE `data/raw/cdli_api/*` y `src/metrology.py` (v0.1, como tabla a contrastar); no modifica
`src/` ni `protocolos/`. Usa un extractor limpio temporal (independiente de `src/atf_parser.py`) que:
  - acepta cualquier ID de línea (`1.`, `1.a`, `1.b1`, `2'.a`, `a001`, ...),
  - separa cantidad (antes de la coma `,`) de calificación (después de la coma),
  - conserva variantes `~a/~b/~c` de fracciones y normaliza `@f/@r/~t` como marcas,
  - no descarta compuestos `|...|` (se registran aparte: no son cantidades),
  - excluye géneros léxicos y tablillas con `>>Q`.

Prueba central: para cada tablilla administrativa con numerales intactos en anverso y reverso,
Σ(anverso) = Σ(reverso) dentro de cada sistema metrológico, con valores exactos `Fraction`.

Produce:
    analisis/01_metrologia/tablas_verificadas.json
    analisis/01_metrologia/resultados.json
    analisis/01_metrologia/anexo_controles.md
Uso:  python analisis/01_metrologia/verificar_metrologia.py
"""

from __future__ import annotations

import csv
import hashlib
import itertools
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "cdli_api"
OUT = Path(__file__).resolve().parent
ATF = RAW / "cdli_uruk_raw.atf"
CAT = RAW / "cdli_uruk_cat.csv"
sys.path.insert(0, str(ROOT))

from src.metrology import METROLOGY_SYSTEMS as V01  # noqa: E402  (solo lectura)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------------------------
# Extractor limpio
# ---------------------------------------------------------------------------------------------
RE_HEADER = re.compile(r"^&(P\d{6})")
RE_ANY_ID = re.compile(r"^(\S+?)\.(?:\s+(.*))?$")
RE_NUMTOK = re.compile(r"^(\d+|n)\(([^()\s]+)\)$")
RE_SIGN = re.compile(r"^(N\d+)([A-Za-z])?('*)(~[a-z]\d*)?('*)(@[a-z])?$")
RE_LAGUNA = re.compile(r"\b(broken|missing|effaced|defaced|traces)\b")
SURFACES = ("obverse", "reverse", "left", "right", "top", "bottom", "edge", "seal", "surface")
KEEP_VARIANT = {"N07", "N24", "N28", "N29", "N30", "N39", "N42"}
EXCLUDED_GENRES = {"Lexical", "Vocabularies"}


def norm_sign(raw: str) -> tuple[str, list[str]]:
    """'N29A~b' -> ('N29~b', ['letra:A']); 'N01@f' -> ('N01', ['@f']); 'N30c'' -> ('N30~c', [...])."""
    m = RE_SIGN.match(raw)
    if not m:
        return raw, ["no_N"]
    base, letter, p1, var, p2, at = m.groups()
    flags = []
    if letter:
        flags.append(f"letra:{letter}")
        if not var and letter.islower():
            var = "~" + letter
    if p1 or p2:
        flags.append("prima")
    if at:
        flags.append(at)
    if base in KEEP_VARIANT:
        name = base + (re.sub(r"\d+$", "", var) if var else "") + (p1 or "") + (p2 or "")
    else:
        name = base
        if var:
            flags.append(var)
    return name, flags


@dataclass
class Notation:
    p: str
    surface: str
    column: str
    lid: str
    qty: list  # [(count:int, sign:str, raw_token:str)]
    text: str
    raw: str
    damaged: bool = False       # cualquier daño en la cantidad (incluye '#')
    hard_damage: bool = False   # [ ], ?, n(...), ..., X, < >: lectura no garantizada
    flags: list = field(default_factory=list)
    compounds_qty: list = field(default_factory=list)
    compounds_text: list = field(default_factory=list)
    text_numerals: list = field(default_factory=list)  # [(count, sign)] tras la coma
    has_comma: bool = True

    def signs(self) -> set:
        return {s for _, s, _ in self.qty}

    def short(self) -> str:
        return f"{self.lid}. {' '.join(t for _, _, t in self.qty)} , {self.text}".strip()


@dataclass
class Tablet:
    p: str
    meta: dict
    notations: list = field(default_factory=list)
    lagunas: Counter = field(default_factory=Counter)
    has_q: bool = False
    raw_lines: list = field(default_factory=list)


def is_qty_like(tok: str) -> bool:
    c = re.sub(r"[\[\]#?!*<>]", "", tok)
    return bool(RE_NUMTOK.match(c)) or "..." in tok or c in {"N", "n", "X", "x"}


def parse_content(p, surface, column, lid, content, raw) -> Notation:
    toks = content.split()
    if "," in toks:
        i = toks.index(",")
        q_toks, t_toks, comma = toks[:i], toks[i + 1:], True
    else:
        j = 0
        while j < len(toks) and is_qty_like(toks[j]):
            j += 1
        q_toks, t_toks, comma = toks[:j], toks[j:], False
    n = Notation(p, surface, column, lid, [], " ".join(t_toks), raw, has_comma=comma)
    inside = False
    for tok in q_toks:
        in_br = inside or "[" in tok or "]" in tok
        for ch in tok:
            if ch == "[":
                inside = True
            elif ch == "]":
                inside = False
        c = re.sub(r"[\[\]#?!*<>]", "", tok)
        if "|" in tok:
            n.compounds_qty.append(c)
            n.flags.append("compuesto_en_cantidad")
            continue
        m = RE_NUMTOK.match(c)
        if not m:
            if "..." in tok or c in {"X", "x", "N", "n"}:
                n.damaged = n.hard_damage = True
            else:
                n.flags.append(f"signo_textual_en_cantidad:{c}")
            continue
        if in_br or "?" in tok or "<" in tok or ">" in tok or m.group(1) == "n":
            n.damaged = n.hard_damage = True
        elif "#" in tok:
            n.damaged = True  # dañado pero legible (nivel H)
        if "!" in tok:
            n.flags.append("corregido!")
        sign, fl = norm_sign(m.group(2))
        n.flags += [f"{sign}:{f}" for f in fl]
        if m.group(1) != "n":
            n.qty.append((int(m.group(1)), sign, tok))
    for tok in t_toks:
        c = re.sub(r"[\[\]#?!*<>]", "", tok)
        if "|" in tok:
            n.compounds_text.append(c)
        else:
            m = RE_NUMTOK.match(c)
            if m and m.group(1) != "n":
                n.text_numerals.append((int(m.group(1)), norm_sign(m.group(2))[0]))
    return n


def load_corpus():
    with CAT.open(encoding="utf-8", newline="") as fh:
        cat = {r["p_number"]: r for r in csv.DictReader(fh)}
    tablets: dict[str, Tablet] = {}
    cur = None
    surface, column = "obverse", "1"
    with ATF.open(encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.strip()
            if not line:
                continue
            mh = RE_HEADER.match(line)
            if mh:
                cur = Tablet(mh.group(1), cat.get(mh.group(1), {}))
                tablets[cur.p] = cur
                surface, column = "obverse", "1"
                continue
            if cur is None:
                continue
            cur.raw_lines.append((surface, line))
            c0 = line[0]
            if c0 == "#":
                continue
            if c0 == ">":
                if line.startswith(">>Q"):
                    cur.has_q = True
                continue
            if c0 == "$":
                if RE_LAGUNA.search(line.lower()):
                    cur.lagunas[surface] += 1
                continue
            if c0 == "@":
                tag = line[1:].strip().lower()
                if tag.startswith("column"):
                    column = tag.split()[1] if len(tag.split()) > 1 else "?"
                elif tag.startswith("object") or tag.startswith("tablet"):
                    surface, column = "obverse", "1"
                else:
                    for s in SURFACES:
                        if tag.startswith(s):
                            surface, column = s, "1"
                            break
                continue
            m = RE_ANY_ID.match(line)
            if not m:
                continue
            cur.notations.append(parse_content(cur.p, surface, column, m.group(1), (m.group(2) or "").strip(), line))
    return cat, tablets



# ---------------------------------------------------------------------------------------------
# Sistemas metrológicos
# ---------------------------------------------------------------------------------------------
# Familias de CÓMPUTO (la verificación las separa al reportar):
#  - "SB": S y B comparten N01/N14/N34 con valores idénticos → degenerados en cualquier notación
#    que solo use esos signos; se separan por N45/N48/N50 (S) y N51/N54/N56 (B).
#  - "SE": ŠE, ŠE′, ŠE″ y ŠE* se suman juntos en los totales (P005105, P006064, P005353 mezclan
#    N14 con N19/N46 en una misma notación) → familia agrupada; cada signo conserva su valor propio
#    y se pone a prueba por separado (equivalencia 1:1 de unidades = hipótesis contrastada).
FAMILIES = ["SB", "S'", "B*", "SE", "GAN2", "EN"]
FIT_FAMILIES = ["SB", "S'", "SE", "GAN2"]  # EN: el reverso no es un total (ver informe); B*: sin datos
LABELS = {
    "SB": "S/B — sexagesimal (S) y bisexagesimal (B)",
    "S'": "S′ — sexagesimal derivado (N02/N15/N35)",
    "B*": "B* — cúmulo N21/N38/N52/N60 (etiqueta tentativa)",
    "SE": "ŠE — capacidad (ŠE, ŠE′, ŠE″, ŠE* agrupados)",
    "GAN2": "GAN2 — superficie",
    "EN": "EN? — cúmulo N07/N08/N09/N11/N12 (Uruk IV; etiqueta tentativa)",
}
BASE = {"SB": "N01", "S'": "N02", "B*": "N21", "SE": "N01", "GAN2": "N01", "EN": "N01"}
SUBSYS = {
    "SB": {"N45": "S", "N48": "S", "N50": "S", "N51": "B", "N54": "B", "N56": "B"},
    "SE": {**{s: "ŠE" for s in ("N16", "N26", "N30~a", "N29~a", "N28", "N24", "N39~a", "N39~b",
                                 "N01", "N14", "N45", "N34", "N48")},
           **{s: "ŠE′" for s in ("N29~b", "N28~b", "N24~b", "N41", "N04", "N19", "N46", "N36", "N49")},
           **{s: "ŠE″" for s in ("N30~c", "N29~c", "N28~c", "N27", "N25", "N42~a", "N42~b",
                                  "N05", "N20", "N47", "N37")},
           **{s: "ŠE*" for s in ("N24~a", "N40", "N03", "N18")}},
}
# Hipótesis de partida H0: factores del RECUERDO de Englund (1998) / Damerow & Englund (1987),
# no leídos en la fuente en esta ronda. Las sumas del corpus deciden; ver `ALTERNATIVES`.
H0 = {
    "SB": {"N01": 1, "N14": 10, "N34": 60, "N45": 600, "N48": 3600, "N50": 36000,
           "N51": 120, "N54": 1200, "N56": 7200},
    "S'": {"N02": 1, "N15": 10, "N35": 60},
    "B*": {"N21": 1, "N38": 6, "N52": 12, "N60": 120},
    "SE": {"N16": Fr(1, 120), "N26": Fr(1, 60), "N30~a": Fr(1, 120), "N29~a": Fr(1, 60), "N28": Fr(1, 30),
           "N24": Fr(1, 10), "N39~a": Fr(1, 5), "N39~b": Fr(1, 5), "N01": 1, "N14": 6, "N45": 60, "N34": 180,
           "N48": 1800,
           "N29~b": Fr(1, 60), "N28~b": Fr(1, 30), "N24~b": Fr(1, 10), "N41": Fr(1, 5),
           "N04": 1, "N19": 6, "N46": 60, "N36": 180, "N49": 1800,
           "N30~c": Fr(1, 120), "N29~c": Fr(1, 60), "N28~c": Fr(1, 30), "N27": Fr(1, 60), "N25": Fr(1, 10),
           "N42~a": Fr(1, 5), "N42~b": Fr(1, 5), "N05": 1, "N20": 6, "N47": 60, "N37": 180,
           "N24~a": Fr(1, 10), "N40": Fr(1, 5), "N03": 1, "N18": 6},
    "GAN2": {"N08": Fr(1, 4), "N01": 1, "N22": 6, "N14": 18, "N50": 180, "N45": 1080},
    "EN": {"N12": Fr(1, 32), "N11": Fr(1, 16), "N09": Fr(1, 8), "N07~b": Fr(1, 4), "N07~a": Fr(1, 4),
           "N08": Fr(1, 2), "N01": 1},
}
H0 = {f: {s: Fr(v) for s, v in t.items()} for f, t in H0.items()}
# v0.1 (src/metrology.py) en nombres normalizados y en familias de cómputo
V01_KEY = {"N39B": "N39~b", "N29A": "N29~a", "N30C": "N30~c"}
V01N = {sys_: {V01_KEY.get(k, k): v for k, v in t.items()} for sys_, t in V01.items()}
V01F = {"SB": {**V01N["S"], **V01N["B"]}, "S'": {}, "B*": {}, "SE": dict(V01N["SE"]),
        "GAN2": dict(V01N["GAN2"]), "EN": {}}

ALTERNATIVES = [
    ("S: N45=600, N48=3600, N50=36000 (recuerdo de Englund, H0)", "SB", {"N45": 600, "N48": 3600, "N50": 36000}),
    ("S: N48=600, N45=3600, N50=36000 (v0.1 + orden de escritura)", "SB", {"N48": 600, "N45": 3600, "N50": 36000}),
    ("B: N54=1200, N56=7200", "SB", {"N54": 1200, "N56": 7200}),
    ("B: N56=1200, N54=36000 (v0.1)", "SB", {"N56": 1200, "N54": 36000}),
    ("ŠE: N45=60, N34=180, N48=1800", "SE", {"N45": 60, "N34": 180, "N48": 1800}),
    ("ŠE: N48=180 (v0.1; N34=180 también)", "SE", {"N48": 180}),
    ("ŠE: N34=60, N45=180 (orden invertido)", "SE", {"N34": 60, "N45": 180}),
    ("ŠE fracciones v0.1: N29~a=1/20, N30~c=1/30", "SE", {"N29~a": Fr(1, 20), "N30~c": Fr(1, 30)}),
    ("ŠE′ = ŠE ×1 (N04=1, N19=6, N46=60, N36=180)", "SE", {"N04": 1, "N19": 6, "N46": 60, "N36": 180}),
    ("ŠE′ con factor 10 (N19=10, N46=100)", "SE", {"N19": 10, "N46": 100}),
    ("GAN2: N22=6, N14=18, N50=180, N45=1080", "GAN2", {"N22": 6, "N14": 18, "N50": 180, "N45": 1080}),
    ("GAN2: N14=6 (v0.1: N14=6 iku, N22 ausente → 3)", "GAN2", {"N22": 3, "N14": 6}),
    ("GAN2: N45=180, N50=1080 (orden invertido)", "GAN2", {"N45": 180, "N50": 1080}),
]


def fmt(v) -> str:
    v = Fr(v)
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def side_value(cnt: Counter, table) -> Fr:
    return sum((table[s] * c for s, c in cnt.items()), Fr(0))


def cnt_of(n) -> Counter:
    c = Counter()
    for k, s, _ in n.qty:
        c[s] += k
    return c


# ---------------------------------------------------------------------------------------------
# Construcción de casos: tablillas (anverso vs reverso) y ecuaciones intra-caso (X.a = Σ X.b…)
# ---------------------------------------------------------------------------------------------
RE_SUBCASE = re.compile(r"^(\d+'?)\.([a-z][a-z0-9'.]*)$")


def compat(n, tables) -> frozenset:
    sg = n.signs()
    return frozenset(f for f in FAMILIES if sg <= tables[f].keys())


def subcase_groups(notations):
    """[(total, [componentes])]: línea X.a frente a las hojas X.b…, X.c… del mismo caso/columna/cara."""
    by = defaultdict(list)
    for n in notations:
        m = RE_SUBCASE.match(n.lid)
        if m:
            by[(n.surface, n.column, m.group(1))].append((m.group(2), n))
    out = []
    for key, items in by.items():
        tot = [n for sid, n in items if sid == "a"]
        if len(tot) != 1 or not tot[0].qty:
            continue
        sids = [sid for sid, _ in items]
        leaves = [n for sid, n in items if not sid.startswith("a")
                  and not any(o != sid and o.startswith(sid) for o in sids)]
        if leaves and all(x.qty for x in leaves):
            out.append((tot[0], leaves))
    return out


@dataclass
class Case:
    p: str
    tier: str
    notations: list
    comp: dict
    assignments: list   # [ {id(n): familia} ]
    exclusive: frozenset
    groups: list


@dataclass
class Pseudo:
    p: str
    tier: str
    total: object
    comps: list
    families: list


EN_SIGNS = {"N07~a", "N07~b", "N09", "N11", "N12"}


def allowed_families(t, tables) -> frozenset:
    """Compuerta semántica para notaciones ambiguas: GAN2 y EN solo se ofrecen si la tablilla los
    respalda (signo exclusivo, o el signo GAN2 en el texto / N08 sin signos EN). Evita que una tabla
    GAN2 o EN mal ajustada 'explique' listas S/B o ŠE por coincidencia de números pequeños."""
    qn = [n for n in t.notations if n.qty]
    excl = {next(iter(c)) for n in qn if len(c := compat(n, tables)) == 1}
    signs = set().union(*[n.signs() for n in qn]) if qn else set()
    text = {re.sub(r"[\[\]#?!*]", "", tok) for n in t.notations for tok in n.text.split()}
    allowed = set(FAMILIES) - {"GAN2", "EN"}
    if "GAN2" in excl or "GAN2" in text or ("N08" in signs and not signs & EN_SIGNS):
        allowed.add("GAN2")
    if "EN" in excl or signs & EN_SIGNS:
        allowed.add("EN")
    return frozenset(allowed)


def build_cases(tablets, tables):
    stats = Counter()
    cases, pseudos = [], []
    excluded = defaultdict(list)
    for p, t in tablets.items():
        genre = t.meta.get("genre", "")
        if genre in EXCLUDED_GENRES or t.has_q:
            stats["excluidas_lexicas_o_Q"] += 1
            continue
        if genre != "Administrative":
            stats["excluidas_otro_genero"] += 1
            continue
        stats["administrativas"] += 1
        ov = [n for n in t.notations if n.surface in ("obverse", "reverse")]
        arith = [n for n in ov if n.qty]
        allowed = allowed_families(t, tables)
        t_excl = frozenset(next(iter(c)) for n in arith if len(c := compat(n, tables)) == 1)
        # ---- ecuaciones intra-caso X.a = Σ hojas (≥2 componentes; el grupo debe estar intacto) ----
        for tot, comps in subcase_groups(arith):
            if len(comps) < 2 or any(x.hard_damage for x in [tot] + comps):
                continue
            fams = frozenset.intersection(*[compat(x, tables) for x in [tot] + comps]) & allowed
            if len(fams) > 1 and fams & t_excl:
                fams &= t_excl
            if fams:
                tier = "H" if any(x.damaged for x in [tot] + comps) else "A"
                pseudos.append(Pseudo(p, tier, tot, comps, sorted(fams)))
        # ---- tablilla completa ----
        if not any(n.surface == "obverse" for n in arith) or not any(n.surface == "reverse" for n in arith):
            stats["sin_numerales_en_ambas_caras"] += 1
            continue
        stats["con_numerales_en_ambas_caras"] += 1
        if any(n.hard_damage for n in ov):
            stats["numeral_danado_ilegible"] += 1
            continue
        if t.lagunas["obverse"] or t.lagunas["reverse"]:
            stats["numerales_legibles_pero_con_lagunas_$"] += 1
            continue
        tier = "H" if any(n.damaged for n in ov) else "A"
        stats[f"evaluables_tier_{tier}"] += 1
        comp = {id(n): (c if len(c := compat(n, tables)) == 1 else c & allowed) for n in arith}
        bad = [n for n in arith if not comp[id(n)]]
        if bad:
            stats[f"tier_{tier}_no_asignables"] += 1
            excluded["no_asignable"].append((p, tier, sorted({s for n in bad for s in n.signs()})))
            continue
        excl = frozenset(next(iter(c)) for c in comp.values() if len(c) == 1)
        amb = [n for n in arith if len(comp[id(n)]) > 1]
        if not amb:
            combos = [[]]
        elif not excl:
            inter = frozenset.intersection(*comp.values())
            combos = [[f] * len(amb) for f in sorted(inter)]
        else:
            cands = [(comp[id(n)] & excl) or comp[id(n)] for n in amb]
            size = 1
            for c in cands:
                size *= len(c)
            if size <= 256:
                combos = [list(x) for x in itertools.product(*[sorted(c) for c in cands])]
            else:
                common = frozenset.intersection(*cands)
                combos = [[f] * len(amb) for f in sorted(common)]
        assignments = []
        for combo in combos:
            fam_of = {id(n): next(iter(comp[id(n)])) for n in arith if len(comp[id(n)]) == 1}
            fam_of.update({id(n): f for n, f in zip(amb, combo)})
            sides = defaultdict(set)
            for n in arith:
                sides[fam_of[id(n)]].add(n.surface)
            # una notación ambigua no puede crear un sistema de un solo lado
            if any(len(sd) < 2 and f not in excl for f, sd in sides.items()):
                continue
            if not any(len(sd) == 2 for sd in sides.values()):
                continue
            assignments.append(fam_of)
        if not assignments:
            stats[f"tier_{tier}_sin_asignacion_valida"] += 1
            continue
        cases.append(Case(p, tier, arith, comp, assignments, excl, subcase_groups(arith)))
    return cases, pseudos, stats, excluded


# ---------------------------------------------------------------------------------------------
# Evaluación: L1 (Σ anv = Σ rev), L1c (con totales de sub-caso colapsados), L2 (subtotales + gran total)
# ---------------------------------------------------------------------------------------------
def evaluate(case: Case, tables):
    best = None
    for fam_of in case.assignments:
        val = {id(n): side_value(cnt_of(n), tables[fam_of[id(n)]]) for n in case.notations}
        drop = set()
        for tot, comps in case.groups:
            f = fam_of[id(tot)]
            if any(fam_of[id(x)] != f for x in comps):
                continue
            if val[id(tot)] == sum(val[id(x)] for x in comps) and (len(comps) > 1 or cnt_of(tot) != cnt_of(comps[0])):
                drop |= {id(x) for x in comps}
        res = {}
        ok = True
        nontriv = False
        two = set()
        for variant, dropped in (("L1", set()), ("L1c", drop)):
            if variant == "L1c" and not drop:
                continue
            o_c, r_c = defaultdict(Counter), defaultdict(Counter)
            for n in case.notations:
                if id(n) in dropped:
                    continue
                (o_c if n.surface == "obverse" else r_c)[fam_of[id(n)]].update(cnt_of(n))
            two = {f for f in o_c if f in r_c}
            res = {f: (side_value(o_c[f], tables[f]), side_value(r_c[f], tables[f])) for f in two}
            ok = bool(two) and all(a == b for a, b in res.values())
            nontriv = any(o_c[f] != r_c[f] for f in two)
            if ok:
                return {"balanced": True, "level": variant, "nontrivial": nontriv, "fam_of": fam_of, "sums": res,
                        "dropped": dropped, "two": two}
        # ---- L2: un subtotal por familia en el reverso + gran total = Σ del resto (misma familia) ----
        kept = [n for n in case.notations if id(n) not in drop]
        obv = defaultdict(Fr)
        for n in kept:
            if n.surface == "obverse":
                obv[fam_of[id(n)]] += val[id(n)]
        rev = [n for n in kept if n.surface == "reverse"]
        if 2 <= len(rev) <= 8:
            fams_o = [f for f in obv if any(fam_of[id(r)] == f for r in rev)]
            choices = [[r for r in rev if fam_of[id(r)] == f and val[id(r)] == obv[f]] for f in fams_o]
            if fams_o and all(choices):
                for pick in itertools.product(*choices):
                    if len(set(map(id, pick))) < len(pick):
                        continue
                    rest = [r for r in rev if all(r is not x for x in pick)]
                    if not rest:
                        continue
                    for g in rev:
                        fg = fam_of[id(g)]
                        others = [r for r in rev if r is not g and fam_of[id(r)] == fg]
                        if any(fam_of[id(r)] != fg for r in rest if r is not g):
                            continue
                        if others and val[id(g)] == sum(val[id(r)] for r in others):
                            res = {f: (obv[f], val[id(x)]) for f, x in zip(fams_o, pick)}
                            return {"balanced": True, "level": "L2", "nontrivial": True, "fam_of": fam_of,
                                    "sums": res, "dropped": drop, "two": set(fams_o), "gran_total": g.lid,
                                    "subtotales": [x.lid for x in pick]}
        # ---- L3 (una sola familia): gran total del reverso = Σ anverso + Σ demás líneas del reverso ----
        fams_all = {fam_of[id(n)] for n in kept}
        if len(fams_all) == 1 and len(rev) >= 2:
            f = next(iter(fams_all))
            for g in rev:
                rest_rev = sum(val[id(r)] for r in rev if r is not g)
                if val[id(g)] == obv[f] + rest_rev:
                    return {"balanced": True, "level": "L3", "nontrivial": True, "fam_of": fam_of,
                            "sums": {f: (obv[f] + rest_rev, val[id(g)])}, "dropped": drop, "two": {f},
                            "gran_total": g.lid}
        if best is None:
            best = {"balanced": False, "level": None, "nontrivial": nontriv, "fam_of": fam_of, "sums": res,
                    "dropped": drop, "two": two}
    return best


def eval_pseudo(ps: Pseudo, tables):
    """Ecuación intra-caso X.a = Σ hojas; devuelve (familia que cuadra o None, no_trivial)."""
    ct = cnt_of(ps.total)
    cc = Counter()
    for x in ps.comps:
        cc.update(cnt_of(x))
    nontriv = ct != cc
    for f in ps.families:
        if all(s in tables[f] for s in set(ct) | set(cc)) and side_value(ct, tables[f]) == side_value(cc, tables[f]):
            return f, nontriv
    return None, nontriv


def score(cases, pseudos, tables):
    nt = sum(1 for c in cases if (e := evaluate(c, tables))["balanced"] and e["nontrivial"])
    npz = 0
    for ps in pseudos:
        f, ntv = eval_pseudo(ps, tables)
        npz += bool(f) and ntv
    return nt + npz, nt, npz


def with_override(tables, fam, overrides):
    t = {f: dict(v) for f, v in tables.items()}
    for s, v in overrides.items():
        if s in t[fam]:
            t[fam][s] = Fr(v)
    return t


MULT_K = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 30, 60]
FRAC_K = [2, 3, 4, 5, 6, 8, 10, 12, 15, 16, 20, 24, 30, 32, 40, 45, 48, 60, 72, 80, 90, 120, 180, 240]


def candidates(tables, fam, sign):
    cur = tables[fam][sign]
    out = {cur}
    if cur >= 1:
        vals = {v for v in tables[fam].values() if v >= 1}
        top = max(vals) * 10
        out |= {v * k for v in vals for k in MULT_K if v * k <= top}
        for sysv in V01N.values():
            if sign in sysv and sysv[sign] >= 1:
                out.add(sysv[sign])
    else:
        out |= {Fr(1, k) for k in FRAC_K}
        for sysv in V01N.values():
            if sign in sysv and sysv[sign] < 1:
                out.add(sysv[sign])
    return sorted(out)


def touching(cases, pseudos, fam, sign):
    sc = [c for c in cases if any(sign in n.signs() and fam in c.comp[id(n)] for n in c.notations)]
    sp = [p for p in pseudos if fam in p.families and any(sign in x.signs() for x in [p.total] + p.comps)]
    return sc, sp


def profile(cases, pseudos, tables, fam, sign):
    sc, sp = touching(cases, pseudos, fam, sign)
    rows = []
    for v in candidates(tables, fam, sign):
        t2 = with_override(tables, fam, {sign: v})
        rows.append((score(sc, sp, t2)[0], v))
    rows.sort(key=lambda x: (-x[0], abs(float(x[1]) - float(tables[fam][sign]))))
    return len(sc) + len(sp), rows


def random_tables(tables, rng, mode):
    """Modelo nulo: 'perm' permuta valores entre signos de cada familia; 'factores' sortea factores."""
    t = {f: dict(v) for f, v in tables.items()}
    for f in FIT_FAMILIES:
        signs = sorted(t[f], key=lambda s: t[f][s])
        if mode == "perm":
            vals = [t[f][s] for s in signs]
            rng.shuffle(vals)
            t[f] = dict(zip(signs, vals))
        else:
            base = BASE[f]
            hi = [s for s in signs if t[f][s] > 1]
            lo = [s for s in signs if t[f][s] < 1]
            v = Fr(1)
            for s in hi:
                v *= rng.choice([2, 3, 4, 5, 6, 10, 12])
                t[f][s] = v
            for s in lo:
                t[f][s] = Fr(1, rng.choice(FRAC_K))
            t[f][base] = Fr(1)
    return t


# ---------------------------------------------------------------------------------------------
# Evidencia de orden y conteo máximo (independiente de las sumas)
# ---------------------------------------------------------------------------------------------
def order_and_counts(tablets, tables):
    prec = defaultdict(Counter)
    maxc = defaultdict(Counter)
    for t in tablets.values():
        if t.meta.get("genre") != "Administrative" or t.has_q:
            continue
        for n in t.notations:
            if n.damaged or not n.qty:
                continue
            c = compat(n, tables)
            if len(c) != 1:
                continue
            f = next(iter(c))
            seq = [(s, k) for k, s, _ in n.qty]
            for i, (s, k) in enumerate(seq):
                maxc[f][(s, k)] += 1
                for s2, _ in seq[i + 1:]:
                    if s2 != s:
                        prec[f][(s, s2)] += 1
    return prec, maxc


def audit_signs(tablets, used_balanced, tables):
    tok_total, tok_qty, tok_text, tok_comp = Counter(), Counter(), Counter(), Counter()
    ex_qty, ex_text = defaultdict(list), defaultdict(list)
    RE_IN = re.compile(r"(\d+)\((N\d+)")
    for t in tablets.values():
        if t.meta.get("genre") != "Administrative" or t.has_q:
            continue
        for n in t.notations:
            for c, s, tok in n.qty:
                b = re.match(r"N\d+", s).group(0) if s.startswith("N") else s
                tok_total[b] += 1
                tok_qty[b] += 1
                if len(ex_qty[b]) < 2:
                    ex_qty[b].append(f"{t.p} {n.raw[:70]}")
            for c, s in n.text_numerals:
                b = re.match(r"N\d+", s).group(0) if s.startswith("N") else s
                tok_total[b] += 1
                tok_text[b] += 1
                if len(ex_text[b]) < 2:
                    ex_text[b].append(f"{t.p} {n.raw[:70]}")
            for comp in n.compounds_qty + n.compounds_text:
                for m in RE_IN.finditer(comp):
                    tok_total[m.group(2)] += 1
                    tok_comp[m.group(2)] += 1
    fam_of_sign = defaultdict(list)
    for f in FAMILIES:
        for s, v in tables[f].items():
            fam_of_sign[re.match(r"N\d+", s).group(0)].append(f"{SUBSYS.get(f, {}).get(s, f)}:{s}={fmt(v)}")
    v01_of_sign = defaultdict(list)
    for x, tb in V01.items():
        for s, v in tb.items():
            v01_of_sign[re.match(r"N\d+", s).group(0)].append(f"{x}:{s}={fmt(v)}")
    rows = []
    for b, n in tok_total.most_common(45):
        rows.append({"signo": b, "tokens_admin": n, "en_cantidad": tok_qty[b], "tras_coma": tok_text[b],
                     "en_compuestos": tok_comp[b], "tabla_verificada": fam_of_sign.get(b, []),
                     "en_v01": v01_of_sign.get(b, []), "ecuaciones_que_cuadran_y_dependen_del_signo": used_balanced[b],
                     "ej_cantidad": ex_qty[b], "ej_tras_coma": ex_text[b]})
    return rows


def audit_u4(tablets):
    forms, pos = Counter(), Counter()
    examples = defaultdict(list)
    lines_with = 0
    for t in tablets.values():
        if t.meta.get("genre") != "Administrative" or t.has_q:
            continue
        for n in t.notations:
            hit = False
            for where, comps in (("cantidad", n.compounds_qty), ("calificacion", n.compounds_text)):
                for comp in comps:
                    if "U4" not in comp or not re.search(r"\(N\d+", comp):
                        continue
                    hit = True
                    shape = re.sub(r"\d+\((N\d+)\)", r"n(\1)", comp)
                    forms[shape] += 1
                    pos[(shape, where)] += 1
                    if len(examples[shape]) < 3:
                        examples[shape].append(f"{t.p} {n.raw[:80]}")
            lines_with += hit
    return forms, pos, examples, lines_with


def en_patterns(tablets):
    """Uruk IV, cúmulo EN: pares (anverso → reverso) en tablillas intactas de una sola entrada."""
    pat = Counter()
    ex = defaultdict(list)
    for t in tablets.values():
        if t.meta.get("genre") != "Administrative":
            continue
        ov = [n for n in t.notations if n.surface in ("obverse", "reverse") and n.qty]
        if not ov or any(n.damaged for n in ov):
            continue
        sg = set().union(*[n.signs() for n in ov])
        if not sg & {"N07~a", "N07~b", "N09", "N11", "N12"}:
            continue
        o = " + ".join(" ".join(t2 for _, _, t2 in n.qty) for n in ov if n.surface == "obverse")
        r = " + ".join(" ".join(t2 for _, _, t2 in n.qty) for n in ov if n.surface == "reverse")
        if o and r:
            pat[(o, r)] += 1
            if len(ex[(o, r)]) < 4:
                ex[(o, r)].append(t.p)
    return [{"anverso": k[0], "reverso": k[1], "n": v, "P": ex[k]} for k, v in pat.most_common(15)]


# ---------------------------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------------------------
def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sublabel(fam, signs):
    if fam == "SB":
        lab = {SUBSYS["SB"].get(s) for s in signs} - {None}
        return "+".join(sorted(lab)) if lab else "S/B (solo N01/N14/N34)"
    if fam == "SE":
        lab = sorted({SUBSYS["SE"].get(s, "?") for s in signs}, key=lambda x: ["ŠE", "ŠE′", "ŠE″", "ŠE*", "?"].index(x))
        return "+".join(lab)
    return fam


def main() -> None:
    import random
    cat, tablets = load_corpus()
    snapshot = {"cdli_uruk_raw.atf": sha256(ATF), "cdli_uruk_cat.csv": sha256(CAT)}
    print(f"bloques ATF: {len(tablets)}; sha256 atf={snapshot['cdli_uruk_raw.atf'][:16]}…")

    tables = {f: dict(t) for f, t in H0.items()}
    cases, pseudos, stats, excluded = build_cases(tablets, tables)
    print("Selección:", dict(stats))
    print(f"casos tablilla: {len(cases)} (A={sum(c.tier == 'A' for c in cases)}, H={sum(c.tier == 'H' for c in cases)}); "
          f"ecuaciones intra-caso: {len(pseudos)} (A={sum(p.tier == 'A' for p in pseudos)})")
    prec, maxc = order_and_counts(tablets, tables)

    def alt_scores(tb):
        rows = []
        for label, fam, ov in ALTERNATIVES:
            t2 = with_override(tb, fam, ov)
            sc, sp = [], []
            for s in ov:
                a, b = touching(cases, pseudos, fam, s)
                sc += [c for c in a if c not in sc]
                sp += [p for p in b if p not in sp]
            rows.append({"alternativa": label, "familia": fam, "casos_que_tocan": len(sc) + len(sp),
                         "cuadran_entre_los_que_tocan": score(sc, sp, t2)[0], "cuadran_total": score(cases, pseudos, t2)[0]})
        return rows

    s0 = score(cases, pseudos, tables)
    alt0 = alt_scores(tables)
    print(f"\nH0: ecuaciones no triviales que cuadran: {s0[0]} (tablillas {s0[1]}, intra-caso {s0[2]})")

    # -------- duelo S (N45/N48) restringido a la familia S/B --------
    # En el puntaje conjunto ŠE "rescata" las ecuaciones con N48 = 10×N34 (ŠE también tiene N48 = 10×N34),
    # así que las dos variantes de S empatan. Aquí cada ecuación con N45/N48/N50 se evalúa SOLO como S/B.
    duel_alts = {"A": ("N45=600, N48=3600 (H0, recuerdo de Englund)", {"N45": 600, "N48": 3600, "N50": 36000}),
                 "B": ("N48=600, N45=3600 (v0.1 + orden de escritura)", {"N48": 600, "N45": 3600, "N50": 36000})}
    duel = {"A": [], "B": []}
    duel_items = []
    s_signs = {"N45", "N48", "N50"}
    for c in cases:
        if not any(n.signs() & s_signs for n in c.notations) or not all("SB" in compat(n, tables) for n in c.notations):
            continue
        cc = Case(c.p, c.tier, c.notations, c.comp, [{id(n): "SB" for n in c.notations}], frozenset({"SB"}), c.groups)
        duel_items.append(("T", c.p, cc))
    for ps in pseudos:
        if "SB" in ps.families and any(x.signs() & s_signs for x in [ps.total] + ps.comps):
            duel_items.append(("I", ps.p, Pseudo(ps.p, ps.tier, ps.total, ps.comps, ["SB"])))
    duel_rows = []
    for kind, p, obj in duel_items:
        row = {"tipo": "tablilla" if kind == "T" else f"intra-caso {obj.total.lid}", "p": p}
        for k, (lab, ov) in duel_alts.items():
            tb = with_override(tables, "SB", ov)
            if kind == "T":
                e = evaluate(obj, tb)
                ok = e["balanced"] and e["nontrivial"]
            else:
                f, ntv = eval_pseudo(obj, tb)
                ok = bool(f) and ntv
            row[k] = ok
            if ok:
                duel[k].append(p)
        txt = " ".join(n.text for n in (obj.notations if kind == "T" else [obj.total] + obj.comps))
        row["texto"] = txt[:90]
        duel_rows.append(row)
    print(f"Duelo S (solo S/B): A {duel_alts['A'][0]} → {len(duel['A'])}; B {duel_alts['B'][0]} → {len(duel['B'])}; "
          f"ecuaciones con N45/N48/N50: {len(duel_items)}")
    s_decision = "A"
    if len(duel["B"]) > len(duel["A"]):
        s_decision = "B"
        for s, v in duel_alts["B"][1].items():
            tables["SB"][s] = Fr(v)
        print("  → se adopta B para S: N48=600, N45=3600 (N50=36000 por orden de escritura)")

    # -------- ascenso por coordenadas (solo familias con totales) --------
    history = []
    for rnd in range(4):
        changed = False
        for fam in FIT_FAMILIES:
            for sign in sorted(tables[fam], key=lambda s: tables[fam][s]):
                if sign == BASE[fam]:
                    continue
                n_t, rows = profile(cases, pseudos, tables, fam, sign)
                if not n_t:
                    continue
                cur = next(sc for sc, v in rows if v == tables[fam][sign])
                best_sc, best_v = rows[0]
                if best_v != tables[fam][sign] and best_sc - cur >= 3:
                    history.append({"ronda": rnd, "familia": fam, "signo": sign, "de": fmt(tables[fam][sign]),
                                    "a": fmt(best_v), "cuadran": [cur, best_sc], "casos_que_tocan": n_t})
                    print(f"  ajuste r{rnd}: {fam} {sign}: {fmt(tables[fam][sign])} -> {fmt(best_v)} ({cur} -> {best_sc} de {n_t})")
                    tables[fam][sign] = best_v
                    changed = True
        if not changed:
            break
    s1 = score(cases, pseudos, tables)
    print(f"Tabla verificada: {s1[0]} (tablillas {s1[1]}, intra-caso {s1[2]}); H0: {s0[0]}")
    alt1 = alt_scores(tables)
    print("\nAlternativas cara a cara (tabla final con sustitución):")
    for r in alt1:
        print(f"  {r['cuadran_total']:4d} total | {r['cuadran_entre_los_que_tocan']:3d}/{r['casos_que_tocan']:3d} | {r['alternativa']}")

    # -------- modelos nulos --------
    rng = random.Random(20261209)
    nulls = {}
    null_hits = Counter()  # especificidad: en cuántas tablas aleatorias ('factores') cuadra cada ecuación
    N_NULL = 200
    for mode in ("perm", "factores"):
        vals = []
        for _ in range(N_NULL):
            tb = random_tables(tables, rng, mode)
            nt = 0
            for c in cases:
                e = evaluate(c, tb)
                if e["balanced"] and e["nontrivial"]:
                    nt += 1
                    if mode == "factores":
                        null_hits[("T", c.p)] += 1
            for i, ps in enumerate(pseudos):
                f, ntv = eval_pseudo(ps, tb)
                if f and ntv:
                    nt += 1
                    if mode == "factores":
                        null_hits[("I", i)] += 1
            vals.append(nt)
        nulls[mode] = {"n": len(vals), "media": round(sum(vals) / len(vals), 2), "max": max(vals),
                       "p_valor": round((1 + sum(v >= s1[0] for v in vals)) / (1 + len(vals)), 4)}
    print("Modelo nulo (200 tablas aleatorias):", nulls, "observado:", s1[0])
    INFORMATIVA = 0.05  # cuadra en ≤5 % de las tablas aleatorias con el mismo orden de signos

    # -------- v0.1 con la misma maquinaria --------
    t_v01 = {f: {s: Fr(v) for s, v in V01F[f].items()} for f in FAMILIES}
    cases01, pseudos01, _, _ = build_cases(tablets, t_v01)
    s_v01 = score(cases01, pseudos01, t_v01)
    v01_bal = {c.p for c in cases01 if (e := evaluate(c, t_v01))["balanced"] and e["nontrivial"]}
    print(f"v0.1 (misma maquinaria): {s_v01[0]} (tablillas {s_v01[1]}, intra-caso {s_v01[2]}); evaluables {len(cases01)}")

    # -------- evidencia por signo --------
    sign_evidence = {}
    for fam in FAMILIES:
        for sign in sorted(tables[fam], key=lambda s: tables[fam][s]):
            n_t, rows = (0, [])
            if sign != BASE[fam]:
                n_t, rows = profile(cases, pseudos, tables, fam, sign)
            cur = tables[fam][sign]
            cur_sc = next((sc for sc, v in rows if v == cur), 0)
            runner = next(((sc, v) for sc, v in rows if v != cur), (0, None))
            mc = {k: v for (s, k), v in maxc[fam].items() if s == sign}
            if sign == BASE[fam]:
                status = "unidad_base"
            elif fam not in FIT_FAMILIES:
                status = "no_evaluable_por_sumas"
            elif cur_sc >= 3 and cur_sc - runner[0] >= 2:
                status = "verificado_por_sumas"
            elif cur_sc >= 1 and cur_sc > runner[0]:
                status = "apoyo_debil_por_sumas"
            elif cur_sc >= 1:
                status = "empate_en_sumas"
            else:
                status = "sin_evidencia_de_sumas"
            sign_evidence[(fam, sign)] = {
                "valor": fmt(cur), "subsistema": SUBSYS.get(fam, {}).get(sign, fam), "estado": status,
                "casos_que_tocan": n_t, "cuadran_con_este_valor": cur_sc,
                "mejor_alternativa": None if runner[1] is None else {"valor": fmt(runner[1]), "cuadran": runner[0]},
                "perfil_top5": [{"valor": fmt(v), "cuadran": sc} for sc, v in rows[:5]],
                "conteo_max_en_notaciones_exclusivas": max(mc) if mc else None,
                "histograma_conteos": dict(sorted(mc.items())),
            }

    if s_decision == "B":
        for s in ("N48", "N45"):
            sign_evidence[("SB", s)]["estado"] = "decidido_por_duelo_S"
            sign_evidence[("SB", s)]["duelo_S"] = {duel_alts[k][0]: sorted(v) for k, v in duel.items()}
    ev08 = sign_evidence[("GAN2", "N08")]
    if ev08["conteo_max_en_notaciones_exclusivas"] and ev08["conteo_max_en_notaciones_exclusivas"] >= 4:
        ev08["estado"] = "no_resuelto"
        ev08["nota"] = (f"conteos de N08 hasta {ev08['conteo_max_en_notaciones_exclusivas']} en notaciones GAN2: "
                        "incompatible con N08 = 1/4 de N01; ninguna ecuación lo aísla (se cancela)")

    # -------- evaluación final por familia / subsistema --------
    final_eval = {c.p: evaluate(c, tables) for c in cases}
    sign_examples = defaultdict(list)  # (familia, signo) -> P de ecuaciones informativas que cuadran
    bal_rows = []
    per = defaultdict(Counter)
    used_balanced = Counter()
    for c in cases:
        e = final_eval[c.p]
        fams = sorted(e["two"]) if e["two"] else sorted(set(e["fam_of"].values()))
        for f in fams:
            signs = set().union(*[n.signs() for n in c.notations if e["fam_of"][id(n)] == f])
            lab = sublabel(f, signs)
            per[lab][f"evaluables_{c.tier}"] += 1
            if e["balanced"]:
                per[lab][f"cuadran_{c.tier}"] += 1
                if e["nontrivial"]:
                    per[lab][f"no_trivial_{c.tier}"] += 1
                    per[lab][f"nivel_{e['level']}_{c.tier}"] += 1
                    if null_hits[("T", c.p)] / N_NULL <= INFORMATIVA:
                        per[lab][f"informativas_{c.tier}"] += 1
                    if c.p in v01_bal:
                        per[lab][f"v01_cuadra_{c.tier}"] += 1
        if e["balanced"] and e["nontrivial"]:
            bal_rows.append({"p": c.p, "tier": c.tier, "nivel": e["level"],
                             "frac_nulo": round(null_hits[("T", c.p)] / N_NULL, 3),
                             "sistemas": [sublabel(f, set().union(*[n.signs() for n in c.notations if e["fam_of"][id(n)] == f]))
                                          for f in sorted(e["two"])],
                             "v01_cuadra": c.p in v01_bal,
                             "sumas": {f: [fmt(a), fmt(b)] for f, (a, b) in e["sums"].items()}})
            for n in c.notations:
                for s in n.signs():
                    used_balanced[re.match(r"N\d+", s).group(0)] += 1
                    ex = sign_examples[(e["fam_of"][id(n)], s)]
                    if c.p not in ex and len(ex) < 8 and null_hits[("T", c.p)] / N_NULL <= INFORMATIVA:
                        ex.append(c.p)
    v01_only = sorted(v01_bal - {r["p"] for r in bal_rows})
    pseudo_rows = []
    for i, ps in enumerate(pseudos):
        f, ntv = eval_pseudo(ps, tables)
        sg = set().union(*[x.signs() for x in [ps.total] + ps.comps])
        lab = sublabel(f or ps.families[0], sg)
        per[lab][f"intracaso_{ps.tier}"] += 1
        if f and ntv:
            per[lab][f"intracaso_cuadran_no_trivial_{ps.tier}"] += 1
            spec = null_hits[("I", i)] / N_NULL
            if spec <= INFORMATIVA:
                per[lab][f"intracaso_informativas_{ps.tier}"] += 1
            pseudo_rows.append({"p": ps.p, "tier": ps.tier, "sistema": lab, "frac_nulo": round(spec, 3),
                                "total": ps.total.short(),
                                "componentes": [x.short() for x in ps.comps]})
            for s in sg:
                used_balanced[re.match(r"N\d+", s).group(0)] += 1
                ex = sign_examples[(f, s)]
                tag = f"{ps.p} ({ps.total.lid})"
                if tag not in ex and len(ex) < 8 and spec <= INFORMATIVA:
                    ex.append(tag)
    print("\nPor (sub)sistema:")
    for lab in sorted(per):
        print(f"  {lab:28} {dict(per[lab])}")
    print(f"  cuadran con v0.1 y NO con la tabla verificada: {v01_only}")

    # -------- casi-cuadres para S (N45/N48) --------
    near = []
    alts_s = [a for a in ALTERNATIVES if a[0].startswith("S:")]
    for c in cases:
        if not any({"N45", "N48"} & n.signs() for n in c.notations):
            continue
        for fam in ("SB", "SE"):
            if not all(fam in c.comp[id(n)] for n in c.notations):
                continue
            row = {"p": c.p, "familia": fam, "tier": c.tier}
            for label, af, ov in (alts_s if fam == "SB" else [("ŠE verificada", "SE", {})]):
                tb = with_override(tables, af, ov)
                o, r = Counter(), Counter()
                for n in c.notations:
                    (o if n.surface == "obverse" else r).update(cnt_of(n))
                so, sr = side_value(o, tb[fam]), side_value(r, tb[fam])
                row[label] = {"anverso": fmt(so), "reverso": fmt(sr), "delta": fmt(so - sr),
                              "error_rel": round(abs(float(so - sr)) / float(max(so, sr)), 5) if max(so, sr) else None}
            near.append(row)

    # -------- errores de escriba candidatos --------
    err = []
    for c in cases:
        e = final_eval[c.p]
        if e["balanced"] or not c.exclusive:
            continue
        for f, (so, sr) in e["sums"].items():
            d = abs(so - sr)
            if f not in FIT_FAMILIES:  # EN: el reverso no es un total; no hay "error" que detectar
                continue
            if d and any(d in (v, 2 * v) for v in tables[f].values()):
                unit = [f"{'2×' if d == 2 * v else ''}{s}" for s, v in tables[f].items() if d in (v, 2 * v)]
                err.append({"p": c.p, "tier": c.tier, "familia": f, "tipo": "anverso≠reverso", "anverso": fmt(so),
                            "reverso": fmt(sr), "delta": fmt(so - sr), "delta_como_unidad": unit})
    for ps in pseudos:
        f, ntv = eval_pseudo(ps, tables)
        if f or len(ps.families) != 1:
            continue
        fam = ps.families[0]
        ct = cnt_of(ps.total)
        cc = Counter()
        for x in ps.comps:
            cc.update(cnt_of(x))
        a, b = side_value(ct, tables[fam]), side_value(cc, tables[fam])
        d = abs(a - b)
        if d and any(d == v for v in tables[fam].values()) and max(a, b) > 3 * d:
            err.append({"p": ps.p, "tier": ps.tier, "familia": fam, "tipo": f"intra-caso {ps.total.lid}",
                        "anverso": fmt(a), "reverso": fmt(b), "delta": fmt(a - b),
                        "delta_como_unidad": [s for s, v in tables[fam].items() if d == v]})
    print(f"\nCandidatos a error de escriba: {len(err)}")

    sign_audit = audit_signs(tablets, used_balanced, tables)
    forms, pos, u4_examples, u4_lines = audit_u4(tablets)
    en_pat = en_patterns(tablets)

    # -------- anexo de controles --------
    def render(c: Case):
        e = final_eval[c.p]
        t = tablets[c.p]
        period = re.sub(r"\s*\(.*", "", t.meta.get("period", ""))
        L = [f"#### {c.p} — {t.meta.get('designation', '')} ({period}; "
             f"{t.meta.get('provenience', '')}; tier {c.tier}; nivel {e['level']})", "", "```"]
        for n in c.notations:
            mark = "  ⟵ componente colapsado" if id(n) in e["dropped"] else ""
            L.append(f"{n.surface[:3]} c{n.column} {n.raw[:110]}{mark}")
        L += ["```", ""]
        for n in c.notations:
            f = e["fam_of"][id(n)]
            if id(n) in e["dropped"]:
                continue
            tb = tables[f]
            ex = " + ".join(f"{k}×{s}" for k, s, _ in n.qty)
            L.append(f"- {n.surface[:3]} c{n.column} {n.lid}: {ex} = **{fmt(side_value(cnt_of(n), tb))}** "
                     f"[{sublabel(f, n.signs())}]")
        lhs = {"L2": ("Σ anverso", "subtotal del reverso"), "L3": ("Σ anverso + demás líneas del reverso", "gran total")}
        a_lab, b_lab = lhs.get(e["level"], ("Σ anverso", "Σ reverso"))
        for f, (a, b) in e["sums"].items():
            L.append(f"- **{f}: {a_lab} = {fmt(a)}; {b_lab} = {fmt(b)} → "
                     f"{'CUADRA' if a == b else f'NO cuadra (Δ = {fmt(a - b)})'}**")
        if e.get("gran_total") and e["level"] == "L2":
            L.append(f"- Gran total en reverso `{e['gran_total']}` = Σ de las demás líneas del reverso.")
        elif e.get("gran_total"):
            L.append(f"- Gran total en reverso `{e['gran_total']}`.")
        L.append(f"- Especificidad: también cuadra en {100 * null_hits[('T', c.p)] / N_NULL:.1f} % de {N_NULL} tablas "
                 f"aleatorias (mismo orden de signos, factores sorteados).")
        L.append(f"- v0.1 (misma maquinaria): {'cuadra' if c.p in v01_bal else 'NO cuadra / no evaluable'}")
        return "\n".join(L) + "\n"

    anexo = ["# Anexo — controles positivos y casos de error (generado por `verificar_metrologia.py`)", "",
             "Valores en unidades base de cada sistema con la tabla verificada. Tier A = ningún numeral dañado en "
             "anverso/reverso; tier H = algún numeral marcado `#` (dañado pero legible). Sin lagunas `$ … broken`.", ""]
    by_lab = defaultdict(list)
    for r in bal_rows:
        by_lab[" | ".join(r["sistemas"])].append(r)
    controls = {}
    case_by_p = {c.p: c for c in cases}

    def rich(r):
        c = case_by_p[r["p"]]
        return (r["tier"] != "A", not (r["nivel"] != "L1" or len(r["sistemas"]) > 1), -len(set().union(*[n.signs() for n in c.notations])), r["p"])
    for lab in sorted(by_lab, key=lambda k: -len(by_lab[k])):
        rows = sorted(by_lab[lab], key=rich)
        controls[lab] = [r["p"] for r in rows]
        anexo += [f"## {lab} — {len(rows)} tablillas cuadran (no trivial)", ""]
        for r in rows[:5]:
            anexo.append(render(case_by_p[r["p"]]))
    anexo += [f"## Ecuaciones intra-caso `X.a = Σ X.b…` que cuadran (no triviales): {len(pseudo_rows)}", ""]
    for r in pseudo_rows[:40]:
        anexo.append(f"- {r['p']} [{r['sistema']}, tier {r['tier']}, nulo {100 * r['frac_nulo']:.1f} %]: `{r['total']}` = "
                     + " + ".join(f"`{x}`" for x in r["componentes"]))
    anexo += ["", f"## Candidatos a error aritmético (Δ = 1 o 2 unidades de un signo): {len(err)}", ""]
    for x in err:
        anexo.append(f"- {x['p']} [{x['familia']}, {x['tipo']}, tier {x['tier']}]: {x['anverso']} vs {x['reverso']} "
                     f"(Δ = {x['delta']} = {', '.join(x['delta_como_unidad'])})")
    anexo += ["", "### Detalle de los candidatos anverso≠reverso", ""]
    for x in err:
        if x["tipo"] == "anverso≠reverso":
            anexo.append(render(case_by_p[x["p"]]))
    anexo += ["## Casi-cuadres con N45/N48 (comparación de alternativas S)", "", "```",
              json.dumps(near, ensure_ascii=False, indent=1), "```"]
    (OUT / "anexo_controles.md").write_text("\n".join(anexo) + "\n", encoding="utf-8")

    # -------- JSON --------
    order_out = {}
    for f in FAMILIES:
        signs = sorted(tables[f], key=lambda s: tables[f][s])
        viol = []
        for i, a in enumerate(signs):
            for b in signs[i + 1:]:
                if prec[f][(a, b)]:
                    viol.append({"menor_escrito_antes_que_mayor": f"{a} antes que {b}", "n": prec[f][(a, b)],
                                 "orden_descendente_n": prec[f][(b, a)]})
        order_out[f] = {"orden_ascendente": signs, "violaciones": viol}
    tv = {
        "version": "ronda1-verificada",
        "snapshot_sha256": snapshot,
        "convencion": ("valor exacto en unidades base del sistema ('num/den'); factor = valor / valor del signo "
                       "inmediatamente inferior en el mismo subsistema"),
        "advertencia_bibliografica": ("H0 = recuerdo de Damerow & Englund (1987) y Englund (1998), NO leído en la fuente "
                                      "en esta ronda (sin acceso web). 'estado' refleja SOLO evidencia del corpus CDLI."),
        "familias_de_computo": {"SB": "S y B fusionados para el cálculo (N01/N14/N34 idénticos)",
                                "SE": "ŠE, ŠE′, ŠE″, ŠE* agrupados (se totalizan juntos, unidades 1:1)"},
        "sistemas": {},
    }
    for f in FAMILIES:
        signs = sorted(tables[f], key=lambda s: tables[f][s])
        out = {}
        prev_by_sub = {}
        for s in signs:
            sub = SUBSYS.get(f, {}).get(s, "S/B" if f == "SB" and s in ("N01", "N14", "N34") else f)
            v = tables[f][s]
            chain_prev = None
            if v > 1:  # factores en cadena solo para múltiplos; las fracciones se dan como fracción de la unidad
                chain_prev = prev_by_sub.get(sub) or (prev_by_sub.get("S/B") if f == "SB" else None)
            ev = sign_evidence[(f, s)]
            out[s] = {**ev, "anterior_en_cadena": chain_prev,
                      "factor_desde_anterior": fmt(v / tables[f][chain_prev]) if chain_prev else None,
                      "fraccion_de_la_unidad_base": fmt(v) if v < 1 else None,
                      "ejemplos_P_informativos": sign_examples.get((f, s), []),
                      "valor_h0": fmt(H0[f][s]),
                      "valor_v01": fmt(V01F[f][s]) if s in V01F[f] else None}
            if v >= 1:
                prev_by_sub[sub] = s
        tv["sistemas"][f] = {"etiqueta": LABELS[f], "unidad_base": BASE[f], "signos": out,
                             "orden_de_escritura": order_out[f]}
    tv["decisiones"] = [{
        "tema": "S: N45 vs N48",
        "decision": duel_alts[s_decision][0],
        "duelo_solo_SB": {duel_alts[k][0]: len(v) for k, v in duel.items()},
        "evidencia_adicional": "orden de escritura, conteo máximo de N48 en S y casi-cuadres (ver informe.md §2)",
    }]
    tv["tablillas_por_subsistema"] = {lab: dict(v) for lab, v in per.items()}
    tv["controles_positivos"] = controls
    (OUT / "tablas_verificadas.json").write_text(json.dumps(tv, ensure_ascii=False, indent=2), encoding="utf-8")

    resultados = {
        "seleccion": dict(stats), "no_asignables": excluded["no_asignable"],
        "n_casos": len(cases), "n_intracaso": len(pseudos),
        "score_H0": s0, "score_verificada": s1, "score_v01_misma_maquinaria": s_v01,
        "v01_evaluables": len(cases01), "ajustes": history, "modelo_nulo": nulls,
        "duelo_S": {"alternativas": {k: v[0] for k, v in duel_alts.items()},
                    "cuadran": {k: sorted(v) for k, v in duel.items()}, "decision": s_decision,
                    "detalle": duel_rows},
        "alternativas_H0": alt0, "alternativas_final": alt1,
        "tablillas_que_cuadran": bal_rows, "intracaso_que_cuadran": pseudo_rows,
        "v01_cuadra_y_verificada_no": v01_only, "casi_cuadres_N45_N48": near,
        "errores_candidatos": err, "auditoria_signos": sign_audit, "patrones_EN": en_pat,
        "u4": {"lineas_con_compuesto_U4_numerico": u4_lines, "formas": forms.most_common(40),
               "posicion": [[k[0], k[1], v] for k, v in pos.most_common(60)],
               "ejemplos": {k: v for k, v in u4_examples.items() if forms[k] >= 3}},
    }
    (OUT / "resultados.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2, default=str),
                                         encoding="utf-8")

    print("\nEstado por signo (valor[estado cuadran/tocan; mejor alternativa]):")
    for f in FAMILIES:
        print(f"  {f}: " + "; ".join(
            f"{s}={sign_evidence[(f, s)]['valor']}[{sign_evidence[(f, s)]['estado'][:14]} "
            f"{sign_evidence[(f, s)]['cuadran_con_este_valor']}/{sign_evidence[(f, s)]['casos_que_tocan']}"
            f"{'; alt ' + sign_evidence[(f, s)]['mejor_alternativa']['valor'] + '→' + str(sign_evidence[(f, s)]['mejor_alternativa']['cuadran']) if sign_evidence[(f, s)]['mejor_alternativa'] else ''}"
            f"; max {sign_evidence[(f, s)]['conteo_max_en_notaciones_exclusivas']}]"
            for s in sorted(tables[f], key=lambda s: tables[f][s])))
    print("U4 formas top:", forms.most_common(10))
    print("EN patrones:", [(r["anverso"], r["reverso"], r["n"]) for r in en_pat[:6]])


if __name__ == "__main__":
    main()
