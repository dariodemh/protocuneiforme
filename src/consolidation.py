"""Protocolo P02 (v2.0): Cadenas de Consolidación entre Tablillas (multi-sistema, sin fallback de signos y FDR a nivel de par).

Características v2.0 (congeladas en protocolos_congelados.json v2.0.0):
- Filtra estrictamente tablillas administrativas intactas (`is_administrative`, sin daño numérico duro).
- Evalúa cada tablilla en su sistema metrológico inferido (`SE`, `S`, `B`, `GAN2` con compuerta), sin duplicar
  una misma tablilla en múltiples sistemas ni mezclar cebada con conteo discreto.
- Elimina el fallback de v0.1 (`signs = e.signs or tab_signs`): exige signos a nivel de entrada en ambos extremos.
- Pondera enlaces por rareza empírica de magnitud (`-log2 P_emp(v)`) + IDF de signos compartidos, penalizando
  cuotas redondas (10, 60, 120) y signos ultra-frecuentes.
- Ejecuta dos controles estadísticos complementarios:
  (1) N=1000 permutaciones dentro de cada estrato `(proveniencia, periodo, sistema)` para evaluar exceso global
      y por estrato en conteo de enlaces, puntaje ponderado por rareza y enlaces multi-entrada (>=2 magnitudes);
  (2) p-value exacto a nivel de par (fuente -> destino) bajo permutación del multiconjunto de totales del estrato,
      corregido por Benjamini-Hochberg FDR sobre el universo completo `M_tested` de pares compatibles por signo.
- Reporta honestamente resultado NEGATIVO si ningún par ni exceso global sobrevive FDR (`q < 0.05`).
"""

from __future__ import annotations

import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from config import FDR_ALPHA, MIN_CONSOLIDATION_VALUE, MIN_SHARED_SIGNS, NULL_PERMUTATIONS, OUT_DIR, RANDOM_SEED
from src.atf_parser import CaseEntry, Tablet
from src.metrology import (
    EN_CLUSTER_SIGNS,
    evaluate_numerals,
    format_fraction,
    infer_likely_systems,
    normalize_numeral_sign,
)

CONSOLIDATION_SYSTEMS: tuple[str, ...] = ("SE", "S", "B", "GAN2")


def benjamini_hochberg(p_values: list[float], total_tests: int | None = None) -> list[float]:
    """Calcula q-values ajustados por Benjamini-Hochberg (FDR) admitiendo m = total_tests >= len(p_values)."""
    k = len(p_values)
    if k == 0:
        return []
    m = max(k, total_tests if total_tests is not None else k)
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    q_vals = [1.0] * k
    prev_q = 1.0
    for rank in range(k, 0, -1):
        orig_idx, p = indexed[rank - 1]
        q = min(prev_q, p * m / rank)
        q_vals[orig_idx] = round(min(1.0, q), 6)
        prev_q = q
    return q_vals


def _primary_system_for_tablet(tablet: Tablet, allowed_systems: tuple[str, ...]) -> str | None:
    """Asigna un único sistema metrológico primario por tablilla para evitar duplicación entre sistemas."""
    all_nums = [n for e in tablet.entries for n in e.numerals]
    if not all_nums:
        return None
    canon_nums = {normalize_numeral_sign(str(n["sign"]))[0] for n in all_nums}
    if canon_nums & EN_CLUSTER_SIGNS:
        return None
    all_signs = [s for e in tablet.entries for s in e.signs]
    inferred = [s for s in infer_likely_systems(all_signs, all_nums) if s in allowed_systems]
    if not inferred:
        return None
    return inferred[0]


