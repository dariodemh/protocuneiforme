"""Controles de v2.6: P10 (qué explica las cuentas que no cierran) y P08d (lector humano). Todos sintéticos."""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import p08d, p10  # noqa: E402

O, R = "obverse", "reverse"


def test_p10_selftest():
    p10.selftest()


def test_p08d_selftest():
    p08d.selftest()


def test_page_data_is_the_generated_one():
    assert json.loads((p08d.WEB / "datos.json").read_text(encoding="utf-8")) == p08d.page_data(p08d.load_truth())


def test_page_has_a_drawing_for_every_sign():
    d = json.loads((p08d.WEB / "datos.json").read_text(encoding="utf-8"))
    for s in d["signos"] + d["otros_signos"]:
        assert (p08d.WEB / "signos" / f"{s}.jpg").exists(), s


def test_page_never_mentions_controls_or_traps():
    html = (p08d.WEB / "index.html").read_text(encoding="utf-8").lower()
    for word in ("trampa", "sham", "discrepancia", "p387744", "errata", "compuerta"):
        assert word not in html, word


def test_essay_is_not_linked_until_a_block_is_finished():
    html = (p08d.WEB / "index.html").read_text(encoding="utf-8")
    assert html.count("../ensayo.html") == 2 and '<p id="despues" hidden' in html  # solo en ese aviso, en los dos idiomas
    essay = (ROOT / "docs" / "ensayo.html").read_text(encoding="utf-8")
    assert essay.count('href="lector/"') == 1 and essay.index('href="lector/"') < essay.index("P387744 ·")


def test_p10_collapses_true_subcases_before_looking_for_errors():
    # 1.a 5 = 1.b1 2 + 1.b2 3 (desglose correcto) y 2. 4; reverso 8: falta una unidad, no cinco más.
    a = p10._acc("P1", [p10._e(O, "1.a", [("N01", 5)]), p10._e(O, "1.b1", [("N01", 2)]), p10._e(O, "1.b2", [("N01", 3)]), p10._e(O, "2", [("N01", 4)])],
                 [p10._e(R, "1", [("N01", 8)])])
    assert a.size == 9 and a.diff == -1 and a.rule_E1(Fraction(0))


def test_p10_delta_null_only_swaps_within_system_units_and_size():
    accs = [p10._acc(f"P{i:02d}", [p10._e(O, "1", [("N14", i + 2)] if i % 4 < 2 else [("N01", 6 * i + 7)])], [p10._e(R, "1", [("N14", i + 4)])],
                     system="S" if i % 2 else "SE") for i in range(48)]
    strata = p10.strata_of(accs)
    assert sorted(i for g in strata for i in g) == list(range(48)) and len(strata) == 12
    for g in strata:
        assert len({(accs[i].system, accs[i].unit_class()) for i in g}) == 1


def test_p10_structured_reverse_does_not_fabricate_wedge_errors():
    """Reversos con subtotales y total, y descuadres sin relación con ninguna cuña: E1 no puede salir como hallazgo."""
    import random

    rng = random.Random(8)
    accs = []
    for i in range(30):
        x, y = rng.randint(5, 40), rng.randint(5, 40)
        accs.append(p10._acc(f"P{i:02d}", [p10._e(O, "1", [("N01", x + rng.choice((1, 2, 3, 5, 8)))]), p10._e(O, "2", [("N01", y)])],
                             [p10._e(R, "1", [("N01", x)]), p10._e(R, "2", [("N01", y)]), p10._e(R, "3", [("N01", x + y)])], system="S"))
    assert p10.run(accs, 400, 20)["pruebas"]["E1"]["veredicto"] != "exceso_sobre_el_azar"


def test_v2_6_refuses_to_run_without_seal(tmp_path, monkeypatch):
    import pytest

    from src import protocol_lock

    monkeypatch.setattr(protocol_lock, "PROTO_DIR", tmp_path)
    with pytest.raises(SystemExit, match="v2.6 no está congelado"):
        protocol_lock.verify_v2_6()
