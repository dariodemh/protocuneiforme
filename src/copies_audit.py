"""Protocolo P04 (v2.0): Detección estadística de copias, borradores paralelos y duplicados de catálogo.

Inspirado en los módulos `14_copias` y `33_estematica` de `quipus`, adaptado al corpus proto-cuneiforme:
- Filtra tablillas administrativas con >= 3 entradas numéricas (evita colisiones triviales de 1–2 líneas).
- Calcula similitud de multiconjuntos en numerales (`J_num`), signos textuales (`J_sign`), firmas exactas
  de línea (`J_line`) y alineación secuencial (`seq_ratio`).
- Evalúa significancia estadística exacta por par mediante distribución hipergeométrica sobre el pool real
  de líneas del mismo periodo (`scipy.stats.hypergeom.sf`) + Benjamini-Hochberg FDR sobre el universo completo
  de pares del mismo periodo `sum_p T_p*(T_p-1)/2`, complementado con muestreo nulo emparejado por tamaño (`N=500`).
- Clasifica los pares sobrevivientes en `exact_duplicate_candidate`, `near_copy_or_draft` y `shared_template_parallel`.
"""

from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from scipy.stats import hypergeom

from config import FDR_ALPHA, OUT_DIR, RANDOM_SEED
from src.atf_parser import Tablet
from src.consolidation import benjamini_hochberg
from src.metrology import normalize_numeral_sign

MIN_NUMERICAL_ENTRIES_P04 = 3
DEFAULT_NULL_DRAWS_P04 = 500


def _tablet_line_profile(tablet: Tablet) -> dict[str, Any] | None:
    """Construye la firma normalizada de líneas numéricas y signos para una tablilla administrativa."""
    if not tablet.is_administrative:
        return None
    num_lines: list[tuple[tuple[tuple[int, str], ...], tuple[str, ...]]] = []
    num_sigs: list[tuple[tuple[int, str], ...]] = []
    sign_bag: Counter[str] = Counter()

    for e in tablet.entries:
        if not e.numerals:
            continue
        if e.numeral_damage == "hard":
            continue
        n_sig = tuple(sorted((int(n["count"]), normalize_numeral_sign(str(n["sign"]))[0]) for n in e.numerals))
        s_sig = tuple(sorted(e.signs))
        num_sigs.append(n_sig)
        num_lines.append((n_sig, s_sig))
        for s in e.signs:
            sign_bag[s] += 1

    if len(num_lines) < MIN_NUMERICAL_ENTRIES_P04:
        return None

    return {
        "p_number": tablet.p_number,
        "designation": tablet.designation,
        "period": tablet.period or "Unknown",
        "provenience": tablet.provenience or "Unknown",
        "cdli_url": tablet.cdli_url,
        "n_entries": len(num_lines),
        "line_seq": num_lines,
        "num_counter": Counter(num_sigs),
        "line_counter": Counter(num_lines),
        "sign_counter": sign_bag,
    }


def _multiset_jaccard(c1: Counter[Any], c2: Counter[Any]) -> tuple[float, int]:
    """Devuelve `(jaccard, interseccion_size)` para dos multiconjuntos."""
    if not c1 and not c2:
        return 0.0, 0
    inter = 0
    for k, v1 in c1.items():
        v2 = c2.get(k, 0)
        if v2:
            inter += v1 if v1 < v2 else v2
    union = sum(c1.values()) + sum(c2.values()) - inter
    return (inter / union if union > 0 else 0.0), inter


def _classify_pair(j_line: float, j_num: float, j_sign: float, seq_ratio: float) -> str:
    if j_line >= 0.85 or (j_num >= 0.90 and j_sign >= 0.85 and seq_ratio >= 0.80):
        return "exact_duplicate_candidate"
    if j_num >= 0.65 and j_sign >= 0.45:
        return "near_copy_or_draft"
    if j_sign >= 0.65:
        return "shared_template_parallel"
    return "partial_numerical_echo"


