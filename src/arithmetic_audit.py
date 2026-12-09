"""Protocolo P01 (v2.0): Auditoría Aritmética Interna con estructuras L1/L1c/L2/L3, intra-caso y nulo de especificidad.

Características v2.0 (congeladas en protocolos_congelados.json v2.0.0):
- Filtra estrictamente tablillas administrativas (`tablet.is_administrative`, excluye léxicas/`>>Q`/sellos).
- Excluye el cúmulo EN (Uruk IV) y aplica compuerta de contexto para GAN2 (`N22` o `GAN2` en texto).
- Separa Nivel A (numerales limpios, sin `#`, sin lagunas) de Nivel H (con `#` legible, sin daño duro).
- Audita 5 estructuras reales: L1, L1c (colapsando subcasos), L2 (subtotal+gran total en reverso),
  L3 (gran total en reverso = anverso + resto del reverso) e intra-caso (`X.a = suma X.b...`).
- Reemplaza el nulo vacuo de permutación anverso/reverso por el modelo nulo de especificidad metrológica
  (N=200 tablas aleatorias de factores crecientes con el mismo orden de signos, excluyendo tautologías 1-a-1).
- Clasifica las discrepancias con taxonomía explícita de error y exporta `outputs/errata_cdli.csv`.
"""

from __future__ import annotations

import csv
import json
import random
from fractions import Fraction
from pathlib import Path
from typing import Any

from config import OUT_DIR, RANDOM_SEED
from src.atf_parser import CaseEntry, Tablet, extract_subcase_groups
from src.metrology import (
    EN_CLUSTER_SIGNS,
    METROLOGY_SYSTEMS,
    PROVISIONAL_SIGNS,
    SE_SUBSYSTEMS,
    evaluate_numerals_detailed,
    format_fraction,
    has_gan2_gate,
    normalize_numeral_sign,
)

AUDIT_SYSTEMS: tuple[str, ...] = ("SE", "S", "B", "GAN2", "S'")
DEFAULT_SPECIFICITY_PERMS = 200
RANDOM_STEP_FACTORS: tuple[int, ...] = (2, 3, 4, 5, 6, 10, 12)


def _canon_num_signs(entries: list[CaseEntry]) -> set[str]:
    out: set[str] = set()
    for e in entries:
        for n in e.numerals:
            out.add(normalize_numeral_sign(str(n["sign"]))[0])
    return out


def _entries_tier(entries: list[CaseEntry], surface_lacunae: dict[str, int], surfaces: tuple[str, ...]) -> str:
    """Devuelve 'A' (limpio), 'H' (legible con '#') o 'broken' (daño duro o laguna)."""
    if any(surface_lacunae.get(s, 0) > 0 for s in surfaces):
        return "broken"
    if any(e.numeral_damage == "hard" for e in entries):
        return "broken"
    if any(e.numeral_damage == "hash_legible" for e in entries):
        return "H"
    return "A"


def _eval_with_table(
    numerals: list[dict[str, Any]],
    table: dict[str, Fraction],
) -> Fraction | None:
    if not numerals:
        return None
    total = Fraction(0, 1)
    for item in numerals:
        sign = normalize_numeral_sign(str(item["sign"]))[0]
        if sign not in table:
            return None
        total += table[sign] * int(item["count"])
    return total


def _is_trivial_1to1(lhs_entries: list[CaseEntry], rhs_entries: list[CaseEntry]) -> bool:
    """True si es una tautología trivial 1-a-1 con exactamente la misma notación numérica."""
    if len(lhs_entries) != 1 or len(rhs_entries) != 1:
        return False
    lhs_sig = sorted((normalize_numeral_sign(str(n["sign"]))[0], int(n["count"])) for n in lhs_entries[0].numerals)
    rhs_sig = sorted((normalize_numeral_sign(str(n["sign"]))[0], int(n["count"])) for n in rhs_entries[0].numerals)
    return lhs_sig == rhs_sig


def _collapse_subcase_entries(
    entries: list[CaseEntry],
    table: dict[str, Fraction],
) -> tuple[list[CaseEntry], bool]:
    """Colapsa sub-casos X.a = suma(X.b...) reteniendo solo X.a para evitar doble conteo (L1c)."""
    groups = extract_subcase_groups(entries)
    if not groups:
        return entries, False
    drop_ids: set[int] = set()
    collapsed_any = False
    for header, leaves in groups:
        h_val = _eval_with_table(header.numerals, table)
        l_vals = [_eval_with_table(lf.numerals, table) for lf in leaves]
        if h_val is None or any(v is None for v in l_vals):
            continue
        if h_val == sum(l_vals, Fraction(0, 1)):
            collapsed_any = True
            for lf in leaves:
                drop_ids.add(id(lf))
    if not collapsed_any:
        return entries, False
    return [e for e in entries if id(e) not in drop_ids], True


