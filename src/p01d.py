"""P01d (v2.4): P01c con las fracciones de ŠE publicadas (D22) y la lectura sin colapso de subcasos (D20).

Dos cambios sobre P01c, los dos documentados como desviaciones en v2.3:

**D22. Fracciones finas de ŠE.** El código heredado de v2.0 usaba valores provisionales que no coinciden
con los publicados. Englund (2004a, fig. 7, pp. 38–39) da, en unidades N01:

    N24 = 1/10 (sin cambio)   N26 = 1/15   N28 = 1/20   N29a = 1/25   N29b = 1/25 (con "?")
    N30a = 1/30               N30c = 1/50

y, en ŠE*, N27 = 1/3 de N42 = 1/15. P01d usa esos valores. N28~b y N28~c reciben el de N28 (1/20; en
ŠE* "N28′" también vale 1/20). **N16 y N29~c no tienen valor publicado**: se retiran de la tabla, de
modo que las líneas que los contienen dejan de ser evaluables en ŠE (en v2.3 recibían un valor inventado).
Los signos siguen marcados como provisionales: el valor es publicado, pero no lo verifican sumas del corpus.

El nulo de especificidad conserva el orden de los signos. En v2.0–v2.3 el nulo imponía el orden de los
valores provisionales (N30 < N26 = N29 < N28); P01d impone el orden publicado
(N30c < N30a < N29 < N28 < N26 = N27 < N24) con valores 2 / (m · d(N24)), donde los cinco m son distintos,
crecientes y se sortean en {3, ..., 12} (lo publicado es m = 3, 4, 5, 6, 10 con d(N24) = 10). Esa forma
conserva la conmensurabilidad de la cadena de v2.0: unos denominadores enteros cualesquiera harían el nulo
artificialmente fácil de superar (revisión adversarial, hallazgo 4). Las m se sortean con un generador
propio (semilla 20261208 + 1, reiniciado en cada contexto), de modo que las tablas nulas de S, B, GAN2 y S'
son exactamente las de v2.3.

**D20. Lectura sin colapsar los pares de una sola hoja.** El colapso de subcasos de v2.0 toma `X.a` como
total de `X.b...` en cuanto coinciden, también cuando `X.a`/`X.b` son dos partidas paralelas que valen lo
mismo por azar (`1.a 1(N01) UDUNITA` / `1.b 1(N01) MASZ`). Tras ese colapso espurio, una L2g genuina deja
de verse (P387747). Si P01c no encuentra ninguna estructura y algún grupo de UNA sola hoja numérica
colapsó, P01d repite L1c, L2, L3 y L2g con un colapso que solo actúa sobre los grupos de dos o más hojas
(la regla que ya usa el intra-caso). Los grupos de dos o más hojas siguen colapsados en las dos lecturas,
así que ninguna de ellas suma una cabecera con sus partidas,
salvo en los pares de una sola hoja, que D20 trata como partidas paralelas (supuesto declarado). Las estructuras halladas así llevan el sufijo
`_sin_colapso_1hoja`. El nulo aplica la misma regla.

Límite heredado (no cambia): la L1 de v2.0 se prueba antes de cualquier colapso, sobre las entradas
crudas, de modo que en una cara con subcasos verdaderos suma cabecera y partidas. P01d la conserva por
comparabilidad; el nulo la paga igual.

No modifica ningún archivo sellado: sustituye funciones y la tabla ŠE solo dentro de un contexto, y las
restaura al salir (v2.0–v2.3 se siguen reproduciendo byte a byte).

Uso: python -m src.p01d [--selftest] [--out-dir analisis/14_v2_4/p01d]
"""

from __future__ import annotations

import argparse
import contextlib
import json
import random
from fractions import Fraction
from pathlib import Path
from typing import Any, Iterator

from src import arithmetic_audit as aa
from src import p01c
from src.atf_parser import CaseEntry

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "analisis" / "14_v2_4" / "p01d"

