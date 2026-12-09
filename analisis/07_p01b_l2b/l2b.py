"""P01b (v2.1) — Estructura L2b: subtotal parcial en el reverso.

Definición: tablilla auditable de P01 v2.0 que NO cerró (estado 'discrepancy'), con >= 2 líneas
numéricas en el reverso, donde alguna línea del reverso es exactamente igual a Σ anverso (anverso
colapsado por sub-casos como en L1c/L2), con vector de cuentas no idéntico (no es una identidad
de cuentas) en el sistema evaluado. Se reporta como estrato separado; NO se suma a P01.
Exclusiones: P006198 (caso que inspiró L2b). Aciertos con signos provisionales se marcan aparte.
Nulos (ambos deben dar p <= 0.01):
  (1) tablas: 1000 tablas aleatorias de factores del generador de P01 (semilla config.RANDOM_SEED);
  (2) estructural: 1000 desarreglos entre candidatos (Σ anverso de i frente a líneas del reverso
      de j != i, mismo sistema, tabla verificada).
Niveles A y H se reportan por separado.
Uso: --selftest | --run (exige v2.1 congelado)
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent
N_NULL = 1000
EXCLUDE = {"P006198"}


def _counts(entries):
    from src.metrology import normalize_numeral_sign
    c = Counter()
    for e in entries:
        for n in e.numerals:
            c[normalize_numeral_sign(str(n["sign"]))[0]] += int(n["count"])
    return c


def obv_sum(obv, tb):
    from src.arithmetic_audit import _collapse_subcase_entries, _eval_with_table
    col, _ = _collapse_subcase_entries(obv, tb)
    vals = [_eval_with_table(e.numerals, tb) for e in col]
    return None if any(v is None for v in vals) else (sum(vals, Fraction(0)), col)


def l2b_tablet(obv, rev, systems, tables):
    from src.arithmetic_audit import _eval_with_table
    for sc in systems:
        tb = tables.get(sc)
        if not tb:
            continue
        r = obv_sum(obv, tb)
        if r is None:
            continue
        s, col = r
        for line in rev:
            v = _eval_with_table(line.numerals, tb)
            if v is not None and v == s and _counts(col) != _counts([line]):
                return sc
    return None


def structural_null(cands, tables, rng, n_null):
    from src.arithmetic_audit import _eval_with_table
    sums, revs = [], []
    for p, obv, rev, systems, tier, prov in cands:
        sums.append({sc: (obv_sum(obv, tables[sc]) or (None,))[0] for sc in systems if sc in tables})
        revs.append({sc: [_eval_with_table(l.numerals, tables[sc]) for l in rev] for sc in systems if sc in tables})
    n = len(cands)
    out = []
    for _ in range(n_null):
        perm = list(range(n))
        while True:
            rng.shuffle(perm)
            if all(i != j for i, j in enumerate(perm)):
                break
        hits = 0
        for i, j in enumerate(perm):
            if any(sums[i].get(sc) is not None and sums[i][sc] in revs[j].get(sc, []) for sc in sums[i]):
                hits += 1
        out.append(hits)
    return out


def analyse(cands, tables_true, random_tables, n_null=N_NULL, seed=0):
    from src.metrology import PROVISIONAL_SIGNS
    hits = []
    for p, obv, rev, systems, tier, prov in cands:
        sc = l2b_tablet(obv, rev, systems, tables_true)
        if sc:
            hits.append({"p_number": p, "system": sc, "tier": tier,
                         "uses_provisional": bool(set(_counts(obv + rev)) & PROVISIONAL_SIGNS.get(sc, frozenset()))})
    obs = len(hits)
    null_t = [sum(1 for c in cands if l2b_tablet(c[1], c[2], c[3], tb)) for tb in random_tables[:n_null]]
    null_s = structural_null(cands, tables_true, random.Random(seed), n_null)
    p_t = (sum(x >= obs for x in null_t) + 1) / (len(null_t) + 1)
    p_s = (sum(x >= obs for x in null_s) + 1) / (len(null_s) + 1)
    return {"n_candidates": len(cands), "observed_l2b": obs,
            "by_tier": dict(Counter(h["tier"] for h in hits)),
            "observed_without_provisional": sum(not h["uses_provisional"] for h in hits),
            "hits": hits, "null_tables_mean": round(sum(null_t) / len(null_t), 3), "null_tables_max": max(null_t),
            "p_tables": p_t, "null_structural_mean": round(sum(null_s) / len(null_s), 3),
            "null_structural_max": max(null_s), "p_structural": p_s, "passes": p_t <= 0.01 and p_s <= 0.01}


def selftest():
    from src.atf_parser import CaseEntry
    tb = {"S": {"N01": Fraction(1), "N14": Fraction(10), "N34": Fraction(60)}}
    rng = random.Random(5)

    def E(surface, nums):
        return CaseEntry(surface=surface, column="1", line_id="1", raw_text="",
                         numerals=[{"count": c, "sign": s, "raw": f"{c}({s})"} for s, c in nums])
    cands = []
    for i in range(40):  # 15 con L2b real, 25 sin estructura
        a1, a2, b = rng.randint(5, 9), rng.randint(5, 9), rng.randint(1, 3)  # a1 + a2 >= 10: hay acarreo
        a = a1 + a2
        obv = [E("obverse", [("N01", a1)]), E("obverse", [("N01", a2)]), E("obverse", [("N14", b)])]
        tot = 10 * b + a
        if i < 15:
            rev = [E("reverse", [("N01", rng.randint(1, 3))]), E("reverse", [("N14", tot // 10), ("N01", tot % 10)])]
        else:
            rev = [E("reverse", [("N01", rng.randint(1, 9))]), E("reverse", [("N14", rng.randint(1, 9)), ("N01", rng.randint(1, 9))])]
        cands.append((f"T{i}", obv, rev, ["S"], "A", "x"))
    rtabs = []
    for _ in range(200):
        f1 = rng.choice((2, 3, 4, 5, 6, 12))
        rtabs.append({"S": {"N01": Fraction(1), "N14": Fraction(f1), "N34": Fraction(f1 * rng.choice((2, 3, 6, 10)))}})
    r = analyse(cands, tb, rtabs, n_null=200, seed=1)
    assert r["observed_l2b"] >= 15 and r["passes"], r
    r0 = analyse(cands[15:], tb, rtabs, n_null=200, seed=1)
    assert not r0["passes"], r0
    print("selftest OK: plantadas", r["observed_l2b"], "p_tablas", r["p_tables"], "p_estructural", r["p_structural"],
          "| sin estructura: pasa =", r0["passes"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if a.run:
        sys.path.insert(0, str(ROOT / "analisis" / "05_metrologia_ciega"))
        from metrologia_ciega import verify_lock
        verify_lock()
        from config import RANDOM_SEED
        from run_pipeline import _load_parsed_tablets
        from src.arithmetic_audit import (AUDIT_SYSTEMS, _allowed_systems_for_tablet,
                                          _generate_random_factor_tables, audit_tablet)
        from src.metrology import METROLOGY_SYSTEMS
        cands = []
        for t in _load_parsed_tablets():
            if t.p_number in EXCLUDE:
                continue
            r = audit_tablet(t)
            if r.get("status") != "discrepancy":
                continue
            obv = [e for e in t.obverse_entries if e.numerals]
            rev = [e for e in t.reverse_entries if e.numerals]
            if len(rev) >= 2:
                cands.append((t.p_number, obv, rev, _allowed_systems_for_tablet(t, obv + rev, AUDIT_SYSTEMS),
                              r.get("damage_tier"), t.provenience))
        rng = random.Random(RANDOM_SEED)
        rtabs = [_generate_random_factor_tables(rng) for _ in range(N_NULL)]
        res = analyse(cands, METROLOGY_SYSTEMS, rtabs, seed=RANDOM_SEED)
        (OUT / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({k: v for k, v in res.items() if k != "hits"}, ensure_ascii=False, indent=1))
        print(res["hits"])


if __name__ == "__main__":
    main()
