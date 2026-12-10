"""Esquemas de tablillas dibujados a partir de su transliteración ATF, con los signos de la lista de Englund.

No son facsímiles: cada casilla del ATF se dibuja como una fila (numerales a la izquierda, signos a la
derecha) y las columnas del ATF una junto a otra. La disposición física de la tablilla es otra. Las fotos
son del CDLI y no se copian: cada figura enlaza a su página.

Dibujos de signos: R. K. Englund, lista de signos proto-cuneiformes publicada por el CDLI
(https://github.com/cdli-gh/proto-cuneiform_signs, CC BY). Se reducen de tamaño y se pasan a escala de
grises; no se modifican de otro modo. Un signo sin dibujo se escribe con su nombre.

Determinista: la misma entrada produce el mismo SVG byte a byte.

Uso: python paper/tablillas.py   (escribe paper/figuras/fig3..fig5 *.svg)
"""

from __future__ import annotations

import base64
import io
import re
import subprocess
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import p01d  # noqa: E402
from src.metrology import METROLOGY_SYSTEMS, normalize_numeral_sign  # noqa: E402

ATF = ROOT / "data" / "raw" / "cdli_api" / "cdli_uruk_raw.atf"
SIGNS_REPO = ROOT / "data" / "raw" / "proto_cuneiform_signs"
OUT = ROOT / "paper" / "figuras"

GLYPH_H = 30          # alto de un signo, px
NUM_SCALE = 0.55      # numerales: escala común sobre el dibujo original (conserva N14 < N45 < N34)
ROW_H = 40
PAD = 10
INK, MUTED, LINE, ACCENT, BG = "#1d1d1f", "#6b6b70", "#c9c4bb", "#257de0", "#faf8f3"
FONT = "font-family:system-ui,-apple-system,'Segoe UI',sans-serif"
MONO = "font-family:ui-monospace,'SFMono-Regular',Consolas,monospace"

RE_NUM = re.compile(r"^\[?(\d+)\((N\d+[^)]*)\)\]?([#?!]*)\]?$")


@dataclass
class Case:
    surface: str
    column: str
    line: str
    numerals: list[tuple[int, str, str]] = field(default_factory=list)  # (cuenta, signo, marcas)
    signs: list[tuple[str, str]] = field(default_factory=list)          # (signo, marcas)
    note: str = ""
    highlight: bool = False


def atf_block(pn: str) -> list[str]:
    out, on = [], False
    for line in ATF.read_text(encoding="utf-8").splitlines():
        if line.startswith("&"):
            if on:
                break
            on = line.startswith(f"&{pn} ")
        elif on:
            out.append(line.rstrip())
    return out


def _tok(t: str) -> tuple[str, str]:
    marks = ""
    if t.startswith("[") or t.endswith("]"):
        marks += "["
    marks += "".join(c for c in t if c in "#?!")
    return t.strip("[]#?!<>"), marks


def parse(pn: str) -> list[Case]:
    cases, surface, column = [], "obverse", "1"
    for raw in atf_block(pn):
        s = raw.strip()
        if s.startswith("@obverse"):
            surface, column = "obverse", "1"
        elif s.startswith("@reverse"):
            surface, column = "reverse", "1"
        elif s.startswith("@column"):
            column = s.split()[1]
        elif re.match(r"^\d+(\.[a-z]\d*)?\.\s", s):
            line, body = s.split(" ", 1)
            left, _, right = body.partition(",")
            c = Case(surface, column, line.rstrip("."))
            for t in left.split():
                m = RE_NUM.match(t)
                if m:
                    c.numerals.append((int(m.group(1)), m.group(2), ("[" if "[" in t else "") + m.group(3)))
            for t in right.split():
                m = RE_NUM.match(t)
                if m:  # calificadores numéricos dentro de la casilla, p. ej. 2(N57)
                    c.signs.append((f"{m.group(1)}({m.group(2)})", ("[" if "[" in t else "") + m.group(3)))
                elif t:
                    c.signs.append(_tok(t))
            cases.append(c)
    return cases


