"""Figuras del manuscrito, generadas solo a partir de los resultados versionados.

Uso: python paper/figuras.py   (escribe paper/figuras/*.svg y *.png)
Paleta: instancia de referencia validada (serie 1 azul; nulo en gris; tintas de texto para etiquetas).
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "figuras"
SERIES_1 = "#257de0"
NULL_GRAY = "#b4b4b4"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXT_2,
    "xtick.color": TEXT_2, "ytick.color": TEXT_2, "axes.spines.top": False, "axes.spines.right": False,
    "svg.fonttype": "none",
})


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.svg", bbox_inches="tight")
    fig.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_p07() -> None:
    """P07b: tablillas independientes que votan por cada valor de S, frente al nulo condicional."""
    d = json.loads((ROOT / "analisis" / "09_v2_2" / "p07b_resultados.json").read_text(encoding="utf-8"))
    hist = d["classes"]["S"]["history"]
    published = {"N14": "10", "N34": "60", "N48": "600"}
    fig, ax = plt.subplots(figsize=(6.4, 2.6))
    for y, h in enumerate(reversed(hist)):
        ax.barh(y, h["null_max_units"], height=0.36, color=NULL_GRAY, zorder=1)
        ax.plot([h["null_mean_units"]] * 2, [y - 0.24, y + 0.24], color=TEXT_2, lw=1.2, zorder=2)
        ax.scatter([h["support_units"]], [y], s=64, color=SERIES_1, zorder=3, edgecolor="white", linewidth=1.5)
        ax.annotate(f"{h['support_units']}", (h["support_units"], y), xytext=(8, 0), textcoords="offset points",
                    va="center", color=TEXT, fontsize=9)
    labels = [f"{h['sign']} = {h['value']}   (Englund: {published[h['sign']]})" for h in reversed(hist)]
    ax.set_yticks(range(len(hist)), labels, color=TEXT)
    ax.set_xlabel("unidades independientes que votan por el valor")
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_xlim(0, max(h["support_units"] for h in hist) * 1.18)
    ax.set_title("Sistema S recuperado sin tabla de valores (P07b)", loc="left", color=TEXT, fontsize=11)
    ax.text(0, -0.32, "Punto azul: observado. Barra gris: máximo del nulo condicional (10 000 sorteos); trazo: su media.",
            transform=ax.transAxes, color=TEXT_2, fontsize=8)
    save(fig, "fig1_p07_metrologia_sin_valores")


if __name__ == "__main__":
    fig_p07()
    print("figuras en", OUT)
