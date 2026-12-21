"""Ingesta del corpus oficial abierto del CDLI (API viva cdli.earth + respaldo local)."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any

import requests

from config import RAW_DIR, TARGET_PERIODS

CDLI_SEARCH_URL = "https://cdli.earth/search"
DEFAULT_API_PERIODS: tuple[str, ...] = ("Uruk V", "Uruk IV", "Uruk III")
SNAPSHOT_NEWLINE = "\r\n"


def _extract_str(obj: Any, *keys: str) -> str:
    for k in keys:
        if isinstance(obj, dict):
            obj = obj.get(k)
        else:
            break
    if isinstance(obj, dict):
        for fallback in ("collection", "genre", "language", "period", "provenience"):
            if fallback in obj and obj[fallback]:
                return str(obj[fallback]).strip()
        return ""
    return str(obj or "").strip()


def fetch_cdli_api(
    raw_dir: Path = RAW_DIR,
    periods: tuple[str, ...] = DEFAULT_API_PERIODS,
    limit: int = 1000,
    delay_sec: float = 0.2,
) -> dict[str, Path]:
    """Descarga el corpus vivo proto-cuneiforme desde la API JSON oficial de cdli.earth."""
    out_dir = raw_dir / "cdli_api"
    out_dir.mkdir(parents=True, exist_ok=True)

    seen_ids: set[int] = set()
    all_items: list[dict[str, Any]] = []

    for period_q in periods:
        url: str | None = f"{CDLI_SEARCH_URL}?period={requests.utils.quote(period_q)}&format=json&limit={limit}"
        while url:
            resp = requests.get(url, timeout=60)
            resp.raise_for_status()
            batch = resp.json()
            if not batch:
                break
            for item in batch:
                aid = int(item["id"])
                if aid not in seen_ids:
                    seen_ids.add(aid)
                    all_items.append(item)
            link = resp.headers.get("Link", "")
            m_next = re.search(r'<([^>]+)>;\s*rel="next"', link)
            url = m_next.group(1) if m_next else None
            if delay_sec > 0:
                time.sleep(delay_sec)

    jsonl_path = out_dir / "cdli_uruk_raw.jsonl"
    atf_path = out_dir / "cdli_uruk_raw.atf"
    cat_path = out_dir / "cdli_uruk_cat.csv"

    with_atf = 0
    # El snapshot sellado se escribió en Windows (finales CRLF) y su SHA-256 se calculó sobre esos bytes.
    # Se fija newline="\r\n" para que la misma descarga dé el mismo hash en cualquier sistema.
    with (
        jsonl_path.open("w", encoding="utf-8", newline=SNAPSHOT_NEWLINE) as fj,
        atf_path.open("w", encoding="utf-8", newline=SNAPSHOT_NEWLINE) as fa,
        cat_path.open("w", encoding="utf-8", newline="") as fc,
    ):
        writer = csv.DictWriter(
            fc,
            fieldnames=[
                "id_text",
                "p_number",
                "designation",
                "period",
                "provenience",
                "genre",
                "subgenre",
                "language",
                "excavation_no",
                "findspot_square",
                "museum_no",
                "collections",
                "height",
                "width",
                "thickness",
                "has_atf",
            ],
        )
        writer.writeheader()
        for it in sorted(all_items, key=lambda x: int(x.get("id", 0))):
            fj.write(json.dumps(it, ensure_ascii=False) + "\n")
            aid = int(it["id"])
            p_num = f"P{aid:06d}"
            ins = it.get("inscription") or {}
            atf = (ins.get("atf") or "").strip()
            if atf:
                with_atf += 1
                fa.write(atf + "\n\n")
            genres = [
                _extract_str(g, "genre", "genre") or _extract_str(g, "genre")
                for g in (it.get("genres") or [])
            ]
            subgenres = [
                _extract_str(g, "comments")
                for g in (it.get("genres") or [])
                if _extract_str(g, "comments")
            ]
            langs = [
                _extract_str(l, "language", "language") or _extract_str(l, "language")
                for l in (it.get("languages") or [])
            ]
            colls = [
                _extract_str(c, "collection", "collection") or _extract_str(c, "collection")
                for c in (it.get("collections") or [])
            ]
            writer.writerow(
                {
                    "id_text": aid,
                    "p_number": p_num,
                    "designation": str(it.get("designation") or ""),
                    "period": _extract_str(it, "period", "period"),
                    "provenience": _extract_str(it, "provenience", "provenience") or "Unknown",
                    "genre": "; ".join(g for g in genres if g),
                    "subgenre": "; ".join(subgenres),
                    "language": "; ".join(l for l in langs if l),
                    "excavation_no": str(it.get("excavation_no") or ""),
                    "findspot_square": str(it.get("findspot_square") or ""),
                    "museum_no": str(it.get("museum_no") or ""),
                    "collections": "; ".join(c for c in colls if c),
                    "height": str(it.get("height") or ""),
                    "width": str(it.get("width") or ""),
                    "thickness": str(it.get("thickness") or ""),
                    "has_atf": int(bool(atf)),
                }
            )

    manifest = {
        "source": f"{CDLI_SEARCH_URL}?period=<{'|'.join(periods)}>&format=json",
        "downloaded_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_artifacts": len(all_items),
        "artifacts_with_atf": with_atf,
        "files": {
            p.name: {"bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
            for p in (jsonl_path, atf_path, cat_path)
        },
    }
    manifest_path = out_dir / "MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    return {
        "cdli_api_dir": out_dir,
        "atf": atf_path,
        "catalogue": cat_path,
        "manifest": manifest_path,
    }


def clone_or_pull_cdli(raw_dir: Path = RAW_DIR, include_signs: bool = False) -> dict[str, Path]:
    """Obtiene el corpus oficial abierto del CDLI usando la API viva de cdli.earth.

    Nota: `cdli-gh/data` en GitHub superó su cuota LFS; `cdli.earth/search?format=json`
    entrega datos oficiales actualizados con metadatos de procedencia, género y findspot.
    """
    api_dir = raw_dir / "cdli_api"
    if (api_dir / "cdli_uruk_raw.atf").exists() and (api_dir / "cdli_uruk_cat.csv").exists():
        return {
            "cdli_api_dir": api_dir,
            "atf": api_dir / "cdli_uruk_raw.atf",
            "catalogue": api_dir / "cdli_uruk_cat.csv",
            "manifest": api_dir / "MANIFEST.json",
        }
    return fetch_cdli_api(raw_dir=raw_dir)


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
    """Lee el catálogo CSV del CDLI (priorizando `cdli_api/cdli_uruk_cat.csv`) y filtra periodos."""
    api_cat = raw_dir / "cdli_api" / "cdli_uruk_cat.csv"
    if api_cat.exists():
        cat_path = api_cat
    else:
        candidates = (
            list(raw_dir.rglob("cdli_*cat*.csv"))
            + list(raw_dir.rglob("*catalogue*.csv"))
        )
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

            raw_id = row.get("p_number") or row.get("id_text") or row.get("artifact_id") or row.get("id") or ""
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
                "excavation_no": (row.get("excavation_no") or "").strip(),
                "findspot_square": (row.get("findspot_square") or "").strip(),
                "cdli_url": f"https://cdli.earth/artifacts/{int(p_num[1:])}" if p_num.startswith("P") else "",
            }
    return catalogue


def discover_atf_files(raw_dir: Path = RAW_DIR) -> list[Path]:
    """Localiza los archivos .atf reales (priorizando `cdli_api/` y omitiendo punteros Git LFS)."""
    api_atf = raw_dir / "cdli_api" / "cdli_uruk_raw.atf"
    if api_atf.exists():
        return [api_atf]
    files = []
    for p in sorted(raw_dir.rglob("*.atf")):
        # Ignorar punteros LFS (~130 bytes que empiezan por 'version https://git-lfs')
        if p.stat().st_size < 300:
            head = p.read_text(encoding="utf-8", errors="ignore")[:40]
            if head.startswith("version https://git-lfs"):
                continue
        files.append(p)
    return files
