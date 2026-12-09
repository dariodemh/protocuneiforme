"""Exporta artefactos JSON ligeros en docs/data/ para el lector web serverless."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import DOCS_DATA_DIR, OUT_DIR
from src.atf_parser import Tablet


def export_web_data(
    tablets: list[Tablet],
    audit_summary: dict[str, Any] | None = None,
    consolidation_summary: dict[str, Any] | None = None,
    network_summary: dict[str, Any] | None = None,
    docs_data_dir: Path = DOCS_DATA_DIR,
    max_tablets_sample: int = 300,
) -> dict[str, Path]:
    """Genera corpus_summary.json, tablets_sample.json y chains.json listos para Hostinger."""
    docs_data_dir.mkdir(parents=True, exist_ok=True)

    period_counts = Counter(t.period or "Unknown" for t in tablets)
    prov_counts = Counter(t.provenience or "Unknown" for t in tablets)

    summary_payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_tablets": len(tablets),
        "periods": dict(period_counts.most_common(12)),
        "proveniences": dict(prov_counts.most_common(12)),
        "p01_audit": {
            "auditable_complete": (audit_summary or {}).get("auditable_complete", 0),
            "exact_matches": (audit_summary or {}).get("exact_matches", 0),
            "discrepancies": (audit_summary or {}).get("discrepancies", 0),
            "observed_match_rate": (audit_summary or {}).get("observed_match_rate", 0.0),
            "null_mean_match_rate": (audit_summary or {}).get("null_mean_match_rate", 0.0),
            "p_value": (audit_summary or {}).get("p_value", 1.0),
            "passes_protocol": (audit_summary or {}).get("passes_protocol", False),
        },
        "p02_consolidation": {
            "total_observed_links": (consolidation_summary or {}).get("total_observed_links", 0),
            "passes_protocol": (consolidation_summary or {}).get("passes_protocol", False),
            "provenience_summary": (consolidation_summary or {}).get("provenience_summary", []),
        },
        "p03_networks": {
            "signs_evaluated": (network_summary or {}).get("signs_evaluated", 0),
            "replicated_significant_signs": (network_summary or {}).get("replicated_significant_signs", 0),
            "passes_protocol": (network_summary or {}).get("passes_protocol", False),
            "top_positional_signs": (network_summary or {}).get("top_positional_signs", [])[:15],
        },
    }

    audit_index = {}
    for rec in (audit_summary or {}).get("exact_records", []):
        audit_index[rec["p_number"]] = rec
    for rec in (audit_summary or {}).get("discrepancy_records", []):
        audit_index[rec["p_number"]] = rec

    # Priorizar tablillas auditables en la muestra web
    ordered_tabs = sorted(
        tablets,
        key=lambda t: (0 if t.p_number in audit_index else 1, t.p_number),
    )[:max_tablets_sample]

    sample_payload = []
    for t in ordered_tabs:
        a = audit_index.get(t.p_number)
        sample_payload.append(
            {
                "p_number": t.p_number,
                "designation": t.designation,
                "period": t.period,
                "provenience": t.provenience,
                "cdli_url": t.cdli_url,
                "audit_status": a["status"] if a else "not_auditable",
                "primary_system": a.get("primary_system", "") if a else "",
                "obverse_sum": a.get("obverse_sum", "") if a else "",
                "reverse_sum": a.get("reverse_sum", "") if a else "",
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

    chains_payload = (consolidation_summary or {}).get("chains", [])[:200]

    p_summary = docs_data_dir / "corpus_summary.json"
    p_sample = docs_data_dir / "tablets_sample.json"
    p_chains = docs_data_dir / "chains.json"

    p_summary.write_text(json.dumps(summary_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    p_sample.write_text(json.dumps(sample_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    p_chains.write_text(json.dumps(chains_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {"summary": p_summary, "sample": p_sample, "chains": p_chains}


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
    )
