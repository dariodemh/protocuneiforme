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
    "svg.hashsalt": "proto_cuneiforme",
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXT_2,
    "xtick.color": TEXT_2, "ytick.color": TEXT_2, "axes.spines.top": False, "axes.spines.right": False,
    "svg.fonttype": "none",
})


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    # Sin fecha ni versión incrustadas: regenerar las figuras no debe producir diferencias espurias.
    fig.savefig(OUT / f"{name}.svg", bbox_inches="tight", metadata={"Date": None, "Creator": None})
    fig.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight", metadata={"Software": None})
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


def fig_p08c() -> None:
    """P08c: exactitud de cada lector en los controles (IC de Wilson 95 %) frente a la compuerta pre-registrada."""
    d = json.loads((ROOT / "analisis" / "11_p08c_confirmatorio" / "evaluacion.json").read_text(encoding="utf-8"))
    e1, cov = d["E1_exactitud_en_controles"], d["cobertura_por_brazo"]
    labels = {"A": "Lector A · Opus 5.5", "B": "Lector B · Sonnet 5.5"}
    fig, ax = plt.subplots(figsize=(6.4, 2.2))
    for y, r in enumerate(("B", "A")):
        x, (lo, hi) = e1[r]["exactitud"], e1[r]["ic95"]
        ax.plot([lo, hi], [y, y], color=SERIES_1, lw=2, solid_capstyle="round", zorder=2)
        ax.scatter([x], [y], s=64, color=SERIES_1, zorder=3, edgecolor="white", linewidth=1.5)
        ax.annotate(f"{x:.2f}  ({e1[r]['aciertos']}/{e1[r]['evaluables'] + e1[r]['extras_falsos'] + e1[r]['tokens_mal_ubicados']} tokens; "
                    f"cobertura {cov[r]['control']:.0%})", (hi, y), xytext=(8, 0), textcoords="offset points", va="center", color=TEXT, fontsize=8.5)
    ax.axvline(0.90, color=TEXT_2, lw=1, ls=(0, (4, 3)), zorder=1)
    ax.text(0.90, 1.45, "compuerta pre-registrada (0,90)", color=TEXT_2, fontsize=8, ha="center",
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5}, zorder=4)
    ax.set_yticks([0, 1], [labels["B"], labels["A"]], color=TEXT)
    ax.set_xlim(0.6, 1.25)
    ax.set_ylim(-0.6, 1.7)
    ax.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0])
    ax.set_xlabel("exactitud frente al ATF en los 20 controles (IC de Wilson 95 %)")
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_title("Lectura ciega por modelos: por debajo de la compuerta (P08c)", loc="left", color=TEXT, fontsize=11)
    save(fig, "fig2_p08c_exactitud_lectores")


if __name__ == "__main__":
    fig_p07()
    fig_p08c()
    print("figuras en", OUT)
