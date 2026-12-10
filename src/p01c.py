"""P01c (v2.3): P01 con la estructura L2 canónica que la implementación v2.0 no detectaba.

Origen: la replicación en sala limpia (`analisis/10_replicacion_sala_limpia/`) reimplementó P01 desde el
texto congelado de v2.0 y encontró 23 tablillas que P01 v2.0 clasifica como discrepancia y que cierran
exactas. El patrón es casi siempre Σ reverso = 2 × Σ anverso: el reverso da subtotales y además el gran
total. Ejemplo, P005379 (MSVO 3, 68), ŠE: anverso 72; reverso 8(N14) SZE~a = 48, 4(N19) = 24, y en la
columna 2 1(N45) 2(N14) = 72 = 48 + 24.

El texto congelado de v2.0 define L2 como "subtotal + gran total en reverso". El código v2.0
(`_check_tablet_structures`) implementa solo una variante: una línea del reverso = Σ anverso y otra línea
= Σ del resto del reverso. P01c añade la forma canónica, **L2g**:

    existe una línea G del reverso con  G = Σ anverso  y  G = Σ (demás líneas del reverso)

Se evalúa con y sin colapso de subcasos, igual que L2/L3 en v2.0, y solo si v2.0 no encontró estructura.
Es trivial (cuenta como exacta pero no como ecuación informativa) si el anverso tiene una sola línea y el
reverso un solo subtotal además de G: es el mismo número escrito tres veces.

No modifica `src/arithmetic_audit.py` (sellado en v2.1): sustituye la función solo dentro de un contexto,
de modo que v2.0 y v2.1 siguen reproduciéndose byte a byte.

Uso: python -m src.p01c [--selftest] [--out-dir analisis/12_p01c]
"""

from __future__ import annotations

import argparse
import contextlib
import json
from fractions import Fraction
from pathlib import Path
from typing import Any, Iterator

from src import arithmetic_audit as aa
from src.atf_parser import CaseEntry

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "analisis" / "12_p01c"
_ORIGINAL = aa._check_tablet_structures


def _l2g(obv: list[CaseEntry], rev: list[CaseEntry], table: dict[str, Fraction]):
    ov = [aa._eval_with_table(e.numerals, table) for e in obv]
    rv = [aa._eval_with_table(e.numerals, table) for e in rev]
    if not obv or len(rv) < 2 or any(v is None for v in ov + rv):
        return None
    obv_sum = sum(ov, Fraction(0))
    total_rev = sum(rv, Fraction(0))
    for g in rv:
        if g == obv_sum and total_rev - g == g:
            nontrivial = not (len(obv) == 1 and len(rv) == 2)
            return obv_sum, g, nontrivial
    return None


def check_structures_v23(obv_entries, rev_entries, table):
    """v2.0 primero (mismo orden L1, L1c, L2, L3); si nada cierra, prueba L2g."""
    res = _ORIGINAL(obv_entries, rev_entries, table)
    if res[0] == "L2" and len(obv_entries) == 1 and len(rev_entries) == 2:
        # Misma regla de trivialidad para la variante v2.0 de L2: 1 línea de anverso y un reverso que
        # la repite dos veces no es una suma (v2.0 la contaba como no trivial; desviación D19).
        return (res[0], res[1], res[2], False, res[4])
    if res[0] is not None or not res[4]:
        return res
    obv_col, did_obv = aa._collapse_subcase_entries(obv_entries, table)
    rev_col, did_rev = aa._collapse_subcase_entries(rev_entries, table)
    variants = [(obv_entries, rev_entries)]
    if did_obv or did_rev:
        variants.append((obv_col if did_obv else obv_entries, rev_col if did_rev else rev_entries))
    for o, r in variants:
        hit = _l2g(o, r, table)
        if hit:
            obv_sum, g, nontrivial = hit
            return "L2g", obv_sum, g, nontrivial, {"obv_sum": obv_sum, "rev_sum": g, "diff": Fraction(0)}
    return res


@contextlib.contextmanager
def structures_v23() -> Iterator[None]:
    aa._check_tablet_structures = check_structures_v23
    try:
        yield
    finally:
        aa._check_tablet_structures = _ORIGINAL