def _check_tablet_structures(
    obv_entries: list[CaseEntry],
    rev_entries: list[CaseEntry],
    table: dict[str, Fraction],
) -> tuple[str | None, Fraction | None, Fraction | None, bool, dict[str, Any]]:
    """Evalúa L1, L1c, L2, L3 sobre una tablilla para una tabla metrológica dada.

    Devuelve `(matched_structure, obv_val, rev_val, is_nontrivial, best_L1_info)`.
    """
    obv_vals = [_eval_with_table(e.numerals, table) for e in obv_entries]
    rev_vals = [_eval_with_table(e.numerals, table) for e in rev_entries]
    if any(v is None for v in obv_vals) or any(v is None for v in rev_vals):
        return None, None, None, False, {}

    obv_sum = sum(obv_vals, Fraction(0, 1))
    rev_sum = sum(rev_vals, Fraction(0, 1))
    l1_info = {"obv_sum": obv_sum, "rev_sum": rev_sum, "diff": rev_sum - obv_sum}

    # L1: Σ obverse == Σ reverse
    if obv_sum == rev_sum:
        nontriv = not _is_trivial_1to1(obv_entries, rev_entries)
        return "L1", obv_sum, rev_sum, nontriv, l1_info

    # L1c: colapsar subcasos internos (X.a = Σ X.b...) en anverso y/o reverso
    obv_col, did_obv = _collapse_subcase_entries(obv_entries, table)
    rev_col, did_rev = _collapse_subcase_entries(rev_entries, table)
    obv_col_vals = [_eval_with_table(e.numerals, table) for e in obv_col]
    rev_col_vals = [_eval_with_table(e.numerals, table) for e in rev_col]
    obv_col_sum = sum(obv_col_vals, Fraction(0, 1))  # type: ignore[arg-type]
    rev_col_sum = sum(rev_col_vals, Fraction(0, 1))  # type: ignore[arg-type]

    if (did_obv or did_rev) and obv_col_sum == rev_col_sum:
        nontriv = not _is_trivial_1to1(obv_col, rev_col)
        return "L1c", obv_col_sum, rev_col_sum, nontriv, {
            "obv_sum": obv_col_sum,
            "rev_sum": rev_col_sum,
            "diff": Fraction(0, 1),
        }

    # Usar anverso colapsado para L2 y L3 si hubo colapso
    eff_obv_sum = obv_col_sum if did_obv else obv_sum
    eff_rev_entries = rev_col if did_rev else rev_entries
    eff_rev_vals: list[Fraction] = rev_col_vals if did_rev else rev_vals  # type: ignore[assignment]

    # L2: en reverso (>=3 líneas o >=2 líneas con subtotal == Σ anv y gran total == Σ resto del reverso)
    if len(eff_rev_vals) >= 2:
        total_rev = sum(eff_rev_vals, Fraction(0, 1))
        for i_sub, v_sub in enumerate(eff_rev_vals):
            if v_sub != eff_obv_sum:
                continue
            for i_grand, v_grand in enumerate(eff_rev_vals):
                if i_grand == i_sub:
                    continue
                if v_grand == total_rev - v_grand:
                    return "L2", eff_obv_sum, v_grand, True, {
                        "obv_sum": eff_obv_sum,
                        "rev_sum": v_grand,
                        "diff": Fraction(0, 1),
                    }

    # L3: una línea del reverso (gran total) == Σ anverso + Σ demás líneas del reverso
    if len(eff_rev_vals) >= 2:
        total_rev = sum(eff_rev_vals, Fraction(0, 1))
        for v_grand in eff_rev_vals:
            other_rev = total_rev - v_grand
            if v_grand == eff_obv_sum + other_rev:
                return "L3", eff_obv_sum + other_rev, v_grand, True, {
                    "obv_sum": eff_obv_sum + other_rev,
                    "rev_sum": v_grand,
                    "diff": Fraction(0, 1),
                }

    best_info = l1_info
    if did_obv or did_rev:
        col_diff = rev_col_sum - obv_col_sum
        if abs(col_diff) < abs(l1_info["diff"]):
            best_info = {"obv_sum": obv_col_sum, "rev_sum": rev_col_sum, "diff": col_diff}
    return None, None, None, False, best_info