# Englund 2004a, fig. 7 (rótulos "=1/k N39", con N39 = 1/5 N1) y p. 40; ŠE*: N27 = 1/3 N42.
ENGLUND_SE_FRACTIONS: dict[str, Fraction] = {
    "N26": Fraction(1, 15),
    "N27": Fraction(1, 15),
    "N28": Fraction(1, 20),
    "N28~b": Fraction(1, 20),
    "N28~c": Fraction(1, 20),
    "N29~a": Fraction(1, 25),
    "N29~b": Fraction(1, 25),
    "N30~a": Fraction(1, 30),
    "N30~c": Fraction(1, 50),
}
# Sin valor publicado: se retiran de la tabla ŠE.
REMOVED_SE_SIGNS: tuple[str, ...] = ("N16", "N29~c")

# Clases de signos finos (los que comparten valor publicado y rango). Las usa también P09.
FINE_CLASSES: dict[str, tuple[str, ...]] = {
    "N26": ("N26",),
    "N27": ("N27",),
    "N28": ("N28", "N28~b", "N28~c"),
    "N29": ("N29~a", "N29~b"),
    "N30a": ("N30~a",),
    "N30c": ("N30~c",),
}

_ORIG_SE = aa.METROLOGY_SYSTEMS["SE"]
FINE_SEED = 20261208 + 1
_fine_rng = random.Random(FINE_SEED)
_ORIG_GEN = aa._generate_random_factor_tables
_ORIG_COLLAPSE = aa._collapse_subcase_entries


def se_table_v24(fine: dict[str, Fraction] | None = None) -> dict[str, Fraction]:
    """Tabla ŠE de v2.4: la de v2.0 sin N16/N29~c y con las fracciones finas dadas (Englund por defecto)."""
    t = {k: v for k, v in _ORIG_SE.items() if k not in REMOVED_SE_SIGNS}
    t.update(ENGLUND_SE_FRACTIONS if fine is None else fine)
    return t


def fine_values_from_classes(class_values: dict[str, Fraction]) -> dict[str, Fraction]:
    """Expande un valor por clase (N26, N27, N28, N29, N30a, N30c) a todos sus signos."""
    return {sign: class_values[c] for c, signs in FINE_CLASSES.items() for sign in signs}


def collapse_multi_leaf(entries: list[CaseEntry], table: dict[str, Fraction]) -> tuple[list[CaseEntry], bool]:
    """El colapso de v2.0 (`_collapse_subcase_entries`) restringido a grupos con >= 2 hojas numéricas."""
    drop: set[int] = set()
    for header, leaves in aa.extract_subcase_groups(entries):
        if len(leaves) < 2:
            continue
        h = aa._eval_with_table(header.numerals, table)
        lv = [aa._eval_with_table(lf.numerals, table) for lf in leaves]
        if h is None or any(v is None for v in lv):
            continue
        if h == sum(lv, Fraction(0)):
            drop.update(id(lf) for lf in leaves)
    if not drop:
        return entries, False
    return [e for e in entries if id(e) not in drop], True


def _single_leaf_collapse(entries, table) -> bool:
    """¿El colapso de v2.0 eliminó alguna hoja que el colapso restringido conserva?"""
    full, did = _ORIG_COLLAPSE(entries, table)
    return did and len(full) != len(collapse_multi_leaf(entries, table)[0])


@contextlib.contextmanager
def _multi_leaf_collapse_only() -> Iterator[None]:
    prev = aa._collapse_subcase_entries
    aa._collapse_subcase_entries = collapse_multi_leaf
    try:
        yield
    finally:
        aa._collapse_subcase_entries = prev


def check_structures_v24(obv_entries, rev_entries, table):
    """P01c primero; si nada cierra y colapsó algún par de una sola hoja, repite sin colapsar esos pares (D20)."""
    res = p01c.check_structures_v23(obv_entries, rev_entries, table)
    if res[0] is not None or not res[4]:
        return res
    if not (_single_leaf_collapse(obv_entries, table) or _single_leaf_collapse(rev_entries, table)):
        return res
    with _multi_leaf_collapse_only():
        alt = p01c.check_structures_v23(obv_entries, rev_entries, table)
    if alt[0] is not None:
        # L1 es la misma en las dos lecturas (entradas crudas): si cerrara, ya lo habría hecho arriba.
        return (f"{alt[0]}_sin_colapso_1hoja", alt[1], alt[2], alt[3], alt[4])
    return res


