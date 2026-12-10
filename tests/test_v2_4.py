"""Controles de v2.4: P01d (fracciones de Englund, lectura sin colapso, nulo ordenado) y P09 (permutación exacta).

Todos son sintéticos: ninguno lee el corpus.
"""

from __future__ import annotations

import random
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import arithmetic_audit as aa  # noqa: E402
from src import metrology, p01c, p01d, p09  # noqa: E402
from src.atf_parser import CaseEntry, Tablet  # noqa: E402


def _e(surface, line, nums, sub="", case=None):
    return CaseEntry(surface=surface, column="1", line_id=line, raw_text="", case_id=case or line, sub_id=sub,
                     numerals=[{"sign": s, "count": c} for s, c in nums])


def _tab(pn, obv, rev):
    return Tablet(p_number=pn, designation=pn, period="Uruk III", provenience="Uruk", genre="Administrative",
                  entries=obv + rev)


def test_p01d_selftest():
    p01d.selftest()


def test_p09_selftest():
    p09.selftest()


def test_englund_values_are_the_published_ones():
    # Englund 2004a, fig. 7: N24 = 1/2, N26 = 1/3, N28 = 1/4, N29a = 1/5, N30a = 1/6, N30c = 1/10 de N39 (= 1/5 N1).
    n39 = Fraction(1, 5)
    t = p01d.se_table_v24()
    assert t["N24"] == n39 / 2 and t["N26"] == n39 / 3 and t["N28"] == n39 / 4
    assert t["N29~a"] == n39 / 5 and t["N30~a"] == n39 / 6 and t["N30~c"] == n39 / 10
    assert t["N27"] == Fraction(1, 15)  # ŠE*: 1/3 de N42 (= 1/5)


def test_sealed_metrology_is_untouched():
    se = metrology.METROLOGY_SYSTEMS["SE"]
    assert se["N30~c"] == Fraction(1, 120) and se["N16"] == Fraction(1, 120)
    with p01d.structures_v24():
        assert aa.METROLOGY_SYSTEMS["SE"]["N30~c"] == Fraction(1, 50)
        assert metrology.METROLOGY_SYSTEMS["SE"]["N30~c"] == Fraction(1, 50)
    assert metrology.METROLOGY_SYSTEMS["SE"] is se and se["N30~c"] == Fraction(1, 120)


def test_context_restores_on_exception():
    try:
        with p01d.structures_v24():
            raise RuntimeError("x")
    except RuntimeError:
        pass
    assert aa._check_tablet_structures is p01c._ORIGINAL
    assert aa._generate_random_factor_tables is p01d._ORIG_GEN
    assert aa.METROLOGY_SYSTEMS["SE"] is p01d._ORIG_SE


def test_removed_signs_make_line_unevaluable():
    obv = [_e("obverse", "1", [("N16", 1)])]
    rev = [_e("reverse", "1", [("N16", 1)])]
    assert p01d.check_structures_v24(obv, rev, p01d.se_table_v24())[4] == {}


