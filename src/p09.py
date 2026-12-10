"""P09 (v2.4): ¿cierran las cuentas del corpus mejor con las fracciones de ŠE publicadas que con cualquier
otra asignación de los mismos valores a los mismos signos?

Pregunta. Englund (2004a, fig. 7) asigna a seis clases de signos finos de ŠE los valores
N26 = 1/15, N27 = 1/15 (ŠE*), N28 = 1/20, N29 = 1/25, N30a = 1/30 y N30c = 1/50 (en unidades N01).
P07/P07b recuperaron sin tabla los valores grandes de S; las fracciones de ŠE nunca se verificaron con
sumas del corpus. P09 lo intenta con una prueba exacta de permutación.

Estadístico T(a): número de ecuaciones exactas no triviales en ŠE (tablillas completas con las estructuras
de P01d y grupos intra-caso X.a = Σ X.b) **entre las que contienen al menos un signo fino**, con la
asignación a de valores a clases. Todo lo demás (tabla ŠE, estructuras, nivel de daño, exclusiones) es
P01d.

Nulo exacto: las 6!/2 = 360 asignaciones distintas del multiconjunto {1/15, 1/15, 1/20, 1/25, 1/30, 1/50}
a las seis clases. p = #{a : T(a) ≥ T(Englund)} / 360 (la asignación de Englund se cuenta a sí misma).

Ecuación sensible: su cierre cambia en al menos una de las 360 asignaciones. T solo depende de los valores
de las clases que aparecen en ecuaciones sensibles, así que la p más pequeña alcanzable es
p_min = #{asignaciones que coinciden con la publicada en esas clases} / 360. La prueba es **evaluable** solo
si p_min <= 0,05 y hay al menos 5 ecuaciones sensibles en al menos 3 tablillas distintas; si no, el veredicto
es "no_evaluable_potencia", nunca "sin apoyo" (revisión adversarial, hallazgo 2).

Predicción declarada: T(publicada) es el máximo de las 360. Como Englund ajustó esos valores con estas
tablillas, una p pequeña se lee como **consistencia aritmética** con lo publicado, no como confirmación.

Límite declarado: Englund dedujo esos valores en parte de estas mismas tablillas (MSVO 4, 66), de modo que
P09 es una reproducción aritmética de lo publicado, no una validación independiente. Y la convención de
Monaco (2005) de valores de referencia fraccionarios que no entran en el total produce discrepancias con
cualquier asignación: resta potencia, no sesga entre asignaciones.

Uso: python -m src.p09 [--selftest] [--out-dir analisis/14_v2_4/p09]
"""

from __future__ import annotations

import argparse
import contextlib
import itertools
import json
from fractions import Fraction
from pathlib import Path
from typing import Any, Iterator

from src import arithmetic_audit as aa
from src import p01d

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "analisis" / "14_v2_4" / "p09"

CLASSES: tuple[str, ...] = ("N26", "N27", "N28", "N29", "N30a", "N30c")
ENGLUND: tuple[Fraction, ...] = tuple(Fraction(1, d) for d in (15, 15, 20, 25, 30, 50))
# Valores provisionales de v2.0–v2.3 por clase (N26, N27 = 1/60; N28 = 1/30; N29~a = 1/60; N30 = 1/120).
# Con P01d (sin N16 ni N29~c en la tabla), así que no reproduce exactamente v2.3: es solo una comparación.
CODIGO_V23: tuple[Fraction, ...] = tuple(Fraction(1, d) for d in (60, 60, 30, 60, 120, 120))
MIN_SENSITIVE = 5
MIN_TABLETS = 3
ALPHA = 0.05
# Valores sin respaldo explícito en Englund 2004a (N28~b por analogía con N28; N29~b lleva "?"): secundario sin ellos.
UNCERTAIN_SIGNS = frozenset({"N28~b", "N29~b"})
FINE_SIGNS = frozenset(s for signs in p01d.FINE_CLASSES.values() for s in signs)


def assignments() -> list[tuple[Fraction, ...]]:
    """Las 360 asignaciones distintas, en orden determinista."""
    return sorted(set(itertools.permutations(ENGLUND)))


@contextlib.contextmanager
def assignment(values: tuple[Fraction, ...]) -> Iterator[None]:
    fine = p01d.fine_values_from_classes(dict(zip(CLASSES, values)))
    with p01d.structures_v24(fine=fine):
        yield


def _has_fine(entries) -> bool:
    return bool(aa._canon_num_signs(entries) & FINE_SIGNS)


def _eq_signs(t, kind, key) -> set[str]:
    if kind is None:
        return aa._canon_num_signs([e for e in t.obverse_entries + t.reverse_entries if e.numerals])
    for header, leaves in aa.extract_subcase_groups(t.entries):
        if f"{t.p_number}:{header.surface}:{header.column}:{header.case_id}" == key:
            return aa._canon_num_signs([header, *leaves])
    return set()


