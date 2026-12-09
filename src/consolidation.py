"""Protocolo P02: Cadenas de Consolidación entre Tablillas con modelo nulo y FDR (Benjamini-Hochberg)."""

from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any

from config import FDR_ALPHA, MIN_CONSOLIDATION_VALUE, MIN_SHARED_SIGNS, NULL_PERMUTATIONS, OUT_DIR, RANDOM_SEED
from src.atf_parser import Tablet
from src.metrology import evaluate_numerals, format_fraction


def benjamini_hochberg(p_values: list[float]) -> list[float]:
    """Calcula q-values ajustados por Benjamini-Hochberg (FDR)."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    q_vals = [1.0] * m
    prev_q = 1.0
    for rank in range(m, 0, -1):
        orig_idx, p = indexed[rank - 1]
        q = min(prev_q, p * m / rank)
        q_vals[orig_idx] = round(q, 6)
        prev_q = q
    return q_vals


def _extract_tablet_signatures(
    tablets: list[Tablet],
    system: str = "S",
    min_value: float = MIN_CONSOLIDATION_VALUE,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extrae totales del reverso y entradas del anverso elegibles para consolidación."""
    rev_nodes: list[dict[str, Any]] = []
    obv_nodes: list[dict[str, Any]] = []

    for tab in tablets:
        if tab.has_broken_numerals:
            continue
        tab_signs = {s for e in tab.entries for s in e.signs}
        for e in tab.reverse_entries:
            val = evaluate_numerals(e.numerals, system)
            if val is not None and float(val) >= min_value:
                signs = set(e.signs) or tab_signs
                rev_nodes.append(
                    {
                        "p_number": tab.p_number,
                        "provenience": tab.provenience,
                        "period": tab.period,
                        "value_str": format_fraction(val),
                        "value_float": float(val),
                        "signs": sorted(signs),
                        "cdli_url": tab.cdli_url,
                    }
                )
        for e in tab.obverse_entries:
            val = evaluate_numerals(e.numerals, system)
            if val is not None and float(val) >= min_value:
                signs = set(e.signs) or tab_signs
                obv_nodes.append(
                    {
                        "p_number": tab.p_number,
                        "provenience": tab.provenience,
                        "period": tab.period,
                        "value_str": format_fraction(val),
                        "value_float": float(val),
                        "signs": sorted(signs),
                        "cdli_url": tab.cdli_url,
                    }
                )
    return rev_nodes, obv_nodes


def _match_chains(
    rev_nodes: list[dict[str, Any]],
    obv_nodes: list[dict[str, Any]],
    min_shared_signs: int = MIN_SHARED_SIGNS,
    same_provenience: bool = True,
) -> list[dict[str, Any]]:
    """Empareja totales de reverso con entradas de anverso en otra tablilla."""
    obv_by_val: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for node in obv_nodes:
        obv_by_val[node["value_str"]].append(node)

    links: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str, str]] = set()

    for r in rev_nodes:
        r_signs = set(r["signs"])
        for o in obv_by_val.get(r["value_str"], []):
            if r["p_number"] == o["p_number"]:
                continue
            if same_provenience and r["provenience"] != o["provenience"]:
                continue
            shared = sorted(r_signs & set(o["signs"]))
            if len(shared) < min_shared_signs:
                continue
            pair_key = (r["p_number"], o["p_number"], r["value_str"])
            if pair_key in seen_pairs:
                continue
            seen_pairs.add(pair_key)
            links.append(
                {
                    "source_p_number": r["p_number"],
                    "target_p_number": o["p_number"],
                    "provenience": r["provenience"],
                    "value": r["value_str"],
                    "value_float": r["value_float"],
                    "shared_signs": shared,
                    "source_url": r["cdli_url"],
                    "target_url": o["cdli_url"],
                }
            )
    return links


def run_consolidation_audit(
    tablets: list[Tablet],
    system: str = "S",
    min_value: float = MIN_CONSOLIDATION_VALUE,
    min_shared_signs: int = MIN_SHARED_SIGNS,
    n_permutations: int = NULL_PERMUTATIONS,
    seed: int = RANDOM_SEED,
    out_dir: Path | None = OUT_DIR,
) -> dict[str, Any]:
    """Ejecuta el protocolo P02 con permutaciones a nivel de tablilla por proveniencia y FDR."""
    rev_nodes, obv_nodes = _extract_tablet_signatures(tablets, system=system, min_value=min_value)
    observed_links = _match_chains(rev_nodes, obv_nodes, min_shared_signs=min_shared_signs)

    # Agrupar enlaces por proveniencia para evaluación estratificada + FDR
    provs = sorted({n["provenience"] for n in rev_nodes} | {n["provenience"] for n in obv_nodes})
    rng = random.Random(seed)
    prov_stats: list[dict[str, Any]] = []
    p_vals: list[float] = []

    for prov in provs:
        p_rev = [n for n in rev_nodes if n["provenience"] == prov]
        p_obv = [n for n in obv_nodes if n["provenience"] == prov]
        obs_count = len(_match_chains(p_rev, p_obv, min_shared_signs=min_shared_signs, same_provenience=False))

        if not p_rev or not p_obv or n_permutations <= 0:
            prov_stats.append(
                {
                    "provenience": prov,
                    "observed_links": obs_count,
                    "null_mean_links": 0.0,
                    "p_value": 1.0,
                }
            )
            p_vals.append(1.0)
            continue

        # Permutación tablilla-por-tablilla: reasigna los valores de reverso entre tablillas de la proveniencia
        rev_values = [n["value_str"] for n in p_rev]
        null_counts: list[int] = []
        for _ in range(n_permutations):
            shuffled_vals = rev_values[:]
            rng.shuffle(shuffled_vals)
            perm_rev = [{**node, "value_str": v} for node, v in zip(p_rev, shuffled_vals)]
            null_counts.append(
                len(_match_chains(perm_rev, p_obv, min_shared_signs=min_shared_signs, same_provenience=False))
            )

        null_mean = sum(null_counts) / len(null_counts)
        p_val = (sum(1 for c in null_counts if c >= obs_count) + 1) / (len(null_counts) + 1)
        prov_stats.append(
            {
                "provenience": prov,
                "observed_links": obs_count,
                "null_mean_links": round(null_mean, 4),
                "p_value": round(p_val, 6),
            }
        )
        p_vals.append(p_val)

    q_vals = benjamini_hochberg(p_vals)
    for rec, q in zip(prov_stats, q_vals):
        rec["q_value_fdr"] = q
        rec["significant"] = bool(q < FDR_ALPHA and rec["observed_links"] > rec["null_mean_links"])

    result = {
        "protocol": "P02_Cadenas_Consolidacion_Entre_Tablillas",
        "system": system,
        "min_value": min_value,
        "min_shared_signs": min_shared_signs,
        "total_observed_links": len(observed_links),
        "null_permutations": n_permutations,
        "fdr_alpha": FDR_ALPHA,
        "provenience_summary": prov_stats,
        "passes_protocol": any(r["significant"] for r in prov_stats),
        "chains": sorted(observed_links, key=lambda x: (-x["value_float"], x["source_p_number"])),
    }

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "consolidation_chains.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return result
