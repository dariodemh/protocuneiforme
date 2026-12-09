"""Orquestador principal reanudable del pipeline de auditoría proto-cuneiforme (v2.0)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from config import OUT_DIR, PROTO_DIR, RAW_DIR
from src.arithmetic_audit import run_arithmetic_audit
from src.atf_parser import CaseEntry, Tablet, parse_atf_file
from src.build_reader import export_web_data, load_json_if_exists
from src.cdli_ingest import clone_or_pull_cdli, discover_atf_files, load_cdli_catalogue
from src.consolidation import run_consolidation_audit
from src.copies_audit import run_copies_audit
from src.protocol_lock import DEFAULT_HASH_FILE, freeze_protocols, verify_protocols
from src.sign_networks import run_sign_network_analysis
from src.state import is_step_done, mark_step_done, reset_state

PARSED_CACHE = OUT_DIR / "parsed_tablets.json"


def _save_parsed_tablets(tablets: list[Tablet], path: Path = PARSED_CACHE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [t.to_dict() for t in tablets]
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _load_parsed_tablets(path: Path = PARSED_CACHE) -> list[Tablet]:
    if not path.exists():
        raise FileNotFoundError(
            f"No existe {path}. Ejecuta primero `python run_pipeline.py --step parse`."
        )
    raw = json.loads(path.read_text(encoding="utf-8"))
    tablets: list[Tablet] = []
    for item in raw:
        entries = [CaseEntry(**e) for e in item.get("entries", [])]
        tablets.append(
            Tablet(
                p_number=item["p_number"],
                designation=item.get("designation", ""),
                period=item.get("period", "Unknown"),
                provenience=item.get("provenience", "Unknown"),
                genre=item.get("genre", ""),
                subgenre=item.get("subgenre", ""),
                excavation_no=item.get("excavation_no", ""),
                findspot_square=item.get("findspot_square", ""),
                cdli_url=item.get("cdli_url", ""),
                entries=entries,
                surface_lacunae=item.get("surface_lacunae", {}),
                has_composite_links=item.get("has_composite_links", False),
            )
        )
    return tablets


def step_fetch() -> None:
    print("[1/7] Descargando / actualizando corpus oficial del CDLI en data/raw/...")
    paths = clone_or_pull_cdli(RAW_DIR)
    mark_step_done("fetch", {"paths": {k: str(v) for k, v in paths.items()}})
    print("      Listo:", paths)


def step_parse() -> list[Tablet]:
    print("[2/7] Cargando catálogo CDLI y parseando transliteraciones ATF v2.0 (Uruk V/IV/III)...")
    catalogue = load_cdli_catalogue(RAW_DIR)
    atf_files = discover_atf_files(RAW_DIR)
    if not atf_files:
        raise FileNotFoundError(
            "No se encontraron archivos .atf en data/raw/. Ejecuta `--step fetch` o coloca tus .atf en data/raw/."
        )

    allowed = set(catalogue.keys()) if catalogue else None
    all_tablets: list[Tablet] = []
    seen: set[str] = set()
    for atf in atf_files:
        parsed = parse_atf_file(atf, catalogue=catalogue, allowed_p_numbers=allowed)
        for tab in parsed:
            if tab.p_number not in seen:
                seen.add(tab.p_number)
                all_tablets.append(tab)

    _save_parsed_tablets(all_tablets)
    n_admin = sum(1 for t in all_tablets if t.is_administrative)
    n_lines = sum(len(t.entries) for t in all_tablets)
    mark_step_done(
        "parse",
        {
            "tablets_parsed": len(all_tablets),
            "administrative_tablets": n_admin,
            "total_lines": n_lines,
            "atf_files": len(atf_files),
        },
    )
    print(f"      Tablillas parseadas: {len(all_tablets)} (administrativas: {n_admin}, líneas: {n_lines})")
    return all_tablets


def step_audit(tablets: list[Tablet]) -> dict[str, Any]:
    print("[3/7] Ejecutando Protocolo P01 v2.0 (Auditoría Aritmética L1/L1c/L2/L3 + intra-caso + nulo de especificidad)...")
    res = run_arithmetic_audit(tablets)
    mark_step_done(
        "audit",
        {
            "evidence_level": res["evidence_level"],
            "auditable_complete": res["auditable_complete"],
            "exact_matches": res["exact_matches"],
            "intracase_exact": res["intracase_exact"],
            "total_nontrivial_equations": res["total_nontrivial_equations"],
            "discrepancies": res["discrepancies"],
            "intracase_discrepancies": res["intracase_discrepancies"],
            "p_value": res["p_value"],
            "passes_protocol": res["passes_protocol"],
        },
    )
    print(
        f"      Tablillas auditables: {res['auditable_complete']} (exactas: {res['exact_matches']}, disc: {res['discrepancies']}) | "
        f"Intra-caso exactas: {res['intracase_exact']}/{res['intracase_auditable']} | "
        f"Ecuaciones no triviales: {res['total_nontrivial_equations']} vs nulo {res['null_mean_equations']} (p={res['p_value']})"
    )
    return res


def step_consolidation(tablets: list[Tablet]) -> dict[str, Any]:
    print("[4/7] Ejecutando Protocolo P02 v2.0 (Consolidación multi-sistema + permutación + FDR a nivel de par)...")
    res = run_consolidation_audit(tablets)
    gs = res["global_summary"]
    mark_step_done(
        "consolidation",
        {
            "evidence_level": res["evidence_level"],
            "compatible_pairs": res["total_compatible_tablet_pairs"],
            "total_links": res["total_observed_links"],
            "multi_entry_pairs": res["total_multi_entry_pairs"],
            "significant_pairs_fdr": res["significant_pairs_fdr"],
            "global_p_score": gs["p_value_score"],
            "passes_protocol": res["passes_protocol"],
        },
    )
    print(
        f"      Enlaces (>=10): {res['total_observed_links']} (nulo {gs['null_mean_links']}) | "
        f"Score: {gs['observed_weighted_score']} vs nulo {gs['null_mean_weighted_score']} (p={gs['p_value_score']}) | "
        f"Pares FDR<0.05: {res['significant_pairs_fdr']} | Pasa P02: {res['passes_protocol']} ({res['evidence_level']})"
    )
    return res


def step_networks(tablets: list[Tablet]) -> dict[str, Any]:
    print("[5/7] Ejecutando Protocolo P03 v2.0 (Asimetría posicional administrativa + compuestos + Fisher PMI + split 80/20)...")
    res = run_sign_network_analysis(tablets)
    mark_step_done(
        "networks",
        {
            "evidence_level": res["evidence_level"],
            "admin_tablets": res["administrative_tablets"],
            "replicated_signs": res["replicated_significant_signs"],
            "replicated_compounds": res["replicated_compound_signs"],
            "passes_protocol": res["passes_protocol"],
        },
    )
    print(
        f"      Administrativas: {res['administrative_tablets']} | "
        f"Signos replicados (|z|>3, FDR<0.05, held-out): {res['replicated_significant_signs']} "
        f"(compuestos: {res['replicated_compound_signs']}) | Pasa P03: {res['passes_protocol']}"
    )
    return res


def step_copies(tablets: list[Tablet]) -> dict[str, Any]:
    print("[6/7] Ejecutando Protocolo P04 v2.0 (Copias, borradores paralelos y duplicados de catálogo)...")
    res = run_copies_audit(tablets)
    mark_step_done(
        "copies",
        {
            "evidence_level": res["evidence_level"],
            "eligible_tablets": res["eligible_tablets_min_entries"],
            "significant_pairs_fdr": res["significant_pairs_fdr"],
            "by_category": res["significant_by_category"],
            "passes_protocol": res["passes_protocol"],
        },
    )
    print(
        f"      Elegibles (>=3 líneas): {res['eligible_tablets_min_entries']} | "
        f"Candidatos: {res['candidate_pairs_above_threshold']} | "
        f"Pares FDR<0.05: {res['significant_pairs_fdr']} ({res['significant_by_category']})"
    )
    return res


def step_web(
    tablets: list[Tablet],
    audit_res: dict[str, Any] | None = None,
    cons_res: dict[str, Any] | None = None,
    net_res: dict[str, Any] | None = None,
    copies_res: dict[str, Any] | None = None,
) -> None:
    print("[7/7] Generando JSONs ligeros para el lector web serverless en docs/data/...")
    audit_res = audit_res or load_json_if_exists(OUT_DIR / "arithmetic_audit.json")
    cons_res = cons_res or load_json_if_exists(OUT_DIR / "consolidation_chains.json")
    net_res = net_res or load_json_if_exists(OUT_DIR / "sign_networks.json")
    copies_res = copies_res or load_json_if_exists(OUT_DIR / "copies_audit.json")
    exported = export_web_data(tablets, audit_res, cons_res, net_res, copies_res)
    mark_step_done("web", {k: str(v) for k, v in exported.items()})
    print("      Exportado:", list(exported.keys()))


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline maestro v2.0 de auditoría proto-cuneiforme.")
    parser.add_argument(
        "--step",
        choices=["all", "fetch", "parse", "audit", "consolidation", "networks", "copies", "web"],
        default="all",
        help="Paso específico o 'all' para correr todo el pipeline.",
    )
    parser.add_argument("--reset", action="store_true", help="Reinicia pipeline_state.json antes de correr.")
    parser.add_argument("--force", action="store_true", help="Re-ejecuta pasos aunque ya estén en el checkpoint.")
    parser.add_argument("--skip-lock-check", action="store_true", help="Omite la verificación SHA-256 de protocolos.")
    args = parser.parse_args()

    if args.reset:
        reset_state()

    if not args.skip_lock_check:
        if not DEFAULT_HASH_FILE.exists():
            print("[AVISO] No existe protocolos/SHA256SUMS.json; congelando por primera vez...")
            freeze_protocols()
        ok, msg = verify_protocols()
        if not ok:
            raise SystemExit(
                f"[ERROR DE INTEGRIDAD] {msg}\n"
                "No se re-congela automáticamente para proteger la disciplina de protocolos. "
                "Si estás creando una nueva versión documentada, ejecuta `python -m src.protocol_lock freeze`."
            )
        print(f"[LOCK] {msg}")

    all_steps = ["fetch", "parse", "audit", "consolidation", "networks", "copies", "web"]
    steps = all_steps if args.step == "all" else [args.step]
    tablets: list[Tablet] | None = None
    audit_res = cons_res = net_res = copies_res = None

    for st in steps:
        if not args.force and is_step_done(st) and args.step == "all":
            print(f"[SKIP] Paso '{st}' ya completado en pipeline_state.json (usa --force para repetir).")
            continue

        if st == "fetch":
            step_fetch()
        elif st == "parse":
            tablets = step_parse()
        elif st == "audit":
            tablets = tablets or _load_parsed_tablets()
            audit_res = step_audit(tablets)
        elif st == "consolidation":
            tablets = tablets or _load_parsed_tablets()
            cons_res = step_consolidation(tablets)
        elif st == "networks":
            tablets = tablets or _load_parsed_tablets()
            net_res = step_networks(tablets)
        elif st == "copies":
            tablets = tablets or _load_parsed_tablets()
            copies_res = step_copies(tablets)
        elif st == "web":
            tablets = tablets or _load_parsed_tablets()
            step_web(tablets, audit_res, cons_res, net_res, copies_res)

    print("Pipeline finalizado correctamente.")


if __name__ == "__main__":
    main()