def _extract_stratum_nodes(
    tablets: list[Tablet],
    systems: tuple[str, ...] = CONSOLIDATION_SYSTEMS,
    min_value: float = MIN_CONSOLIDATION_VALUE,
    include_tier_h: bool = True,
) -> dict[tuple[str, str, str], dict[str, Any]]:
    """Agrupa nodos de reverso y anverso por estrato `(provenience, period, system)` sin fallback de signos."""
    strata: dict[tuple[str, str, str], dict[str, Any]] = {}

    for tab in tablets:
        if not tab.is_administrative:
            continue
        if tab.has_broken_numerals or tab.has_obv_rev_lacunae:
            continue
        if not include_tier_h and tab.has_hash_numerals:
            continue

        sys_code = _primary_system_for_tablet(tab, systems)
        if sys_code is None:
            continue

        key = (tab.provenience or "Unknown", tab.period or "Unknown", sys_code)
        bucket = strata.setdefault(
            key,
            {"rev_nodes": [], "obv_nodes": [], "tablet_signs_df": Counter(), "tablets": set()},
        )
        bucket["tablets"].add(tab.p_number)
        tab_unique_signs = {s for e in tab.entries for s in e.signs}
        for s in tab_unique_signs:
            bucket["tablet_signs_df"][s] += 1

        def _collect(entries: list[CaseEntry], target: list[dict[str, Any]]) -> None:
            for e in entries:
                if not e.numerals or not e.signs:
                    # Sin fallback a todos los signos de la tablilla (corrige sesgo de v0.1)
                    continue
                val = evaluate_numerals(e.numerals, sys_code)
                if val is None or float(val) < min_value:
                    continue
                target.append(
                    {
                        "p_number": tab.p_number,
                        "designation": tab.designation,
                        "provenience": key[0],
                        "period": key[1],
                        "system": sys_code,
                        "line_id": e.line_id,
                        "value_str": format_fraction(val),
                        "value_float": float(val),
                        "signs": frozenset(e.signs),
                        "cdli_url": tab.cdli_url,
                    }
                )

        _collect(tab.reverse_entries, bucket["rev_nodes"])
        _collect(tab.obverse_entries, bucket["obv_nodes"])

    return strata


def _prepare_stratum_weights(bucket: dict[str, Any]) -> tuple[dict[str, float], dict[str, float]]:
    """Calcula rareza empírica de magnitud (`-log2 P`) e IDF de signos dentro del estrato."""
    rev_nodes = bucket["rev_nodes"]
    obv_nodes = bucket["obv_nodes"]
    val_counts = Counter(n["value_str"] for n in rev_nodes) + Counter(n["value_str"] for n in obv_nodes)
    total_vals = sum(val_counts.values()) or 1
    val_rarity = {v: -math.log2(c / total_vals) for v, c in val_counts.items()}

    n_tabs = max(1, len(bucket["tablets"]))
    sign_idf = {
        s: math.log2((1.0 + n_tabs) / (1.0 + df))
        for s, df in bucket["tablet_signs_df"].items()
    }
    return val_rarity, sign_idf


