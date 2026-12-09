"""Protocolo P03: Diferenciación estructural de signos (PMI, asimetría posicional y split 80/20)."""

from __future__ import annotations

import json
import math
import random
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import Any

from config import OUT_DIR, RANDOM_SEED
from src.atf_parser import Tablet
from src.consolidation import benjamini_hochberg


def _positional_counts(tablets: list[Tablet]) -> dict[str, dict[str, int]]:
    """Cuenta cuántas veces aparece cada signo antes vs. después del primer numeral en cada caso."""
    stats: dict[str, dict[str, int]] = {}
    for tab in tablets:
        for entry in tab.entries:
            first_num_idx = next(
                (i for i, tok in enumerate(entry.tokens_ordered) if tok["type"].startswith("numeral")),
                None,
            )
            if first_num_idx is None:
                continue
            for idx, tok in enumerate(entry.tokens_ordered):
                if tok["type"] != "sign":
                    continue
                s = tok["value"]
                rec = stats.setdefault(s, {"before": 0, "after": 0})
                if idx < first_num_idx:
                    rec["before"] += 1
                else:
                    rec["after"] += 1
    return stats


def _compute_asymmetry_table(
    pos_counts: dict[str, dict[str, int]],
    min_occ: int = 3,
) -> list[dict[str, Any]]:
    """Calcula índice de asimetría posicional, z-score binomial y q-value FDR por signo."""
    rows: list[dict[str, Any]] = []
    p_vals: list[float] = []

    for sign, c in pos_counts.items():
        n = c["before"] + c["after"]
        if n < min_occ:
            continue
        # Asimetría en [-1, +1]: +1 siempre después del numeral, -1 siempre antes
        asym = (c["after"] - c["before"]) / n
        z = (c["after"] - 0.5 * n) / (0.5 * math.sqrt(n))
        # p-value bilateral por aproximación normal exacta con erfc
        p = math.erfc(abs(z) / math.sqrt(2.0))
        rows.append(
            {
                "sign": sign,
                "before_numeral": c["before"],
                "after_numeral": c["after"],
                "total": n,
                "asymmetry": round(asym, 4),
                "z_score": round(z, 4),
                "p_value": round(p, 6),
                "inferred_role": "producto_o_calificador_postnumeral" if asym > 0 else "cabecera_o_prenumeral",
            }
        )
        p_vals.append(p)

    q_vals = benjamini_hochberg(p_vals)
    for row, q in zip(rows, q_vals):
        row["q_value_fdr"] = q

    rows.sort(key=lambda r: (-abs(r["z_score"]), -r["total"], r["sign"]))
    return rows


def compute_sign_pmi(tablets: list[Tablet], min_pair_count: int = 2, top_k: int = 50) -> list[dict[str, Any]]:
    """Calcula Pointwise Mutual Information (PMI) de co-ocurrencia de signos por tablilla."""
    n_tabs = len(tablets)
    if n_tabs == 0:
        return []
    sign_doc_freq: Counter[str] = Counter()
    pair_doc_freq: Counter[tuple[str, str]] = Counter()

    for tab in tablets:
        unique_signs = sorted({s for e in tab.entries for s in e.signs})
        for s in unique_signs:
            sign_doc_freq[s] += 1
        for a, b in combinations(unique_signs, 2):
            pair_doc_freq[(a, b)] += 1

    edges: list[dict[str, Any]] = []
    for (a, b), count in pair_doc_freq.items():
        if count < min_pair_count:
            continue
        p_ab = count / n_tabs
        p_a = sign_doc_freq[a] / n_tabs
        p_b = sign_doc_freq[b] / n_tabs
        pmi = math.log2(p_ab / (p_a * p_b))
        edges.append(
            {
                "sign_a": a,
                "sign_b": b,
                "co_tablets": count,
                "pmi": round(pmi, 4),
            }
        )

    edges.sort(key=lambda e: (-e["pmi"], -e["co_tablets"]))
    return edges[:top_k]


def run_sign_network_analysis(
    tablets: list[Tablet],
    min_occ: int = 3,
    seed: int = RANDOM_SEED,
    out_dir: Path | None = OUT_DIR,
) -> dict[str, Any]:
    """Ejecuta el protocolo P03 con partición determinista 80/20 (train/held-out)."""
    shuffled = list(tablets)
    rng = random.Random(seed)
    rng.shuffle(shuffled)

    split_idx = max(1, int(0.8 * len(shuffled))) if len(shuffled) > 1 else len(shuffled)
    train_tabs = shuffled[:split_idx]
    heldout_tabs = shuffled[split_idx:]

    train_asym = _compute_asymmetry_table(_positional_counts(train_tabs), min_occ=min_occ)
    heldout_map = {r["sign"]: r for r in _compute_asymmetry_table(_positional_counts(heldout_tabs), min_occ=1)}

    replicated: list[dict[str, Any]] = []
    for row in train_asym:
        ho = heldout_map.get(row["sign"])
        same_direction = bool(ho and (ho["asymmetry"] * row["asymmetry"] > 0))
        row["heldout_asymmetry"] = ho["asymmetry"] if ho else None
        row["replicated_in_heldout"] = same_direction
        if abs(row["z_score"]) > 3.0 and row["q_value_fdr"] < 0.05 and same_direction:
            replicated.append(row)

    pmi_edges = compute_sign_pmi(tablets)

    summary = {
        "protocol": "P03_Diferenciacion_Estructural_Signos",
        "total_tablets": len(tablets),
        "train_tablets": len(train_tabs),
        "heldout_tablets": len(heldout_tabs),
        "signs_evaluated": len(train_asym),
        "replicated_significant_signs": len(replicated),
        "passes_protocol": len(replicated) > 0,
        "top_positional_signs": train_asym[:40],
        "top_pmi_pairs": pmi_edges,
    }

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "sign_networks.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return summary