def test_dual_reading_never_adds_header_and_leaves():
    # Contraejemplo de la revisión adversarial: 1.a 5 = 1.b1 2 + 1.b2 3 (colapso verdadero) y 2. 1; reverso 4, 7, 11.
    # Sumar cabecera y partidas daría anverso 11 = 4 + 7 (L2g espuria). P01d no debe verla.
    t = {"N01": Fraction(1)}
    obv = [_e("obverse", "1.a", [("N01", 5)], "a", "1"), _e("obverse", "1.b1", [("N01", 2)], "b1", "1"),
           _e("obverse", "1.b2", [("N01", 3)], "b2", "1"), _e("obverse", "2", [("N01", 1)])]
    rev = [_e("reverse", "1", [("N01", 4)]), _e("reverse", "2", [("N01", 7)]), _e("reverse", "3", [("N01", 11)])]
    assert p01d.check_structures_v24(obv, rev, t)[0] is None
    # Con un par paralelo de una hoja añadido (3.a 1 / 3.b 1), el grupo de dos hojas sigue colapsado:
    # anverso alternativo = 5 + 1 + 1 + 1 = 8, nunca 5 + 2 + 3 + ... Un reverso 8 = 3 + 5 cierra como L2g.
    obv2 = obv + [_e("obverse", "3.a", [("N01", 1)], "a", "3"), _e("obverse", "3.b", [("N01", 1)], "b", "3")]
    rev2 = [_e("reverse", "1", [("N01", 3)]), _e("reverse", "2", [("N01", 5)]), _e("reverse", "3", [("N01", 8)])]
    r = p01d.check_structures_v24(obv2, rev2, t)
    assert r[0] == "L2g_sin_colapso_1hoja" and r[1] == 8, r
    # Un reverso 4 + 9 = 13 solo cerraría con el anverso 13 = 5 + 2 + 3 + 1 + 1 + 1 (cabecera + partidas): no cierra.
    rev3 = [_e("reverse", "1", [("N01", 4)]), _e("reverse", "2", [("N01", 9)]), _e("reverse", "3", [("N01", 13)])]
    assert p01d.check_structures_v24(obv2, rev3, t)[0] is None


def test_nested_contexts_restore_outer_table():
    with p01d.structures_v24():
        with p01d.structures_v24(d22=False):
            assert aa.METROLOGY_SYSTEMS["SE"]["N30~c"] == Fraction(1, 50)  # d22=False no toca la tabla exterior
        assert aa.METROLOGY_SYSTEMS["SE"]["N30~c"] == Fraction(1, 50)
    assert aa.METROLOGY_SYSTEMS["SE"] is p01d._ORIG_SE


def test_null_main_stream_identical_to_v23():
    a, b = random.Random(3), random.Random(3)
    with p01d.structures_v24():
        for _ in range(50):
            x, y = p01d.null_tables_v24(a), p01d._ORIG_GEN(b)
            assert x["S"] == y["S"] and x["B"] == y["B"] and x["GAN2"] == y["GAN2"] and x["S'"] == y["S'"]
            assert x["SE"]["N24"] == y["SE"]["N24"] and x["SE"]["N48"] == y["SE"]["N48"]


def test_null_v24_englund_reachable_and_ordered():
    rng = random.Random(7)
    seen_10 = False
    for _ in range(2000):  # fuera de contexto: usa el generador de fracciones del módulo
        se = p01d.null_tables_v24(rng)["SE"]
        d2 = se["N24"].denominator
        ms = [2 * se["N24"] / se[s] for s in ("N26", "N28", "N29~a", "N30~a", "N30~c")]
        assert ms == sorted(ms) and len(set(ms)) == 5 and all(m.denominator == 1 and 3 <= m <= 12 for m in ms)
        seen_10 |= d2 == 10
    assert seen_10, "el generador debe poder producir d(N24) = 10, donde los valores de Englund son alcanzables"


def test_p09_assignments_are_exhaustive():
    a = p09.assignments()
    assert len(a) == 360
    assert all(sorted(x) == sorted(p09.ENGLUND) for x in a)


def test_p09_p_value_counts_ties_against_englund():
    # Dos tablillas: una cierra solo con N30c = 1/50; otra es insensible. Con 1 sensible: no evaluable.
    t1 = _tab("PA", [_e("obverse", "1", [("N30~c", 5)]), _e("obverse", "2", [("N24", 1)])], [_e("reverse", "1", [("N39~a", 1)])])
    r = p09.evaluate([t1])
    assert r["veredicto"] == "no_evaluable_potencia" and r["ecuaciones_sensibles"] == 1
    # p exacta: asignaciones con N30c = 1/50 → 1/50 aparece una vez en el multiconjunto: 5!/2 = 60 de 360.
    assert r["p_exacta"] == round(60 / 360, 6)
