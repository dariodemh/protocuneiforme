"""Congelado y verificación criptográfica (SHA-256) de protocolos pre-registrados."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import PROTO_DIR

DEFAULT_PROTOCOL_FILE = PROTO_DIR / "protocolos_congelados.json"
DEFAULT_HASH_FILE = PROTO_DIR / "SHA256SUMS.json"


def compute_sha256(file_path: Path) -> str:
    """Calcula el digest SHA-256 hexadecimal de un archivo."""
    h = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def freeze_protocols(
    protocol_file: Path = DEFAULT_PROTOCOL_FILE,
    hash_file: Path = DEFAULT_HASH_FILE,
) -> dict[str, Any]:
    """Congela el archivo de protocolos registrando su SHA-256 y timestamp UTC."""
    if not protocol_file.exists():
        raise FileNotFoundError(f"No se encontró el archivo de protocolos: {protocol_file}")
    digest = compute_sha256(protocol_file)
    record = {
        "file": protocol_file.name,
        "sha256": digest,
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    hash_file.parent.mkdir(parents=True, exist_ok=True)
    hash_file.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return record


def verify_protocols(
    protocol_file: Path = DEFAULT_PROTOCOL_FILE,
    hash_file: Path = DEFAULT_HASH_FILE,
) -> tuple[bool, str]:
    """Verifica que los protocolos actuales coincidan exactamente con el SHA-256 congelado."""
    if not hash_file.exists():
        return False, f"Falta {hash_file.name}. Ejecuta `python -m src.protocol_lock freeze` primero."
    if not protocol_file.exists():
        return False, f"No se encontró {protocol_file}."

    expected = json.loads(hash_file.read_text(encoding="utf-8"))
    actual_digest = compute_sha256(protocol_file)
    if actual_digest != expected.get("sha256"):
        return (
            False,
            f"INTEGRIDAD ROTA: esperado {expected.get('sha256')[:12]}..., actual {actual_digest[:12]}...",
        )
    return True, f"OK: SHA-256 verificado ({actual_digest[:16]}...)"


def freeze_version(protocol_file: Path, hash_file: Path, code_files: list[str], input_files: list[str]) -> dict[str, Any]:
    """Congela una versión con hashes de código (v2.1+): rellena `code_sha256` (archivos o directorios,
    con el mismo hash que `src.verify`) e `inputs_sha256`, y después sella el archivo de protocolo."""
    from src.verify import dir_sha256

    root = protocol_file.resolve().parents[1]
    proto = json.loads(protocol_file.read_text(encoding="utf-8"))
    proto["code_sha256"] = {
        rel: (dir_sha256(root / rel) if (root / rel).is_dir() else compute_sha256(root / rel)) for rel in code_files
    }
    proto["inputs_sha256"] = {rel: compute_sha256(root / rel) for rel in input_files}
    protocol_file.write_text(json.dumps(proto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return freeze_protocols(protocol_file, hash_file)


V2_3_CODE = [
    "src/p01c.py",
    "src/arithmetic_audit.py",
    "src/atf_parser.py",
    "src/metrology.py",
    "src/verify.py",
    "run_pipeline.py",
    "config.py",
    "analisis/04_prediccion_ciega/registrar_predicciones.py",
    "analisis/09_v2_2/p08b_preparar_v2_2.py",
    "analisis/11_p08c_confirmatorio/p08c_preparar.py",
    "analisis/11_p08c_confirmatorio/p08c_lectores.py",
    "analisis/11_p08c_confirmatorio/p08c_evaluar.py",
    "analisis/11_p08c_confirmatorio/instrucciones_lector.md",
    "analisis/11_p08c_confirmatorio/clave_signos",
]
V2_3_INPUTS = ["outputs/parsed_tablets.json", "outputs/arithmetic_audit.json", "outputs/errata_cdli.csv"]
V2_4_CODE = [
    "src/p01d.py",
    "src/p09.py",
    "src/p01c.py",
    "src/arithmetic_audit.py",
    "src/atf_parser.py",
    "src/metrology.py",
    "src/verify.py",
    "src/protocol_lock.py",
    "run_pipeline.py",
    "config.py",
    "tests/test_v2_4.py",
]
V2_4_INPUTS = ["outputs/parsed_tablets.json", "analisis/12_p01c/arithmetic_audit.json"]

V2_5_CODE = [
    "src/p01e.py",
    "src/p02c.py",
    "src/p01d.py",
    "src/p01c.py",
    "src/consolidation.py",
    "src/arithmetic_audit.py",
    "src/atf_parser.py",
    "src/metrology.py",
    "src/verify.py",
    "src/protocol_lock.py",
    "run_pipeline.py",
    "config.py",
    "tests/test_v2_5.py",
]
V2_5_INPUTS = ["outputs/parsed_tablets.json", "outputs/consolidation_chains.json", "analisis/14_v2_4/p01d/arithmetic_audit.json"]


def _verify_published(tag: str, ignore: tuple[str, ...] = ()) -> None:
    """Condición para ejecutar una versión: sello válido, código igual al sellado y sello ya publicado en el remoto.

    Lo último es la respuesta a D27: en v2.0–v2.4 el sello y los resultados llegaron juntos a GitHub, así que nadie
    de fuera puede comprobar su orden. Desde v2.5 el sello tiene que estar en una rama remota antes de ejecutar nada."""
    from src import verify

    proto, seal = PROTO_DIR / f"protocolos_v2_{tag[-1]}.json", PROTO_DIR / f"SHA256SUMS_v2_{tag[-1]}.json"
    if not seal.exists():
        raise SystemExit(f"{tag} no está congelado: falta {seal.name}")
    if not verify.match_eol(proto.read_bytes(), json.loads(seal.read_text(encoding="utf-8"))["sha256"]):
        raise SystemExit(f"{tag}: el protocolo no coincide con su sello")
    root = PROTO_DIR.parent
    code = json.loads(proto.read_text(encoding="utf-8"))["code_sha256"]
    # Registrar una versión futura obliga a tocar el verificador y este archivo (D23, D31), y eso no debe impedir
    # repetir una versión anterior: aquí se exige solo el código que calcula. `src.verify` comprueba e informa de todo lo sellado.
    compute = {rel: h for rel, h in code.items() if rel not in ("src/verify.py", "src/protocol_lock.py", *ignore) and not rel.startswith("tests/")}
    changed = [rel for rel, h in compute.items()
               if not (verify.dir_sha256(root / rel) == h if (root / rel).is_dir() else verify.match_eol((root / rel).read_bytes(), h))]
    if changed:
        raise SystemExit(f"{tag}: el código cambió después del sello: {changed}")
    inputs = json.loads(proto.read_text(encoding="utf-8"))["inputs_sha256"]
    wrong = [rel for rel, h in inputs.items() if not (root / rel).exists() or not verify.match_eol((root / rel).read_bytes(), h)]
    if wrong:
        raise SystemExit(f"{tag}: las entradas no son las selladas: {wrong}. ¿Falta ejecutar run_pipeline.py --step fetch y --step parse?")
    if not (root / ".git").exists():
        return  # copia sin historial (p. ej. un ZIP): no hay nada que comprobar en el remoto
    commit = verify.seal_commit(f"protocolos/{seal.name}")
    if commit is None or not verify.git("branch", "-r", "--contains", commit):
        raise SystemExit(f"{tag}: el sello todavía no está en GitHub; súbelo (git push) antes de ejecutar")


def verify_v2_5() -> None:
    _verify_published("v2.5")


def verify_v2_6() -> None:
    # La página puede recibir arreglos de aspecto sin invalidar la evaluación; sus datos, no.
    _verify_published("v2.6", ignore=("docs/lector/index.html",))


V2_6_CODE = [
    "src/p10.py",
    "src/p08d.py",
    "src/p01e.py",
    "src/p01d.py",
    "src/p01c.py",
    "src/arithmetic_audit.py",
    "src/atf_parser.py",
    "src/metrology.py",
    "src/consolidation.py",
    "analisis/11_p08c_confirmatorio/p08c_evaluar.py",
    "analisis/11_p08c_confirmatorio/p08c_preparar.py",
    "docs/lector/index.html",
    "docs/lector/signos",
    "src/verify.py",
    "src/protocol_lock.py",
    "run_pipeline.py",
    "config.py",
    "tests/test_v2_6.py",
]
V2_6_INPUTS = ["outputs/parsed_tablets.json", "analisis/17_v2_5/p01e/arithmetic_audit.json",
               "analisis/11_p08c_confirmatorio/verdad_sellada.json", "docs/lector/datos.json"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Congela o verifica protocolos pre-registrados (SHA-256).")
    parser.add_argument("action", choices=["freeze", "verify", "freeze-v2.3", "freeze-v2.4", "freeze-v2.5", "freeze-v2.6"], help="Acción a ejecutar.")
    args = parser.parse_args()

    if args.action == "freeze-v2.3":
        rec = freeze_version(PROTO_DIR / "protocolos_v2_3.json", PROTO_DIR / "SHA256SUMS_v2_3.json", V2_3_CODE, V2_3_INPUTS)
        print(f"Protocolo v2.3 congelado: {rec['file']} -> {rec['sha256']}")
        return
    if args.action == "freeze-v2.4":
        rec = freeze_version(PROTO_DIR / "protocolos_v2_4.json", PROTO_DIR / "SHA256SUMS_v2_4.json", V2_4_CODE, V2_4_INPUTS)
        print(f"Protocolo v2.4 congelado: {rec['file']} -> {rec['sha256']}")
        return
    if args.action == "freeze-v2.5":
        rec = freeze_version(PROTO_DIR / "protocolos_v2_5.json", PROTO_DIR / "SHA256SUMS_v2_5.json", V2_5_CODE, V2_5_INPUTS)
        print(f"Protocolo v2.5 congelado: {rec['file']} -> {rec['sha256']}")
        return
    if args.action == "freeze-v2.6":
        rec = freeze_version(PROTO_DIR / "protocolos_v2_6.json", PROTO_DIR / "SHA256SUMS_v2_6.json", V2_6_CODE, V2_6_INPUTS)
        print(f"Protocolo v2.6 congelado: {rec['file']} -> {rec['sha256']}")
        return
    if args.action == "freeze":
        rec = freeze_protocols()
        print(f"Protocolo congelado: {rec['file']} -> {rec['sha256']}")
    else:
        ok, msg = verify_protocols()
        print(msg)
        if not ok:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