def null_tables_v24(rng: random.Random) -> dict[str, dict[str, Fraction]]:
    """Generador nulo de v2.0 con las fracciones finas de ŠE en el orden publicado (D22)."""
    tabs = _ORIG_GEN(rng)  # mismo consumo del generador principal que v2.0–v2.3
    se = {k: v for k, v in tabs["SE"].items() if k not in REMOVED_SE_SIGNS}
    n24 = se["N24"]  # 1/d2
    ms = sorted(_fine_rng.sample(range(3, 13), 5))  # N26/N27 > N28 > N29 > N30a > N30c
    cls = dict(zip(("N26", "N28", "N29", "N30a", "N30c"), (2 * n24 / m for m in ms)))
    cls["N27"] = cls["N26"]
    se.update(fine_values_from_classes(cls))
    tabs["SE"] = se
    return tabs


@contextlib.contextmanager
def structures_v24(fine: dict[str, Fraction] | None = None, d22: bool = True, d20: bool = True) -> Iterator[None]:
    """Activa P01d. `d22`/`d20` permiten la descomposición descriptiva de cada cambio por separado."""
    global _fine_rng
    prev_check, prev_gen, prev_se = aa._check_tablet_structures, aa._generate_random_factor_tables, aa.METROLOGY_SYSTEMS["SE"]
    prev_rng, _fine_rng = _fine_rng, random.Random(FINE_SEED)
    aa._check_tablet_structures = check_structures_v24 if d20 else p01c.check_structures_v23
    if d22:
        aa.METROLOGY_SYSTEMS["SE"] = se_table_v24(fine)
        aa._generate_random_factor_tables = null_tables_v24
    try:
        yield
    finally:
        aa._check_tablet_structures = prev_check
        aa._generate_random_factor_tables = prev_gen
        aa.METROLOGY_SYSTEMS["SE"] = prev_se
        _fine_rng = prev_rng


def compare_with_v23(new: dict[str, Any], old: dict[str, Any]) -> dict[str, Any]:
    def status(d):
        out = {r["p_number"]: ("exact", r.get("structure"), r.get("primary_system"), r.get("is_nontrivial", True))
               for r in d["exact_records"]}
        out.update({r["p_number"]: ("disc", r.get("structure"), r.get("primary_system"), None)
                    for r in d["discrepancy_records"]})
        return out

    def ic_status(d):
        out = {r["case_key"]: "exact" for r in d.get("intracase_exact_records", [])}
        out.update({r["case_key"]: "disc" for r in d.get("intracase_discrepancy_records", [])})
        return out

    o, n = status(old), status(new)
    keys = sorted(set(o) | set(n))
    changes = {p: {"v2_3": list(o.get(p, ("fuera",))), "v2_4": list(n.get(p, ("fuera",)))}
               for p in keys if o.get(p, ("fuera",)) != n.get(p, ("fuera",))}
    oi, ni = ic_status(old), ic_status(new)
    ic_changes = {k: {"v2_3": oi.get(k, "fuera"), "v2_4": ni.get(k, "fuera")}
                  for k in sorted(set(oi) | set(ni)) if oi.get(k) != ni.get(k)}
    return {
        "campos_comparados": ["estado", "estructura", "sistema_primario", "no_trivial"],
        "no_trivial_v23_a_trivial_v24": sorted(p for p in keys if o.get(p, ("?",))[0] == "exact" and n.get(p, ("?",))[0] == "exact"
                                             and o[p][3] and not n[p][3]),
        "trivial_v23_a_no_trivial_v24": sorted(p for p in keys if o.get(p, ("?",))[0] == "exact" and n.get(p, ("?",))[0] == "exact"
                                             and not o[p][3] and n[p][3]),
        "disc_v23_a_exacta_v24": sorted(p for p in keys if o.get(p, ("?",))[0] == "disc" and n.get(p, ("?",))[0] == "exact"),
        "exacta_v23_a_disc_v24": sorted(p for p in keys if o.get(p, ("?",))[0] == "exact" and n.get(p, ("?",))[0] == "disc"),
        "auditable_v23_no_auditable_v24": sorted(p for p in o if p not in n),
        "no_auditable_v23_auditable_v24": sorted(p for p in n if p not in o),
        "cambios_de_tablilla": changes,
        "cambios_intra_caso": ic_changes,
    }


