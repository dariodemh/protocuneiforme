"""Clean-room replication of P01 whole-tablet arithmetic audit.
Usage: python audit_p01.py  -> writes p01_replica.csv, replica_resumen.json,
p01_replica_all.csv (diagnostics, every administrative tablet) in this folder."""
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from atfparse import parse_atf  # noqa: E402
from rules import (EXCLUDE_GENRES, NONMETRO, EN_CLUSTER, SYSTEMS, SYSTEMS_EXTRA)  # noqa: E402

RAW = r'C:\Users\D\Documents\GitHub\protocuneiforme\data\raw\cdli_api'
AUDITED = ('obverse', 'reverse')
SYS_ORDER = ['S', 'B', 'SE', 'GAN2', "S'"]  # D18: display/evaluation order only

LACUNA_DOLLAR = re.compile(r'broken|bloken|break|destroyed|missing|lost|defaced|not given|\[\.\.\.\]', re.I)

DEFAULT_CFG = dict(
    genre_mode='administrative_only',   # or 'not_excluded'
    lacuna_mode='surface',              # or 'strict' (any [...] / ... on audited surface)
    u4_days=False,                      # True: drop numerals of lines whose sign field has bare U4
    extra_systems=False,                # True: also B*
    l2_require_subtotals=True,
)


def fr(x):
    return str(x) if x.denominator != 1 else str(x.numerator)


def summed_numerals(line, cfg):
    out = []
    if cfg['u4_days'] and re.search(r'(^|[\s,])U4[#?!*]*(\s|,|$)', re.sub(r'\|[^|]*\|', ' ', line.body)):
        return out
    for n in line.numerals:
        if n.sign in NONMETRO or n.sign in EN_CLUSTER:
            continue
        out.append(n)
    return out


def line_damage(line, cfg):
    """returns ('none'|'hash'|'hard')"""
    nums = summed_numerals(line, cfg)
    hard = False
    hashed = False
    for n in nums:
        if n.bracketed or n.inserted or '?' in n.flags or n.count == 'n':
            hard = True
        elif '#' in n.flags:
            hashed = True
    if line.unknown_tokens:
        hard = True
    return 'hard' if hard else ('hash' if hashed else 'none')


def tablet_tier(t, cfg):
    reasons = []
    aud_lines = [l for l in t.lines if l.surface in AUDITED]
    dmg = [line_damage(l, cfg) for l in aud_lines if summed_numerals(l, cfg) or l.unknown_tokens]
    if 'hard' in dmg:
        reasons.append('hard_numeral_damage')
    lac = [d for d in t.dollar if d[0] in AUDITED and LACUNA_DOLLAR.search(d[1])]
    if lac:
        reasons.append('surface_lacuna($)')
    if any("'" in l.label for l in aud_lines):
        reasons.append('primed_labels')
    if cfg['lacuna_mode'] == 'strict':
        if any('...' in l.body for l in aud_lines):
            reasons.append('strict_lacuna([...])')
    if reasons:
        return 'excluded', reasons
    if 'hash' in dmg:
        return 'H', []
    return 'A', []


def numeral_value(n, table):
    if n.sign not in table:
        return None
    return int(n.count) * table[n.sign]


def line_value(line, table, cfg):
    v = Fraction(0)
    for n in summed_numerals(line, cfg):
        x = numeral_value(n, table)
        if x is None:
            return None
        v += x
    return v


def letters(part):
    m = re.match(r'^([A-Za-z]+)', part)
    return m.group(1).lower() if m else part


def build_cases(lines):
    """cases keyed by (column, first label part) in order; each a nested dict."""
    cases = {}
    order = []
    for l in lines:
        key = (l.column, l.label_parts[0] if l.label_parts else l.label)
        if key not in cases:
            cases[key] = {'own': [], 'children': {}, 'corder': []}
            order.append(key)
        node = cases[key]
        for part in l.label_parts[1:]:
            if part not in node['children']:
                node['children'][part] = {'own': [], 'children': {}, 'corder': []}
                node['corder'].append(part)
            node = node['children'][part]
        node['own'].append(l)
    return [cases[k] for k in order], order


def node_plain(node, val):
    return sum((val[id(l)] for l in node['own']), Fraction(0)) + \
        sum((node_plain(node['children'][c], val) for c in node['corder']), Fraction(0))


