"""Controles sintéticos de los análisis de v2.2 (P07b, P04b, P08b)."""

from __future__ import annotations

import importlib.util
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


p07b = _load("analisis/09_v2_2/p07b_metrologia_v2_2.py", "p07b_v2_2")
p04b = _load("analisis/09_v2_2/p04b_copias_v2_2.py", "p04b_v2_2")
p08b = _load("analisis/09_v2_2/p08b_preparar_v2_2.py", "p08b_v2_2")


def test_p07b_selftest_and_one_to_one_exclusion():
    p07b.selftest()
    assert p07b.is_trivial_one_to_one(Counter({"N07~a": 1}), Counter({"N08": 1}))
    assert not p07b.is_trivial_one_to_one(Counter({"N01": 6}), Counter({"N14": 1}))


def test_p04b_selftest_jsign_filter_and_no_zero_p():
    p04b.selftest()
    assert p04b._safe_log10(0.0) == -300.0
    assert p04b._safe_log10(1e-12) == -12.0


def test_p08b_selftest_filters_trivial_equations():
    p08b.selftest()
