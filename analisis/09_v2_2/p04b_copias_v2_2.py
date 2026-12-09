"""P04b (v2.2) — Copias, borradores y duplicados con filtro pre-registrado J_sign >= 0.35 y BH empírico.

Corrige las desviaciones D2, D4 y D9 de P04 v2.0:
  - D4: Exige `J_sign >= 0.35` como criterio pre-registrado para evitar falsos positivos de listas
    genéricas de `1(N01)` (p. ej. P005438/P325759).
  - D2: Nunca reporta `p = 0.0` por redondeo; reporta `log10_p_hypergeom` exacto (con piso -300)
    y `p_emp_size_matched = (exceedances + 1) / (N_NULL + 1)`.
  - D9: Aplica Benjamini-Hochberg directamente sobre las p empíricas (`N_NULL = 5 000`) sobre la
    familia de pares candidatos evaluados (`q_bh_empirical <= 0.01`), además de exigir
    `q_bh_universe <= 0.05` sobre la p hipergeométrica exacta a nivel de universo de pares.

Uso: --selftest (sintético) | --run (corpus; exige v2.2 congelado y hashes de código)
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from scipy.stats import hypergeom

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent

from src.consolidation import benjamini_hochberg  # noqa: E402
from src.copies_audit import _classify_pair, _multiset_jaccard, _tablet_line_profile  # noqa: E402

MIN_ENTRIES = 3
MIN_COMPOSITE_SIM = 0.55
MIN_J_SIGN = 0.35
N_NULL = 5000
ALPHA_EMP_FDR = 0.01
ALPHA_UNIV_FDR = 0.05
SEED = 20261210


def _safe_log10(p: float) -> float:
    if p <= 0.0:
        return -300.0
    return round(math.log10(p), 4)


def run_p04b(
    tablets,
    min_entries: int = MIN_ENTRIES,
    min_composite_sim: float = MIN_COMPOSITE_SIM,
    min_j_sign: float = MIN_J_SIGN,
    n_null_draws: int = N_NULL,
    seed: int = SEED,
) -> dict[str, Any]:
    rng = random.Random(seed)
    by_period: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for t in tablets:
        prof = _tablet_line_profile(t)
        if prof is not None and prof["n_entries"] >= min_entries:
            by_period[prof["period"]].append(prof)

    candidate_pairs: list[dict[str, Any]] = []
    total_period_pairs = 0
    total_eligible = 0
    period_summaries: list[dict[str, Any]] = []

    for period, profs in sorted(by_period.items()):
        n_tabs = len(profs)
        total_eligible += n_tabs
        if n_tabs < 2:
            continue
        total_period_pairs += n_tabs * (n_tabs - 1) // 2

        pool_lines: list[tuple[str, tuple[str, ...]]] = []
        pool_line_counts: Counter = Counter()
        pool_num_counts: Counter = Counter()
        for p in profs:
            for ln in p["line_seq"]:
                pool_line_counts[ln] += 1
                pool_lines.append(ln)
            for ns, cnt in p["num_counter"].items():
                pool_num_counts[ns] += cnt
        L_pool = len(pool_lines)

        inv_lines: dict[str, list[int]] = defaultdict(list)
        inv_nums: dict[str, list[int]] = defaultdict(list)
        for idx, p in enumerate(profs):
            for ln in p["line_counter"]:
                inv_lines[ln].append(idx)
            for ns in p["num_counter"]:
                inv_nums[ns].append(idx)

        pair_hits: Counter[tuple[int, int]] = Counter()
        for bucket in inv_lines.values():
            if len(bucket) > 250:
                continue
            for a_i in range(len(bucket)):
                ia = bucket[a_i]
                for b_i in range(a_i + 1, len(bucket)):
                    ib = bucket[b_i]
                    pair_hits[(ia, ib) if ia < ib else (ib, ia)] += 2
        for bucket in inv_nums.values():
            if len(bucket) > 250:
                continue
            for a_i in range(len(bucket)):
                ia = bucket[a_i]
                for b_i in range(a_i + 1, len(bucket)):
                    ib = bucket[b_i]
                    pair_hits[(ia, ib) if ia < ib else (ib, ia)] += 1

        eval_indices = [pair for pair, score in pair_hits.items() if score >= 2]
        period_cands: list[dict[str, Any]] = []

        for i, j in eval_indices:
            pA, pB = profs[i], profs[j]
            j_num, k_num = _multiset_jaccard(pA["num_counter"], pB["num_counter"])
            j_sign, k_sign = _multiset_jaccard(pA["sign_counter"], pB["sign_counter"])
            sim_comp = 0.5 * j_num + 0.5 * j_sign
            j_line, k_line = _multiset_jaccard(pA["line_counter"], pB["line_counter"])

            if j_sign < min_j_sign:
                continue
            if sim_comp < min_composite_sim and j_line < 0.50:
                continue

            seq_ratio = SequenceMatcher(None, pA["line_seq"], pB["line_seq"]).ratio()
            small, big = (pA, pB) if pA["n_entries"] <= pB["n_entries"] else (pB, pA)
            rem_pool = max(1, L_pool - small["n_entries"])
            n_draw = min(big["n_entries"], rem_pool)

            m_line = min(
                rem_pool,
                sum(max(0, pool_line_counts[ln] - small["line_counter"][ln]) for ln in small["line_counter"]),
            )
            p_line = float(hypergeom.sf(k_line - 1, rem_pool, m_line, n_draw)) if (k_line >= 1 and m_line >= k_line) else 1.0

            m_num = min(
                rem_pool,
                sum(max(0, pool_num_counts[ns] - small["num_counter"][ns]) for ns in small["num_counter"]),
            )
            p_num = float(hypergeom.sf(k_num - 1, rem_pool, m_num, n_draw)) if (k_num >= 1 and m_num >= k_num) else 1.0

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
                    "log10_p_hypergeom": _safe_log10(p_exact),
                    "_p_hypergeom_raw": p_exact,
                    "url_a": pA["cdli_url"],
                    "url_b": pB["cdli_url"],
                }
            )

        size_buckets = {
            (min(c["n_entries_a"], c["n_entries_b"]), max(c["n_entries_a"], c["n_entries_b"]))
            for c in period_cands
        }
        bucket_null_sims: dict[tuple[int, int], list[float]] = {}
        if n_null_draws > 0 and L_pool >= 2 * min_entries:
            for s1, s2 in sorted(size_buckets):
                if s1 + s2 > L_pool:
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
                exceed = sum(1 for v in nsims if v >= c["composite_similarity"] - 1e-9)
                c["null_mean_sim"] = round(sum(nsims) / len(nsims), 4)
                c["null_max_sim"] = round(max(nsims), 4)
                c["null_exceedances"] = exceed
                c["p_emp_size_matched"] = round((exceed + 1) / (len(nsims) + 1), 6)
            else:
                c["null_mean_sim"] = 0.0
                c["null_max_sim"] = 0.0
                c["null_exceedances"] = 0
                c["p_emp_size_matched"] = 1.0

        candidate_pairs.extend(period_cands)
        period_summaries.append(
            {
                "period": period,
                "eligible_tablets": n_tabs,
                "total_pairs": n_tabs * (n_tabs - 1) // 2,
                "candidate_pairs_after_jsign": len(period_cands),
            }
        )

    # BH #1: sobre las p empíricas en la familia de candidatos evaluados (D9 resuelto)
    p_emp_list = [c["p_emp_size_matched"] for c in candidate_pairs]
    q_emp_list = benjamini_hochberg(p_emp_list, total_tests=max(1, len(p_emp_list))) if p_emp_list else []

    # BH #2: guarda adicional a nivel de universo de pares del mismo periodo (sin redondear p a 0.0)
    p_hyp_list = [c["_p_hypergeom_raw"] for c in candidate_pairs]
    q_univ_list = (
        benjamini_hochberg(p_hyp_list, total_tests=max(len(p_hyp_list), total_period_pairs)) if p_hyp_list else []
    )

    for c, qe, qu in zip(candidate_pairs, q_emp_list, q_univ_list):
        c["q_bh_empirical_candidates"] = round(qe, 6)
        c["log10_q_bh_universe"] = _safe_log10(qu)
        c["significant_p04b"] = bool(qe <= ALPHA_EMP_FDR and qu <= ALPHA_UNIV_FDR and c["jaccard_sign"] >= min_j_sign)
        del c["_p_hypergeom_raw"]

    candidate_pairs.sort(
        key=lambda c: (
            c["q_bh_empirical_candidates"],
            c["log10_q_bh_universe"],
            -c["composite_similarity"],
            c["p_number_a"],
        )
    )
    sig_pairs = [c for c in candidate_pairs if c["significant_p04b"]]
    by_cat = dict(Counter(c["category"] for c in sig_pairs))

    return {
        "protocol": "P04b_Copias_Filtro_Jsign_y_BH_Empirico_v2_2",
        "params": {
            "min_entries": min_entries,
            "min_composite_sim": min_composite_sim,
            "min_j_sign": min_j_sign,
            "n_null_draws": n_null_draws,
            "alpha_emp_fdr": ALPHA_EMP_FDR,
            "alpha_univ_fdr": ALPHA_UNIV_FDR,
            "seed": seed,
        },
        "eligible_tablets": total_eligible,
        "total_same_period_pairs": total_period_pairs,
        "candidate_pairs_tested": len(candidate_pairs),
        "significant_pairs_count": len(sig_pairs),
        "significant_by_category": by_cat,
        "evidence_level": "bien_apoyado" if len(sig_pairs) >= 3 else ("apoyado" if sig_pairs else "negativa"),
        "passes_protocol": len(sig_pairs) > 0,
        "period_summaries": period_summaries,
        "significant_pairs": sig_pairs,
        "top_candidates": candidate_pairs[:30],
    }


def selftest():
    import io
    from src.atf_parser import parse_atf_stream

    # Par copia real (alta J_sign y J_num) + par falso positivo de listas 1(N01) (J_sign = 0)
    atf = """