def run_copies_audit(
    tablets: list[Tablet],
    min_entries: int = MIN_NUMERICAL_ENTRIES_P04,
    min_composite_sim: float = 0.50,
    n_null_draws: int = DEFAULT_NULL_DRAWS_P04,
    seed: int = RANDOM_SEED,
    out_dir: Path | None = OUT_DIR,
) -> dict[str, Any]:
    """Ejecuta el protocolo P04 v2.0: copias, borradores y duplicados de catálogo por periodo."""
    profiles_by_period: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for tab in tablets:
        prof = _tablet_line_profile(tab)
        if prof is not None and prof["n_entries"] >= min_entries:
            profiles_by_period[prof["period"]].append(prof)

    rng = random.Random(seed)
    total_eligible = sum(len(v) for v in profiles_by_period.values())
    total_period_pairs = sum(len(v) * (len(v) - 1) // 2 for v in profiles_by_period.values())

    candidate_pairs: list[dict[str, Any]] = []
    period_summaries: list[dict[str, Any]] = []

    for period in sorted(profiles_by_period.keys()):
        profs = sorted(profiles_by_period[period], key=lambda p: p["p_number"])
        n_tabs = len(profs)
        if n_tabs < 2:
            period_summaries.append(
                {
                    "period": period,
                    "eligible_tablets": n_tabs,
                    "total_pairs": 0,
                    "candidate_pairs": 0,
                }
            )
            continue

        # Pool global de líneas y numerales del periodo para p-value hipergeométrico exacto y muestreo nulo
        pool_lines: list[tuple[tuple[tuple[int, str], ...], tuple[str, ...]]] = []
        pool_num_counts: Counter[Any] = Counter()
        pool_line_counts: Counter[Any] = Counter()
        for p in profs:
            for ln in p["line_seq"]:
                pool_lines.append(ln)
                pool_num_counts[ln[0]] += 1
                pool_line_counts[ln] += 1
        L_pool = len(pool_lines)

        # Índice invertido sobre líneas exactas y firmas numéricas no ultra-masivas para encontrar pares candidatos rápido
        line_inv: dict[Any, list[int]] = defaultdict(list)
        num_inv: dict[Any, list[int]] = defaultdict(list)
        max_posting = max(40, int(0.35 * n_tabs))

        for idx, p in enumerate(profs):
            for ln in p["line_counter"].keys():
                line_inv[ln].append(idx)
            for ns in p["num_counter"].keys():
                num_inv[ns].append(idx)

        pair_hits: Counter[tuple[int, int]] = Counter()
        for posting in line_inv.values():
            if 2 <= len(posting) <= max_posting:
                for i_pos in range(len(posting)):
                    a = posting[i_pos]
                    for j_pos in range(i_pos + 1, len(posting)):
                        pair_hits[(a, posting[j_pos])] += 2
        for posting in num_inv.values():
            if 2 <= len(posting) <= max_posting:
                for i_pos in range(len(posting)):
                    a = posting[i_pos]
                    for j_pos in range(i_pos + 1, len(posting)):
                        pair_hits[(a, posting[j_pos])] += 1

        # Si el periodo es pequeño (p.ej. tests sintéticos o Uruk V <= 80 tablillas), evaluar todos los pares
        if n_tabs <= 80:
            eval_pair_indices = [(i, j) for i in range(n_tabs) for j in range(i + 1, n_tabs)]
        else:
            eval_pair_indices = [pk for pk, h in pair_hits.items() if h >= 2]

        period_cands: list[dict[str, Any]] = []
        for i, j in eval_pair_indices:
            pA = profs[i]
            pB = profs[j]
            j_num, k_num = _multiset_jaccard(pA["num_counter"], pB["num_counter"])
            j_sign, k_sign = _multiset_jaccard(pA["sign_counter"], pB["sign_counter"])
            sim_comp = 0.5 * j_num + 0.5 * j_sign
            j_line, k_line = _multiset_jaccard(pA["line_counter"], pB["line_counter"])

            if sim_comp < min_composite_sim and j_line < 0.50:
                continue

            seq_ratio = SequenceMatcher(None, pA["line_seq"], pB["line_seq"]).ratio()

            # p-value exacto hipergeométrico: probabilidad de acertar >= k líneas exactas o >= k numerales al azar
            # Condicionado en la tablilla más pequeña (más conservador)
            small, big = (pA, pB) if pA["n_entries"] <= pB["n_entries"] else (pB, pA)
            rem_pool = max(1, L_pool - small["n_entries"])
            n_draw = min(big["n_entries"], rem_pool)

            # Líneas en el resto del pool que coinciden exactamente con alguna línea de `small`
            m_line = sum(max(0, pool_line_counts[ln] - small["line_counter"][ln]) for ln in small["line_counter"])
            m_line = min(m_line, rem_pool)
            if k_line >= 1 and m_line >= k_line:
                p_line = float(hypergeom.sf(k_line - 1, rem_pool, m_line, n_draw))
            else:
                p_line = 1.0

            m_num = sum(max(0, pool_num_counts[ns] - small["num_counter"][ns]) for ns in small["num_counter"])
            m_num = min(m_num, rem_pool)
            if k_num >= 1 and m_num >= k_num:
                p_num = float(hypergeom.sf(k_num - 1, rem_pool, m_num, n_draw))
            else:
                p_num = 1.0

            # Corrección Bonferroni x2 por evaluar dos estadísticas (líneas exactas y numerales)
            p_exact = min(1.0, 2.0 * min(p_line, p_num))

            category = _classify_pair(j_line, j_num, j_sign, seq_ratio)
            period_cands.append(
                {
                    "p_number_a": pA["p_number"],
                    "p_number_b": pB["p_number"],
                    "designation_a": pA["designation"],
                    "designation_b": pB["designation"],
                    "period": period,
                    "provenience_a": pA["provenience"],
                    "provenience_b": pB["provenience"],
                    "same_provenience": pA["provenience"] == pB["provenience"],
                    "n_entries_a": pA["n_entries"],
                    "n_entries_b": pB["n_entries"],
                    "shared_exact_lines": k_line,
                    "shared_num_lines": k_num,
                    "shared_signs_count": k_sign,
                    "jaccard_line": round(j_line, 4),
                    "jaccard_num": round(j_num, 4),
                    "jaccard_sign": round(j_sign, 4),
                    "seq_ratio": round(seq_ratio, 4),
                    "composite_similarity": round(sim_comp, 4),
                    "category": category,
                    "p_value_exact": round(p_exact, 10),
                    "url_a": pA["cdli_url"],
                    "url_b": pB["cdli_url"],
                }
            )

        # Muestreo nulo emparejado por tamaño (N = n_null_draws) por bucket `(min_n, max_n)`
        size_buckets = {(min(c["n_entries_a"], c["n_entries_b"]), max(c["n_entries_a"], c["n_entries_b"])) for c in period_cands}
        bucket_null_sims: dict[tuple[int, int], list[float]] = {}
        if n_null_draws > 0 and L_pool >= 2 * min_entries:
            for s1, s2 in size_buckets:
                tot_s = min(L_pool, s1 + s2)
                if tot_s < s1 + s2:
                    bucket_null_sims[(s1, s2)] = [0.0] * n_null_draws
                    continue
                sims: list[float] = []
                for _ in range(n_null_draws):
                    drawn = rng.sample(pool_lines, s1 + s2)
                    d1, d2 = drawn[:s1], drawn[s1:]
                    jn, _ = _multiset_jaccard(Counter(x[0] for x in d1), Counter(x[0] for x in d2))
                    js, _ = _multiset_jaccard(
                        Counter(sg for x in d1 for sg in x[1]),
                        Counter(sg for x in d2 for sg in x[1]),
                    )
                    sims.append(0.5 * jn + 0.5 * js)
                bucket_null_sims[(s1, s2)] = sims

        for c in period_cands:
            bk = (min(c["n_entries_a"], c["n_entries_b"]), max(c["n_entries_a"], c["n_entries_b"]))
            nsims = bucket_null_sims.get(bk, [])
            if nsims:
                c["null_mean_sim"] = round(sum(nsims) / len(nsims), 4)
                c["null_max_sim"] = round(max(nsims), 4)
                c["p_value_empirical_size_matched"] = round(
                    (sum(1 for v in nsims if v >= c["composite_similarity"] - 1e-9) + 1) / (len(nsims) + 1),
                    6,
                )
            else:
                c["null_mean_sim"] = 0.0
                c["null_max_sim"] = 0.0
                c["p_value_empirical_size_matched"] = 1.0

        candidate_pairs.extend(period_cands)
        period_summaries.append(
            {
                "period": period,
                "eligible_tablets": n_tabs,
                "total_pairs": n_tabs * (n_tabs - 1) // 2,
                "candidate_pairs": len(period_cands),
            }
        )

    # Benjamini-Hochberg FDR a nivel de par sobre el universo completo de pares del mismo periodo
    p_vals = [c["p_value_exact"] for c in candidate_pairs]
    q_vals = benjamini_hochberg(p_vals, total_tests=max(len(p_vals), total_period_pairs))
    for c, q in zip(candidate_pairs, q_vals):
        c["q_value_fdr"] = q
        c["significant_fdr"] = bool(q < FDR_ALPHA and c["p_value_empirical_size_matched"] <= 0.05)

    candidate_pairs.sort(
        key=lambda c: (
            c["q_value_fdr"],
            -c["jaccard_line"],
            -c["composite_similarity"],
            c["p_number_a"],
        )
    )
    sig_pairs = [c for c in candidate_pairs if c["significant_fdr"]]

    by_category: dict[str, int] = {}
    for c in sig_pairs:
        by_category[c["category"]] = by_category.get(c["category"], 0) + 1

    passes = len(sig_pairs) > 0
    evidence_level = "bien_apoyado" if len(sig_pairs) >= 3 else ("apoyado" if passes else "negativa")

    summary = {
        "protocol": "P04_Copias_Borradores_y_Duplicados_v2",
        "evidence_level": evidence_level,
        "total_tablets": len(tablets),
        "eligible_tablets_min_entries": total_eligible,
        "min_numerical_entries": min_entries,
        "total_same_period_pairs_tested": total_period_pairs,
        "candidate_pairs_above_threshold": len(candidate_pairs),
        "significant_pairs_fdr": len(sig_pairs),
        "fdr_alpha": FDR_ALPHA,
        "null_draws_per_size_bucket": n_null_draws,
        "passes_protocol": passes,
        "significant_by_category": by_category,
        "period_summary": period_summaries,
        "significant_pairs": sig_pairs[:200],
        "top_candidate_pairs": candidate_pairs[:200],
    }

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "copies_audit.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return summary