def selftest() -> None:
    def E(surface, line, nums, sub=None, case=None):
        return CaseEntry(surface=surface, column="1", line_id=line, raw_text="", case_id=case or line, sub_id=sub,
                         numerals=[{"sign": s, "count": c} for s, c in nums])

    # Tabla v2.4: valores de Englund, signos sin valor publicado retirados, el resto intacto.
    t = se_table_v24()
    assert t["N30~c"] == Fraction(1, 50) and t["N26"] == Fraction(1, 15) and t["N29~a"] == Fraction(1, 25)
    assert "N16" not in t and "N29~c" not in t and t["N24"] == Fraction(1, 10) and t["N48"] == 1800
    assert aa.METROLOGY_SYSTEMS["SE"] is _ORIG_SE

    # D22: 5 N30~c + 1 N24 = 1/5 = 1 N39~a  (cierra con 1/50, no con 1/120)
    obv = [E("obverse", "1", [("N30~c", 5)]), E("obverse", "2", [("N24", 1)])]
    rev = [E("reverse", "1", [("N39~a", 1)])]
    assert aa._check_tablet_structures(obv, rev, _ORIG_SE)[0] is None
    with structures_v24():
        assert aa.METROLOGY_SYSTEMS["SE"]["N30~c"] == Fraction(1, 50)
        assert aa._check_tablet_structures(obv, rev, aa.METROLOGY_SYSTEMS["SE"])[0] == "L1"
        with structures_v24(d20=False):  # anidado: al salir debe volver la tabla del contexto exterior
            pass
        assert aa.METROLOGY_SYSTEMS["SE"]["N30~c"] == Fraction(1, 50), "restauración anidada"
        assert aa._check_tablet_structures is check_structures_v24
    assert aa.METROLOGY_SYSTEMS["SE"] is _ORIG_SE and aa._check_tablet_structures is p01c._ORIGINAL

    # D20: P387747 (CUSAS 31, 059). Anverso: 1.a/1.b, 2.a/2.b, 3.a/3.b paralelos (1 = 1) y 4 → 7 × 1.
    # Reverso: 7 (gran total), 3 + 2 + 2. El colapso espurio deja el anverso en 4 y oculta L2g.
    tS = {"N01": Fraction(1), "N14": Fraction(10)}
    obv7 = [E("obverse", "1.a", [("N01", 1)], "a", "1"), E("obverse", "1.b", [("N01", 1)], "b", "1"),
            E("obverse", "2.a", [("N01", 1)], "a", "2"), E("obverse", "2.b", [("N01", 1)], "b", "2"),
            E("obverse", "3.a", [("N01", 1)], "a", "3"), E("obverse", "3.b", [("N01", 1)], "b", "3"),
            E("obverse", "4", [("N01", 1)])]
    rev7 = [E("reverse", "1", [("N01", 7)]), E("reverse", "2", [("N01", 3)]), E("reverse", "3", [("N01", 2)]),
            E("reverse", "4", [("N01", 2)])]
    assert p01c.check_structures_v23(obv7, rev7, tS)[0] is None, "P01c no debería verlo (D20)"
    s = check_structures_v24(obv7, rev7, tS)
    assert s[0] == "L2g_sin_colapso_1hoja" and s[1] == 7 and s[3] is True, s
    assert aa._collapse_subcase_entries is _ORIG_COLLAPSE
    # P464156 (CUSAS 31, 070): 1.a 4 / 1.b 2 y 5.a 1 / 5.b 1; anverso 11; reverso 5 + 5 + 1 y gran total 1(N14) 1(N01)
    obv11 = [E("obverse", "1.a", [("N01", 4)], "a", "1"), E("obverse", "1.b", [("N01", 2)], "b", "1"),
             E("obverse", "2", [("N01", 1)]), E("obverse", "3", [("N01", 1)]), E("obverse", "4", [("N01", 1)]),
             E("obverse", "5.a", [("N01", 1)], "a", "5"), E("obverse", "5.b", [("N01", 1)], "b", "5")]
    rev11 = [E("reverse", "1", [("N01", 5)]), E("reverse", "2", [("N01", 5)]), E("reverse", "3", [("N01", 1)]),
             E("reverse", "4", [("N14", 1), ("N01", 1)])]
    assert p01c.check_structures_v23(obv11, rev11, tS)[0] is None
    assert check_structures_v24(obv11, rev11, tS)[0] == "L2g_sin_colapso_1hoja"
    # Control negativo: el gran total no cuadra con las partidas
    assert check_structures_v24(obv7, rev7[:3] + [E("reverse", "4", [("N01", 3)])], tS)[0] is None
    # Un colapso verdadero (5 = 2 + 3) que ya cierra en L1c no se toca
    obvc = [E("obverse", "1.a", [("N01", 5)], "a", "1"), E("obverse", "1.b1", [("N01", 2)], "b1", "1"),
            E("obverse", "1.b2", [("N01", 3)], "b2", "1")]
    assert check_structures_v24(obvc, [E("reverse", "1", [("N01", 5)])], tS)[0] == "L1c"
    # Contraejemplo de la revisión adversarial (hallazgo 1): con un colapso verdadero de 2 hojas y nada de una
    # sola hoja, la lectura alternativa no se activa y nunca suma la cabecera 5 con sus partidas 2 + 3.
    obvx = obvc + [E("obverse", "2", [("N01", 1)])]
    revx = [E("reverse", "1", [("N01", 4)]), E("reverse", "2", [("N01", 7)]), E("reverse", "3", [("N01", 11)])]
    assert check_structures_v24(obvx, revx, tS)[0] is None
    # Y si además hay un par de una hoja, el grupo de dos hojas sigue colapsado en la lectura alternativa.
    obvy = obvx + [E("obverse", "3.a", [("N01", 1)], "a", "3"), E("obverse", "3.b", [("N01", 1)], "b", "3")]
    revy = [E("reverse", "1", [("N01", 4)]), E("reverse", "2", [("N01", 7)]), E("reverse", "3", [("N01", 11)])]
    r = check_structures_v24(obvy, revy, tS)
    assert r[0] is None or r[1] != 13, r  # 13 = 5 + 2 + 3 + 1 + 1 + 1 sumaría cabecera y partidas

    # Nulo: orden publicado estricto, forma 2/(m·d2), N27 = N26, signos retirados ausentes, mismo flujo principal.
    rng_a, rng_b = random.Random(1), random.Random(1)
    with structures_v24():
        for _ in range(300):
            tabs = null_tables_v24(rng_a)
            ref = _ORIG_GEN(rng_b)
            se = tabs["SE"]
            assert tabs["S"] == ref["S"] and tabs["GAN2"] == ref["GAN2"], "el nulo principal debe ser el de v2.3"
            assert se["N30~c"] < se["N30~a"] < se["N29~a"] < se["N28"] < se["N26"] < se["N24"]
            assert all((2 * se["N24"] / se[k]).denominator == 1 and 3 <= 2 * se["N24"] / se[k] <= 12
                       for k in ("N26", "N28", "N29~a", "N30~a", "N30~c"))
            assert se["N27"] == se["N26"] and "N16" not in se and "N29~c" not in se
    print("p01d selftest OK: tabla Englund, D22 cierra con 1/50, D20 recupera P387747 y P464156 sin sumar cabecera"
          " y partidas, contextos anidados, nulo ordenado y con el mismo flujo principal que v2.3")


