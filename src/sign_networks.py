"""Protocolo P03 (v2.0): Diferenciación estructural de signos (estrictamente administrativo, compuestos |...|, binomial exacta, Fisher PMI y split determinista 80/20).

Características v2.0 (congeladas en protocolos_congelados.json v2.0.0):
- Excluye listas léxicas (`Lexical`, `Vocabularies`, `Seals` y cualquier tablilla con enlaces `>>Q`).
- Conserva signos compuestos `|...|` como tokens de primer orden (y excluye calificadores temporales `|U4...|`).
- Partición determinista 80/20 basada en SHA-256 de `(seed, p_number)`, independiente del orden del archivo.
- Usa prueba binomial exacta bilateral (`scipy.stats.binomtest`) + Benjamini-Hochberg FDR en train (80%) y exige
  replicación direccional + `p < 0.05` en la partición held-out del 20% (con umbral relajado solo si held-out < 20).
- Calcula PMI de co-ocurrencia por tablilla con prueba exacta de Fisher unilateral y corrección BH FDR.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from itertools import combinations
from pathlib import Path
from typing import Any

from scipy.stats import binomtest, fisher_exact

from config import FDR_ALPHA, OUT_DIR, RANDOM_SEED
from src.atf_parser import Tablet
from src.consolidation import benjamini_hochberg


def _deterministic_split(tablets: list[Tablet], seed: int, train_frac: float = 0.8) -> tuple[list[Tablet], list[Tablet]]:
    """Partición determinista 80/20 basada en hash SHA-256 de `(seed, p_number)`."""
    if len(tablets) <= 1:
        return list(tablets), []

    scored: list[tuple[int, Tablet]] = []
    for tab in tablets:
        h = hashlib.sha256(f"{seed}:{tab.p_number}".encode("utf-8")).hexdigest()
        bucket = int(h[:8], 16) % 10000
        scored.append((bucket, tab))

    cutoff = int(train_frac * 10000)
    train = [t for b, t in scored if b < cutoff]
    heldout = [t for b, t in scored if b >= cutoff]

    # Garantizar ambas particiones no vacías en tests pequeños
    if not heldout or not train:
        scored.sort(key=lambda x: (x[0], x[1].p_number))
        split_idx = max(1, min(len(scored) - 1, int(round(train_frac * len(scored)))))
        train = [t for _, t in scored[:split_idx]]
        heldout = [t for _, t in scored[split_idx:]]

    return train, heldout


def _positional_counts(tablets: list[Tablet]) -> dict[str, dict[str, int]]:
    """Cuenta cuántas veces aparece cada signo antes vs. después del primer numeral en cada caso."""
    stats: dict[str, dict[str, int]] = {}
    for tab in tablets:
        for entry in tab.entries:
            first_num_idx = next(
                (i for i, tok in enumerate(entry.tokens_ordered) if tok["type"] in {"numeral", "numeral_broken"}),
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
    min_occ: int = 5,
) -> list[dict[str, Any]]:
    """Calcula índice de asimetría posicional, z-score, p-value binomial exacto y q-value FDR por signo."""
    rows: list[dict[str, Any]] = []
    p_vals: list[float] = []

    for sign, c in pos_counts.items():
        n = c["before"] + c["after"]
        if n < min_occ:
            continue
        asym = (c["after"] - c["before"]) / n
        z = (c["after"] - 0.5 * n) / (0.5 * math.sqrt(n))
        p = float(binomtest(c["after"], n, p=0.5, alternative="two-sided").pvalue)
        rows.append(
            {
                "sign": sign,
                "is_compound": "|" in sign,
                "before_numeral": c["before"],
                "after_numeral": c["after"],
                "total": n,
                "asymmetry": round(asym, 4),
                "z_score": round(z, 4),
                "p_value": round(p, 8),
                "inferred_role": "producto_o_calificador_postnumeral" if asym > 0 else "cabecera_o_prenumeral",
            }
        )
        p_vals.append(p)

    q_vals = benjamini_hochberg(p_vals)
    for row, q in zip(rows, q_vals):
        row["q_value_fdr"] = q

    rows.sort(key=lambda r: (-abs(r["z_score"]), -r["total"], r["sign"]))
    return rows


def compute_sign_pmi(
    tablets: list[Tablet],
    min_pair_count: int | None = None,
    top_k: int = 80,
) -> list[dict[str, Any]]:
    """Calcula PMI de co-ocurrencia por tablilla con prueba exacta de Fisher unilateral y BH FDR."""
    n_tabs = len(tablets)
    if n_tabs == 0:
        return []
    eff_min_pair = min_pair_count if min_pair_count is not None else (5 if n_tabs >= 100 else 2)

    sign_doc_freq: Counter[str] = Counter()
    pair_doc_freq: Counter[tuple[str, str]] = Counter()

    for tab in tablets:
        unique_signs = sorted({s for e in tab.entries for s in e.signs})
        for s in unique_signs:
            sign_doc_freq[s] += 1
        for a, b in combinations(unique_signs, 2):
            pair_doc_freq[(a, b)] += 1

    cand_edges: list[dict[str, Any]] = []
    p_vals: list[float] = []
    for (a, b), count in pair_doc_freq.items():
        if count < eff_min_pair:
            continue
        fa = sign_doc_freq[a]
        fb = sign_doc_freq[b]
        p_ab = count / n_tabs
        p_a = fa / n_tabs
        p_b = fb / n_tabs
        pmi = math.log2(p_ab / (p_a * p_b))
        # Tabla 2x2 para prueba exacta de Fisher (asociación positiva)
        n11 = count
        n10 = fa - count
        n01 = fb - count
        n00 = max(0, n_tabs - fa - fb + count)
        _, p_fisher = fisher_exact([[n11, n10], [n01, n00]], alternative="greater")
        cand_edges.append(
            {
                "sign_a": a,
                "sign_b": b,
                "co_tablets": count,
                "df_a": fa,
                "df_b": fb,
                "pmi": round(pmi, 4),
                "p_value_fisher": round(float(p_fisher), 8),
            }
        )
        p_vals.append(float(p_fisher))

    q_vals = benjamini_hochberg(p_vals)
    for edge, q in zip(cand_edges, q_vals):
        edge["q_value_fdr"] = q
        edge["significant_fdr"] = bool(q < FDR_ALPHA and edge["pmi"] > 0)

    cand_edges.sort(key=lambda e: (e["q_value_fdr"], -e["pmi"], -e["co_tablets"]))
    return cand_edges[:top_k]


def run_sign_network_analysis(
    tablets: list[Tablet],
    min_occ: int | None = None,
    seed: int = RANDOM_SEED,
    out_dir: Path | None = OUT_DIR,
) -> dict[str, Any]:
    """Ejecuta el protocolo P03 v2.0 sobre el corpus estrictamente administrativo."""
    admin_tablets = [t for t in tablets if t.is_administrative]
    excluded_non_admin = len(tablets) - len(admin_tablets)

    eff_min_occ = min_occ if min_occ is not None else (5 if len(admin_tablets) >= 100 else 3)
    train_tabs, heldout_tabs = _deterministic_split(admin_tablets, seed=seed, train_frac=0.8)

    train_asym = _compute_asymmetry_table(_positional_counts(train_tabs), min_occ=eff_min_occ)
    heldout_map = {r["sign"]: r for r in _compute_asymmetry_table(_positional_counts(heldout_tabs), min_occ=1)}

    strict_heldout_p = len(heldout_tabs) >= 20
    replicated: list[dict[str, Any]] = []
    for row in train_asym:
        ho = heldout_map.get(row["sign"])
        same_dir = bool(ho and (ho["asymmetry"] * row["asymmetry"] > 0))
        ho_p = ho["p_value"] if ho else 1.0
        ho_total = ho["total"] if ho else 0
        replicated_flag = bool(same_dir and (ho_p < 0.05 if strict_heldout_p else ho_total >= 1))

        row["heldout_total"] = ho_total
        row["heldout_asymmetry"] = ho["asymmetry"] if ho else None
        row["heldout_p_value"] = ho_p if ho else None
        row["replicated_direction"] = same_dir
        row["replicated_in_heldout"] = replicated_flag

        if abs(row["z_score"]) > 3.0 and row["q_value_fdr"] < FDR_ALPHA and replicated_flag:
            replicated.append(row)

    pmi_edges = compute_sign_pmi(admin_tablets)
    sig_pmi = [e for e in pmi_edges if e["significant_fdr"]]

    # Estadísticas básicas de red bipartita (grado de signos)
    sign_df: Counter[str] = Counter()
    compound_df: Counter[str] = Counter()
    for tab in admin_tablets:
        uniq = {s for e in tab.entries for s in e.signs}
        for s in uniq:
            sign_df[s] += 1
            if "|" in s:
                compound_df[s] += 1

    passes = bool(len(replicated) > 0)
    evidence_level = "bien_apoyado" if len(replicated) >= 5 else ("apoyado" if passes else "negativa")

    summary = {
        "protocol": "P03_Diferenciacion_Estructural_Signos_v2",
        "evidence_level": evidence_level,
        "total_tablets": len(tablets),
        "administrative_tablets": len(admin_tablets),
        "non_administrative_excluded": excluded_non_admin,
        "train_tablets": len(train_tabs),
        "heldout_tablets": len(heldout_tabs),
        "strict_heldout_p05_required": strict_heldout_p,
        "unique_signs": len(sign_df),
        "unique_compound_signs": len(compound_df),
        "signs_evaluated": len(train_asym),
        "replicated_significant_signs": len(replicated),
        "replicated_compound_signs": sum(1 for r in replicated if r["is_compound"]),
        "replicated_prenumeral_signs": sum(1 for r in replicated if r["asymmetry"] < 0),
        "replicated_postnumeral_signs": sum(1 for r in replicated if r["asymmetry"] > 0),
        "significant_pmi_pairs_top": len(sig_pmi),
        "passes_protocol": passes,
        "top_hub_signs": [{"sign": s, "tablets": c} for s, c in sign_df.most_common(25)],
        "top_compound_signs": [{"sign": s, "tablets": c} for s, c in compound_df.most_common(25)],
        "top_positional_signs": train_asym[:60],
        "replicated_signs_list": replicated[:60],
        "top_pmi_pairs": pmi_edges,
    }

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "sign_networks.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return summary
