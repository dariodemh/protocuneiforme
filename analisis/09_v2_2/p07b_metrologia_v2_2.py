"""P07b (v2.2) — Metrología sin valores corregida (excluye 1 X = 1 Y y modela subtotales L1_multi/L2_rev).

Corrige dos fallos diagnosticados en P07 (v2.1):
  1. Excluye ecuaciones triviales de sustitución 1:1 (`1 X = 1 Y`, un único token con cuenta 1
     en cada lado, sin suma ni acarreo), que hicieron fallar el control negativo EN por la fórmula
     `1(N07~a) ↔ 1(N08)` en el lote W 9578/9579/9655.
  2. Añade ecuaciones estructurales sin tabla de valores para tablillas con reverso multilínea
     (necesarias para ŠE, que usa subtotales):
       - `L1_multi_rev`: Σ anverso (colapsado) = Σ reverso (colapsado) cuando len(rev) >= 2.
       - `L2_rev_grand`: Σ reverso[:-1] = reverso[-1] cuando len(rev) >= 3 (subtotal + gran total).
     Se mantiene el voto por UNIDAD INDEPENDIENTE, nulo condicional (N = 10 000), BH sobre los 31
     objetivos, hold-out por clúster y control negativo EN.

Uso: --selftest (sintético) | --run (corpus; exige v2.2 congelado y hashes de código)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent

# Reutilizamos las primitivas matemáticas probadas de P07 v2.1 (sin modificar el archivo congelado)
import importlib.util

_spec = importlib.util.spec_from_file_location(
    "p07_base", ROOT / "analisis" / "05_metrologia_ciega" / "metrologia_ciega.py"
)
_p07 = importlib.util.module_from_spec(_spec)
sys.modules["p07_base"] = _p07
_spec.loader.exec_module(_p07)

Eq = _p07.Eq
ALLOWED = _p07.ALLOWED
CONTROL = _p07.CONTROL
TARGETS = _p07.TARGETS
UNITS = _p07.UNITS
N_NULL = _p07.N_NULL
N_NULL_HOLDOUT = _p07.N_NULL_HOLDOUT
N_SEMISYN = _p07.N_SEMISYN
SEED = 20261210


def is_trivial_one_to_one(side_items: Counter, side_total: Counter) -> bool:
    """True si la ecuación es una sustitución 1:1 sin suma ni acarreo (`1 X = 1 Y`)."""
    return (
        len(side_items) == 1
        and len(side_total) == 1
        and sum(side_items.values()) == 1
        and sum(side_total.values()) == 1
    )


def build_equations_v2_2(tablets, en_only: bool = False) -> list[Eq]:
    from src.arithmetic_audit import _entries_tier
    from src.atf_parser import extract_subcase_groups
    from src.metrology import EN_CLUSTER_SIGNS, normalize_numeral_sign

    def canon(n):
        return normalize_numeral_sign(str(n["sign"]))[0]

    def side(entries):
        c = Counter()
        for e in entries:
            for n in e.numerals:
                c[canon(n)] += int(n["count"])
        return c

    find = _p07._union_find(_p07.copy_pairs())
    eqs: list[Eq] = []
    for t in tablets:
        if not t.is_administrative:
            continue
        nums = [n for e in t.entries for n in e.numerals]
        nsigns = {canon(n) for n in nums}
        is_en = bool(nsigns & (EN_CLUSTER_SIGNS - {"N08"}))
        if en_only != is_en:
            continue
        cls = "EN" if en_only else _p07.classify(nsigns, [s for e in t.entries for s in e.signs], nums)
        if cls is None:
            continue
        if not en_only and cls != "GAN2" and "N08" in nsigns:
            continue

        unit = find(t.p_number)
        groups = extract_subcase_groups(t.entries)
        leaf_ids = {id(lf) for h, lvs in groups if h.numerals for lf in lvs}
        obv = [e for e in t.obverse_entries if e.numerals and id(e) not in leaf_ids]
        rev = [e for e in t.reverse_entries if e.numerals and id(e) not in leaf_ids]

        tier_tab = _entries_tier(t.obverse_entries + t.reverse_entries, t.surface_lacunae, ("obverse", "reverse"))
        if tier_tab != "broken" and obv and rev:
            s_obv = side(obv)
            if len(rev) == 1:
                s_rev = side(rev)
                if not is_trivial_one_to_one(s_obv, s_rev):
                    eqs.append(Eq(f"{t.p_number}:L1", t.p_number, cls, "L1", tier_tab, t.period, s_obv, s_rev, unit))
            else:
                # L1_multi_rev: anverso = suma de líneas del reverso (sin tabla de valores)
                s_rev_all = side(rev)
                if not is_trivial_one_to_one(s_obv, s_rev_all):
                    eqs.append(
                        Eq(f"{t.p_number}:L1m", t.p_number, cls, "L1_multi_rev", tier_tab, t.period, s_obv, s_rev_all, unit)
                    )
                # L2_rev_grand: subtotales en reverso[:-1] suman al gran total en reverso[-1]
                if not en_only and len(rev) >= 3:
                    s_sub = side(rev[:-1])
                    s_grand = side([rev[-1]])
                    if not is_trivial_one_to_one(s_sub, s_grand):
                        eqs.append(
                            Eq(f"{t.p_number}:L2r", t.p_number, cls, "L2_rev_grand", tier_tab, t.period, s_sub, s_grand, unit)
                        )

        if en_only:
            continue

        for header, leaves in groups:
            if len(leaves) < 2 or not header.numerals or not all(lf.numerals for lf in leaves):
                continue
            grp = [header, *leaves]
            tier_g = _entries_tier(grp, {}, ())
            if tier_g == "broken":
                continue
            s_lvs, s_hdr = side(leaves), side([header])
            if not is_trivial_one_to_one(s_lvs, s_hdr):
                eqs.append(
                    Eq(
                        f"{t.p_number}:{header.surface}:{header.column}:{header.case_id}",
                        t.p_number,
                        cls,
                        "intra_case",
                        tier_g,
                        t.period,
                        s_lvs,
                        s_hdr,
                        unit,
                    )
                )

    if en_only:
        return [e for e in eqs if e.coef()]
    return [e for e in eqs if e.coef() and set(e.side_items) | set(e.side_total) <= ALLOWED[e.cls]]


def selftest():
    # 1. Verifica que 1 X = 1 Y sea filtrado y no pase como voto
    assert is_trivial_one_to_one(Counter({"N07~a": 1}), Counter({"N08": 1}))
    assert not is_trivial_one_to_one(Counter({"N01": 10}), Counter({"N14": 1}))
    assert not is_trivial_one_to_one(Counter({"N01": 1, "N14": 1}), Counter({"N34": 1}))

    # 2. Control sintético de ŠE con subtotales (L2_rev_grand) y L1
    rng = random.Random(42)
    truth_se = {
        "N01": Fraction(1),
        "N39~a": Fraction(1, 5),
        "N14": Fraction(6),
        "N45": Fraction(60),
        "N34": Fraction(180),
    }
    eqs = _p07._synthetic(rng, truth_se, 100, 20, {"N01": 6, "N39~a": 6, "N14": 10, "N45": 4, "N34": 3})
    eqs = [e for e in eqs if not is_trivial_one_to_one(e.side_items, e.side_total)]
    known, hist, _ = _p07.peel(eqs, "N01")
    for k, v in truth_se.items():
        assert known.get(k) == v, (k, known.get(k), v)

    # 3. Control negativo EN sintético (10 tablillas con 1 N07~a = 1 N08) -> 0 ecuaciones
    en_raw = [
        Eq(f"en{i}", f"E{i}", "EN", "L1", "A", "Uruk IV", Counter({"N07~a": 1}), Counter({"N08": 1}), f"E{i}")
        for i in range(10)
    ]
    en_filt = [e for e in en_raw if not is_trivial_one_to_one(e.side_items, e.side_total)]
    assert len(en_filt) == 0
    print("p07b selftest OK: SE recovered =", {k: str(v) for k, v in known.items()}, "| EN 1:1 filtered = 0")


def verify_lock():
    from src.protocol_lock import compute_sha256

    lock = json.loads((ROOT / "protocolos" / "SHA256SUMS_v2_2.json").read_text(encoding="utf-8"))
    proto_path = ROOT / "protocolos" / "protocolos_v2_2.json"
    assert compute_sha256(proto_path) == lock["sha256"], "v2.2 no congelado"
    proto = json.loads(proto_path.read_text(encoding="utf-8"))
    bad = [f for f, h in proto["code_sha256"].items() if compute_sha256(ROOT / f) != h]
    assert not bad, f"código v2.2 cambió tras el congelamiento: {bad}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if a.run:
        verify_lock()
        from run_pipeline import _load_parsed_tablets
        from src.arithmetic_audit import _generate_random_factor_tables

        tablets = _load_parsed_tablets()
        eqs = build_equations_v2_2(tablets)
        eqs_en = build_equations_v2_2(tablets, en_only=True)
        rng = random.Random(SEED)
        rtabs = [_generate_random_factor_tables(rng) for _ in range(max(N_NULL_HOLDOUT, N_SEMISYN))]
        res = _p07.analyse(eqs, eqs_en, rtabs, n_null=N_NULL, seed=SEED)
        res["protocol"] = "P07b_Metrologia_sin_Valores_v2_2"
        res["n_equations_total"] = len(eqs)
        res["equations_by_kind"] = dict(Counter(e.kind for e in eqs))
        (OUT / "p07b_resultados.json").write_text(
            json.dumps(res, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8"
        )
        summary = {
            c: {
                "solved": v["solved"],
                "control_pass": v["control"]["pass"],
                "n_eq": v["n_equations"],
                "n_units": v["n_units"],
            }
            for c, v in res["classes"].items()
        }
        print("P07b classes:", json.dumps(summary, ensure_ascii=False, indent=2))
        print("P07b negative_control_EN:", {k: v for k, v in res["negative_control_EN"].items() if k != "accepted"})


if __name__ == "__main__":
    main()
