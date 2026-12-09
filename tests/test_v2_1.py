"""Controles sintéticos de los análisis de v2.1 (P07 metrología ciega, P02b consolidación por partidas)."""

from __future__ import annotations

import importlib.util
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # necesario para @dataclass
    spec.loader.exec_module(mod)
    return mod


mc = _load("analisis/05_metrologia_ciega/metrologia_ciega.py", "metrologia_ciega")
p2b = _load("analisis/06_consolidacion_items/p02b_consolidacion_items.py", "p02b")


def test_p07_recovers_planted_table_despite_junk():
    mc.selftest()


def test_p07_does_not_accept_value_below_min_support():
    eqs = [mc.Eq("a", "T1", "S", "L1", "A", "x", Counter({"N01": 12}), Counter({"N14": 1, "N01": 2})),
           mc.Eq("b", "T2", "S", "L1", "A", "x", Counter({"N01": 15}), Counter({"N14": 1, "N01": 5}))]
    known, hist, unresolved = mc.peel(eqs, "N01")
    assert "N14" not in known and hist == []
    assert unresolved["N14"][0] == ("10", 2)


def test_p07_conflicting_votes_need_dominance():
    eqs = []
    for i in range(3):
        eqs.append(mc.Eq(f"a{i}", f"A{i}", "S", "L1", "A", "x", Counter({"N01": 12}), Counter({"N14": 1, "N01": 2})))
        eqs.append(mc.Eq(f"b{i}", f"B{i}", "S", "L1", "A", "x", Counter({"N01": 8}), Counter({"N14": 1, "N01": 2})))
    known, hist, _ = mc.peel(eqs, "N01")
    assert "N14" not in known  # 10 y 6 empatan: ninguno domina


def test_p07_bh_monotone():
    q = mc.bh({"a": 0.001, "b": 0.02, "c": 0.04})
    assert q["a"] <= q["b"] <= q["c"] <= 1


def test_p07_count_exact():
    table = {"N01": Fraction(1), "N14": Fraction(10)}
    ok = mc.Eq("a", "T", "S", "L1", "A", "x", Counter({"N01": 12}), Counter({"N14": 1, "N01": 2}))
    bad = mc.Eq("b", "U", "S", "L1", "A", "x", Counter({"N01": 13}), Counter({"N14": 1, "N01": 2}))
    assert mc.count_exact([ok, bad], table) == 1


def test_p02b_negative_and_planted_controls():
    p2b.selftest()


def test_p02b_one_extra_line_is_copy_not_consolidation():
    it = [((("N01", k),), (f"S{k}",)) for k in range(1, 5)]
    tabs = {"X": {"prov": "g", "period": "x", "items": Counter(it)},
            "Y": {"prov": "g", "period": "x", "items": Counter(it + [((("N01", 9),), ("Z",))])}}
    pairs = p2b.containment_pairs(tabs, p2b.tablet_freq(tabs), set())
    assert len(pairs) == 1 and pairs[0]["copia_o_borrador"] and not pairs[0]["candidato_consolidacion"]


def test_p02b_two_extra_lines_is_candidate():
    it = [((("N01", k),), (f"S{k}",)) for k in range(1, 5)]
    extra = [((("N01", 9),), ("Z",)), ((("N01", 8),), ("W",)), ((("N01", 7),), ("V",))]
    tabs = {"X": {"prov": "g", "period": "x", "items": Counter(it)},
            "Y": {"prov": "g", "period": "x", "items": Counter(it + extra)}}
    pairs = p2b.containment_pairs(tabs, p2b.tablet_freq(tabs), set())
    assert pairs[0]["candidato_consolidacion"] and pairs[0]["informativo"]


def test_p02b_p04_pair_counts_as_copy():
    it = [((("N01", k),), (f"S{k}",)) for k in range(1, 5)]
    extra = [((("N01", 9),), ("Z",)), ((("N01", 8),), ("W",)), ((("N01", 7),), ("V",))]
    tabs = {"X": {"prov": "g", "period": "x", "items": Counter(it)},
            "Y": {"prov": "g", "period": "x", "items": Counter(it + extra)}}
    pairs = p2b.containment_pairs(tabs, p2b.tablet_freq(tabs), {frozenset(("X", "Y"))})
    assert pairs[0]["copia_o_borrador"]


def test_p07_one_unit_cannot_resolve_alone():
    rep = [mc.Eq(f"r{i}", "P1", "S", "intra_case", "A", "x", Counter({"N34": 7}), Counter({"N50": 1}), "P1")
           for i in range(5)]
    known, _, _ = mc.peel(rep, "N01", init={"N01": Fraction(1), "N34": Fraction(60)})
    assert "N50" not in known


def test_p07_classify_discards_mixed_classes():
    assert mc.classify({"N01", "N51", "N22"}, [], []) is None
    assert mc.classify({"N01", "N14"}, [], []) == "S"
    assert mc.classify({"N39~a", "N01"}, [], []) == "SE"
