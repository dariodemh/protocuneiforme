"""Ronda 3 (Exploratorio GPU — RTX 5060 CUDA): Escaneo exhaustivo 6,642 x 6,642 de similitud archivística.

Objetivo:
  Aprovechar la GPU RTX 5060 (PyTorch CUDA) para calcular sin truncamiento la matriz completa de
  similitud coseno TF-IDF sobre los 22,054,761 pares de tablillas administrativas (signos + compuestos
  + firmas numéricas), descubriendo clústeres de archivo completos (como el lote W 20274 o Jemdet Nasr)
  y verificando si el umbral >=3 líneas de P04 v2.0 dejó fuera copias o fragmentos emparentados.

  NOTA DE DISCIPLINA: Este script es un análisis exploratorio separado (`analisis/03_gpu_escala/`) y NO
  modifica ningún artefacto del protocolo congelado v2.0 (`protocolos/` ni `outputs/`).
"""

from __future__ import annotations

import json
import math
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch

from config import RAW_DIR
from src.atf_parser import parse_atf_file
from src.cdli_ingest import load_cdli_catalogue
from src.metrology import normalize_numeral_sign

OUT_DIR = Path("analisis/03_gpu_escala")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    t0 = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[GPU] Dispositivo activo: {device}" + (f" ({torch.cuda.get_device_name(0)})" if device.type == "cuda" else ""))

    cat = load_cdli_catalogue(RAW_DIR)
    all_tabs = parse_atf_file(RAW_DIR / "cdli_api" / "cdli_uruk_raw.atf", catalogue=cat)
    admin = [t for t in all_tabs if t.is_administrative]
    n_docs = len(admin)
    print(f"[DATA] Tablillas administrativas: {n_docs} ({n_docs * (n_docs - 1) // 2:,} pares posibles)")

    # Construir vocabulario de rasgos por tablilla:
    #   S:<signo> (incluye compuestos |...|) y N:<qty>(<sign>) para líneas sin daño duro
    doc_feats: list[Counter[str]] = []
    df: Counter[str] = Counter()
    doc_n_signs: list[int] = []
    doc_n_nums: list[int] = []

    for tab in admin:
        c: Counter[str] = Counter()
        n_s = 0
        n_n = 0
        for e in tab.entries:
            for s in e.signs:
                if s in {"X", "x", "..."}:
                    continue
                c[f"S:{s}"] += 1
                n_s += 1
            if e.numerals and e.numeral_damage != "hard":
                n_sig = "+".join(
                    f"{int(n['count'])}({normalize_numeral_sign(str(n['sign']))[0]})"
                    for n in e.numerals
                )
                c[f"N:{n_sig}"] += 1
                n_n += 1
        doc_feats.append(c)
        doc_n_signs.append(n_s)
        doc_n_nums.append(n_n)
        for k in c.keys():
            df[k] += 1

    # Retener rasgos con df >= 2 (rasgos únicos no pueden contribuir a similitud entre pares)
    vocab = sorted(k for k, cnt in df.items() if cnt >= 2)
    v_idx = {k: i for i, k in enumerate(vocab)}
    n_vocab = len(vocab)
    print(f"[FEAT] Vocabulario compartido (df>=2): {n_vocab:,} rasgos")

    # Construir matriz TF-IDF L2-normalizada separada en: (a) signos+numerales combinados, (b) solo signos
    idf = np.array([math.log((1.0 + n_docs) / (1.0 + df[k])) + 1.0 for k in vocab], dtype=np.float32)

    X_comb = np.zeros((n_docs, n_vocab), dtype=np.float32)
    X_sign = np.zeros((n_docs, n_vocab), dtype=np.float32)
    sign_mask = np.array([k.startswith("S:") for k in vocab], dtype=bool)

    for i, c in enumerate(doc_feats):
        for k, tf in c.items():
            j = v_idx.get(k)
            if j is None:
                continue
            w = (1.0 + math.log(tf)) * idf[j]
            X_comb[i, j] = w
            if sign_mask[j]:
                X_sign[i, j] = w

    def _l2_norm(mat: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return mat / norms

    X_comb = _l2_norm(X_comb)
    X_sign = _l2_norm(X_sign)

    # Multiplicación completa en RTX 5060 CUDA: (6642 x V) @ (V x 6642) = 22.05M pares exactos
    t_gpu0 = time.perf_counter()
    with torch.no_grad():
        tc = torch.from_numpy(X_comb).to(device)
        ts = torch.from_numpy(X_sign).to(device)
        sim_comb = torch.matmul(tc, tc.T)
        sim_sign = torch.matmul(ts, ts.T)

        # Enmascarar diagonal y triángulo inferior
        tri_mask = torch.triu(torch.ones((n_docs, n_docs), dtype=torch.bool, device=device), diagonal=1)
        # Requerir al menos 4 signos totales en ambas tablillas para evitar trivialidades de 1–2 signos
        ok_len = torch.tensor([ns >= 4 for ns in doc_n_signs], dtype=torch.bool, device=device)
        valid_mask = tri_mask & ok_len.unsqueeze(1) & ok_len.unsqueeze(0)

        # Extraer pares de altísima similitud (cos_comb >= 0.72 y cos_sign >= 0.65)
        high_mask = valid_mask & (sim_comb >= 0.72) & (sim_sign >= 0.65)
        idx_i, idx_j = torch.where(high_mask)
        vals_c = sim_comb[idx_i, idx_j].cpu().numpy()
        vals_s = sim_sign[idx_i, idx_j].cpu().numpy()
        idx_i_np = idx_i.cpu().numpy()
        idx_j_np = idx_j.cpu().numpy()

        # También encontrar el vecindario completo del lote W 20274 (alrededor de P003531, P003587, P003504)
        p_to_idx = {t.p_number: i for i, t in enumerate(admin)}
        seed_ps = ["P003531", "P003587", "P003504"]
        w20274_neighbors: dict[str, list[dict]] = {}
        for sp in seed_ps:
            if sp not in p_to_idx:
                continue
            si = p_to_idx[sp]
            row_s = sim_sign[si].cpu().numpy()
            row_c = sim_comb[si].cpu().numpy()
            top_idx = np.argsort(-row_s)[:15]
            nbrs = []
            for ni in top_idx:
                if ni == si:
                    continue
                t_n = admin[int(ni)]
                nbrs.append(
                    {
                        "p_number": t_n.p_number,
                        "designation": t_n.designation,
                        "excavation_no": t_n.excavation_no,
                        "findspot_square": t_n.findspot_square,
                        "provenience": t_n.provenience,
                        "cos_sign": round(float(row_s[ni]), 4),
                        "cos_comb": round(float(row_c[ni]), 4),
                        "n_entries": len(t_n.entries),
                    }
                )
            w20274_neighbors[sp] = nbrs

        # 10,000 permutaciones nulas en GPU sobre P02 (sensibilidad / potencia) o estadística de distribución nula de similitud
        # Muestrear 200,000 pares aleatorios válidos para cuantiles de fondo de cos_comb y cos_sign
        rng = np.random.default_rng(20261208)
        eligible_idx = np.where(np.array(doc_n_signs) >= 4)[0]
        r_a = rng.choice(eligible_idx, size=200000, replace=True)
        r_b = rng.choice(eligible_idx, size=200000, replace=True)
        neq = r_a != r_b
        r_a, r_b = r_a[neq], r_b[neq]
        bg_c = sim_comb[torch.from_numpy(r_a).to(device), torch.from_numpy(r_b).to(device)].cpu().numpy()
        bg_s = sim_sign[torch.from_numpy(r_a).to(device), torch.from_numpy(r_b).to(device)].cpu().numpy()

    if device.type == "cuda":
        torch.cuda.synchronize()
    gpu_sec = time.perf_counter() - t_gpu0
    print(f"[GPU] Matriz exacta 6642x6642 (22.05M pares) + vecindarios completados en {gpu_sec:.3f}s")

    # Ordenar pares de alta similitud
    order = np.argsort(-vals_c)
    high_pairs = []
    same_prov_count = 0
    same_exc_prefix = 0
    adj: dict[str, set[str]] = defaultdict(set)

    for pos in order:
        i = int(idx_i_np[pos])
        j = int(idx_j_np[pos])
        ta, tb = admin[i], admin[j]
        same_p = (ta.provenience == tb.provenience) and ("uncertain" not in (ta.provenience or "").lower())
        if same_p:
            same_prov_count += 1
        exc_a = (ta.excavation_no or "").split(",")[0].strip()
        exc_b = (tb.excavation_no or "").split(",")[0].strip()
        if exc_a and exc_a == exc_b:
            same_exc_prefix += 1
        adj[ta.p_number].add(tb.p_number)
        adj[tb.p_number].add(ta.p_number)
        high_pairs.append(
            {
                "p_a": ta.p_number,
                "desig_a": ta.designation,
                "prov_a": ta.provenience,
                "exc_a": ta.excavation_no,
                "p_b": tb.p_number,
                "desig_b": tb.designation,
                "prov_b": tb.provenience,
                "exc_b": tb.excavation_no,
                "period_a": ta.period,
                "period_b": tb.period,
                "n_signs_a": doc_n_signs[i],
                "n_signs_b": doc_n_signs[j],
                "cos_comb": round(float(vals_c[pos]), 4),
                "cos_sign": round(float(vals_s[pos]), 4),
            }
        )

    # Componentes conexas (clústeres archivísticos)
    visited: set[str] = set()
    clusters: list[list[str]] = []
    for node in adj:
        if node in visited:
            continue
        comp: list[str] = []
        stack = [node]
        visited.add(node)
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in adj[u]:
                if v not in visited:
                    visited.add(v)
                    stack.append(v)
        clusters.append(sorted(comp))
    clusters.sort(key=lambda c: (-len(c), c[0]))

    by_p = {t.p_number: t for t in admin}
    top_clusters = [
        {
            "size": len(cl),
            "members": [
                {
                    "p_number": p,
                    "designation": by_p[p].designation,
                    "provenience": by_p[p].provenience,
                    "excavation_no": by_p[p].excavation_no,
                    "period": by_p[p].period,
                }
                for p in cl
            ],
        }
        for cl in clusters[:20]
    ]

    summary = {
        "device": str(device),
        "gpu_name": torch.cuda.get_device_name(0) if device.type == "cuda" else "cpu",
        "gpu_elapsed_sec": round(gpu_sec, 4),
        "total_elapsed_sec": round(time.perf_counter() - t0, 4),
        "admin_tablets": n_docs,
        "total_pairs_evaluated": n_docs * (n_docs - 1) // 2,
        "eligible_tablets_min4_signs": int(len(eligible_idx)),
        "background_quantiles_cos_comb": {
            "p50": round(float(np.quantile(bg_c, 0.50)), 4),
            "p99": round(float(np.quantile(bg_c, 0.99)), 4),
            "p999": round(float(np.quantile(bg_c, 0.999)), 4),
            "p9999": round(float(np.quantile(bg_c, 0.9999)), 4),
            "max_200k": round(float(np.max(bg_c)), 4),
        },
        "threshold": {"cos_comb_min": 0.72, "cos_sign_min": 0.65, "min_signs_each": 4},
        "high_similarity_pairs_count": len(high_pairs),
        "high_pairs_same_known_provenience": same_prov_count,
        "high_pairs_same_excavation_lot": same_exc_prefix,
        "connected_clusters_count": len(clusters),
        "top_clusters": top_clusters,
        "w20274_neighborhoods": w20274_neighbors,
        "top_50_pairs": high_pairs[:50],
    }

    out_path = OUT_DIR / "resultados_gpu_pares.json"
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[OUT] Guardado en {out_path}")
    print(f"      Pares alta similitud (cos_comb>=0.72, cos_sign>=0.65): {len(high_pairs)} | Clústeres: {len(clusters)}")
    print(f"      Cuantiles fondo (200k pares): {summary['background_quantiles_cos_comb']}")
    print("      Top 10 pares GPU:")
    for hp in high_pairs[:10]:
        print(f"        {hp['p_a']} ({hp['desig_a']}) <-> {hp['p_b']} ({hp['desig_b']}) | cosC={hp['cos_comb']} cosS={hp['cos_sign']} | {hp['prov_a']} / {hp['exc_a']} vs {hp['exc_b']}")
    print("      Top 5 clústeres:")
    for cl in top_clusters[:5]:
        m_str = ", ".join(f"{m['p_number']}({m['designation']})" for m in cl["members"][:6])
        print(f"        size={cl['size']}: {m_str}" + ("..." if cl["size"] > 6 else ""))


if __name__ == "__main__":
    main()
