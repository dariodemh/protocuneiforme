"""Orquestador principal reanudable del pipeline de auditoría proto-cuneiforme."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from config import OUT_DIR, RAW_DIR
from src.arithmetic_audit import run_arithmetic_audit
from src.atf_parser import CaseEntry, Tablet, parse_atf_file
from src.build_reader import export_web_data, load_json_if_exists
from src.cdli_ingest import clone_or_pull_cdli, discover_atf_files, load_cdli_catalogue
from src.consolidation import run_consolidation_audit
from src.protocol_lock import freeze_protocols, verify_protocols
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
    print("[1/6] Descargando / actualizando repositorios oficiales del CDLI en data/raw/...")
    paths = clone_or_pull_cdli(RAW_DIR)
    mark_step_done("fetch", {"paths": {k: str(v) for k, v in paths.items()}})
    print("      Listo:", paths)


def step_parse() -> list[Tablet]:
    print("[2/6] Cargando catálogo CDLI y parseando transliteraciones ATF (Uruk IV/III/V)...")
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
    mark_step_done("parse", {"tablets_parsed": len(all_tablets), "atf_files": len(atf_files)})
    print(f"      Tablillas proto-cuneiformes parseadas: {len(all_tablets)}")
    return all_tablets


def step_audit(tablets: list[Tablet]) -> dict[str, Any]:
    print("[3/6] Ejecutando Protocolo P01 (Auditoría Aritmética Interna + modelo nulo)...")
    res = run_arithmetic_audit(tablets)
    mark_step_done(
        "audit",
        {
            "auditable": res["auditable_complete"],
            "exact_matches": res["exact_matches"],
            "discrepancies": res["discrepancies"],
            "p_value": res["p_value"],
        },
    )
    print(
        f"      Auditables: {res['auditable_complete']} | Exactas: {res['exact_matches']} "
        f"| Discrepancias: {res['discrepancies']} | p={res['p_value']}"
    )
    return res


def step_consolidation(tablets: list[Tablet]) -> dict[str, Any]:
    print("[4/6] Ejecutando Protocolo P02 (Cadenas de Consolidación + permutación + FDR)...")
    res = run_consolidation_audit(tablets)
    mark_step_done(
        "consolidation",
        {"total_links": res["total_observed_links"], "passes_protocol": res["passes_protocol"]},
    )
    print(f"      Enlaces observados (>=10): {res['total_observed_links']} | Pasa FDR: {res['passes_protocol']}")
    return res


def step_networks(tablets: list[Tablet]) -> dict[str, Any]:
    print("[5/6] Ejecutando Protocolo P03 (Asimetría posicional + PMI + split 80/20)...")
    res = run_sign_network_analysis(tablets)
    mark_step_done(
        "networks",
        {"replicated_signs": res["replicated_significant_signs"], "passes_protocol": res["passes_protocol"]},
    )
    print(f"      Signos replicados (z>3, held-out): {res['replicated_significant_signs']}")
    return res


def step_web(
    tablets: list[Tablet],
    audit_res: dict[str, Any] | None = None,
    cons_res: dict[str, Any] | None = None,
    net_res: dict[str, Any] | None = None,
) -> None:
    print("[6/6] Generando JSONs ligeros para el lector web serverless en docs/data/...")
    audit_res = audit_res or load_json_if_exists(OUT_DIR / "arithmetic_audit.json")
    cons_res = cons_res or load_json_if_exists(OUT_DIR / "consolidation_chains.json")
    net_res = net_res or load_json_if_exists(OUT_DIR / "sign_networks.json")
    exported = export_web_data(tablets, audit_res, cons_res, net_res)
    mark_step_done("web", {k: str(v) for k, v in exported.items()})
    print("      Exportado:", list(exported.keys()))


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline maestro de auditoría proto-cuneiforme.")
    parser.add_argument(
        "--step",
        choices=["all", "fetch", "parse", "audit", "consolidation", "networks", "web"],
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
        ok, msg = verify_protocols()
        if not ok:
            print(f"[AVISO] {msg}")
            print("        Congelando protocolos automáticamente por primera vez...")
            freeze_protocols()
            ok, msg = verify_protocols()
            if not ok:
                raise SystemExit(f"Error verificando protocolos: {msg}")
        print(f"[LOCK] {msg}")

    steps = ["fetch", "parse", "audit", "consolidation", "networks", "web"] if args.step == "all" else [args.step]
    tablets: list[Tablet] | None = None
    audit_res = cons_res = net_res = None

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
        elif st == "web":
            tablets = tablets or _load_parsed_tablets()
            step_web(tablets, audit_res, cons_res, net_res)

    print("Pipeline finalizado correctamente.")


if __name__ == "__main__":
    main()
