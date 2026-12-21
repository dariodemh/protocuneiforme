"""Controles de v2.5: P01e (jerarquía de subcasos, nulo ampliado) y P02c (potencia y calibración). Todos sintéticos."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import arithmetic_audit as aa  # noqa: E402
from src import p01d, p01e, p02c  # noqa: E402
from src.atf_parser import CaseEntry, Tablet  # noqa: E402


def _e(surface, line, nums, dmg="none"):
    return CaseEntry(surface=surface, column="1", line_id=line, raw_text="", numeral_damage=dmg,
                     numerals=[{"sign": s, "count": c} for s, c in nums])


def _tab(pn, entries):
    return Tablet(p_number=pn, designation=pn, period="Uruk III", provenience="Uruk", genre="Administrative", entries=entries)


def _corpus():
    ten = [_e("obverse", "1.a", [("N14", 1)])] + [_e("obverse", f"1.b{i}", [("N01", 1)]) for i in range(1, 11)]
    return [
        _tab("P000001", [_e("obverse", "1", [("N01", 6)]), _e("obverse", "2", [("N01", 4)]), _e("reverse", "1", [("N14", 1)])]),
        _tab("P000002", [_e("obverse", "1", [("N01", 2)]), _e("obverse", "2", [("N01", 3)]), _e("reverse", "1", [("N01", 5)], "hash_legible")]),
        _tab("P000003", ten),
    ]


def test_p01e_selftest():
    p01e.selftest()


def test_p02c_selftest():
    p02c.selftest()


def test_p01e_ten_leaves_close_only_with_the_fix():
    with p01d.structures_v24():
        old = [r["status"] for r in aa.audit_intracase_groups(_corpus()[2])]
    with p01e.structures_v25():
        new = [r["status"] for r in aa.audit_intracase_groups(_corpus()[2])]
    assert old == ["discrepancy"] and new == ["exact_match"]


def test_p01e_null_extends_p01d_and_is_worker_independent():
    c = _corpus()
    one = p01e.run(c, None, n_tables=260, workers=1)["nulo"]
    two = p01e.run(c, None, n_tables=260, workers=2)["nulo"]
    assert one == two
    assert one["A_y_H"]["observado"] == 3 and one["A_y_H"]["nulo_minimo"] >= 1  # P000002 cierra con toda tabla
    assert one["Nivel_A"]["observado"] == 2 and one["Nivel_A"]["nulo_minimo"] == 0  # P000002 es de Nivel H
    assert sum(one["A_y_H"]["histograma"].values()) == 260


def test_p01e_first_tables_are_those_of_p01d():
    import random

    rng = random.Random(aa.RANDOM_SEED)
    with p01d.structures_v24():
        ref = [aa._generate_random_factor_tables(rng) for _ in range(20)]
    assert p01e.draw_tables(20) == ref


def test_p02c_pair_gate_matches_brute_force():
    """El k mínimo de la fórmula es el que da BH de verdad cuando k pares tienen la p mínima de su estrato."""
    from src.consolidation import benjamini_hochberg

    for strata in ([(50, 200), (43, 464)], [(50, 664)], [(400, 30), (100, 70)], [(12, 73), (29, 98)], [(40, 400)]):
        m = sum(p for _, p in strata)
        floors = sorted(1 / n for n, p in strata for _ in range(p))
        brute = next((k for k in range(1, m + 1) if min(benjamini_hochberg(floors[:k], total_tests=m)) < 0.05), None)
        assert p02c.min_simultaneous_pairs(strata) == brute, (strata, brute)


def test_v2_5_refuses_to_run_without_seal(tmp_path, monkeypatch):
    import pytest

    from src import protocol_lock

    monkeypatch.setattr(protocol_lock, "PROTO_DIR", tmp_path)
    with pytest.raises(SystemExit, match="no está congelado"):
        protocol_lock.verify_v2_5()
