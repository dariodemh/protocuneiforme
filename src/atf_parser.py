"""Parser determinista de transliteraciones ATF (ASCII Transliteration Format) del CDLI."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

# Patrones estándar de CDLI ATF para proto-cuneiforme
RE_TABLET_HEADER = re.compile(r"^&(P\d{6})\s*=\s*(.*)$")
RE_LINE_ENTRY = re.compile(r"^(\d+[a-z']*(?:\.\d+[a-z']*)*)\.\s+(.*)$")
# Ejemplos de numerales ATF: 3(N14), 1(N01), 2(N34)#, 1(N39B)?, n(N01)
RE_NUMERAL = re.compile(r"^(\d+|n)\(([A-Z]\d+[A-Z0-9~]*)\)$")


@dataclass
class CaseEntry:
    """Una línea/caso administrativo dentro de una cara y columna de la tablilla."""

    surface: str
    column: str
    line_id: str
    raw_text: str
    numerals: list[dict[str, Any]] = field(default_factory=list)
    signs: list[str] = field(default_factory=list)
    tokens_ordered: list[dict[str, str]] = field(default_factory=list)
    is_broken: bool = False


@dataclass
class Tablet:
    """Representación estructurada de una tablilla proto-cuneiforme en formato ATF."""

    p_number: str
    designation: str
    period: str = "Unknown"
    provenience: str = "Unknown"
    genre: str = ""
    cdli_url: str = ""
    entries: list[CaseEntry] = field(default_factory=list)

    @property
    def obverse_entries(self) -> list[CaseEntry]:
        return [e for e in self.entries if e.surface == "obverse"]

    @property
    def reverse_entries(self) -> list[CaseEntry]:
        return [e for e in self.entries if e.surface == "reverse"]

    @property
    def has_broken_numerals(self) -> bool:
        return any(e.is_broken for e in self.entries)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _clean_token(tok: str) -> tuple[str, bool]:
    """Limpia anotaciones epigráficas ATF (#, ?, !, [, ]) e indica si hay daño/rotura."""
    broken = any(ch in tok for ch in ("[", "]", "...")) or tok in {"x", "X", "n"}
    cleaned = tok.strip()
    cleaned = cleaned.replace("[", "").replace("]", "")
    cleaned = cleaned.rstrip("#?!*")
    return cleaned, broken


def parse_case_tokens(text: str) -> tuple[list[dict[str, Any]], list[str], list[dict[str, str]], bool]:
    """Extrae numerales, signos ideográficos y orden secuencial desde una línea ATF."""
    numerals: list[dict[str, Any]] = []
    signs: list[str] = []
    tokens_ordered: list[dict[str, str]] = []
    is_broken = ("..." in text) or ("[" in text) or ("]" in text)

    for raw_tok in text.split():
        if raw_tok.startswith(("$", "#", "@")):
            continue
        cleaned, tok_broken = _clean_token(raw_tok)
        if tok_broken:
            is_broken = True
        if not cleaned or cleaned in {"x", "X", "...", "-", "|"}:
            continue

        m_num = RE_NUMERAL.match(cleaned)
        if m_num:
            qty_str, sign_code = m_num.groups()
            if qty_str == "n":
                is_broken = True
                tokens_ordered.append({"type": "numeral_broken", "value": sign_code})
            else:
                qty = int(qty_str)
                numerals.append({"count": qty, "sign": sign_code})
                tokens_ordered.append({"type": "numeral", "value": f"{qty}({sign_code})"})
        else:
            # Ignorar glosas o separadores vacíos
            if re.match(r"^[A-Z0-9]", cleaned):
                signs.append(cleaned)
                tokens_ordered.append({"type": "sign", "value": cleaned})

    return numerals, signs, tokens_ordered, is_broken


def parse_atf_stream(
    lines: Iterable[str],
    catalogue: dict[str, dict[str, Any]] | None = None,
    allowed_p_numbers: set[str] | None = None,
) -> list[Tablet]:
    """Parsea un flujo de líneas ATF en objetos Tablet enriquecidos con metadatos del catálogo."""
    tablets: list[Tablet] = []
    current: Tablet | None = None
    surface = "obverse"
    column = "1"
    skip_current = False

    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("$"):
            continue

        m_head = RE_TABLET_HEADER.match(line)
        if m_head:
            if current is not None and not skip_current:
                tablets.append(current)
            p_num, desig = m_head.group(1), m_head.group(2).strip()
            if allowed_p_numbers is not None and p_num not in allowed_p_numbers:
                current = None
                skip_current = True
                continue
            skip_current = False
            meta = (catalogue or {}).get(p_num, {})
            current = Tablet(
                p_number=p_num,
                designation=desig or meta.get("designation", ""),
                period=meta.get("period", "Unknown"),
                provenience=meta.get("provenience", "Unknown"),
                genre=meta.get("genre", ""),
                cdli_url=meta.get("cdli_url") or f"https://cdli.earth/artifacts/{p_num[1:]}",
            )
            surface = "obverse"
            column = "1"
            continue

        if current is None or skip_current:
            continue

        if line.startswith("@"):
            tag = line[1:].lower().strip()
            if tag.startswith("obverse"):
                surface = "obverse"
                column = "1"
            elif tag.startswith("reverse"):
                surface = "reverse"
                column = "1"
            elif tag.startswith(("left", "right", "top", "bottom", "edge")):
                surface = tag.split()[0]
                column = "1"
            elif tag.startswith("column"):
                parts = tag.split()
                column = parts[1] if len(parts) > 1 else "1"
            continue

        m_line = RE_LINE_ENTRY.match(line)
        if m_line:
            line_id, content = m_line.group(1), m_line.group(2).strip()
            numerals, signs, tokens_ordered, is_broken = parse_case_tokens(content)
            current.entries.append(
                CaseEntry(
                    surface=surface,
                    column=column,
                    line_id=line_id,
                    raw_text=content,
                    numerals=numerals,
                    signs=signs,
                    tokens_ordered=tokens_ordered,
                    is_broken=is_broken,
                )
            )

    if current is not None and not skip_current:
        tablets.append(current)

    return tablets


def parse_atf_file(
    atf_path: Path,
    catalogue: dict[str, dict[str, Any]] | None = None,
    allowed_p_numbers: set[str] | None = None,
) -> list[Tablet]:
    """Parsea un archivo .atf completo desde disco."""
    with atf_path.open("r", encoding="utf-8", errors="replace") as fh:
        return parse_atf_stream(fh, catalogue=catalogue, allowed_p_numbers=allowed_p_numbers)
