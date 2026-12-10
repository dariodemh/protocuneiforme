"""Publica el manuscrito: paper/manuscrito.md -> docs/articulo.html (pandoc) y copia las figuras.

Uso: python paper/build.py
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
DOCS = ROOT / "docs"


def main() -> None:
    src = (PAPER / "manuscrito.md").read_text(encoding="utf-8")
    pending = [ln for ln in src.splitlines() if "{{" in ln]
    if pending:
        raise SystemExit(f"quedan marcadores sin rellenar: {pending[:3]}")
    (DOCS / "figuras").mkdir(parents=True, exist_ok=True)
    for f in (PAPER / "figuras").glob("*.png"):
        shutil.copy2(f, DOCS / "figuras" / f.name)
    for f in (PAPER / "figuras").glob("fig[3-9]_*.svg"):  # esquemas de tablillas (paper/tablillas.py)
        shutil.copy2(f, DOCS / "figuras" / f.name)
    shutil.copy2(PAPER / "estilo.css", DOCS / "articulo.css")
    subprocess.run(
        ["pandoc", str(PAPER / "manuscrito.md"), "--standalone", "--toc", "--toc-depth=2", "--css", "articulo.css",
         "--resource-path", str(PAPER), "-o", str(DOCS / "articulo.html")],
        check=True, cwd=PAPER,
    )
    print("escrito docs/articulo.html")


if __name__ == "__main__":
    main()
