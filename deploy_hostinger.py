"""Despliegue automático por SFTP de docs/ hacia Hostinger (puerto 65002)."""

from __future__ import annotations

import os
import posixpath
from pathlib import Path

from config import DOCS_DIR

try:
    from dotenv import load_dotenv  # type: ignore
except ImportError:  # pragma: no cover
    load_dotenv = None

try:
    import paramiko  # type: ignore
except ImportError:  # pragma: no cover
    paramiko = None


def _ensure_remote_dir(sftp: object, remote_dir: str) -> None:
    """Crea directorios remotos recursivamente en SFTP si no existen."""
    parts = [p for p in remote_dir.split("/") if p]
    current = "/" if remote_dir.startswith("/") else ""
    for part in parts:
        current = posixpath.join(current, part)
        try:
            sftp.stat(current)  # type: ignore[attr-defined]
        except OSError:
            sftp.mkdir(current)  # type: ignore[attr-defined]


def deploy_docs(local_dir: Path = DOCS_DIR) -> int:
    """Sube recursivamente el contenido estático de docs/ al directorio remoto de Hostinger."""
    if load_dotenv is not None:
        load_dotenv()

    if paramiko is None:
        raise RuntimeError("Instala paramiko (`pip install paramiko python-dotenv`) para desplegar por SFTP.")

    host = os.environ.get("HOSTINGER_SFTP_HOST", "").strip()
    port = int(os.environ.get("HOSTINGER_SFTP_PORT", "65002"))
    user = os.environ.get("HOSTINGER_SFTP_USER", "").strip()
    password = os.environ.get("HOSTINGER_SFTP_PASSWORD", "").strip()
    remote_root = os.environ.get("HOSTINGER_REMOTE_DIR", "/public_html/protocuneiforme").strip()

    if not all((host, user, password)):
        raise ValueError(
            "Faltan credenciales SFTP en .env (HOSTINGER_SFTP_HOST, HOSTINGER_SFTP_USER, HOSTINGER_SFTP_PASSWORD)."
        )

    transport = paramiko.Transport((host, port))
    transport.connect(username=user, password=password)
    sftp = paramiko.SFTPClient.from_transport(transport)
    uploaded = 0

    try:
        _ensure_remote_dir(sftp, remote_root)
        for path in sorted(local_dir.rglob("*")):
            if path.name.startswith("."):
                continue
            rel = path.relative_to(local_dir).as_posix()
            remote_path = posixpath.join(remote_root, rel)
            if path.is_dir():
                _ensure_remote_dir(sftp, remote_path)
            else:
                _ensure_remote_dir(sftp, posixpath.dirname(remote_path))
                sftp.put(str(path), remote_path)
                uploaded += 1
                print(f"  [OK] {rel} -> {remote_path}")
    finally:
        sftp.close()
        transport.close()

    print(f"\nDespliegue completado: {uploaded} archivos subidos a {host}:{remote_root}")
    return uploaded


if __name__ == "__main__":
    deploy_docs()