_GLYPHS: dict[tuple[str, int | None], tuple[str, int, int] | None] = {}


def glyph(name: str, height: int | None) -> tuple[str, int, int] | None:
    """PNG en base64, ancho y alto, o None si la lista de signos no tiene dibujo. Con height=None (numerales)
    se usa una escala común sobre el dibujo original, de modo que se conservan los tamaños relativos."""
    key = (name, height)
    if key in _GLYPHS:
        return _GLYPHS[key]
    from PIL import Image

    cands = [name, name.split("@")[0], re.sub(r"~[a-z]\d*$", "~a", name.split("@")[0])]
    data = None
    for c in dict.fromkeys(cands):
        r = subprocess.run(["git", "-C", str(SIGNS_REPO), "show", f"HEAD:archsigns/{c}.jpg"], capture_output=True)
        if r.returncode == 0 and r.stdout:
            data = r.stdout
            break
    if data is None:
        _GLYPHS[key] = None
        return None
    im = Image.open(io.BytesIO(data)).convert("L")
    bbox = Image.eval(im, lambda v: 255 - v).point(lambda v: 255 if v > 40 else 0).getbbox()
    if bbox:
        im = im.crop(bbox)
    if height is None:
        height = max(6, round(im.height * NUM_SCALE))
    w = max(1, round(im.width * height / im.height))
    im = im.resize((w, height), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    _GLYPHS[key] = (base64.b64encode(buf.getvalue()).decode(), w, height)
    return _GLYPHS[key]


def value(c: Case, table: dict[str, Fraction]) -> Fraction | None:
    if not c.numerals:
        return None
    tot = Fraction(0)
    for n, s, _ in c.numerals:
        k = normalize_numeral_sign(s)[0]
        if k not in table:
            return None
        tot += table[k] * n
    return tot


def fmt(v: Fraction | None) -> str:
    if v is None:
        return ""
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


LEGEND = ("Esquema de la transliteración ATF del CDLI, no facsímil: la disposición física es otra.",
          "Signos: R. K. Englund, lista de signos (CDLI), CC BY. Tenue: restituido; trama: dañado.")


class Svg:
    def __init__(self) -> None:
        self.parts: list[str] = []

    def add(self, s: str) -> None:
        self.parts.append(s)

    def text(self, x, y, s, size=12, color=INK, anchor="start", weight="normal", mono=False) -> None:
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
                 f'font-weight="{weight}" style="{MONO if mono else FONT}">{escape(s)}</text>')

    def image(self, x, y, w, h, b64, opacity=1.0) -> None:
        self.add(f'<image x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" opacity="{opacity}" '
                 f'href="data:image/png;base64,{b64}"/>')


def draw_token(svg: Svg, x: float, y: float, name: str, marks: str, h: int | None) -> float:
    """Dibuja un signo en (x, y) y devuelve el ancho usado. Restituido [..] en tenue; dañado # con trama."""
    g = glyph(name, h)
    faint = "[" in marks
    if g:
        b64, w, gh = g
        svg.image(x, y + (GLYPH_H - gh) / 2, w, gh, b64, opacity=0.35 if faint else 1.0)
    else:
        w = 7 * len(name) + 8
        svg.add(f'<rect x="{x:.1f}" y="{y + 6:.1f}" width="{w}" height="{GLYPH_H - 12}" rx="3" fill="none" '
                f'stroke="{LINE}"/>')
        svg.text(x + w / 2, y + GLYPH_H / 2 + 4, name, size=10, color=MUTED if faint else INK, anchor="middle", mono=True)
    if "#" in marks:
        svg.add(f'<rect x="{x - 1:.1f}" y="{y:.1f}" width="{w + 2}" height="{GLYPH_H}" fill="url(#dano)"/>')
    return w


def case_width(c: Case) -> float:
    w = 0.0
    for n, s, _ in c.numerals:
        g = glyph(f"1({s})", None)
        w += n * ((g[1] if g else 30) + 2) + 4
    w += 14
    for s, _ in c.signs:
        g = glyph(s, GLYPH_H)
        w += (g[1] if g else 7 * len(s) + 8) + 4
    return w