def _classify_discrepancy(
    diff: Fraction,
    obv_entries: list[CaseEntry],
    rev_entries: list[CaseEntry],
    sys_code: str,
    tablet: Tablet,
) -> str:
    """Taxonomía determinista de errores para discrepancias aritméticas en tablillas intactas."""
    abs_diff = abs(diff)
    table = METROLOGY_SYSTEMS[sys_code]
    present_signs = _canon_num_signs(obv_entries + rev_entries)
    present_vals = {table[s] for s in present_signs if s in table}

    # 1. Off-by-one wedge: Δ coincide exactamente con 1 unidad de un signo presente en la tablilla
    if abs_diff in present_vals:
        return "off_by_one_wedge"

    # 2. Error pequeño de unidad o fracción simple (<= 2 o 1/5 o 1/10)
    if abs_diff in {Fraction(1, 10), Fraction(1, 5), Fraction(1, 1), Fraction(2, 1)}:
        return "small_unit_error"

    # 3. Posible entrada faltante o duplicada: |Δ| coincide con el valor exacto de una línea del anverso/reverso
    entry_vals = {
        v
        for e in (obv_entries + rev_entries)
        if (v := _eval_with_table(e.numerals, table)) is not None
    }
    if abs_diff in entry_vals:
        return "missing_or_extra_entry"

    # 4. Posible error de acarreo o base (Δ coincide con un escalón del sistema o múltiplo simple de 6/10/60)
    base_steps = set(table.values())
    if abs_diff in base_steps:
        return "carry_or_base_error"

    # 5. Posible mezcla de sistemas / múltiples productos sin total único
    all_signs = {s for e in (obv_entries + rev_entries) for s in e.signs}
    if len(rev_entries) >= 3 or len(all_signs) >= 8:
        return "multi_account_or_non_summing_reverse"

    return "unexplained_or_possible_cdli_erratum"


def _allowed_systems_for_tablet(tablet: Tablet, entries: list[CaseEntry], systems: tuple[str, ...]) -> list[str]:
    all_signs = [s for e in tablet.entries for s in e.signs]
    all_nums = [n for e in entries for n in e.numerals]
    gan2_ok = has_gan2_gate(all_signs, all_nums)
    out: list[str] = []
    for sys_code in systems:
        if sys_code == "GAN2" and not gan2_ok:
            continue
        out.append(sys_code)
    return out


