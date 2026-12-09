"""Ingesta del corpus oficial abierto del CDLI (catálogo CSV + transliteraciones ATF)."""

from __future__ import annotations

import csv
import subprocess
from pathlib import Path
from typing import Any

from config import CDLI_DATA_REPO, CDLI_SIGNS_REPO, RAW_DIR, TARGET_PERIODS


def clone_or_pull_cdli(raw_dir: Path = RAW_DIR, include_signs: bool = True) -> dict[str, Path]:
    """Clona (o actualiza) los repositorios oficiales abiertos del CDLI en data/raw/."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    data_dest = raw_dir / "cdli_data"
    if not data_dest.exists():
        subprocess.run(
            ["git", "clone", "--depth", "1", CDLI_DATA_REPO, str(data_dest)],
            check=True,
        )
    else:
        subprocess.run(["git", "-C", str(data_dest), "pull", "--ff-only"], check=False)
    paths["cdli_data"] = data_dest

    if include_signs:
        signs_dest = raw_dir / "proto_cuneiform_signs"
        if not signs_dest.exists():
            subprocess.run(
                ["git", "clone", "--depth", "1", CDLI_SIGNS_REPO, str(signs_dest)],
                check=True,
            )
        paths["proto_cuneiform_signs"] = signs_dest

    return paths


def _normalize_p_number(raw_id: str) -> str:
    """Normaliza IDs numéricos del catálogo CDLI a formato canónico P000001."""
    s = str(raw_id or "").strip()
    if not s:
        return ""
    if s.upper().startswith("P") and s[1:].isdigit():
        return f"P{int(s[1:]):06d}"
    if s.isdigit():
        return f"P{int(s):06d}"
    return s


def load_cdli_catalogue(
    raw_dir: Path = RAW_DIR,
    target_periods: tuple[str, ...] = TARGET_PERIODS,
) -> dict[str, dict[str, Any]]:
    """Lee el catálogo CSV del CDLI y filtra los periodos proto-cuneiformes objetivo."""
    candidates = list(raw_dir.rglob("cdli_cat*.csv")) + list(raw_dir.rglob("*catalogue*.csv"))
    if not candidates:
        return {}

    cat_path = sorted(candidates, key=lambda p: p.stat().st_size, reverse=True)[0]
    catalogue: dict[str, dict[str, Any]] = {}
    period_prefixes = tuple(p.lower() for p in target_periods)

    with cat_path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            period = (row.get("period") or row.get("Period") or "").strip()
            if target_periods and not any(period.lower().startswith(pref) for pref in period_prefixes):
                continue

            raw_id = row.get("id_text") or row.get("artifact_id") or row.get("id") or ""
            p_num = _normalize_p_number(raw_id)
            if not p_num:
                continue

            catalogue[p_num] = {
                "p_number": p_num,
                "designation": (row.get("designation") or "").strip(),
                "period": period,
                "provenience": (row.get("provenience") or "Unknown").strip() or "Unknown",
                "genre": (row.get("genre") or "").strip(),
                "subgenre": (row.get("subgenre") or "").strip(),
                "language": (row.get("language") or "").strip(),
                "cdli_url": f"https://cdli.earth/artifacts/{p_num[1:]}" if p_num.startswith("P") else "",
            }
    return catalogue


def discover_atf_files(raw_dir: Path = RAW_DIR) -> list[Path]:
    """Localiza todos los archivos .atf disponibles en data/raw/."""
    return sorted(raw_dir.rglob("*.atf"))