def render(pn: str, title: str, table: dict[str, Fraction], notes: dict[str, str] | None = None,
           highlight: set[str] | None = None, surfaces: tuple[str, ...] = ("obverse", "reverse"),
           footer: list[str] | None = None, unit: str = "", legend: bool = True) -> str:
    """Un panel por cara; dentro, las columnas del ATF una junto a otra."""
    notes, highlight = notes or {}, highlight or set()
    cases = [c for c in parse(pn) if c.surface in surfaces]
    for c in cases:
        k = f"{c.surface[0]}{c.column}:{c.line}"
        c.note, c.highlight = notes.get(k, ""), k in highlight
    label = {"obverse": "Anverso", "reverse": "Reverso"}
    svg = Svg()
    y = 34
    blocks = []
    width = 0.0
    for surf in surfaces:
        cols = sorted({c.column for c in cases if c.surface == surf}, key=int)
        colw = {col: max([case_width(c) for c in cases if c.surface == surf and c.column == col] + [60]) + 70
                for col in cols}
        colh = [sum(ROW_H + (18 if c.note else 0) for c in cases if c.surface == surf and c.column == col) for col in cols]
        h = 30 + max(colh) + 14
        blocks.append((surf, cols, colw, y, h))
        width = max(width, sum(colw.values()) + PAD * 2 + 20 * (len(cols) - 1))
        y += h + 16
    width = max(width, 520)
    foot = footer or []
    height = y + 16 * len(foot) + (44 if legend else 4)
    svg.add(f'<rect x="0" y="0" width="{width:.0f}" height="{height:.0f}" fill="{BG}"/>')
    svg.text(PAD, 22, title, size=14, weight="600")
    for surf, cols, colw, y0, h in blocks:
        svg.add(f'<rect x="{PAD / 2}" y="{y0}" width="{width - PAD:.0f}" height="{h}" rx="14" fill="#ffffff" stroke="{LINE}"/>')
        svg.text(PAD + 6, y0 + 18, label[surf].upper(), size=10, color=MUTED, weight="600")
        x = PAD + 4
        for col in cols:
            svg.text(x + 2, y0 + 34, f"col. {col}", size=9, color=MUTED)
            ry = y0 + 40
            for c in [c for c in cases if c.surface == surf and c.column == col]:
                cw = colw[col] - 8
                if c.highlight:
                    svg.add(f'<rect x="{x - 2:.1f}" y="{ry - 4:.1f}" width="{cw:.0f}" height="{ROW_H - 2}" rx="6" '
                            f'fill="{ACCENT}" fill-opacity="0.10" stroke="{ACCENT}" stroke-width="1.5"/>')
                svg.text(x + 2, ry + GLYPH_H / 2 + 4, c.line, size=9, color=MUTED, mono=True)
                cx = x + 30
                for n, s, m in c.numerals:
                    for _ in range(n):
                        cx += draw_token(svg, cx, ry, f"1({s})", m, None) + 2
                    cx += 4
                if c.numerals and c.signs:
                    svg.add(f'<line x1="{cx + 4:.1f}" y1="{ry + 4}" x2="{cx + 4:.1f}" y2="{ry + GLYPH_H - 4}" stroke="{LINE}"/>')
                cx += 12
                for s, m in c.signs:
                    cx += draw_token(svg, cx, ry, s, m, GLYPH_H) + 4
                v = value(c, table)
                if v is not None:
                    svg.text(x + cw - 6, ry + GLYPH_H / 2 + 4, f"{fmt(v)}{unit}", size=11,
                             color=ACCENT if c.highlight else INK, anchor="end", mono=True)
                if c.note:
                    svg.text(x + 30, ry + ROW_H + 8, c.note, size=10, color=ACCENT)
                    ry += 18
                ry += ROW_H
            x += colw[col] + 20
    fy = y + 6
    for line in foot:
        svg.text(PAD, fy, line, size=11, color=INK)
        fy += 16
    if legend:
        svg.text(PAD, height - 22, LEGEND[0], size=9, color=MUTED)
        svg.text(PAD, height - 10, LEGEND[1], size=9, color=MUTED)
    defs = (f'<defs><pattern id="dano" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<line x1="0" y1="0" x2="0" y2="5" stroke="{MUTED}" stroke-width="1" stroke-opacity="0.45"/></pattern></defs>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
            f'viewBox="0 0 {width:.0f} {height:.0f}" role="img" aria-label="{escape(title)}">{defs}'
            + "".join(svg.parts) + "</svg>\n")