def audit_tablet(tablet: Tablet, systems: tuple[str, ...] = AUDIT_SYSTEMS) -> dict[str, Any]:
    """Audita una tablilla completa (anverso vs. reverso) bajo P01 v2.0."""
    base_meta = {
        "p_number": tablet.p_number,
        "designation": tablet.designation,
        "period": tablet.period,
        "provenience": tablet.provenience,
        "genre": tablet.genre,
        "cdli_url": tablet.cdli_url,
    }

    if not tablet.is_administrative:
        return {**base_meta, "status": "non_administrative", "reason": "genero_no_administrativo_o_Q"}

    obv_all = tablet.obverse_entries
    rev_all = tablet.reverse_entries
    obv_num_entries = [e for e in obv_all if e.numerals]
    rev_num_entries = [e for e in rev_all if e.numerals]

    if not obv_num_entries or not rev_num_entries:
        return {**base_meta, "status": "not_auditable", "reason": "sin_totales_en_ambas_caras"}

    # Comprobar daño duro o lagunas en anverso/reverso (solo líneas numéricas o con daño numérico duro)
    tier = _entries_tier(obv_all + rev_all, tablet.surface_lacunae, ("obverse", "reverse"))
    if tier == "broken":
        return {**base_meta, "status": "broken", "damage_tier": "broken", "reason": "numerales_danados_o_laguna"}

    # Excluir cúmulo EN (Uruk IV)
    canon_signs = _canon_num_signs(obv_num_entries + rev_num_entries)
    if canon_signs & EN_CLUSTER_SIGNS:
        return {**base_meta, "status": "excluded_en_cluster", "damage_tier": tier, "reason": "signos_EN_sin_totales"}

    cand_systems = _allowed_systems_for_tablet(tablet, obv_num_entries + rev_num_entries, systems)

    matched_records: list[dict[str, Any]] = []
    best_mismatch: dict[str, Any] | None = None

    for sys_code in cand_systems:
        table = METROLOGY_SYSTEMS[sys_code]
        prov_set = PROVISIONAL_SIGNS.get(sys_code, frozenset())
        uses_prov = bool(canon_signs & prov_set)

        struct, obv_v, rev_v, is_nontriv, info = _check_tablet_structures(obv_num_entries, rev_num_entries, table)
        if not info:
            continue

        if struct is not None and obv_v is not None and rev_v is not None:
            matched_records.append(
                {
                    "system": sys_code,
                    "structure": struct,
                    "is_nontrivial": is_nontriv,
                    "uses_provisional": uses_prov,
                    "obverse_sum": format_fraction(obv_v),
                    "reverse_sum": format_fraction(rev_v),
                    "obverse_sum_float": float(obv_v),
                    "reverse_sum_float": float(rev_v),
                    "diff": "0",
                    "abs_diff_float": 0.0,
                }
            )
        else:
            obv_s = info["obv_sum"]
            rev_s = info["rev_sum"]
            diff = info["diff"]
            rec = {
                "system": sys_code,
                "structure": "L1_mismatch",
                "uses_provisional": uses_prov,
                "obverse_sum": format_fraction(obv_s),
                "reverse_sum": format_fraction(rev_s),
                "obverse_sum_float": float(obv_s),
                "reverse_sum_float": float(rev_s),
                "diff": format_fraction(diff),
                "diff_fraction": diff,
                "abs_diff_float": abs(float(diff)),
            }
            if best_mismatch is None or rec["abs_diff_float"] < best_mismatch["abs_diff_float"]:
                best_mismatch = rec

    if matched_records:
        # Priorizar no-provisional, luego estructura L1 > L1c > L2 > L3, luego orden AUDIT_SYSTEMS
        struct_rank = {"L1": 0, "L1c": 1, "L2": 2, "L3": 3}
        matched_records.sort(key=lambda r: (r["uses_provisional"], struct_rank.get(r["structure"], 9)))
        primary = matched_records[0]
        return {
            **base_meta,
            "status": "exact_match",
            "damage_tier": tier,
            "primary_system": primary["system"],
            "structure": primary["structure"],
            "is_nontrivial": primary["is_nontrivial"],
            "uses_provisional": primary["uses_provisional"],
            "matched_systems": [m["system"] for m in matched_records],
            "obverse_sum": primary["obverse_sum"],
            "reverse_sum": primary["reverse_sum"],
            "obverse_sum_float": primary["obverse_sum_float"],
            "reverse_sum_float": primary["reverse_sum_float"],
            "diff": "0",
        }

    if best_mismatch is not None:
        diff_frac: Fraction = best_mismatch["diff_fraction"]
        err_cat = _classify_discrepancy(
            diff_frac,
            obv_num_entries,
            rev_num_entries,
            best_mismatch["system"],
            tablet,
        )
        return {
            **base_meta,
            "status": "discrepancy",
            "damage_tier": tier,
            "primary_system": best_mismatch["system"],
            "structure": "mismatch",
            "uses_provisional": best_mismatch["uses_provisional"],
            "error_category": err_cat,
            "obverse_sum": best_mismatch["obverse_sum"],
            "reverse_sum": best_mismatch["reverse_sum"],
            "obverse_sum_float": best_mismatch["obverse_sum_float"],
            "reverse_sum_float": best_mismatch["reverse_sum_float"],
            "diff": best_mismatch["diff"],
            "abs_diff_float": best_mismatch["abs_diff_float"],
        }

    return {
        **base_meta,
        "status": "incompatible_signs",
        "damage_tier": tier,
        "reason": "signos_numericos_fuera_de_sistemas_base",
    }