def _analyze_stratum(
    stratum_key: tuple[str, str, str],
    bucket: dict[str, Any],
    min_shared_signs: int,
    n_permutations: int,
    rng: random.Random,
) -> dict[str, Any]:
    """Ejecuta emparejamiento escalar, multi-entrada, p-value exacto por par y permutaciones en un estrato."""
    prov, period, sys_code = stratum_key
    rev_nodes: list[dict[str, Any]] = bucket["rev_nodes"]
    obv_nodes: list[dict[str, Any]] = bucket["obv_nodes"]

    if not rev_nodes or not obv_nodes:
        return {
            "stratum_stat": {
                "provenience": prov,
                "period": period,
                "system": sys_code,
                "rev_nodes": len(rev_nodes),
                "obv_nodes": len(obv_nodes),
                "compatible_tablet_pairs": 0,
                "observed_links": 0,
                "null_mean_links": 0.0,
                "p_value_links": 1.0,
                "observed_weighted_score": 0.0,
                "null_mean_weighted_score": 0.0,
                "p_value_score": 1.0,
                "observed_multi_entry_pairs": 0,
                "null_mean_multi_entry_pairs": 0.0,
                "p_value_multi_entry": 1.0,
            },
            "links": [],
            "multi_entry_pairs": [],
            "perm_link_counts": [0] * n_permutations,
            "perm_scores": [0.0] * n_permutations,
            "perm_multi_counts": [0] * n_permutations,
            "compatible_tablet_pairs": 0,
        }

    val_rarity, sign_idf = _prepare_stratum_weights(bucket)

    # Pre-indexar nodos de anverso por signo para encontrar rápidamente pares compatibles por signo
    obv_by_sign: dict[str, list[int]] = defaultdict(list)
    for o_idx, o in enumerate(obv_nodes):
        for s in o["signs"]:
            obv_by_sign[s].append(o_idx)

    # Para cada nodo de reverso r_idx, precomputar nodos de anverso compatibles (otra tablilla, >= min_shared_signs)
    # Guardamos: (o_idx, o_p_number, o_val_str, shared_signs_tuple, shared_idf_sum)
    compat_edges: list[list[tuple[int, str, str, tuple[str, ...], float]]] = []
    compatible_tablet_pairs: set[tuple[str, str]] = set()
    # También mapa (r_p, o_p) -> list[(r_idx, o_val_str, shared_idf_sum)] para p-value exacto por par
    compat_by_pair: dict[tuple[str, str], list[tuple[int, str, float]]] = defaultdict(list)

    for r_idx, r in enumerate(rev_nodes):
        r_p = r["p_number"]
        r_signs = r["signs"]
        cand_obv_idxs: set[int] = set()
        for s in r_signs:
            cand_obv_idxs.update(obv_by_sign.get(s, ()))

        r_edges: list[tuple[int, str, str, tuple[str, ...], float]] = []
        for o_idx in cand_obv_idxs:
            o = obv_nodes[o_idx]
            if o["p_number"] == r_p:
                continue
            shared = r_signs & o["signs"]
            if len(shared) < min_shared_signs:
                continue
            shared_sorted = tuple(sorted(shared))
            s_idf = sum(sign_idf.get(s, 0.0) for s in shared_sorted)
            r_edges.append((o_idx, o["p_number"], o["value_str"], shared_sorted, s_idf))
            pair_id = (r_p, o["p_number"])
            compatible_tablet_pairs.add(pair_id)
            compat_by_pair[pair_id].append((r_idx, o["value_str"], s_idf))
        compat_edges.append(r_edges)

    def _eval_assignment(rev_val_strs: list[str]) -> tuple[int, float, int, list[dict[str, Any]], dict[tuple[str, str], set[str]]]:
        seen_pair_val: set[tuple[str, str, str]] = set()
        pair_best_link: dict[tuple[str, str, str], dict[str, Any]] = {}
        pair_matched_vals: dict[tuple[str, str], set[str]] = defaultdict(set)
        total_score = 0.0

        for r_idx, v_str in enumerate(rev_val_strs):
            r = rev_nodes[r_idx]
            r_p = r["p_number"]
            w_v = val_rarity.get(v_str, 0.0)
            for o_idx, o_p, o_v, shared_t, s_idf in compat_edges[r_idx]:
                if o_v != v_str:
                    continue
                score = w_v + s_idf
                pv_key = (r_p, o_p, v_str)
                pair_matched_vals[(r_p, o_p)].add(v_str)
                if pv_key not in seen_pair_val:
                    seen_pair_val.add(pv_key)
                    total_score += score
                    o = obv_nodes[o_idx]
                    pair_best_link[pv_key] = {
                        "source_p_number": r_p,
                        "target_p_number": o_p,
                        "provenience": prov,
                        "period": period,
                        "system": sys_code,
                        "value": v_str,
                        "value_float": o["value_float"],
                        "value_rarity_bits": round(w_v, 4),
                        "shared_signs": list(shared_t),
                        "shared_sign_idf": round(s_idf, 4),
                        "rarity_score": round(score, 4),
                        "_raw_score": score,
                        "source_line_id": r["line_id"],
                        "target_line_id": o["line_id"],
                        "source_url": r["cdli_url"],
                        "target_url": o["cdli_url"],
                    }
                elif score > pair_best_link[pv_key]["_raw_score"]:
                    total_score += score - pair_best_link[pv_key]["_raw_score"]
                    o = obv_nodes[o_idx]
                    pair_best_link[pv_key].update(
                        {
                            "shared_signs": list(shared_t),
                            "shared_sign_idf": round(s_idf, 4),
                            "rarity_score": round(score, 4),
                            "_raw_score": score,
                            "source_line_id": r["line_id"],
                            "target_line_id": o["line_id"],
                        }
                    )

        multi_count = sum(1 for vals in pair_matched_vals.values() if len(vals) >= 2)
        return len(seen_pair_val), total_score, multi_count, list(pair_best_link.values()), pair_matched_vals

    obs_vals = [r["value_str"] for r in rev_nodes]
    obs_links_n, obs_score, obs_multi_n, obs_links, obs_pair_vals = _eval_assignment(obs_vals)

    # Calcular p-value exacto a nivel de par bajo permutación uniforme de obs_vals (multiconjunto de reverso)
    rev_val_multiset = Counter(obs_vals)
    n_rev_total = len(obs_vals)

    # Mejor puntaje exacto (sin redondear) por par dirigido (source_p, target_p)
    best_score_by_pair: dict[tuple[str, str], float] = {}
    for lk in obs_links:
        pk = (lk["source_p_number"], lk["target_p_number"])
        raw_sc = lk["_raw_score"]
        if pk not in best_score_by_pair or raw_sc > best_score_by_pair[pk]:
            best_score_by_pair[pk] = raw_sc

    exact_p_by_pair: dict[tuple[str, str], float] = {}
    for pk, obs_pair_score in best_score_by_pair.items():
        # Agrupar nodos de reverso de source_p compatibles con target_p
        by_r_idx: dict[int, set[str]] = defaultdict(set)
        for r_idx, o_v, s_idf in compat_by_pair.get(pk, ()):
            cand_score = val_rarity.get(o_v, 0.0) + s_idf
            if cand_score >= obs_pair_score - 1e-9:
                by_r_idx[r_idx].add(o_v)
        # Probabilidad de que al menos un nodo de reverso de source_p reciba un valor con score >= obs_pair_score
        prob_no_hit = 1.0
        for _r_idx, hit_vals in by_r_idx.items():
            m_hits = sum(rev_val_multiset.get(v, 0) for v in hit_vals)
            p_r = min(1.0, m_hits / n_rev_total) if n_rev_total > 0 else 1.0
            prob_no_hit *= max(0.0, 1.0 - p_r)
        min_floor = (1.0 / n_rev_total) if n_rev_total > 0 else 1.0
        exact_p_by_pair[pk] = round(min(1.0, max(min_floor, 1.0 - prob_no_hit)), 8)

    for lk in obs_links:
        lk.pop("_raw_score", None)
        pk = (lk["source_p_number"], lk["target_p_number"])
        lk["pair_exact_p_value"] = exact_p_by_pair.get(pk, 1.0)
        lk["multi_entry_count"] = len(obs_pair_vals.get(pk, set()))

    multi_entry_records: list[dict[str, Any]] = []
    for (src_p, tgt_p), matched_vals in obs_pair_vals.items():
        if len(matched_vals) >= 2:
            multi_entry_records.append(
                {
                    "source_p_number": src_p,
                    "target_p_number": tgt_p,
                    "provenience": prov,
                    "period": period,
                    "system": sys_code,
                    "matched_values": sorted(matched_vals),
                    "n_matched_values": len(matched_vals),
                    "pair_exact_p_value": exact_p_by_pair.get((src_p, tgt_p), 1.0),
                }
            )

    # Permutaciones de tablilla/reverso dentro del estrato
    perm_link_counts: list[int] = []
    perm_scores: list[float] = []
    perm_multi_counts: list[int] = []

    if n_permutations > 0 and compatible_tablet_pairs:
        # Versión rápida de evaluación para el bucle de permutaciones (sin construir dicts)
        for _ in range(n_permutations):
            shuffled = obs_vals[:]
            rng.shuffle(shuffled)
            seen_pv: dict[tuple[str, str, str], float] = {}
            p_vals_map: dict[tuple[str, str], set[str]] = defaultdict(set)
            for r_idx, v_str in enumerate(shuffled):
                edges = compat_edges[r_idx]
                if not edges:
                    continue
                r_p = rev_nodes[r_idx]["p_number"]
                w_v = val_rarity.get(v_str, 0.0)
                for _o_idx, o_p, o_v, _sh, s_idf in edges:
                    if o_v != v_str:
                        continue
                    sc = w_v + s_idf
                    pv = (r_p, o_p, v_str)
                    p_vals_map[(r_p, o_p)].add(v_str)
                    if pv not in seen_pv or sc > seen_pv[pv]:
                        seen_pv[pv] = sc
            perm_link_counts.append(len(seen_pv))
            perm_scores.append(sum(seen_pv.values()))
            perm_multi_counts.append(sum(1 for vs in p_vals_map.values() if len(vs) >= 2))
    else:
        perm_link_counts = [0] * n_permutations
        perm_scores = [0.0] * n_permutations
        perm_multi_counts = [0] * n_permutations

    if n_permutations > 0 and compatible_tablet_pairs:
        null_mean_links = sum(perm_link_counts) / n_permutations
        null_mean_score = sum(perm_scores) / n_permutations
        null_mean_multi = sum(perm_multi_counts) / n_permutations
        p_links = (sum(1 for c in perm_link_counts if c >= obs_links_n) + 1) / (n_permutations + 1)
        p_score = (sum(1 for s in perm_scores if s >= obs_score - 1e-9) + 1) / (n_permutations + 1)
        p_multi = (sum(1 for m in perm_multi_counts if m >= obs_multi_n) + 1) / (n_permutations + 1)
    else:
        null_mean_links = null_mean_score = null_mean_multi = 0.0
        p_links = p_score = p_multi = 1.0

    stratum_stat = {
        "provenience": prov,
        "period": period,
        "system": sys_code,
        "rev_nodes": len(rev_nodes),
        "obv_nodes": len(obv_nodes),
        "compatible_tablet_pairs": len(compatible_tablet_pairs),
        "observed_links": obs_links_n,
        "null_mean_links": round(null_mean_links, 4),
        "p_value_links": round(p_links, 6),
        "observed_weighted_score": round(obs_score, 4),
        "null_mean_weighted_score": round(null_mean_score, 4),
        "p_value_score": round(p_score, 6),
        "observed_multi_entry_pairs": obs_multi_n,
        "null_mean_multi_entry_pairs": round(null_mean_multi, 4),
        "p_value_multi_entry": round(p_multi, 6),
    }

    return {
        "stratum_stat": stratum_stat,
        "links": obs_links,
        "multi_entry_pairs": multi_entry_records,
        "perm_link_counts": perm_link_counts,
        "perm_scores": perm_scores,
        "perm_multi_counts": perm_multi_counts,
        "compatible_tablet_pairs": len(compatible_tablet_pairs),
    }