def run(out: Path | None, d22: bool = True, d20: bool = True, n_null: int | None = None) -> dict[str, Any]:
    from run_pipeline import _load_parsed_tablets

    tablets = _load_parsed_tablets()
    kw = {} if n_null is None else {"n_permutations": n_null}
    with structures_v24(d22=d22, d20=d20):
        return aa.run_arithmetic_audit(tablets, out_dir=out, **kw)


def tier_a_null(summary: dict[str, Any], n_null: int = aa.DEFAULT_SPECIFICITY_PERMS, seed: int = aa.RANDOM_SEED) -> dict[str, Any]:
    """Secundario (D24): estadístico y nulo restringidos al Nivel A, con las mismas tablas nulas que el primario."""
    from run_pipeline import _load_parsed_tablets

    tablets = {t.p_number: t for t in _load_parsed_tablets()}
    tier_a = {r["p_number"] for r in summary["exact_records"] + summary["discrepancy_records"] if r.get("damage_tier") == "A"}
    with structures_v24():
        tab_inputs = []
        for pn in sorted(tier_a):
            t = tablets[pn]
            obv_e = [e for e in t.obverse_entries if e.numerals]
            rev_e = [e for e in t.reverse_entries if e.numerals]
            tab_inputs.append((t, obv_e, rev_e, aa._allowed_systems_for_tablet(t, obv_e + rev_e, aa.AUDIT_SYSTEMS)))
        grp_inputs = []
        for t in tablets.values():
            if not t.is_administrative:
                continue
            for header, leaves in aa.extract_subcase_groups(t.entries):
                grp = [header, *leaves]
                if len(leaves) < 2 or aa._entries_tier(grp, {}, ()) != "A" or aa._canon_num_signs(grp) & aa.EN_CLUSTER_SIGNS:
                    continue
                grp_inputs.append((f"{t.p_number}:{header.surface}:{header.column}:{header.case_id}", header, leaves,
                                   aa._allowed_systems_for_tablet(t, grp, aa.AUDIT_SYSTEMS)))
        totals, _ = aa._evaluate_null_specificity(tab_inputs, grp_inputs, n_null_tables=n_null, seed=seed)
    obs = summary["total_nontrivial_tier_A"]
    return {
        "estadistico": "ecuaciones exactas no triviales de Nivel A (tablillas completas e intra-caso)",
        "observado": obs,
        "tablillas_nivel_A": len(tab_inputs),
        "grupos_intra_caso_nivel_A": len(grp_inputs),
        "nulo_media": round(sum(totals) / len(totals), 3),
        "nulo_maximo": max(totals),
        "p": round((sum(1 for c in totals if c >= obs) + 1) / (len(totals) + 1), 6),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    out = a.out_dir
    out.mkdir(parents=True, exist_ok=True)
    summary = run(out)
    old = json.loads((ROOT / "analisis" / "12_p01c" / "arithmetic_audit.json").read_text(encoding="utf-8"))
    new = json.loads((out / "arithmetic_audit.json").read_text(encoding="utf-8"))
    cmp = compare_with_v23(new, old)
    # Descomposición descriptiva (sin nulo): cada cambio por separado.
    for name, d22, d20 in (("solo_D22", True, False), ("solo_D20", False, True)):
        part = run(None, d22=d22, d20=d20, n_null=0)
        cmp[f"descomposicion_{name}"] = {
            k: v for k, v in compare_with_v23(part, old).items() if k not in ("cambios_de_tablilla", "cambios_intra_caso")
        }
    (out / "comparacion_v2_3.json").write_text(json.dumps(cmp, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    nivel_a = tier_a_null(summary)
    (out / "nivel_A.json").write_text(json.dumps(nivel_a, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    keys = ("auditable_complete", "auditable_tier_A", "exact_matches", "exact_matches_tier_A", "discrepancies",
            "total_nontrivial_equations", "total_nontrivial_tier_A", "null_mean_equations", "null_max_equations",
            "p_value", "passes_protocol", "evidence_level")
    print(json.dumps({k: summary.get(k) for k in keys}, ensure_ascii=False, indent=1))
    print(json.dumps({"nivel_A": nivel_a}, ensure_ascii=False))
    print(json.dumps({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in cmp.items() if not k.startswith("desc")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