&P990001 = Copy A
@obverse
1. 3(N14) 2(N01) , SZE~a GAL~a
2. 1(N34) 4(N14) , EN~a NUN~a
3. 2(N14) 5(N01) , KU~b2 SZIM~a
@reverse
1. 2(N34) 1(N01) , SZE~a

&P990002 = Copy B
@obverse
1. 3(N14) 2(N01) , SZE~a GAL~a
2. 1(N34) 4(N14) , EN~a NUN~a
3. 2(N14) 5(N01) , KU~b2 SZIM~a
@reverse
1. 2(N34) 1(N01) , SZE~a

&P990003 = List 1N01 A
@obverse
1. 1(N01) , ALPHA~a
2. 1(N01) , BETA~a
3. 1(N01) , GAMMA~a
4. 1(N01) , DELTA~a

&P990004 = List 1N01 B
@obverse
1. 1(N01) , EPSILON~a
2. 1(N01) , ZETA~a
3. 1(N01) , ETA~a
4. 1(N01) , THETA~a
"""
    tabs = list(parse_atf_stream(io.StringIO(atf)))
    for idx, t in enumerate(tabs):
        t.period = "Uruk III"
        t.genre = "Administrative"
    # Añadimos 12 tablillas de fondo distintas para que el pool sea realista
    for k in range(12):
        bg = list(parse_atf_stream(io.StringIO(
            f"&P9901{k:02d} = BG {k}\n@obverse\n"
            f"1. {k + 2}(N01) , BG{k}_A\n2. {k + 3}(N14) , BG{k}_B\n3. {k + 1}(N34) , BG{k}_C\n"
        )))[0]
        bg.period = "Uruk III"
        bg.genre = "Administrative"
        tabs.append(bg)

    res = run_p04b(tabs, n_null_draws=500, seed=123)
    sig_ids = {(p["p_number_a"], p["p_number_b"]) for p in res["significant_pairs"]}
    assert ("P990001", "P990002") in sig_ids, res
    assert ("P990003", "P990004") not in sig_ids, res
    for p in res["significant_pairs"]:
        assert p["p_emp_size_matched"] > 0.0
    print("p04b selftest OK: detected real copy, rejected 1(N01) false positive, no p=0.0")


def verify_lock():
    from src.protocol_lock import compute_sha256

    lock = json.loads((ROOT / "protocolos" / "SHA256SUMS_v2_2.json").read_text(encoding="utf-8"))
    proto_path = ROOT / "protocolos" / "protocolos_v2_2.json"
    assert compute_sha256(proto_path) == lock["sha256"], "v2.2 no congelado"
    proto = json.loads(proto_path.read_text(encoding="utf-8"))
    bad = [f for f, h in proto["code_sha256"].items() if compute_sha256(ROOT / f) != h]
    assert not bad, f"código v2.2 cambió tras el congelamiento: {bad}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if a.run:
        verify_lock()
        from run_pipeline import _load_parsed_tablets

        tablets = _load_parsed_tablets()
        res = run_p04b(tablets)
        (OUT / "p04b_resultados.json").write_text(
            json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(
            json.dumps(
                {
                    "significant_pairs_count": res["significant_pairs_count"],
                    "candidate_pairs_tested": res["candidate_pairs_tested"],
                    "significant_by_category": res["significant_by_category"],
                    "pairs": [
                        (p["p_number_a"], p["p_number_b"], p["jaccard_sign"], p["p_emp_size_matched"], p["q_bh_empirical_candidates"])
                        for p in res["significant_pairs"]
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