def run_consolidation_audit(
    tablets: list[Tablet],
    systems: tuple[str, ...] = CONSOLIDATION_SYSTEMS,
    min_value: float = MIN_CONSOLIDATION_VALUE,
    min_shared_signs: int = MIN_SHARED_SIGNS,
    n_permutations: int = NULL_PERMUTATIONS,
    seed: int = RANDOM_SEED,
    out_dir: Path | None = OUT_DIR,
    system: str | None = None,
) -> dict[str, Any]:
    """Ejecuta el protocolo P02 v2.0 con control por estrato, puntaje de rareza y FDR a nivel de par."""
    active_systems = (system,) if system is not None else systems
    strata = _extract_stratum_nodes(tablets, systems=active_systems, min_value=min_value)
    rng = random.Random(seed)

    stratum_stats: list[dict[str, Any]] = []
    all_links: list[dict[str, Any]] = []
    all_multi_pairs: list[dict[str, Any]] = []
    total_compatible_pairs = 0

    global_perm_links = [0] * n_permutations
    global_perm_scores = [0.0] * n_permutations
    global_perm_multi = [0] * n_permutations

    for stratum_key in sorted(strata.keys()):
        res = _analyze_stratum(
            stratum_key,
            strata[stratum_key],
            min_shared_signs=min_shared_signs,
            n_permutations=n_permutations,
            rng=rng,
        )
        stratum_stats.append(res["stratum_stat"])
        all_links.extend(res["links"])
        all_multi_pairs.extend(res["multi_entry_pairs"])
        total_compatible_pairs += res["compatible_tablet_pairs"]
        for i in range(n_permutations):
            global_perm_links[i] += res["perm_link_counts"][i]
            global_perm_scores[i] += res["perm_scores"][i]
            global_perm_multi[i] += res["perm_multi_counts"][i]

    # BH FDR a nivel de estrato (sobre estratos evaluables con >=1 par compatible)
    eval_strata = [s for s in stratum_stats if s["compatible_tablet_pairs"] > 0]
    q_strata_score = benjamini_hochberg([s["p_value_score"] for s in eval_strata])
    q_strata_links = benjamini_hochberg([s["p_value_links"] for s in eval_strata])
    for s, qs, ql in zip(eval_strata, q_strata_score, q_strata_links):
        s["q_value_score_fdr"] = qs
        s["q_value_links_fdr"] = ql
        s["significant"] = bool(qs < FDR_ALPHA and s["observed_weighted_score"] > s["null_mean_weighted_score"])
    for s in stratum_stats:
        s.setdefault("q_value_score_fdr", 1.0)
        s.setdefault("q_value_links_fdr", 1.0)
        s.setdefault("significant", False)

    # BH FDR a NIVEL DE PAR sobre TODO el universo `total_compatible_pairs` de pares compatibles por signo
    best_link_per_pair: dict[tuple[str, str, str], dict[str, Any]] = {}
    for lk in all_links:
        pk = (lk["source_p_number"], lk["target_p_number"], lk["system"])
        if pk not in best_link_per_pair or lk["rarity_score"] > best_link_per_pair[pk]["rarity_score"]:
            best_link_per_pair[pk] = lk

    pair_keys_sorted = sorted(best_link_per_pair.keys())
    pair_pvals = [best_link_per_pair[pk]["pair_exact_p_value"] for pk in pair_keys_sorted]
    pair_qvals = benjamini_hochberg(pair_pvals, total_tests=max(len(pair_pvals), total_compatible_pairs))
    pair_q_map = {pk: q for pk, q in zip(pair_keys_sorted, pair_qvals)}

    for lk in all_links:
        pk = (lk["source_p_number"], lk["target_p_number"], lk["system"])
        lk["pair_q_value_fdr"] = pair_q_map.get(pk, 1.0)
        lk["pair_significant_fdr"] = bool(lk["pair_q_value_fdr"] < FDR_ALPHA)

    for mp in all_multi_pairs:
        pk = (mp["source_p_number"], mp["target_p_number"], mp["system"])
        mp["pair_q_value_fdr"] = pair_q_map.get(pk, 1.0)
        mp["pair_significant_fdr"] = bool(mp["pair_q_value_fdr"] < FDR_ALPHA)

    significant_pairs = [
        best_link_per_pair[pk]
        for pk in pair_keys_sorted
        if pair_q_map[pk] < FDR_ALPHA
    ]

    # Estadísticas globales agregadas
    global_obs_links = len(all_links)
    global_obs_score = sum(lk["rarity_score"] for lk in all_links)
    global_obs_multi = len(all_multi_pairs)

    if n_permutations > 0 and total_compatible_pairs > 0:
        g_null_links = sum(global_perm_links) / n_permutations
        g_null_score = sum(global_perm_scores) / n_permutations
        g_null_multi = sum(global_perm_multi) / n_permutations
        g_p_links = (sum(1 for c in global_perm_links if c >= global_obs_links) + 1) / (n_permutations + 1)
        g_p_score = (sum(1 for s in global_perm_scores if s >= global_obs_score - 1e-9) + 1) / (n_permutations + 1)
        g_p_multi = (sum(1 for m in global_perm_multi if m >= global_obs_multi) + 1) / (n_permutations + 1)
    else:
        g_null_links = g_null_score = g_null_multi = 0.0
        g_p_links = g_p_score = g_p_multi = 1.0

    any_stratum_sig = any(s["significant"] for s in stratum_stats)
    global_sig = bool(g_p_score < FDR_ALPHA and global_obs_score > g_null_score)
    passes = bool(significant_pairs or any_stratum_sig or global_sig)

    if significant_pairs and (global_sig or any_stratum_sig):
        evidence_level = "bien_apoyado"
    elif passes:
        evidence_level = "propuesto"
    else:
        evidence_level = "negativa"

    all_links.sort(key=lambda x: (x["pair_q_value_fdr"], -x["rarity_score"], -x["value_float"], x["source_p_number"]))
    all_multi_pairs.sort(key=lambda x: (-x["n_matched_values"], x["pair_q_value_fdr"], x["source_p_number"]))

    result = {
        "protocol": "P02_Cadenas_Consolidacion_Entre_Tablillas_v2",
        "evidence_level": evidence_level,
        "systems": list(active_systems),
        "min_value": min_value,
        "min_shared_signs": min_shared_signs,
        "no_tablet_sign_fallback": True,
        "total_compatible_tablet_pairs": total_compatible_pairs,
        "total_observed_links": global_obs_links,
        "total_multi_entry_pairs": global_obs_multi,
        "significant_pairs_fdr": len(significant_pairs),
        "null_permutations": n_permutations,
        "fdr_alpha": FDR_ALPHA,
        "global_summary": {
            "observed_links": global_obs_links,
            "null_mean_links": round(g_null_links, 4),
            "p_value_links": round(g_p_links, 6),
            "observed_weighted_score": round(global_obs_score, 4),
            "null_mean_weighted_score": round(g_null_score, 4),
            "p_value_score": round(g_p_score, 6),
            "observed_multi_entry_pairs": global_obs_multi,
            "null_mean_multi_entry_pairs": round(g_null_multi, 4),
            "p_value_multi_entry": round(g_p_multi, 6),
            "global_significant": global_sig,
        },
        "provenience_summary": stratum_stats,
        "passes_protocol": passes,
        "significant_pair_records": significant_pairs,
        "multi_entry_pairs": all_multi_pairs[:200],
        "chains": all_links[:500],
    }

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "consolidation_chains.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return result
