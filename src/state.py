"""Gestor atómico de checkpoints (pipeline_state.json) para ejecución reanudable."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import STATE_FILE


def load_state(path: Path = STATE_FILE) -> dict[str, Any]:
    """Carga el estado persistido o devuelve una estructura inicial vacía."""
    if not path.exists():
        return {"completed_steps": [], "metadata": {}, "updated_at": None}
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_state(state: dict[str, Any], path: Path = STATE_FILE) -> None:
    """Guarda el estado de forma atómica (tmp + os.replace) para evitar corrupción."""
    path.parent.mkdir(parents=True, exist_ok=True)
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".state_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise


def mark_step_done(step: str, info: dict[str, Any] | None = None, path: Path = STATE_FILE) -> dict[str, Any]:
    """Registra un paso como completado junto con metadatos opcionales."""
    state = load_state(path)
    if step not in state["completed_steps"]:
        state["completed_steps"].append(step)
    if info:
        state["metadata"][step] = info
    save_state(state, path)
    return state


def is_step_done(step: str, path: Path = STATE_FILE) -> bool:
    """Verifica si un paso ya se completó en una ejecución previa."""
    return step in load_state(path).get("completed_steps", [])


def reset_state(path: Path = STATE_FILE) -> None:
    """Elimina el checkpoint para forzar una corrida limpia desde cero."""
    if path.exists():
        path.unlink()