def closes_tablet_v23(obv, rev, table) -> bool:
    return check_structures_v23(obv, rev, table)[0] is not None


def compare_with_v20(new: dict[str, Any], old: dict[str, Any]) -> dict[str, Any]:
    def status(d):
        out = {r["p_number"]: ("exact", r.get("structure")) for r in d["exact_records"]}
        out.update({r["p_number"]: ("disc", r.get("structure")) for r in d["discrepancy_records"]})
        return out

    o, n = status(old), status(new)
    flipped = sorted(p for p in o if o[p][0] == "disc" and n.get(p, ("?",))[0] == "exact")
    lost = sorted(p for p in o if o[p][0] == "exact" and n.get(p, ("?",))[0] != "exact")
    return {
        "disc_v20_a_exacta_v23": flipped,
        "exacta_v20_perdida_v23": lost,
        "estructura_de_las_que_cambian": {p: n[p][1] for p in flipped},
    }


def selftest() -> None:
    def E(surface, line, nums):
        return CaseEntry(surface=surface, column="1", line_id=line, raw_text="", numerals=[{"sign": s, "count": c} for s, c in nums])

    table = {"N01": Fraction(1), "N14": Fraction(6), "N45": Fraction(60), "N19": Fraction(6)}
    # P005379: anverso 72; reverso 48 + 24 + 72
    obv = [E("obverse", "1", [("N14", 3)]), E("obverse", "2", [("N14", 2)]), E("obverse", "3", [("N14", 3)]), E("obverse", "4", [("N19", 4)])]
    rev = [E("reverse", "1", [("N14", 8)]), E("reverse", "2", [("N19", 4)]), E("reverse", "3", [("N45", 1), ("N14", 2)])]
    assert _ORIGINAL(obv, rev, table)[0] is None, "v2.0 no debería verlo (es el fallo documentado)"
    s = check_structures_v23(obv, rev, table)
    assert s[0] == "L2g" and s[1] == 72 and s[3] is True
    # Un solo subtotal y un anverso de una línea: exacto pero trivial
    s2 = check_structures_v23([E("obverse", "1", [("N01", 3)])], [E("reverse", "1", [("N01", 3)]), E("reverse", "2", [("N01", 3)])], table)
    assert s2[0] in ("L2", "L2g") and s2[3] is False
    assert _ORIGINAL([E("obverse", "1", [("N01", 3)])], [E("reverse", "1", [("N01", 3)]), E("reverse", "2", [("N01", 3)])], table)[3] is True
    # Control negativo: el gran total no coincide
    bad = rev[:2] + [E("reverse", "3", [("N45", 1), ("N14", 3)])]
    assert check_structures_v23(obv, bad, table)[0] is None
    # L1 sigue teniendo prioridad
    assert check_structures_v23(obv, [E("reverse", "1", [("N45", 1), ("N14", 2)])], table)[0] == "L1"
    # El contexto restaura la función original
    with structures_v23():
        assert aa._check_tablet_structures is check_structures_v23
    assert aa._check_tablet_structures is _ORIGINAL
    print("p01c selftest OK: L2g detecta P005379, trivial marcado, negativo rechazado, contexto restaurado")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    from run_pipeline import _load_parsed_tablets

    out = a.out_dir
    out.mkdir(parents=True, exist_ok=True)
    tablets = _load_parsed_tablets()
    with structures_v23():
        summary = aa.run_arithmetic_audit(tablets, out_dir=out)
    old = json.loads((ROOT / "outputs" / "arithmetic_audit.json").read_text(encoding="utf-8"))
    new = json.loads((out / "arithmetic_audit.json").read_text(encoding="utf-8"))
    cmp = compare_with_v20(new, old)
    (out / "comparacion_v2_0.json").write_text(json.dumps(cmp, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    keys = ("auditable_complete", "auditable_tier_A", "exact_matches", "exact_matches_tier_A", "discrepancies",
            "total_nontrivial_equations", "total_nontrivial_tier_A", "null_mean_equations", "null_max_equations",
            "p_value", "passes_protocol", "evidence_level")
    print(json.dumps({k: summary.get(k) for k in keys}, ensure_ascii=False, indent=1))
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in cmp.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