def equations(tablets) -> list[tuple[str, Any, Any]]:
    """Ecuaciones candidatas: (clave, tablilla, None) para tablillas completas y (clave, tablilla, case_key) para
    grupos intra-caso, si contienen algún signo fino. La auditabilidad no depende de los valores."""
    out = []
    for t in tablets:
        if not t.is_administrative:
            continue
        nums = [e for e in t.obverse_entries + t.reverse_entries if e.numerals]
        if _has_fine(nums):
            out.append((t.p_number, t, None))
        for header, leaves in aa.extract_subcase_groups(t.entries):
            if len(leaves) >= 2 and _has_fine([header, *leaves]):
                out.append((f"{t.p_number}:{header.surface}:{header.column}:{header.case_id}", t, "ic"))
    return out


def closes(eqs) -> dict[str, dict[str, Any]]:
    """Con el contexto activo: qué ecuaciones cierran exactas y no triviales en ŠE, y su nivel de daño."""
    res: dict[str, dict[str, Any]] = {}
    for key, t, kind in eqs:
        if kind is None:
            r = aa.audit_tablet(t, systems=("SE",))
            if r["status"] in ("exact_match", "discrepancy"):
                ok = r["status"] == "exact_match" and r.get("is_nontrivial", True)
                res[key] = {"cierra": ok, "nivel": r.get("damage_tier"), "estructura": r.get("structure")}
        else:
            for r in aa.audit_intracase_groups(t, systems=("SE",)):
                if r["case_key"] == key:
                    res[key] = {"cierra": r["status"] == "exact_match", "nivel": r.get("damage_tier"), "estructura": "intra_case"}
    return res


def _stats(table, keys, eng, label_keys=None) -> dict[str, Any]:
    """T y p exacta sobre un subconjunto de ecuaciones (todas, Nivel A, completas, intra-caso...)."""
    def T(res):
        return sum(1 for k in keys if res.get(k, {}).get("cierra"))

    dist = sorted(T(r) for r in table.values())
    t_eng = T(table[eng])
    return {"n_ecuaciones": len(keys), "T_publicada": t_eng, "T_maximo": max(dist) if dist else 0,
            "p": round(sum(1 for x in dist if x >= t_eng) / len(dist), 6)}


def evaluate(tablets) -> dict[str, Any]:
    eqs = equations(tablets)
    by_key = {k: (t, kind) for k, t, kind in eqs}
    table: dict[tuple, dict[str, dict[str, Any]]] = {}
    for a in assignments():
        with assignment(a):
            table[a] = closes(eqs)
    with assignment(CODIGO_V23):
        code_res = closes(eqs)

    eng = tuple(ENGLUND)
    keys = sorted({k for r in table.values() for k in r})
    sensitive = [k for k in keys if len({table[a].get(k, {}).get("cierra") for a in table}) > 1]
    sens_tablets = sorted({k.split(":")[0] for k in sensitive})
    classes_present = sorted({c for k in sensitive for c, signs in p01d.FINE_CLASSES.items()
                              if set(signs) & _eq_signs(*by_key[k], k)})
    idx = {c: i for i, c in enumerate(CLASSES)}
    n_match = sum(1 for a in table if all(a[idx[c]] == eng[idx[c]] for c in classes_present))
    p_min = n_match / len(table)

    def T(res, sel=None):
        return sum(1 for k, v in res.items() if v["cierra"] and (sel is None or sel(k, v)))

    t_eng = T(table[eng])
    dist = sorted(T(r) for r in table.values())
    p = sum(1 for x in dist if x >= t_eng) / len(dist)
    best = max(dist)
    best_assignments = [dict(zip(CLASSES, (str(v) for v in a))) for a in table if T(table[a]) == best]
    evaluable = p_min <= ALPHA and len(sensitive) >= MIN_SENSITIVE and len(sens_tablets) >= MIN_TABLETS
    if not evaluable:
        verdict = "no_evaluable_potencia"
    elif p <= ALPHA:
        verdict = "consistencia_aritmetica_con_lo_publicado"
    else:
        verdict = "sin_consistencia_aritmetica"

    tier_a = [k for k in keys if table[eng][k]["nivel"] == "A"]
    complete = [k for k in keys if by_key[k][1] is None]
    intra = [k for k in keys if by_key[k][1] is not None]
    certain = [k for k in keys if not (_eq_signs(*by_key[k], k) & UNCERTAIN_SIGNS)]
    return {
        "protocolo": "P09",
        "n_asignaciones": len(table),
        "ecuaciones_con_signo_fino_auditables": len(keys),
        "ecuaciones_sensibles": len(sensitive),
        "tablillas_con_ecuaciones_sensibles": len(sens_tablets),
        "clases_en_ecuaciones_sensibles": classes_present,
        "p_minima_alcanzable": round(p_min, 6),
        "compuerta": {"p_min_max": ALPHA, "min_sensibles": MIN_SENSITIVE, "min_tablillas": MIN_TABLETS},
        "evaluable": evaluable,
        "T_publicada": t_eng,
        "T_valores_v2_3_sin_N16_N29c": T(code_res),
        "p_exacta": round(p, 6),
        "prediccion_T_publicada_es_maximo": t_eng == best,
        "distribucion_T": {str(k): dist.count(k) for k in sorted(set(dist))},
        "T_maximo": best,
        "asignaciones_con_T_maximo": best_assignments if len(best_assignments) <= 30 else f"{len(best_assignments)} asignaciones",
        "secundarios": {
            "nivel_A": _stats(table, tier_a, eng),
            "solo_tablillas_completas": _stats(table, complete, eng),
            "solo_intra_caso": _stats(table, intra, eng),
            "sin_N28b_ni_N29b": _stats(table, certain, eng),
        },
        "claves_sensibles": sensitive,
        "cierre_por_ecuacion_publicada": {k: table[eng][k] for k in sensitive},
        "cierre_por_ecuacion_valores_v2_3": {k: code_res.get(k) for k in sensitive},
        "veredicto": verdict,
    }


