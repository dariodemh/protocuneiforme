"""Protocolo P01: Auditoría Aritmética Interna (Anverso vs. Reverso) con modelo nulo."""

from __future__ import annotations

import csv
import json
import random
from fractions import Fraction
from pathlib import Path
from typing import Any

from config import NULL_PERMUTATIONS, OUT_DIR, RANDOM_SEED
from src.atf_parser import Tablet
from src.metrology import evaluate_numerals, format_fraction

AUDIT_SYSTEMS = ("S", "B", "SE", "GAN2")


def audit_tablet(tablet: Tablet, systems: tuple[str, ...] = AUDIT_SYSTEMS) -> dict[str, Any]:
    """Audita si la suma de entradas del anverso coincide exactamente con el reverso."""
    obv_num_entries = [e for e in tablet.obverse_entries if e.numerals]
    rev_num_entries = [e for e in tablet.reverse_entries if e.numerals]

    if not obv_num_entries or not rev_num_entries:
        return {
            "p_number": tablet.p_number,
            "period": tablet.period,
            "provenience": tablet.provenience,
            "cdli_url": tablet.cdli_url,
            "status": "not_auditable",
            "reason": "sin_totales_en_ambas_caras",
        }

    if tablet.has_broken_numerals:
        return {
            "p_number": tablet.p_number,
            "period": tablet.period,
            "provenience": tablet.provenience,
            "cdli_url": tablet.cdli_url,
            "status": "broken",
            "reason": "numerales_danados_o_incompletos",
        }

    best_mismatch: dict[str, Any] | None = None
    matched_systems: list[dict[str, Any]] = []

    for sys_code in systems:
        obv_vals = [evaluate_numerals(e.numerals, sys_code) for e in obv_num_entries]
        rev_vals = [evaluate_numerals(e.numerals, sys_code) for e in rev_num_entries]
        if any(v is None for v in obv_vals) or any(v is None for v in rev_vals):
            continue

        obv_sum = sum(obv_vals, Fraction(0, 1))
        rev_sum = sum(rev_vals, Fraction(0, 1))
        diff = rev_sum - obv_sum

        record = {
            "system": sys_code,
            "obverse_sum": format_fraction(obv_sum),
            "reverse_sum": format_fraction(rev_sum),
            "obverse_sum_float": float(obv_sum),
            "reverse_sum_float": float(rev_sum),
            "diff": format_fraction(diff),
            "abs_diff_float": abs(float(diff)),
        }
        if diff == 0:
            matched_systems.append(record)
        else:
            if best_mismatch is None or record["abs_diff_float"] < best_mismatch["abs_diff_float"]:
                best_mismatch = record

    if matched_systems:
        primary = matched_systems[0]
        return {
            "p_number": tablet.p_number,
            "designation": tablet.designation,
            "period": tablet.period,
            "provenience": tablet.provenience,
            "cdli_url": tablet.cdli_url,
            "status": "exact_match",
            "primary_system": primary["system"],
            "matched_systems": [m["system"] for m in matched_systems],
            "obverse_sum": primary["obverse_sum"],
            "reverse_sum": primary["reverse_sum"],
            "obverse_sum_float": primary["obverse_sum_float"],
            "reverse_sum_float": primary["reverse_sum_float"],
            "diff": "0",
        }

    if best_mismatch is not None:
        return {
            "p_number": tablet.p_number,
            "designation": tablet.designation,
            "period": tablet.period,
            "provenience": tablet.provenience,
            "cdli_url": tablet.cdli_url,
            "status": "discrepancy",
            "primary_system": best_mismatch["system"],
            "obverse_sum": best_mismatch["obverse_sum"],
            "reverse_sum": best_mismatch["reverse_sum"],
            "obverse_sum_float": best_mismatch["obverse_sum_float"],
            "reverse_sum_float": best_mismatch["reverse_sum_float"],
            "diff": best_mismatch["diff"],
        }

    return {
        "p_number": tablet.p_number,
        "period": tablet.period,
        "provenience": tablet.provenience,
        "cdli_url": tablet.cdli_url,
        "status": "incompatible_signs",
        "reason": "signos_numericos_fuera_de_sistemas_base",
    }


def run_arithmetic_audit(
    tablets: list[Tablet],
    n_permutations: int = NULL_PERMUTATIONS,
    seed: int = RANDOM_SEED,
    out_dir: Path | None = OUT_DIR,
) -> dict[str, Any]:
    """Ejecuta el protocolo P01 completo con prueba de permutación nula y exporta erratas."""
    results = [audit_tablet(t) for t in tablets]
    auditable = [r for r in results if r["status"] in {"exact_match", "discrepancy"}]
    exact = [r for r in auditable if r["status"] == "exact_match"]
    discrepancies = [r for r in auditable if r["status"] == "discrepancy"]

    observed_rate = len(exact) / len(auditable) if auditable else 0.0

    # Modelo nulo: permutar los totales del reverso entre tablillas auditables
    rng = random.Random(seed)
    obv_list = [r["obverse_sum"] for r in auditable]
    rev_list = [r["reverse_sum"] for r in auditable]
    null_rates: list[float] = []

    if auditable and n_permutations > 0:
        for _ in range(n_permutations):
            shuffled_rev = rev_list[:]
            rng.shuffle(shuffled_rev)
            hits = sum(1 for o, rv in zip(obv_list, shuffled_rev) if o == rv)
            null_rates.append(hits / len(auditable))

    null_mean = sum(null_rates) / len(null_rates) if null_rates else 0.0
    p_value = (
        (sum(1 for nr in null_rates if nr >= observed_rate) + 1) / (len(null_rates) + 1)
        if null_rates
        else 1.0
    )

    summary = {
        "protocol": "P01_Auditoria_Aritmetica_Interna",
        "total_tablets": len(tablets),
        "auditable_complete": len(auditable),
        "exact_matches": len(exact),
        "discrepancies": len(discrepancies),
        "broken_skipped": sum(1 for r in results if r["status"] == "broken"),
        "observed_match_rate": round(observed_rate, 6),
        "null_mean_match_rate": round(null_mean, 6),
        "null_permutations": n_permutations,
        "p_value": round(p_value, 6),
        "passes_protocol": bool(auditable and p_value <= 0.001 and observed_rate > null_mean),
        "discrepancy_records": discrepancies,
        "exact_records": exact,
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
            "primary_system",
            "obverse_sum",
            "reverse_sum",
            "diff",
            "cdli_url",
        ]
        with errata_path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            for rec in discrepancies:
                writer.writerow({k: rec.get(k, "") for k in fieldnames})

    return summary