def audit_intracase_groups(
    tablet: Tablet,
    systems: tuple[str, ...] = AUDIT_SYSTEMS,
) -> list[dict[str, Any]]:
    """Audita ecuaciones intra-caso `X.a = suma(X.b...)` (requiere >= 2 hojas numéricas intactas)."""
    if not tablet.is_administrative:
        return []
    groups = extract_subcase_groups(tablet.entries)
    out: list[dict[str, Any]] = []

    for header, leaves in groups:
        if len(leaves) < 2:
            continue
        group_entries = [header, *leaves]
        tier = _entries_tier(group_entries, {}, ())
        if tier == "broken":
            continue
        canon_signs = _canon_num_signs(group_entries)
        if canon_signs & EN_CLUSTER_SIGNS:
            continue

        cand_systems = _allowed_systems_for_tablet(tablet, group_entries, systems)
        matched: list[dict[str, Any]] = []
        best_mismatch: dict[str, Any] | None = None

        for sys_code in cand_systems:
            table = METROLOGY_SYSTEMS[sys_code]
            h_val = _eval_with_table(header.numerals, table)
            l_vals = [_eval_with_table(lf.numerals, table) for lf in leaves]
            if h_val is None or any(v is None for v in l_vals):
                continue
            leaves_sum = sum(l_vals, Fraction(0, 1))  # type: ignore[arg-type]
            diff = h_val - leaves_sum
            uses_prov = bool(canon_signs & PROVISIONAL_SIGNS.get(sys_code, frozenset()))
            if diff == 0:
                matched.append(
                    {
                        "system": sys_code,
                        "uses_provisional": uses_prov,
                        "header_sum": format_fraction(h_val),
                        "leaves_sum": format_fraction(leaves_sum),
                        "diff": "0",
                    }
                )
            else:
                rec = {
                    "system": sys_code,
                    "uses_provisional": uses_prov,
                    "header_sum": format_fraction(h_val),
                    "leaves_sum": format_fraction(leaves_sum),
                    "diff": format_fraction(diff),
                    "diff_fraction": diff,
                    "abs_diff_float": abs(float(diff)),
                }
                if best_mismatch is None or rec["abs_diff_float"] < best_mismatch["abs_diff_float"]:
                    best_mismatch = rec

        case_key = f"{tablet.p_number}:{header.surface}:{header.column}:{header.case_id}"
        base = {
            "case_key": case_key,
            "p_number": tablet.p_number,
            "designation": tablet.designation,
            "period": tablet.period,
            "provenience": tablet.provenience,
            "cdli_url": tablet.cdli_url,
            "surface": header.surface,
            "column": header.column,
            "case_id": header.case_id,
            "n_leaves": len(leaves),
            "damage_tier": tier,
            "structure": "intra_case",
        }
        if matched:
            matched.sort(key=lambda r: r["uses_provisional"])
            p = matched[0]
            out.append(
                {
                    **base,
                    "status": "exact_match",
                    "primary_system": p["system"],
                    "matched_systems": [m["system"] for m in matched],
                    "uses_provisional": p["uses_provisional"],
                    "obverse_sum": p["leaves_sum"],
                    "reverse_sum": p["header_sum"],
                    "diff": "0",
                    "is_nontrivial": True,
                }
            )
        elif best_mismatch is not None:
            err_cat = _classify_discrepancy(
                best_mismatch["diff_fraction"],
                leaves,
                [header],
                best_mismatch["system"],
                tablet,
            )
            out.append(
                {
                    **base,
                    "status": "discrepancy",
                    "primary_system": best_mismatch["system"],
                    "uses_provisional": best_mismatch["uses_provisional"],
                    "error_category": err_cat,
                    "obverse_sum": best_mismatch["leaves_sum"],
                    "reverse_sum": best_mismatch["header_sum"],
                    "diff": best_mismatch["diff"],
                    "abs_diff_float": best_mismatch["abs_diff_float"],
                }
            )
    return out