def stacked(svgs: list[str], gap: int = 12) -> str:
    """Pone varios SVG uno debajo del otro (para el par de Kish), con la leyenda al pie."""
    dims = [tuple(int(v) for v in re.search(r'width="(\d+)" height="(\d+)"', s).groups()) for s in svgs]
    W = max(w for w, _ in dims)
    H = sum(h for _, h in dims) + gap * (len(svgs) - 1) + 40
    out, y = [], 0
    for i, (s, (w, h)) in enumerate(zip(svgs, dims)):
        inner = re.sub(r"^<svg[^>]*>", "", s.strip())[: -len("</svg>")]
        inner = inner.replace('id="dano"', f'id="dano{i}"').replace("url(#dano)", f"url(#dano{i})")
        out.append(f'<g transform="translate(0,{y})">{inner}</g>')
        y += h + gap
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">'
            f'<rect width="{W}" height="{H}" fill="{BG}"/>' + "".join(out)
            + f'<text x="{PAD}" y="{H - 22}" font-size="9" fill="{MUTED}" style="{FONT}">{escape(LEGEND[0])}</text>'
            + f'<text x="{PAD}" y="{H - 10}" font-size="9" fill="{MUTED}" style="{FONT}">{escape(LEGEND[1])}</text></svg>\n')


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    se = p01d.se_table_v24()
    figs = {
        "fig3_P005379_L2g": render(
            "P005379", "P005379 (MSVO 3, 68): subtotales y gran total en el reverso (L2g)", se,
            notes={"r1:1": "subtotal 48", "r1:2": "subtotal 24", "r2:1": "gran total 72 = 48 + 24 = Σ anverso"},
            highlight={"r1:1", "r1:2", "r2:1"},
            footer=["Σ anverso = 18 + 12 + 12 + 18 + 12 = 72 unidades de cebada (N01). v2.0 lo daba como discrepancia",
                    "(Σ reverso = 144 = 2 × 72); la réplica en sala limpia mostró que es una cuenta correcta (D18)."]),
        "fig4_P387744_errata": render(
            "P387744", "P387744 (CUSAS 31, 111): errata candidata en anverso, línea 2", se,
            notes={"o1:2": "ATF 2(N45) = 144; tres pares de lectores ciegos leen 1(N45) = 84"},
            highlight={"o1:2"},
            footer=["Con el ATF: Σ anverso = 129 + 144 + 14 = 287 ≠ 227 = reverso (diferencia 60 = un N45).",
                    "Con la lectura ciega: 129 + 84 + 14 = 227 = reverso. Exploratorio: lectores automáticos; pide colación."]),
    }
    kish = stacked([
        render("P005476", "P005476 (MSVO 4, 74), Kish, excavada", se, surfaces=("obverse",), legend=False),
        render("P006429", "P006429 (CUSAS 31, 005), sin procedencia", se, surfaces=("obverse",), legend=False,
               highlight={"o2:2"}, notes={"o2:2": "mismos signos, otro orden en el ATF"}),
    ])
    figs["fig5_P006429_Kish"] = kish
    for name, s in figs.items():
        (OUT / f"{name}.svg").write_text(s, encoding="utf-8", newline="\n")
        print(f"escrito paper/figuras/{name}.svg ({len(s) // 1024} KB)")
    missing = sorted(k[0] for k, v in _GLYPHS.items() if v is None)
    if missing:
        print("sin dibujo (se escriben con su nombre):", ", ".join(dict.fromkeys(missing)))


if __name__ == "__main__":
    main()
