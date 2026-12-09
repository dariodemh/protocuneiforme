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


def main() -> None:
    parser = argparse.ArgumentParser(description="Congela o verifica protocolos pre-registrados (SHA-256).")
    parser.add_argument("action", choices=["freeze", "verify"], help="Acción a ejecutar.")
    args = parser.parse_args()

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