def selftest() -> None:
    from src.atf_parser import CaseEntry, Tablet

    a = assignments()
    assert len(a) == 360 and tuple(ENGLUND) in a and len(set(a)) == 360

    def E(surface, line, nums):
        return CaseEntry(surface=surface, column="1", line_id=line, raw_text="", case_id=line,
                         numerals=[{"sign": s, "count": c} for s, c in nums])

    def tab(pn, obv, rev):
        return Tablet(p_number=pn, designation=pn, period="Uruk III", provenience="Uruk", genre="Administrative",
                      entries=obv + rev)

    # Cierra solo si N30c = 1/50: 5 N30~c + 1 N24 = 1 N39~a (1/10 + 1/10 = 1/5)
    t1 = tab("PX1", [E("obverse", "1", [("N30~c", 5)]), E("obverse", "2", [("N24", 1)])], [E("reverse", "1", [("N39~a", 1)])])
    assert t1.is_administrative, "el selftest necesita una tablilla administrativa"
    eqs = equations([t1])
    assert [k for k, *_ in eqs] == ["PX1"]
    with assignment(tuple(ENGLUND)):
        assert closes(eqs)["PX1"]["cierra"] is True
    with assignment(CODIGO_V23):
        assert closes(eqs)["PX1"]["cierra"] is False
    # Una ecuación en la que las fracciones se cancelan no es sensible
    t2 = tab("PX2", [E("obverse", "1", [("N28", 2), ("N01", 1)])], [E("reverse", "1", [("N28", 2)]), E("reverse", "2", [("N01", 1)])])
    r = evaluate([t1, t2])
    assert r["claves_sensibles"] == ["PX1"] and r["veredicto"] == "no_evaluable_potencia", r
    assert r["T_publicada"] == 2 and r["T_valores_v2_3_sin_N16_N29c"] == 1
    # Hallazgo 2: seis ecuaciones sensibles con una sola clase (N30c) no bastan: p_min = 60/360 > 0,05.
    many = [tab(f"PY{i}", [E("obverse", "1", [("N30~c", 5)]), E("obverse", "2", [("N24", 1)])],
                [E("reverse", "1", [("N39~a", 1)])]) for i in range(6)]
    r2 = evaluate(many)
    assert r2["ecuaciones_sensibles"] == 6 and r2["p_minima_alcanzable"] == round(60 / 360, 6)
    assert r2["veredicto"] == "no_evaluable_potencia", r2["veredicto"]
    # Con cuatro clases informativas en tres tablillas, la compuerta se supera y lo publicado es el único máximo.
    def fine(pn, sign, k):  # k × signo + 1 N24 = 1 N39~a  <=>  valor(signo) = 1/(10k)
        return tab(pn, [E("obverse", "1", [(sign, k)]), E("obverse", "2", [("N24", 1)])], [E("reverse", "1", [("N39~a", 1)])])
    pos = [fine("PZ1", "N30~c", 5), fine("PZ2", "N30~a", 3), fine("PZ3", "N28", 2), fine("PZ4", "N29~a", 1),
           fine("PZ5", "N30~c", 5)]
    pos[3] = tab("PZ4", [E("obverse", "1", [("N29~a", 5)]), E("obverse", "2", [("N24", 1)]), E("obverse", "3", [("N24", 1)])],
                 [E("reverse", "1", [("N39~a", 1)]), E("reverse", "2", [("N24", 1)])])  # 5/25 + 2/10 = 1/5 + 1/10
    r3 = evaluate(pos)
    assert r3["evaluable"] and r3["p_minima_alcanzable"] <= 0.05, r3
    assert r3["prediccion_T_publicada_es_maximo"] and r3["veredicto"] == "consistencia_aritmetica_con_lo_publicado", r3
    assert aa.METROLOGY_SYSTEMS["SE"] is p01d._ORIG_SE
    print("p09 selftest OK: 360 asignaciones, Englund cierra donde v2.3 no, cancelación no sensible, compuerta de"
          " potencia con p mínima alcanzable, control positivo con cuatro clases")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    from run_pipeline import _load_parsed_tablets

    res = evaluate(_load_parsed_tablets())
    a.out_dir.mkdir(parents=True, exist_ok=True)
    (a.out_dir / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if not k.startswith(("cierre_", "claves_"))}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
