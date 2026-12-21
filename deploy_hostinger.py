"""Despliegue automático por SFTP de docs/ hacia Hostinger (puerto 65002)."""

from __future__ import annotations

import base64
import hashlib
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


def _env(name: str, default: str = "") -> str:
    """Lee HOSTINGER_SFTP_<name>; acepta también HOSTINGER_<name>, el nombre que daba el antiguo .env.example."""
    alias = {"KEY": "SSH_KEY"}.get(name, name)
    return (os.environ.get(f"HOSTINGER_SFTP_{name}") or os.environ.get(f"HOSTINGER_{alias}") or default).strip()


def fingerprint(key: object) -> str:
    """Huella SHA-256 de la clave pública del servidor, en el formato de `ssh-keygen -l`."""
    digest = hashlib.sha256(key.asbytes()).digest()  # type: ignore[attr-defined]
    return "SHA256:" + base64.b64encode(digest).decode().rstrip("=")


def check_host_key(actual: str, expected: str) -> None:
    """Corta la conexión antes de enviar credenciales si el servidor no es el esperado."""
    if not expected:
        raise RuntimeError(
            f"Servidor sin verificar. Su huella es {actual}. Compruébala en el panel de Hostinger y, si coincide, "
            "ponla en .env como HOSTINGER_SFTP_FINGERPRINT. No se ha enviado ninguna credencial."
        )
    norm = expected if expected.startswith("SHA256:") else f"SHA256:{expected}"
    if actual != norm.rstrip("="):
        raise RuntimeError(f"La huella del servidor ({actual}) no es la esperada ({norm}). No se ha enviado ninguna credencial.")


def deploy_docs(local_dir: Path = DOCS_DIR) -> int:
    """Sube recursivamente el contenido estático de docs/ al directorio remoto de Hostinger."""
    if load_dotenv is not None:
        load_dotenv()

    if paramiko is None:
        raise RuntimeError("Instala paramiko (`pip install paramiko python-dotenv`) para desplegar por SFTP.")

    host, user, password, key_path = _env("HOST"), _env("USER"), _env("PASSWORD"), _env("KEY")
    port = int(_env("PORT", "65002"))
    remote_root = os.environ.get("HOSTINGER_REMOTE_DIR", "/public_html/protocuneiforme").strip()

    if not (host and user and (password or key_path)):
        raise ValueError(
            "Faltan credenciales SFTP en .env (HOSTINGER_SFTP_HOST, HOSTINGER_SFTP_USER y "
            "HOSTINGER_SFTP_PASSWORD o HOSTINGER_SFTP_KEY)."
        )
    pkey = paramiko.PKey.from_path(Path(key_path).expanduser(), passphrase=password.encode() if password else None) if key_path else None

    transport = paramiko.Transport((host, port))
    try:
        transport.start_client(timeout=30)
        check_host_key(fingerprint(transport.get_remote_server_key()), _env("FINGERPRINT"))
        if pkey is not None:
            transport.auth_publickey(user, pkey)
        else:
            transport.auth_password(user, password)
    except BaseException:
        transport.close()
        raise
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