def _generate_random_factor_tables(rng: random.Random) -> dict[str, dict[str, Fraction]]:
    """Genera tablas nulas con el mismo orden estricto de signos pero factores aleatorios en {2,3,4,5,6,10,12}."""
    # S: N01 < N14 < N34 < N48 < N45 < N50
    s_steps = [rng.choice(RANDOM_STEP_FACTORS) for _ in range(5)]
    s_tab: dict[str, Fraction] = {"N01": Fraction(1, 1)}
    cur = Fraction(1, 1)
    for sign, f in zip(("N14", "N34", "N48", "N45", "N50"), s_steps):
        cur *= f
        s_tab[sign] = cur

    # B: comparte N01/N14/N34 con S, luego N51 < N54 < N56
    b_tab: dict[str, Fraction] = {"N01": s_tab["N01"], "N14": s_tab["N14"], "N34": s_tab["N34"]}
    cur_b = b_tab["N34"]
    for sign in ("N51", "N54", "N56"):
        cur_b *= rng.choice(RANDOM_STEP_FACTORS)
        b_tab[sign] = cur_b

    # S': N02 < N15 < N35
    sp_tab: dict[str, Fraction] = {"N02": Fraction(1, 1)}
    cur_sp = Fraction(1, 1)
    for sign in ("N15", "N35"):
        cur_sp *= rng.choice(RANDOM_STEP_FACTORS)
        sp_tab[sign] = cur_sp

    # SE (manteniendo equivalencia 1:1 entre ŠE, ŠE', ŠE'', ŠE* en cada rango de escala)
    d1 = rng.choice(RANDOM_STEP_FACTORS)          # 1/d1 (equiv N39)
    d2 = d1 * rng.choice(RANDOM_STEP_FACTORS)     # 1/d2 (equiv N24)
    d3 = d2 * rng.choice((2, 3, 4, 5))            # 1/d3 (equiv N28)
    d4 = d3 * rng.choice((2, 3))                  # 1/d4 (equiv N29)
    d5 = d4 * rng.choice((2, 3))                  # 1/d5 (equiv N30)
    u1 = Fraction(rng.choice(RANDOM_STEP_FACTORS), 1)
    u2 = u1 * rng.choice(RANDOM_STEP_FACTORS)
    u3 = u2 * rng.choice(RANDOM_STEP_FACTORS)
    u4 = u3 * rng.choice(RANDOM_STEP_FACTORS)

    rank_values = {
        "f5": Fraction(1, d5),
        "f4": Fraction(1, d4),
        "f3": Fraction(1, d3),
        "f2": Fraction(1, d2),
        "f1": Fraction(1, d1),
        "u0": Fraction(1, 1),
        "u1": u1,
        "u2": u2,
        "u3": u3,
        "u4": u4,
    }
    se_rank_map = {
        "N16": "f5", "N30~a": "f5", "N30~c": "f5",
        "N26": "f4", "N27": "f4", "N29~a": "f4", "N29~b": "f4", "N29~c": "f4",
        "N28": "f3", "N28~b": "f3", "N28~c": "f3",
        "N24": "f2", "N24~a": "f2", "N24~b": "f2", "N25": "f2",
        "N39~a": "f1", "N39~b": "f1", "N40": "f1", "N41": "f1", "N42~a": "f1", "N42~b": "f1",
        "N01": "u0", "N03": "u0", "N04": "u0", "N05": "u0",
        "N14": "u1", "N18": "u1", "N19": "u1", "N20": "u1",
        "N45": "u2", "N46": "u2", "N47": "u2",
        "N34": "u3", "N36": "u3", "N37": "u3",
        "N48": "u4", "N49": "u4",
    }
    se_tab = {sign: rank_values[rk] for sign, rk in se_rank_map.items()}

    # GAN2: N01 < N22 < N14 < N50 < N45
    g_tab: dict[str, Fraction] = {"N01": Fraction(1, 1)}
    cur_g = Fraction(1, 1)
    for sign in ("N22", "N14", "N50", "N45"):
        cur_g *= rng.choice(RANDOM_STEP_FACTORS)
        g_tab[sign] = cur_g

    return {"SE": se_tab, "S": s_tab, "B": b_tab, "GAN2": g_tab, "S'": sp_tab}


def _evaluate_null_specificity(
    auditable_tablets: list[tuple[Tablet, list[CaseEntry], list[CaseEntry], list[str]]],
    auditable_groups: list[tuple[str, CaseEntry, list[CaseEntry], list[str]]],
    n_null_tables: int,
    seed: int,
) -> tuple[list[int], dict[str, int]]:
    """Corre N tablas aleatorias de factores crecientes y cuenta aciertos no triviales y por ecuación."""
    rng = random.Random(seed)
    null_totals: list[int] = []
    eq_null_hits: dict[str, int] = {}

    for _ in range(n_null_tables):
        rand_tables = _generate_random_factor_tables(rng)
        hits = 0
        for tab, obv_e, rev_e, cands in auditable_tablets:
            matched_nontriv = False
            for sys_code in cands:
                struct, _ov, _rv, is_nt, _info = _check_tablet_structures(obv_e, rev_e, rand_tables[sys_code])
                if struct is not None and is_nt:
                    matched_nontriv = True
                    break
            if matched_nontriv:
                hits += 1
                eq_null_hits[tab.p_number] = eq_null_hits.get(tab.p_number, 0) + 1

        for case_key, header, leaves, cands in auditable_groups:
            matched_grp = False
            for sys_code in cands:
                tab_m = rand_tables[sys_code]
                hv = _eval_with_table(header.numerals, tab_m)
                lvs = [_eval_with_table(lf.numerals, tab_m) for lf in leaves]
                if hv is not None and all(v is not None for v in lvs) and hv == sum(lvs, Fraction(0, 1)):
                    matched_grp = True
                    break
            if matched_grp:
                hits += 1
                eq_null_hits[case_key] = eq_null_hits.get(case_key, 0) + 1

        null_totals.append(hits)

    return null_totals, eq_null_hits


