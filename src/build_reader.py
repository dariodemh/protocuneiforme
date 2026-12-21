"""Exporta artefactos JSON ligeros en docs/data/ para el lector web serverless (v2.0)."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import DOCS_DATA_DIR, OUT_DIR, PROTO_DIR
from src.atf_parser import Tablet


def _load_protocol_lock_meta() -> dict[str, Any]:
    lock_file = PROTO_DIR / "SHA256SUMS.json"
    proto_file = PROTO_DIR / "protocolos_congelados.json"
    meta: dict[str, Any] = {}
    if lock_file.exists():
        meta.update(json.loads(lock_file.read_text(encoding="utf-8")))
    if proto_file.exists():
        pdata = json.loads(proto_file.read_text(encoding="utf-8"))
        meta["version"] = pdata.get("version", "")
        meta["corpus_snapshot_sha256"] = pdata.get("corpus_snapshot_sha256", "")
    for tag, lf in (("v2_1", "SHA256SUMS_v2_1.json"), ("v2_2", "SHA256SUMS_v2_2.json")):
        p = PROTO_DIR / lf
        if p.exists():
            meta[tag] = json.loads(p.read_text(encoding="utf-8"))
    return meta


def _load_v2_1_v2_2_summary() -> dict[str, Any]:
    root = PROTO_DIR.parent
    out: dict[str, Any] = {}
    p01b = load_json_if_exists(root / "analisis" / "07_p01b_l2b" / "resultados.json")
    if p01b:
        out["p01b_l2b"] = {
            "observed_l2b": p01b.get("observed_l2b"),
            "n_candidates": p01b.get("n_candidates"),
            "by_tier": p01b.get("by_tier"),
            "null_tables_mean": p01b.get("null_tables_mean"),
            "null_structural_mean": p01b.get("null_structural_mean"),
            "p_tables": p01b.get("p_tables"),
            "p_structural": p01b.get("p_structural"),
            "passes": p01b.get("passes"),
        }
    p07b = load_json_if_exists(root / "analisis" / "09_v2_2" / "p07b_resultados.json")
    if p07b:
        s_cls = p07b.get("classes", {}).get("S", {})
        se_cls = p07b.get("classes", {}).get("SE", {})
        out["p07b_metrology"] = {
            "s_solved": s_cls.get("solved", {}),
            "s_n_equations": s_cls.get("n_equations", 0),
            "s_n_units": s_cls.get("n_units", 0),
            "s_control_pass": s_cls.get("control", {}).get("pass"),
            "se_n_equations": se_cls.get("n_equations", 0),
            "se_solved": se_cls.get("solved", {}),
            "en_negative_control_pass": p07b.get("negative_control_EN", {}).get("pass"),
        }
    p04b = load_json_if_exists(root / "analisis" / "09_v2_2" / "p04b_resultados.json")
    if p04b:
        out["p04b_copies"] = {
            "significant_pairs_count": p04b.get("significant_pairs_count", 0),
            "candidate_pairs_tested": p04b.get("candidate_pairs_tested", 0),
            "significant_by_category": p04b.get("significant_by_category", {}),
            "evidence_level": p04b.get("evidence_level"),
            "significant_pairs": p04b.get("significant_pairs", []),
        }
    p02b = load_json_if_exists(root / "analisis" / "06_consolidacion_items" / "resultados.json")
    if p02b:
        out["p02b_items"] = {
            "estado": p02b.get("estado"),
            "n_pairs": p02b.get("n_pairs"),
            "kushim_detected_as_candidate": p02b.get("kushim_detected_as_candidate"),
        }
    p08 = load_json_if_exists(root / "analisis" / "04_prediccion_ciega" / "evaluacion.json")
    if p08:
        out["p08_pilot"] = p08.get("primario", {})
    p08b = load_json_if_exists(root / "analisis" / "09_v2_2" / "p08b_registro_ciego.json")
    if p08b:
        out["p08b_prereg"] = {
            "n_discrepancy": p08b.get("n_discrepancy", 0),
            "n_control": p08b.get("n_control", 0),
            "n_total": p08b.get("n_total", 0),
            "kappa_min": p08b.get("kappa_min", 0.6),
        }
    return out


# Auditoría P01 vigente para el lector de tablillas: la más reciente que exista. `outputs/` es v2.0, que daba como
# discrepancia cuentas que P01c y P01d resolvieron (D18, D20).
CURRENT_AUDIT = ("analisis/17_v2_5/p01e/arithmetic_audit.json", "analisis/14_v2_4/p01d/arithmetic_audit.json")


def current_audit(root: Path = PROTO_DIR.parent) -> dict[str, Any] | None:
    return next((d for rel in CURRENT_AUDIT if (d := load_json_if_exists(root / rel))), None)


def export_web_data(
    tablets: list[Tablet],
    audit_summary: dict[str, Any] | None = None,
    consolidation_summary: dict[str, Any] | None = None,
    network_summary: dict[str, Any] | None = None,
    copies_summary: dict[str, Any] | None = None,
    docs_data_dir: Path = DOCS_DATA_DIR,
    max_tablets_sample: int = 350,
) -> dict[str, Path]:
    """Genera corpus_summary.json, tablets_sample.json, chains.json y copies.json para docs/."""
    docs_data_dir.mkdir(parents=True, exist_ok=True)

    period_counts = Counter(t.period or "Unknown" for t in tablets)
    prov_counts = Counter(t.provenience or "Unknown" for t in tablets)
    genre_counts = Counter(t.genre or "Unspecified" for t in tablets)
    admin_count = sum(1 for t in tablets if t.is_administrative)

    a = audit_summary or {}
    c = consolidation_summary or {}
    n = network_summary or {}
    cp = copies_summary or {}

    summary_payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "protocol_lock": _load_protocol_lock_meta(),
        "total_tablets": len(tablets),
        "administrative_tablets": admin_count,
        "periods": dict(period_counts.most_common(12)),
        "proveniences": dict(prov_counts.most_common(12)),
        "genres": dict(genre_counts.most_common(10)),
        "p01_audit": {
            "evidence_level": a.get("evidence_level", "pendiente"),
            "auditable_complete": a.get("auditable_complete", 0),
            "auditable_tier_A": a.get("auditable_tier_A", 0),
            "exact_matches": a.get("exact_matches", 0),
            "exact_matches_tier_A": a.get("exact_matches_tier_A", 0),
            "intracase_exact": a.get("intracase_exact", 0),
            "intracase_auditable": a.get("intracase_auditable", 0),
            "total_nontrivial_equations": a.get("total_nontrivial_equations", 0),
            "informative_equations_p05": a.get("informative_equations_p05", 0),
            "discrepancies": a.get("discrepancies", 0),
            "intracase_discrepancies": a.get("intracase_discrepancies", 0),
            "observed_match_rate": a.get("observed_match_rate", 0.0),
            "null_mean_equations": a.get("null_mean_equations", 0.0),
            "null_max_equations": a.get("null_max_equations", 0),
            "null_mean_match_rate": a.get("null_mean_match_rate", 0.0),
            "p_value": a.get("p_value", 1.0),
            "passes_protocol": a.get("passes_protocol", False),
            "exact_by_structure": a.get("exact_by_structure", {}),
            "exact_by_system": a.get("exact_by_system", {}),
            "error_taxonomy": a.get("error_taxonomy", {}),
        },
        "p02_consolidation": {
            "evidence_level": c.get("evidence_level", "pendiente"),
            "total_compatible_tablet_pairs": c.get("total_compatible_tablet_pairs", 0),
            "total_observed_links": c.get("total_observed_links", 0),
            "total_multi_entry_pairs": c.get("total_multi_entry_pairs", 0),
            "significant_pairs_fdr": c.get("significant_pairs_fdr", 0),
            "global_summary": c.get("global_summary", {}),
            "passes_protocol": c.get("passes_protocol", False),
            "provenience_summary": c.get("provenience_summary", [])[:30],
        },
        "p03_networks": {
            "evidence_level": n.get("evidence_level", "pendiente"),
            "administrative_tablets": n.get("administrative_tablets", 0),
            "signs_evaluated": n.get("signs_evaluated", 0),
            "replicated_significant_signs": n.get("replicated_significant_signs", 0),
            "replicated_compound_signs": n.get("replicated_compound_signs", 0),
            "replicated_prenumeral_signs": n.get("replicated_prenumeral_signs", 0),
            "replicated_postnumeral_signs": n.get("replicated_postnumeral_signs", 0),
            "passes_protocol": n.get("passes_protocol", False),
            "top_positional_signs": n.get("replicated_signs_list", n.get("top_positional_signs", []))[:25],
            "top_pmi_pairs": n.get("top_pmi_pairs", [])[:25],
        },
        "p04_copies": {
            "evidence_level": cp.get("evidence_level", "pendiente"),
            "eligible_tablets_min_entries": cp.get("eligible_tablets_min_entries", 0),
            "total_same_period_pairs_tested": cp.get("total_same_period_pairs_tested", 0),
            "significant_pairs_fdr": cp.get("significant_pairs_fdr", 0),
            "significant_by_category": cp.get("significant_by_category", {}),
            "passes_protocol": cp.get("passes_protocol", False),
        },
        "v2_1_v2_2": _load_v2_1_v2_2_summary(),
        "metrology": web_metrology(),
    }

    reader_audit = current_audit() or a
    audit_index: dict[str, dict[str, Any]] = {}
    for rec in reader_audit.get("exact_records", []):
        audit_index[rec["p_number"]] = rec
    for rec in reader_audit.get("discrepancy_records", []):
        audit_index[rec["p_number"]] = rec

    ordered_tabs = sorted(
        tablets,
        key=lambda t: (
            0 if (t.p_number in audit_index and audit_index[t.p_number].get("damage_tier") == "A") else 1,
            0 if t.p_number in audit_index else 1,
            t.p_number,
        ),
    )[:max_tablets_sample]

    sample_payload = []
    for t in ordered_tabs:
        rec = audit_index.get(t.p_number)
        sample_payload.append(
            {
                "p_number": t.p_number,
                "designation": t.designation,
                "period": t.period,
                "provenience": t.provenience,
                "genre": t.genre,
                "cdli_url": t.cdli_url,
                "audit_status": rec["status"] if rec else "not_auditable",
                "damage_tier": rec.get("damage_tier", "") if rec else "",
                "structure": rec.get("structure", "") if rec else "",
                "primary_system": rec.get("primary_system", "") if rec else "",
                "error_category": rec.get("error_category", "") if rec else "",
                "obverse_sum": rec.get("obverse_sum", "") if rec else "",
                "reverse_sum": rec.get("reverse_sum", "") if rec else "",
                "diff": rec.get("diff", "") if rec else "",
                "obverse": [
                    {"line_id": e.line_id, "raw_text": e.raw_text, "signs": e.signs, "numerals": e.numerals}
                    for e in t.obverse_entries[:25]
                ],
                "reverse": [
                    {"line_id": e.line_id, "raw_text": e.raw_text, "signs": e.signs, "numerals": e.numerals}
                    for e in t.reverse_entries[:25]
                ],
            }
        )

    chains_payload = c.get("chains", [])[:200]
    copies_payload = cp.get("significant_pairs", cp.get("top_candidate_pairs", []))[:200]

    p_summary = docs_data_dir / "corpus_summary.json"
    p_sample = docs_data_dir / "tablets_sample.json"
    p_chains = docs_data_dir / "chains.json"
    p_copies = docs_data_dir / "copies.json"

    p_summary.write_text(json.dumps(summary_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    p_sample.write_text(json.dumps(sample_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    p_chains.write_text(json.dumps(chains_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    p_copies.write_text(json.dumps(copies_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {"summary": p_summary, "sample": p_sample, "chains": p_chains, "copies": p_copies}


def web_metrology() -> dict[str, dict[str, list[int]]]:
    """Tablas del conversor web, generadas de las del código (ŠE con las fracciones publicadas, v2.4) para que no diverjan."""
    from src.metrology import METROLOGY_SYSTEMS
    from src.p01d import se_table_v24

    tables = {k: METROLOGY_SYSTEMS[k] for k in ("S", "B", "GAN2", "S'")}
    return {k: {s: [v.numerator, v.denominator] for s, v in t.items()} for k, t in {"SE": se_table_v24(), **tables}.items()}


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def rebuild_web_from_outputs(tablets: list[Tablet], out_dir: Path = OUT_DIR) -> dict[str, Path]:
    """Reconstruye docs/data/ leyendo los JSON ya generados en outputs/."""
    return export_web_data(
        tablets=tablets,
        audit_summary=load_json_if_exists(out_dir / "arithmetic_audit.json"),
        consolidation_summary=load_json_if_exists(out_dir / "consolidation_chains.json"),
        network_summary=load_json_if_exists(out_dir / "sign_networks.json"),
        copies_summary=load_json_if_exists(out_dir / "copies_audit.json"),
    )