def node_has(node, has):
    return any(has[id(l)] for l in node['own']) or any(node_has(node['children'][c], has) for c in node['corder'])


def node_collapse(node, val, has):
    """D13: a node with its own numerals is its own total (descendants ignored).
    Otherwise, if the numeral-bearing children are exactly an 'a' group and a 'b'
    group, the 'a' group is the total (X.a = sum X.b).  Else sum the children."""
    if any(has[id(l)] for l in node['own']):
        return sum((val[id(l)] for l in node['own']), Fraction(0))
    kids = [c for c in node['corder'] if node_has(node['children'][c], has)]
    groups = defaultdict(list)
    for c in kids:
        groups[letters(c)].append(c)
    if set(groups) == {'a', 'b'}:
        return sum((node_collapse(node['children'][c], val, has) for c in groups['a']), Fraction(0))
    return sum((node_collapse(node['children'][c], val, has) for c in kids), Fraction(0))


def side_info(lines, table, cfg):
    val, has = {}, {}
    for l in lines:
        v = line_value(l, table, cfg)
        if v is None:
            return None
        val[id(l)] = v
        has[id(l)] = bool(summed_numerals(l, cfg))
    cases, _ = build_cases(lines)
    plain = sum(val.values(), Fraction(0))
    collapsed = sum((node_collapse(c, val, has) for c in cases), Fraction(0))
    entries = [node_collapse(c, val, has) for c in cases if node_has(c, has)]
    return dict(plain=plain, collapsed=collapsed, entries=entries)


def gate_gan2(t):
    txt = ' '.join(t.raw)
    if re.search(r'\d+\(N22[^)]*\)', txt):
        return True
    return re.search(r'(?<![A-Za-z0-9~])GAN2(?![0-9])', txt) is not None


def test_structures(O, R, cfg):
    """O, R: side_info dicts. Returns list of (structure, obv_value, rev_value)."""
    hits = []
    if O['plain'] == R['plain']:
        hits.append(('L1', O['plain'], R['plain']))
    else:
        for o in (O['plain'], O['collapsed']):
            for r in (R['plain'], R['collapsed']):
                if (o, r) != (O['plain'], R['plain']) and o == r:
                    hits.append(('L1c', o, r))
                    break
            if hits and hits[-1][0] == 'L1c':
                break
    ents = R['entries']
    obv_opts = sorted({O['plain'], O['collapsed']})
    for o in obv_opts:
        done = False
        for i, g in enumerate(ents):
            others = ents[:i] + ents[i + 1:]
            if g == o and len(others) >= 2 and g != 0:
                if (not cfg['l2_require_subtotals']) or sum(others, Fraction(0)) == g:
                    hits.append(('L2', o, g))
                    done = True
                    break
        if done:
            break
    for o in obv_opts:
        done = False
        for i, g in enumerate(ents):
            others = ents[:i] + ents[i + 1:]
            if len(others) >= 1 and g == o + sum(others, Fraction(0)) and o != 0:
                hits.append(('L3', o, g))
                done = True
                break
        if done:
            break
    return hits


def extra_structures(O, R):
    """Non-spec structures, reported separately (never counted as exact)."""
    out = []
    ents = R['entries']
    # Lsub: obverse sum restated as one reverse entry, and another reverse entry is
    # the grand total of the remaining reverse entries.
    for o in {O['plain'], O['collapsed']}:
        if len(ents) >= 2 and o in ents:
            out.append('Lsub(obv=one_rev_entry)')
            k = ents.index(o)
            for i, g in enumerate(ents):
                oth = [e for j, e in enumerate(ents) if j != i]
                if i != k and len(oth) >= 2 and sum(oth, Fraction(0)) == g:
                    out.append('L2b(obv=subtotal;grand=sum_rest)')
                    break
            break
    return out


def trivial_flags(obv_lines, rev_lines, cfg):
    o = [l for l in obv_lines if summed_numerals(l, cfg)]
    r = [l for l in rev_lines if summed_numerals(l, cfg)]
    if len(o) != 1 or len(r) != 1:
        return False, False
    key = lambda l: sorted((n.count, n.sign) for n in summed_numerals(l, cfg))  # noqa: E731
    same = key(o[0]) == key(r[0])
    strict = same and len(key(o[0])) == 1
    return same, strict