def run_arithmetic_audit(
    tablets: list[Tablet],
    n_permutations: int = DEFAULT_SPECIFICITY_PERMS,
    seed: int = RANDOM_SEED,
    out_dir: Path | None = OUT_DIR,
) -> dict[str, Any]:
    """Ejecuta el protocolo P01 v2.0 completo (Nivel A + Nivel H + intra-caso + nulo de especificidad)."""
    tab_results = [audit_tablet(t) for t in tablets]
    intracase_results: list[dict[str, Any]] = []
    for t in tablets:
        intracase_results.extend(audit_intracase_groups(t))

    auditable_tab = [r for r in tab_results if r["status"] in {"exact_match", "discrepancy"}]
    exact_tab = [r for r in auditable_tab if r["status"] == "exact_match"]
    disc_tab = [r for r in auditable_tab if r["status"] == "discrepancy"]

    exact_tab_nontriv = [r for r in exact_tab if r.get("is_nontrivial", True)]
    exact_tab_tier_a = [r for r in exact_tab if r.get("damage_tier") == "A"]
    exact_tab_nontriv_a = [r for r in exact_tab_nontriv if r.get("damage_tier") == "A"]

    exact_ic = [r for r in intracase_results if r["status"] == "exact_match"]
    disc_ic = [r for r in intracase_results if r["status"] == "discrepancy"]
    exact_ic_a = [r for r in exact_ic if r.get("damage_tier") == "A"]

    # Preparar candidatos para el nulo de especificidad (tablas aleatorias de factores)
    tab_by_id = {t.p_number: t for t in tablets}
    null_tab_inputs: list[tuple[Tablet, list[CaseEntry], list[CaseEntry], list[str]]] = []
    for r in auditable_tab:
        t = tab_by_id[r["p_number"]]
        obv_e = [e for e in t.obverse_entries if e.numerals]
        rev_e = [e for e in t.reverse_entries if e.numerals]
        cands = _allowed_systems_for_tablet(t, obv_e + rev_e, AUDIT_SYSTEMS)
        null_tab_inputs.append((t, obv_e, rev_e, cands))

    null_grp_inputs: list[tuple[str, CaseEntry, list[CaseEntry], list[str]]] = []
    for t in tablets:
        if not t.is_administrative:
            continue
        for header, leaves in extract_subcase_groups(t.entries):
            if len(leaves) < 2:
                continue
            grp_e = [header, *leaves]
            if _entries_tier(grp_e, {}, ()) == "broken":
                continue
            if _canon_num_signs(grp_e) & EN_CLUSTER_SIGNS:
                continue
            cands = _allowed_systems_for_tablet(t, grp_e, AUDIT_SYSTEMS)
            ckey = f"{t.p_number}:{header.surface}:{header.column}:{header.case_id}"
            null_grp_inputs.append((ckey, header, leaves, cands))

    obs_nontriv_total = len(exact_tab_nontriv) + len(exact_ic)
    obs_nontriv_tier_a = len(exact_tab_nontriv_a) + len(exact_ic_a)

    n_null = min(max(n_permutations, 0), 500)
    if n_null > 0 and (null_tab_inputs or null_grp_inputs):
        null_totals, eq_null_hits = _evaluate_null_specificity(
            null_tab_inputs, null_grp_inputs, n_null_tables=n_null, seed=seed
        )
        null_mean_eq = sum(null_totals) / len(null_totals)
        null_max_eq = max(null_totals)
        p_value = (sum(1 for c in null_totals if c >= obs_nontriv_total) + 1) / (len(null_totals) + 1)
    else:
        null_totals, eq_null_hits = [], {}
        null_mean_eq = 0.0
        null_max_eq = 0
        p_value = 1.0

    # Marcar especificidad individual (informativa si <= 5% de tablas nulas la aciertan)
    informative_count = 0
    for rec in exact_tab:
        hits = eq_null_hits.get(rec["p_number"], 0)
        rate = hits / n_null if n_null > 0 else 0.0
        rec["null_hit_rate"] = round(rate, 4)
        rec["is_informative"] = bool(rec.get("is_nontrivial", False) and rate <= 0.05)
        if rec["is_informative"]:
            informative_count += 1
    for rec in exact_ic:
        hits = eq_null_hits.get(rec["case_key"], 0)
        rate = hits / n_null if n_null > 0 else 0.0
        rec["null_hit_rate"] = round(rate, 4)
        rec["is_informative"] = bool(rate <= 0.05)
        if rec["is_informative"]:
            informative_count += 1

    # Resúmenes por estructura, sistema, nivel de daño y taxonomía de error
    by_structure: dict[str, int] = {}
    by_system: dict[str, int] = {}
    for rec in exact_tab + exact_ic:
        st = rec.get("structure", "unknown")
        by_structure[st] = by_structure.get(st, 0) + 1
        sy = rec.get("primary_system", "unknown")
        by_system[sy] = by_system.get(sy, 0) + 1

    error_taxonomy: dict[str, int] = {}
    for rec in disc_tab + disc_ic:
        cat = rec.get("error_category", "unknown")
        error_taxonomy[cat] = error_taxonomy.get(cat, 0) + 1

    tier_a_auditable = sum(1 for r in auditable_tab if r.get("damage_tier") == "A")
    tier_h_auditable = sum(1 for r in auditable_tab if r.get("damage_tier") == "H")
    observed_rate = len(exact_tab) / len(auditable_tab) if auditable_tab else 0.0
    observed_rate_a = len(exact_tab_tier_a) / tier_a_auditable if tier_a_auditable else 0.0
    total_eval_units = len(auditable_tab) + len(intracase_results)
    null_mean_rate = (null_mean_eq / total_eval_units) if total_eval_units else 0.0

    passes = bool(obs_nontriv_total > 0 and p_value <= 0.01 and obs_nontriv_total > null_mean_eq)
    evidence_level = "bien_apoyado" if passes and obs_nontriv_tier_a >= 10 else ("apoyado" if passes else "negativa")

    # Priorizar erratas/discrepancias (primero Tier A, luego off_by_one_wedge / small_unit_error, luego menor |Δ|)
    cat_priority = {
        "off_by_one_wedge": 0,
        "small_unit_error": 1,
        "carry_or_base_error": 2,
        "missing_or_extra_entry": 3,
        "unexplained_or_possible_cdli_erratum": 4,
        "multi_account_or_non_summing_reverse": 5,
    }
    all_discrepancies = sorted(
        disc_tab + disc_ic,
        key=lambda r: (
            0 if r.get("damage_tier") == "A" else 1,
            cat_priority.get(r.get("error_category", ""), 9),
            r.get("abs_diff_float", 1e9),
            r["p_number"],
        ),
    )

    summary = {
        "protocol": "P01_Auditoria_Aritmetica_Interna_v2",
        "evidence_level": evidence_level,
        "total_tablets": len(tablets),
        "administrative_tablets": sum(1 for t in tablets if t.is_administrative),
        "non_administrative_skipped": sum(1 for r in tab_results if r["status"] == "non_administrative"),
        "excluded_en_cluster": sum(1 for r in tab_results if r["status"] == "excluded_en_cluster"),
        "broken_skipped": sum(1 for r in tab_results if r["status"] == "broken"),
        "auditable_complete": len(auditable_tab),
        "auditable_tier_A": tier_a_auditable,
        "auditable_tier_H": tier_h_auditable,
        "exact_matches": len(exact_tab),
        "exact_matches_tier_A": len(exact_tab_tier_a),
        "exact_matches_nontrivial": len(exact_tab_nontriv),
        "discrepancies": len(disc_tab),
        "intracase_auditable": len(intracase_results),
        "intracase_exact": len(exact_ic),
        "intracase_exact_tier_A": len(exact_ic_a),
        "intracase_discrepancies": len(disc_ic),
        "total_nontrivial_equations": obs_nontriv_total,
        "total_nontrivial_tier_A": obs_nontriv_tier_a,
        "informative_equations_p05": informative_count,
        "observed_match_rate": round(observed_rate, 6),
        "observed_match_rate_tier_A": round(observed_rate_a, 6),
        "null_model": "order_preserving_random_factor_tables",
        "null_permutations": n_null,
        "null_mean_equations": round(null_mean_eq, 3),
        "null_max_equations": null_max_eq,
        "null_mean_match_rate": round(null_mean_rate, 6),
        "p_value": round(p_value, 6),
        "passes_protocol": passes,
        "exact_by_structure": by_structure,
        "exact_by_system": by_system,
        "error_taxonomy": error_taxonomy,
        "discrepancy_records": disc_tab,
        "intracase_discrepancy_records": disc_ic,
        "exact_records": exact_tab,
        "intracase_exact_records": exact_ic,
    }

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "arithmetic_audit.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        errata_path = out_dir / "errata_cdli.csv"
        fieldnames = [
            "p_number",
            "designation",
            "period",
            "provenience",
            "damage_tier",
            "structure",
            "primary_system",
            "error_category",
            "uses_provisional",
            "obverse_sum",
            "reverse_sum",
            "diff",
            "case_id",
            "cdli_url",
        ]
        with errata_path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            for rec in all_discrepancies:
                writer.writerow({k: rec.get(k, "") for k in fieldnames})

    return summary
