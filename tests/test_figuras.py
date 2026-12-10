"""Las figuras de tablillas del artículo (paper/tablillas.py) dicen lo mismo que la transliteración."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import p01d  # noqa: E402


def test_tablet_figures_match_the_atf():
    """Las sumas que dicen las figuras 1, 3 y 5 del artículo salen de la transliteración (requiere el corpus)."""
    import importlib.util

    import pytest

    if not (ROOT / "data" / "raw" / "cdli_api" / "cdli_uruk_raw.atf").exists():
        pytest.skip("sin corpus")
    spec = importlib.util.spec_from_file_location("tablillas", ROOT / "paper" / "tablillas.py")
    tb = importlib.util.module_from_spec(spec)
    sys.modules["tablillas"] = tb  # dataclasses lo necesita
    spec.loader.exec_module(tb)
    se = p01d.se_table_v24()

    def side(pn, surf):
        return [tb.value(c, se) for c in tb.parse(pn) if c.surface == surf and tb.value(c, se) is not None]

    assert sum(side("P005379", "obverse")) == 72 and side("P005379", "reverse") == [48, 24, 72]
    assert side("P387744", "obverse") == [129, 144, 14] and side("P387744", "reverse") == [227]

    def content(pn):
        return [(c.column, c.line, sorted((n, s) for n, s, _ in c.numerals), sorted(s for s, _ in c.signs))
                for c in tb.parse(pn) if c.surface == "obverse"]

    assert content("P005476") == content("P006429")  # mismos signos y numerales en cada casilla