def run(cfg=None, write=True, tag=''):
    cfg = dict(DEFAULT_CFG, **(cfg or {}))
    tabs = parse_atf(os.path.join(RAW, 'cdli_uruk_raw.atf'))
    cat = {r['p_number']: r for r in csv.DictReader(open(os.path.join(RAW, 'cdli_uruk_cat.csv'), encoding='utf-8'))}
    systems = dict(SYSTEMS)
    if cfg['extra_systems']:
        systems.update(SYSTEMS_EXTRA)
    order = SYS_ORDER + [s for s in systems if s not in SYS_ORDER]
    stats = Counter()
    rows, allrows = [], []
    unknown_signs = Counter()
    for t in tabs:
        c = cat.get(t.p, {})
        genre = c.get('genre', '')
        if cfg['genre_mode'] == 'administrative_only':
            adm = genre == 'Administrative'
        else:
            adm = genre not in EXCLUDE_GENRES
        if not adm:
            continue
        stats['administrative_with_atf'] += 1
        diag = dict(p_number=t.p, period=c.get('period', ''), provenience=c.get('provenience', ''))
        if t.has_Q:
            stats['excluded_Q'] += 1
            allrows.append(dict(diag, stage='excluded_Q'))
            continue
        obv = [l for l in t.lines if l.surface == 'obverse']
        rev = [l for l in t.lines if l.surface == 'reverse']
        o_has = any(summed_numerals(l, cfg) for l in obv)
        r_has = any(summed_numerals(l, cfg) for l in rev)
        if not (o_has and r_has):
            stats['no_numerals_both_sides'] += 1
            allrows.append(dict(diag, stage='no_numerals_both_sides'))
            continue
        stats['numerals_both_sides'] += 1
        tier, reasons = tablet_tier(t, cfg)
        if tier == 'excluded':
            stats['excluded_damage'] += 1
            allrows.append(dict(diag, stage='excluded_damage', detail=';'.join(reasons)))
            continue
        stats['tier_' + tier] += 1
        signs = {n.sign for l in obv + rev for n in summed_numerals(l, cfg)}
        evaluable = []
        for s in order:
            if s == 'GAN2' and not gate_gan2(t):
                continue
            if all(x in systems[s] for x in signs):
                evaluable.append(s)
        if not evaluable:
            for x in signs:
                if not any(x in systems[s] for s in systems):
                    unknown_signs[x] += 1
            stats['no_system_' + tier] += 1
            # Sensitivity only (never counted as exact): partition lines by system.
            part_hits = []
            for s in order:
                if s == 'GAN2' and not gate_gan2(t):
                    continue
                ok = lambda l: all(n.sign in systems[s] for n in summed_numerals(l, cfg))  # noqa: E731
                o2 = [l for l in obv if ok(l)]
                r2 = [l for l in rev if ok(l)]
                if any(summed_numerals(l, cfg) for l in o2) and any(summed_numerals(l, cfg) for l in r2):
                    h = test_structures(side_info(o2, systems[s], cfg), side_info(r2, systems[s], cfg), cfg)
                    if h:
                        part_hits.append(s + ':' + '/'.join(x[0] for x in h))
            if part_hits:
                stats['no_system_partition_match_' + tier] += 1
            allrows.append(dict(diag, stage='no_covering_system', tier=tier,
                                detail='signs=' + ' '.join(sorted(signs)) +
                                       ('; partition_match=' + ','.join(part_hits) if part_hits else '')))
            continue
        stats['auditable_' + tier] += 1
        matched = []
        extras = set()
        first = None
        for s in evaluable:
            O = side_info(obv, systems[s], cfg)
            R = side_info(rev, systems[s], cfg)
            if first is None:
                first = (O, R)
            hits = test_structures(O, R, cfg)
            for e in extra_structures(O, R):
                extras.add(e)
            if hits:
                matched.append((s, hits))
        triv, triv_strict = trivial_flags(obv, rev, cfg)
        if matched:
            structs = []
            for s, hits in matched:
                for h in hits:
                    if h[0] not in structs:
                        structs.append(h[0])
            s0, h0 = matched[0]
            row = dict(p_number=t.p, tier=tier, status='exact_match', structure='|'.join(structs),
                       systems='|'.join(s for s, _ in matched), obverse_sum=fr(h0[0][1]),
                       reverse_total=fr(h0[0][2]), trivial=triv, sums_shown_under=s0 + ':' + h0[0][0])
            stats['exact_' + tier] += 1
            if not triv:
                stats['nontrivial_exact_' + tier] += 1
            for st in structs:
                stats['struct_%s_%s' % (st, tier)] += 1
        else:
            O, R = first
            row = dict(p_number=t.p, tier=tier, status='discrepancy', structure='',
                       systems='', obverse_sum=fr(O['plain']),
                       reverse_total=fr(R['plain']), trivial=triv, sums_shown_under=evaluable[0] + ':L1(plain)')
            stats['discrepancy_' + tier] += 1
            for e in extras:
                stats['discrepancy_with_%s_%s' % (e, tier)] += 1
        row['trivial_strict_single_token'] = triv_strict
        row['evaluable_systems'] = '|'.join(evaluable)
        row['nonspec_structures'] = '|'.join(sorted(extras))
        row['period'] = diag['period']
        rows.append(row)
        allrows.append(dict(diag, stage=row['status'], tier=tier, detail=row['structure']))
    summary = {
        'config': cfg,
        'administrative_tablets_with_atf': stats['administrative_with_atf'],
        'excluded_composite_Q': stats['excluded_Q'],
        'with_summable_numerals_on_obverse_and_reverse': stats['numerals_both_sides'],
        'excluded_by_damage_or_lacuna': stats['excluded_damage'],
        'tier_A_before_system_check': stats['tier_A'],
        'tier_H_before_system_check': stats['tier_H'],
        'no_covering_system': {'A': stats['no_system_A'], 'H': stats['no_system_H']},
        'no_covering_system_but_match_if_lines_partitioned_by_system (sensitivity, not counted)': {
            'A': stats['no_system_partition_match_A'], 'H': stats['no_system_partition_match_H']},
        'auditable': {'A': stats['auditable_A'], 'H': stats['auditable_H'],
                      'total': stats['auditable_A'] + stats['auditable_H']},
        'exact': {'A': stats['exact_A'], 'H': stats['exact_H']},
        'nontrivial_exact': {'A': stats['nontrivial_exact_A'], 'H': stats['nontrivial_exact_H']},
        'discrepancies': {'A': stats['discrepancy_A'], 'H': stats['discrepancy_H']},
        'structure_counts (a tablet may hold several)': {k[7:]: v for k, v in sorted(stats.items()) if k.startswith('struct_')},
        'discrepancies_satisfying_nonspec_structures': {k[len('discrepancy_with_'):]: v for k, v in sorted(stats.items())
                                                        if k.startswith('discrepancy_with_')},
        'unknown_numeral_signs_blocking_all_systems': dict(unknown_signs.most_common()),
    }
    if write:
        fields = ['p_number', 'tier', 'status', 'structure', 'systems', 'obverse_sum', 'reverse_total', 'trivial',
                  'sums_shown_under', 'trivial_strict_single_token', 'evaluable_systems', 'nonspec_structures', 'period']
        with open(os.path.join(HERE, 'p01_replica%s.csv' % tag), 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            for r in rows:
                w.writerow(r)
        with open(os.path.join(HERE, 'p01_replica_all%s.csv' % tag), 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=['p_number', 'period', 'provenience', 'stage', 'tier', 'detail'])
            w.writeheader()
            for r in allrows:
                w.writerow(r)
    return summary, rows


if __name__ == '__main__':
    summ, _ = run()
    variants = {
        'genre_not_excluded': dict(genre_mode='not_excluded'),
        'strict_lacuna_any_[...]': dict(lacuna_mode='strict'),
        'u4_days_lines_dropped': dict(u4_days=True),
        'with_B*_system': dict(extra_systems=True),
        'L2_without_subtotal_check': dict(l2_require_subtotals=False),
    }
    sens = {}
    for name, v in variants.items():
        s, _ = run(v, write=False)
        sens[name] = {k: s[k] for k in ('administrative_tablets_with_atf', 'auditable', 'exact', 'nontrivial_exact',
                                        'discrepancies')}
    summ['sensitivity_variants'] = sens
    with open(os.path.join(HERE, 'replica_resumen.json'), 'w', encoding='utf-8') as fh:
        json.dump(summ, fh, ensure_ascii=False, indent=2, default=str)
    print(json.dumps(summ, ensure_ascii=False, indent=2, default=str))
