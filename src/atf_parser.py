"""Parser determinista v2.0 de transliteraciones ATF (CDLI) para proto-cuneiforme.

Implementa las recomendaciones verificadas de Ronda 0 y Ronda 1:
- Captura todas las formas de ID de línea (`1.`, `1'.`, `1.a.`, `1.b1.`, `1.b1.b01.`, `6-7.`, `a001.`),
  guardando jerarquía `(case_id, sub_id)`.
- Separa cantidad vs. calificación en la primera coma `,` aislada (o prefijo numérico si no hay coma).
- Preserva variantes de fracciones y de `N07`, normalizando `N29A~b -> N29~b`, `@f`, etc.
- Distingue 3 niveles de daño (`none`, `hash_legible`, `hard`) por separado para numerales y texto,
  evitando marcar como rotas tablillas con daño puramente textual.
- Conserva signos compuestos `|...|`, extrae calificadores temporales `|U4...|` aparte y separa
  contadores no metrológicos (`N57`, `N58`, `N59`, `LAGAB~a`).
- Registra lagunas `$ ... broken/missing/effaced/defaced/traces` por cara y enlaces léxicos `>>Q...`.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

from src.metrology import NON_METROLOGICAL_SIGNS, normalize_numeral_sign

RE_TABLET_HEADER = re.compile(r"^&(P\d{6})(?:\s*=\s*(.*))?$")
# Captura cualquier ID de línea seguido de punto (las 29 formas reales medidas en Ronda 0)
RE_LINE_ENTRY = re.compile(r"^(\S+?)\.(?:\s+(.*))?$")
# Token numérico limpio: 3(N14), 1(N39~a), 1(N01@f), n(N01), 4(LAGAB~a)
RE_NUMERAL = re.compile(r"^(\d+|n)\(([^()\s]+)\)$")
# Sub-caso jerárquico: 1.a, 1.b1, 1'.a, 1.b1.b01, 2.b3', 3.b1A1
RE_SUBCASE_ID = re.compile(r"^(\d+'?)\.([A-Za-z][A-Za-z0-9'.]*)$")
RE_LACUNA = re.compile(r"\b(broken|missing|effaced|defaced|traces)\b", re.IGNORECASE)
RE_U4_COMPOUND = re.compile(r"^\|U4([x.+])(.+)\|$")

SURFACES: tuple[str, ...] = (
    "obverse",
    "reverse",
    "left",
    "right",
    "top",
    "bottom",
    "edge",
    "seal",
    "surface",
)
NON_ADMIN_GENRES: frozenset[str] = frozenset(
    {
        "lexical",
        "vocabularies",
        "seals and sealings",
        "literary",
        "official or display",
    }
)


def parse_line_hierarchy(line_id: str) -> tuple[str, str]:
    """Descompone un ID de línea en `(case_id, sub_id)`.

    Ejemplos:
      '1'        -> ('1', '')
      '1.a'      -> ('1', 'a')
      '1.b1'     -> ('1', 'b1')
      '1.b1.b01' -> ('1', 'b1.b01')
      '2'.a'     -> ("2'", 'a')
    """
    m = RE_SUBCASE_ID.match(line_id)
    if m:
        return m.group(1), m.group(2)
    return line_id, ""


def _parse_u4_compound(clean_tok: str) -> dict[str, Any] | None:
    """Extrae metadatos estructurados de un compuesto temporal/etario `|U4...|`."""
    m = RE_U4_COMPOUND.match(clean_tok)
    if not m:
        return None
    op, inner = m.group(1), m.group(2)
    nums = [
        {"count": int(c) if c.isdigit() else None, "sign": normalize_numeral_sign(s)[0]}
        for c, s in re.findall(r"(\d+|n)\((N\d+[^()\s]*)\)", inner)
    ]
    return {"raw": clean_tok, "operator": op, "inner": inner, "numerals": nums}


@dataclass
class CaseEntry:
    """Una línea/caso administrativo dentro de una cara y columna de la tablilla."""

    surface: str
    column: str
    line_id: str
    raw_text: str
    case_id: str = ""
    sub_id: str = ""
    numerals: list[dict[str, Any]] = field(default_factory=list)
    non_metrological_counts: list[dict[str, Any]] = field(default_factory=list)
    qualifier_numerals: list[dict[str, Any]] = field(default_factory=list)
    signs: list[str] = field(default_factory=list)
    compounds: list[str] = field(default_factory=list)
    u4_qualifiers: list[dict[str, Any]] = field(default_factory=list)
    tokens_ordered: list[dict[str, str]] = field(default_factory=list)
    has_comma: bool = False
    numeral_damage: str = "none"  # "none" | "hash_legible" | "hard"
    text_damage: str = "none"     # "none" | "hash_legible" | "hard"
    is_broken: bool = False       # True SOLO si numeral_damage == "hard"
    flags: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.case_id and self.line_id:
            self.case_id, self.sub_id = parse_line_hierarchy(self.line_id)


@dataclass
class Tablet:
    """Representación estructurada de una tablilla proto-cuneiforme en formato ATF."""

    p_number: str
    designation: str
    period: str = "Unknown"
    provenience: str = "Unknown"
    genre: str = ""
    subgenre: str = ""
    excavation_no: str = ""
    findspot_square: str = ""
    cdli_url: str = ""
    entries: list[CaseEntry] = field(default_factory=list)
    surface_lacunae: dict[str, int] = field(default_factory=dict)
    has_composite_links: bool = False

    @property
    def obverse_entries(self) -> list[CaseEntry]:
        return [e for e in self.entries if e.surface == "obverse"]

    @property
    def reverse_entries(self) -> list[CaseEntry]:
        return [e for e in self.entries if e.surface == "reverse"]

    @property
    def has_broken_numerals(self) -> bool:
        """True únicamente si algún numeral tiene daño duro (`[...]`, `?`, `n(...)`, `X`, `< >`)."""
        return any(e.numeral_damage == "hard" for e in self.entries)

    @property
    def has_hash_numerals(self) -> bool:
        """True si algún numeral lleva marca `#` (dañado pero legible, nivel H)."""
        return any(e.numeral_damage == "hash_legible" for e in self.entries)

    @property
    def has_broken_text(self) -> bool:
        """True si algún signo textual tiene daño duro."""
        return any(e.text_damage == "hard" for e in self.entries)

    @property
    def has_obv_rev_lacunae(self) -> bool:
        """True si existe una laguna `$ ... broken/missing/...` en anverso o reverso."""
        return (self.surface_lacunae.get("obverse", 0) + self.surface_lacunae.get("reverse", 0)) > 0

    @property
    def is_administrative(self) -> bool:
        """Excluye listas léxicas (`>>Q`, Lexical, Vocabularies) y géneros no administrativos."""
        if self.has_composite_links:
            return False
        if not self.genre:
            return True
        genres_lower = {g.strip().lower() for g in self.genre.split(";") if g.strip()}
        if "administrative" in genres_lower or "account" in genres_lower:
            return True
        return not bool(genres_lower & NON_ADMIN_GENRES)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _strip_epigraphic(tok: str) -> str:
    return re.sub(r"[\[\]#?!*<>]", "", tok).strip()


def _is_qty_like(tok: str) -> bool:
    c = _strip_epigraphic(tok)
    return bool(RE_NUMERAL.match(c)) or "..." in tok or c in {"N", "n", "X", "x"}


def _upgrade_damage(current: str, new: str) -> str:
    rank = {"none": 0, "hash_legible": 1, "hard": 2}
    return new if rank[new] > rank[current] else current


def parse_case_tokens(text: str) -> dict[str, Any]:
    """Parsea una línea ATF separando cantidad vs. calificación, daño y compuestos."""
    toks = text.split()
    if "," in toks:
        idx = toks.index(",")
        q_toks, t_toks, has_comma = toks[:idx], toks[idx + 1 :], True
    else:
        j = 0
        while j < len(toks) and _is_qty_like(toks[j]):
            j += 1
        q_toks, t_toks, has_comma = toks[:j], toks[j:], False

    numerals: list[dict[str, Any]] = []
    non_metrological_counts: list[dict[str, Any]] = []
    qualifier_numerals: list[dict[str, Any]] = []
    signs: list[str] = []
    compounds: list[str] = []
    u4_qualifiers: list[dict[str, Any]] = []
    tokens_ordered: list[dict[str, str]] = []
    flags: list[str] = []

    numeral_damage = "none"
    text_damage = "none"

    # Estado de corchetes [ ... ] propagado de izquierda a derecha a lo largo de la línea
    inside_brackets = False

    def _consume_brackets(tok: str) -> bool:
        nonlocal inside_brackets
        in_br = inside_brackets or ("[" in tok) or ("]" in tok)
        for ch in tok:
            if ch == "[":
                inside_brackets = True
            elif ch == "]":
                inside_brackets = False
        return in_br

    # 1. Zona de CANTIDAD (antes de la coma)
    for raw_tok in q_toks:
        if raw_tok.startswith(("$", "#", "@")):
            continue
        in_br = _consume_brackets(raw_tok)
        cleaned = _strip_epigraphic(raw_tok)
        tok_hard = in_br or ("?" in raw_tok) or ("<" in raw_tok) or (">" in raw_tok) or ("..." in raw_tok)
        tok_hash = "#" in raw_tok

        if "|" in raw_tok:
            u4_meta = _parse_u4_compound(cleaned)
            if u4_meta is not None:
                u4_qualifiers.append(u4_meta)
                tokens_ordered.append({"type": "u4_qualifier", "value": cleaned})
            else:
                compounds.append(cleaned)
                signs.append(cleaned)
                tokens_ordered.append({"type": "sign", "value": cleaned})
            flags.append("compuesto_en_cantidad")
            if tok_hard:
                text_damage = _upgrade_damage(text_damage, "hard")
            elif tok_hash:
                text_damage = _upgrade_damage(text_damage, "hash_legible")
            continue

        m_num = RE_NUMERAL.match(cleaned)
        if m_num:
            qty_str, raw_sign = m_num.groups()
            canon_sign, sign_flags = normalize_numeral_sign(raw_sign)
            if "!" in raw_tok:
                flags.append("corregido!")
            for sf in sign_flags:
                flags.append(f"{canon_sign}:{sf}")

            if qty_str == "n" or tok_hard:
                numeral_damage = _upgrade_damage(numeral_damage, "hard")
            elif tok_hash:
                numeral_damage = _upgrade_damage(numeral_damage, "hash_legible")

            if qty_str == "n":
                tokens_ordered.append({"type": "numeral_broken", "value": canon_sign})
            else:
                qty = int(qty_str)
                entry_obj: dict[str, Any] = {"count": qty, "sign": canon_sign, "raw": raw_tok}
                if sign_flags:
                    entry_obj["modifiers"] = sign_flags
                if canon_sign in NON_METROLOGICAL_SIGNS or raw_sign in NON_METROLOGICAL_SIGNS:
                    non_metrological_counts.append(entry_obj)
                    tokens_ordered.append({"type": "non_metro_count", "value": f"{qty}({canon_sign})"})
                else:
                    numerals.append(entry_obj)
                    tokens_ordered.append({"type": "numeral", "value": f"{qty}({canon_sign})"})
            continue

        if "..." in raw_tok or cleaned in {"X", "x", "N", "n"}:
            numeral_damage = _upgrade_damage(numeral_damage, "hard")
            continue

        if cleaned and cleaned != "-":
            signs.append(cleaned)
            tokens_ordered.append({"type": "sign", "value": cleaned})
            flags.append(f"signo_en_cantidad:{cleaned}")
            if tok_hard:
                text_damage = _upgrade_damage(text_damage, "hard")
            elif tok_hash:
                text_damage = _upgrade_damage(text_damage, "hash_legible")

    # 2. Zona de CALIFICACIÓN / TEXTO (después de la coma)
    for raw_tok in t_toks:
        if raw_tok.startswith(("$", "#", "@")):
            continue
        in_br = _consume_brackets(raw_tok)
        cleaned = _strip_epigraphic(raw_tok)
        tok_hard = in_br or ("?" in raw_tok) or ("<" in raw_tok) or (">" in raw_tok) or ("..." in raw_tok)
        tok_hash = "#" in raw_tok

        if not cleaned or cleaned in {"x", "X", "...", "-", ",", "n", "N"}:
            if tok_hard or cleaned in {"x", "X", "n", "N"} or "..." in raw_tok:
                text_damage = _upgrade_damage(text_damage, "hard")
            continue

        if tok_hard:
            text_damage = _upgrade_damage(text_damage, "hard")
        elif tok_hash:
            text_damage = _upgrade_damage(text_damage, "hash_legible")

        if "|" in raw_tok:
            u4_meta = _parse_u4_compound(cleaned)
            if u4_meta is not None:
                u4_qualifiers.append(u4_meta)
                tokens_ordered.append({"type": "u4_qualifier", "value": cleaned})
            else:
                compounds.append(cleaned)
                signs.append(cleaned)
                tokens_ordered.append({"type": "sign", "value": cleaned})
            continue

        m_num = RE_NUMERAL.match(cleaned)
        if m_num:
            qty_str, raw_sign = m_num.groups()
            canon_sign, sign_flags = normalize_numeral_sign(raw_sign)
            if not has_comma and not numerals:
                # Línea sin coma donde un signo precede al numeral (ej. cabecera pre-numeral)
                if qty_str == "n" or tok_hard:
                    numeral_damage = _upgrade_damage(numeral_damage, "hard")
                elif tok_hash:
                    numeral_damage = _upgrade_damage(numeral_damage, "hash_legible")
                if qty_str == "n":
                    tokens_ordered.append({"type": "numeral_broken", "value": canon_sign})
                else:
                    entry_obj = {"count": int(qty_str), "sign": canon_sign, "raw": raw_tok}
                    if sign_flags:
                        entry_obj["modifiers"] = sign_flags
                    if canon_sign in NON_METROLOGICAL_SIGNS or raw_sign in NON_METROLOGICAL_SIGNS:
                        non_metrological_counts.append(entry_obj)
                        tokens_ordered.append({"type": "non_metro_count", "value": f"{qty_str}({canon_sign})"})
                    else:
                        numerals.append(entry_obj)
                        tokens_ordered.append({"type": "numeral", "value": f"{qty_str}({canon_sign})"})
            else:
                if qty_str != "n":
                    qualifier_numerals.append({"count": int(qty_str), "sign": canon_sign, "raw": raw_tok})
                tokens_ordered.append({"type": "qualifier_numeral", "value": cleaned})
            continue

        signs.append(cleaned)
        tokens_ordered.append({"type": "sign", "value": cleaned})

    return {
        "numerals": numerals,
        "non_metrological_counts": non_metrological_counts,
        "qualifier_numerals": qualifier_numerals,
        "signs": signs,
        "compounds": compounds,
        "u4_qualifiers": u4_qualifiers,
        "tokens_ordered": tokens_ordered,
        "has_comma": has_comma,
        "numeral_damage": numeral_damage,
        "text_damage": text_damage,
        "is_broken": numeral_damage == "hard",
        "flags": flags,
    }


def extract_subcase_groups(entries: list[CaseEntry]) -> list[tuple[CaseEntry, list[CaseEntry]]]:
    """Agrupa sub-casos `X.a` frente a sus hojas `X.b...` dentro de la misma cara/columna/caso."""
    by_case: dict[tuple[str, str, str], list[tuple[str, CaseEntry]]] = defaultdict(list)
    for e in entries:
        if e.sub_id:
            by_case[(e.surface, e.column, e.case_id)].append((e.sub_id, e))

    groups: list[tuple[CaseEntry, list[CaseEntry]]] = []
    for _key, items in by_case.items():
        totals = [e for sid, e in items if sid == "a"]
        if len(totals) != 1 or not totals[0].numerals:
            continue
        sids = [sid for sid, _ in items]
        leaves = [
            e
            for sid, e in items
            if not sid.startswith("a")
            and not any(other != sid and other.startswith(sid) for other in sids)
        ]
        num_leaves = [lf for lf in leaves if lf.numerals or lf.numeral_damage == "hard"]
        if len(num_leaves) >= 1 and all(lf.numerals for lf in num_leaves):
            groups.append((totals[0], num_leaves))
    return groups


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
        if not line or line.startswith("#"):
            continue

        m_head = RE_TABLET_HEADER.match(line)
        if m_head:
            if current is not None and not skip_current:
                tablets.append(current)
            p_num = m_head.group(1)
            desig = (m_head.group(2) or "").strip()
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
                subgenre=meta.get("subgenre", ""),
                excavation_no=meta.get("excavation_no", ""),
                findspot_square=meta.get("findspot_square", ""),
                cdli_url=meta.get("cdli_url") or f"https://cdli.earth/artifacts/{int(p_num[1:])}",
            )
            surface = "obverse"
            column = "1"
            continue

        if current is None or skip_current:
            continue

        if line.startswith(">"):
            if line.startswith(">>Q"):
                current.has_composite_links = True
            continue

        if line.startswith("$"):
            if RE_LACUNA.search(line):
                current.surface_lacunae[surface] = current.surface_lacunae.get(surface, 0) + 1
            continue

        if line.startswith("@"):
            tag = line[1:].lower().strip()
            if tag.startswith("column"):
                parts = tag.split()
                column = parts[1] if len(parts) > 1 else "1"
            elif tag.startswith(("object", "tablet")):
                surface = "obverse"
                column = "1"
            else:
                for surf in SURFACES:
                    if tag.startswith(surf):
                        surface = surf
                        column = "1"
                        break
            continue

        m_line = RE_LINE_ENTRY.match(line)
        if m_line:
            line_id = m_line.group(1)
            content = (m_line.group(2) or "").strip()
            case_id, sub_id = parse_line_hierarchy(line_id)
            parsed = parse_case_tokens(content)
            current.entries.append(
                CaseEntry(
                    surface=surface,
                    column=column,
                    line_id=line_id,
                    case_id=case_id,
                    sub_id=sub_id,
                    raw_text=content,
                    **parsed,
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
