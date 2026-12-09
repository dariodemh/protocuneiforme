"""Sistemas metrológicos exactos del proto-cuneiforme verificados en Ronda 1 con fractions.Fraction.

Fuente empírica: `analisis/01_metrologia/tablas_verificadas.json` (166 ecuaciones no triviales exactas
sobre el corpus vivo de CDLI Uruk V/IV/III, p <= 0.005 frente a 200 tablas nulas).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

# Signos cuya variante (~a, ~b, ~c) distingue subsistema metrológico y DEBE conservarse
KEEP_VARIANT_SIGNS: frozenset[str] = frozenset({"N07", "N24", "N28", "N29", "N30", "N39", "N42"})

# Contadores/marcadores no metrológicos: nunca se suman en auditorías de totales
NON_METROLOGICAL_SIGNS: frozenset[str] = frozenset({"N57", "N58", "N59", "LAGAB~a"})

# Cúmulo EN (Uruk IV): el reverso no es una suma; queda fuera de P01
EN_CLUSTER_SIGNS: frozenset[str] = frozenset({"N07", "N07~a", "N07~b", "N08", "N09", "N11", "N12"})

_RE_SIGN_CODE = re.compile(r"^(N\d+)([A-Za-z])?('*)(~[a-z]\d*)?('*)(@[a-z])?$")

# Alias históricos de v0.1 / transliteraciones compactas -> forma canónica de Ronda 1
LEGACY_SIGN_ALIASES: dict[str, str] = {
    "N39A": "N39~a",
    "N39B": "N39~b",
    "N42A": "N42~a",
    "N42B": "N42~b",
    "N24A": "N24~a",
    "N24B": "N24~b",
    "N28B": "N28~b",
    "N28C": "N28~c",
    "N29A": "N29~a",
    "N29B": "N29~b",
    "N29C": "N29~c",
    "N30A": "N30~a",
    "N30C": "N30~c",
    "N07A": "N07~a",
    "N07B": "N07~b",
}


def normalize_numeral_sign(raw: str) -> tuple[str, list[str]]:
    """Normaliza un código de signo numérico preservando variantes de fracción y N07.

    Ejemplos:
      'N29A~b' -> ('N29~b', ['letra:A'])
      'N39B'   -> ('N39~b', ['alias:N39B'])
      'N01@f'  -> ('N01', ['@f'])
      'N30c'   -> ('N30~c', ['letra:c'])
    """
    raw = raw.strip()
    if raw in LEGACY_SIGN_ALIASES:
        return LEGACY_SIGN_ALIASES[raw], [f"alias:{raw}"]

    m = _RE_SIGN_CODE.match(raw)
    if not m:
        return raw, ["no_N"]

    base, letter, p1, var, p2, at = m.groups()
    flags: list[str] = []
    if letter:
        flags.append(f"letra:{letter}")
        if not var:
            var = "~" + letter.lower()
    if p1 or p2:
        flags.append("prima")
    if at:
        flags.append(at)

    if base in KEEP_VARIANT_SIGNS:
        clean_var = re.sub(r"\d+$", "", var) if var else ""
        canonical = base + clean_var + (p1 or "") + (p2 or "")
    else:
        canonical = base
        if var:
            flags.append(var)
    return canonical, flags


# ---------------------------------------------------------------------------
# Tablas exactas verificadas en Ronda 1 (`tablas_verificadas.json`)
# ---------------------------------------------------------------------------
# Nota: U4 (calificador de fecha/edad tras la coma) y EN (Uruk IV sin totales)
# están explícitamente excluidos de METROLOGY_SYSTEMS.
METROLOGY_SYSTEMS: dict[str, dict[str, Fraction]] = {
    # Sexagesimal (S): conteo discreto (N01 x10 N14 x6 N34 x10 N48 x6 N45 x10 N50)
    "S": {
        "N01": Fraction(1, 1),
        "N14": Fraction(10, 1),
        "N34": Fraction(60, 1),
        "N48": Fraction(600, 1),
        "N45": Fraction(3600, 1),
        "N50": Fraction(36000, 1),
    },
    # Bisexagesimal (B): raciones discretas (N01 x10 N14 x6 N34 x2 N51 x10 N54 x6 N56)
    # Nota Ronda 1: fijado por orden de escritura y conteos máximos; sin totales intactos en el corpus.
    "B": {
        "N01": Fraction(1, 1),
        "N14": Fraction(10, 1),
        "N34": Fraction(60, 1),
        "N51": Fraction(120, 1),
        "N54": Fraction(1200, 1),
        "N56": Fraction(7200, 1),
    },
    # Familia fusionada S/B para evaluación cuando S y B comparten N01/N14/N34
    "SB": {
        "N01": Fraction(1, 1),
        "N14": Fraction(10, 1),
        "N34": Fraction(60, 1),
        "N51": Fraction(120, 1),
        "N48": Fraction(600, 1),
        "N54": Fraction(1200, 1),
        "N45": Fraction(3600, 1),
        "N56": Fraction(7200, 1),
        "N50": Fraction(36000, 1),
    },
    # Sexagesimal derivado (S′): trazos diagonales
    "S'": {
        "N02": Fraction(1, 1),
        "N15": Fraction(10, 1),
        "N35": Fraction(60, 1),
    },
    # Capacidad / Cebada (SE): unifica ŠE, ŠE′, ŠE″ y ŠE* (se totalizan 1:1 en unidades de N01)
    # Cadena principal: 1/10 x2 1/5 x5 1 x6 6 x10 60 x3 180 x10 1800
    "SE": {
        # --- Fracciones finas PROVISIONALES (no verificadas por sumas: se cancelan en el corpus) ---
        "N16": Fraction(1, 120),
        "N30~a": Fraction(1, 120),
        "N30~c": Fraction(1, 120),
        "N26": Fraction(1, 60),
        "N27": Fraction(1, 60),
        "N29~a": Fraction(1, 60),
        "N29~b": Fraction(1, 60),
        "N29~c": Fraction(1, 60),
        "N28": Fraction(1, 30),
        "N28~b": Fraction(1, 30),
        "N28~c": Fraction(1, 30),
        # --- ŠE base ---
        "N24": Fraction(1, 10),
        "N39~a": Fraction(1, 5),
        "N39~b": Fraction(1, 5),
        "N01": Fraction(1, 1),
        "N14": Fraction(6, 1),
        "N45": Fraction(60, 1),
        "N34": Fraction(180, 1),
        "N48": Fraction(1800, 1),
        # --- ŠE′ (malta / cebada germinada, 1:1 con ŠE) ---
        "N24~b": Fraction(1, 10),
        "N41": Fraction(1, 5),
        "N04": Fraction(1, 1),
        "N19": Fraction(6, 1),
        "N46": Fraction(60, 1),
        "N36": Fraction(180, 1),
        "N49": Fraction(1800, 1),
        # --- ŠE″ (escanda / trigo emmer, 1:1 con ŠE) ---
        "N25": Fraction(1, 10),
        "N42~a": Fraction(1, 5),
        "N42~b": Fraction(1, 5),
        "N05": Fraction(1, 1),
        "N20": Fraction(6, 1),
        "N47": Fraction(60, 1),
        "N37": Fraction(180, 1),
        # --- ŠE* (sémola / derivados de cebada, 1:1 con ŠE) ---
        "N24~a": Fraction(1, 10),
        "N40": Fraction(1, 5),
        "N03": Fraction(1, 1),
        "N18": Fraction(6, 1),
    },
    # Área / Campos (GAN2): en iku (N01=1 iku, N22=6 eše, N14=18 bur, N50=180 bur′u, N45=1080 šar)
    # Nota Ronda 1: N08 queda NO RESUELTO (aparece hasta 9x, incompatible con 1/4) y se excluye por defecto.
    "GAN2": {
        "N01": Fraction(1, 1),
        "N22": Fraction(6, 1),
        "N14": Fraction(18, 1),
        "N50": Fraction(180, 1),
        "N45": Fraction(1080, 1),
    },
}

# Signos cuya equivalencia es PROVISIONAL o NO RESUELTA (deben propagar bandera `provisional=True`)
PROVISIONAL_SIGNS: dict[str, frozenset[str]] = {
    "S": frozenset({"N50"}),
    "B": frozenset({"N51", "N54", "N56"}),
    "SB": frozenset({"N50", "N51", "N54", "N56"}),
    "S'": frozenset({"N15", "N35"}),
    "SE": frozenset(
        {
            "N16",
            "N26",
            "N27",
            "N28",
            "N28~b",
            "N28~c",
            "N29~a",
            "N29~b",
            "N29~c",
            "N30~a",
            "N30~c",
            "N24~b",
            "N37",
        }
    ),
    "GAN2": frozenset({"N08", "N45"}),
}

# Estado granular de evidencia empírica en el corpus CDLI (Ronda 1)
SIGN_EVIDENCE_STATUS: dict[str, dict[str, str]] = {
    "S": {
        "N01": "unidad_base",
        "N14": "verificado_por_sumas",
        "N34": "verificado_por_sumas",
        "N48": "decidido_por_duelo_S",
        "N45": "decidido_por_duelo_S",
        "N50": "orden_de_escritura",
    },
    "B": {
        "N01": "unidad_base",
        "N14": "verificado_por_sumas",
        "N34": "verificado_por_sumas",
        "N51": "orden_y_conteo",
        "N54": "orden_y_conteo",
        "N56": "orden_y_conteo",
    },
    "S'": {
        "N02": "unidad_base",
        "N15": "apoyo_debil",
        "N35": "orden_de_escritura",
    },
    "SE": {
        "N16": "provisional",
        "N26": "provisional",
        "N27": "provisional",
        "N28": "provisional",
        "N28~b": "provisional",
        "N28~c": "provisional",
        "N29~a": "provisional",
        "N29~b": "provisional",
        "N29~c": "provisional",
        "N30~a": "provisional",
        "N30~c": "provisional",
        "N24": "verificado_por_sumas",
        "N24~a": "apoyo_por_sumas",
        "N24~b": "provisional",
        "N25": "verificado_por_sumas",
        "N39~a": "verificado_por_sumas",
        "N39~b": "apoyo_por_variante",
        "N40": "verificado_por_sumas",
        "N41": "apoyo_por_sumas",
        "N42~a": "verificado_por_sumas",
        "N42~b": "apoyo_por_variante",
        "N01": "unidad_base",
        "N03": "verificado_por_sumas",
        "N04": "verificado_por_sumas",
        "N05": "verificado_por_sumas",
        "N14": "verificado_por_sumas",
        "N18": "verificado_por_sumas",
        "N19": "verificado_por_sumas",
        "N20": "verificado_por_sumas",
        "N45": "verificado_por_sumas",
        "N46": "verificado_por_sumas",
        "N47": "verificado_por_sumas",
        "N34": "verificado_por_sumas",
        "N36": "verificado_por_sumas",
        "N37": "provisional",
        "N48": "verificado_por_sumas",
        "N49": "verificado_por_sumas",
    },
    "GAN2": {
        "N01": "unidad_base",
        "N22": "apoyo_intracaso",
        "N14": "apoyo_intracaso",
        "N50": "apoyo_intracaso",
        "N45": "orden_y_conteo",
    },
}

# Mapeo signo -> subsistema dentro de SE y SB
SE_SUBSYSTEMS: dict[str, str] = {
    **{
        s: "ŠE"
        for s in (
            "N16", "N26", "N30~a", "N29~a", "N28", "N24", "N39~a", "N39~b",
            "N01", "N14", "N45", "N34", "N48",
        )
    },
    **{
        s: "ŠE′"
        for s in ("N29~b", "N28~b", "N24~b", "N41", "N04", "N19", "N46", "N36", "N49")
    },
    **{
        s: "ŠE″"
        for s in ("N30~c", "N29~c", "N28~c", "N27", "N25", "N42~a", "N42~b", "N05", "N20", "N47", "N37")
    },
    **{s: "ŠE*" for s in ("N24~a", "N40", "N03", "N18")},
}

SB_SUBSYSTEMS: dict[str, str] = {
    "N45": "S",
    "N48": "S",
    "N50": "S",
    "N51": "B",
    "N54": "B",
    "N56": "B",
}

SYSTEM_LABELS: dict[str, str] = {
    "S": "Sexagesimal (conteo discreto)",
    "B": "Bisexagesimal (raciones discretas)",
    "SB": "Sexagesimal / Bisexagesimal (familia S/B)",
    "S'": "Sexagesimal derivado (S′)",
    "SE": "Capacidad / Cebada (ŠE + ŠE′ + ŠE″ + ŠE*)",
    "GAN2": "Área / Superficie (GAN2, en iku)",
}

# Signos exclusivos que identifican inequívocamente una familia metrológica
EXCLUSIVE_SYSTEM_SIGNS: dict[str, frozenset[str]] = {
    "SE": frozenset(SE_SUBSYSTEMS.keys()) - {"N01", "N14", "N34", "N45", "N48"},
    "B": frozenset({"N51", "N54", "N56"}),
    "S'": frozenset({"N02", "N15", "N35"}),
    "GAN2": frozenset({"N22"}),
}


@dataclass
class EvaluationResult:
    """Resultado detallado de evaluar una notación en un sistema metrológico."""

    system: str
    value: Fraction
    subsystems: list[str]
    uses_provisional: bool
    provisional_signs: list[str]


def _canonical_sign(sign: str) -> str:
    return normalize_numeral_sign(sign)[0]


def evaluate_numerals_detailed(
    numerals: list[dict[str, Any]],
    system: str,
    allow_provisional: bool = True,
) -> EvaluationResult | None:
    """Evalúa numerales en un sistema devolviendo valor exacto, subsistemas y bandera provisional."""
    if not numerals:
        return None
    table = METROLOGY_SYSTEMS.get(system)
    if table is None:
        raise ValueError(f"Sistema metrológico desconocido: {system}")

    prov_set = PROVISIONAL_SIGNS.get(system, frozenset())
    total = Fraction(0, 1)
    provisional_used: set[str] = set()
    subsystems: set[str] = set()

    for item in numerals:
        sign = _canonical_sign(str(item["sign"]))
        count = int(item["count"])
        if sign not in table:
            return None
        if sign in prov_set:
            if not allow_provisional:
                return None
            provisional_used.add(sign)
        total += table[sign] * count
        if system == "SE" and sign in SE_SUBSYSTEMS:
            subsystems.add(SE_SUBSYSTEMS[sign])
        elif system in {"S", "B", "SB"} and sign in SB_SUBSYSTEMS:
            subsystems.add(SB_SUBSYSTEMS[sign])

    if not subsystems:
        subsystems.add(system)

    return EvaluationResult(
        system=system,
        value=total,
        subsystems=sorted(subsystems),
        uses_provisional=bool(provisional_used),
        provisional_signs=sorted(provisional_used),
    )


def evaluate_numerals(
    numerals: list[dict[str, Any]],
    system: str,
    allow_provisional: bool = True,
) -> Fraction | None:
    """Evalúa [{'count': k, 'sign': 'N14'}, ...] bajo un sistema exacto; devuelve None si no es compatible."""
    res = evaluate_numerals_detailed(numerals, system, allow_provisional=allow_provisional)
    return res.value if res is not None else None


def evaluate_entry_systems(
    numerals: list[dict[str, Any]],
    systems: tuple[str, ...] = ("S", "B", "SE", "GAN2", "S'"),
    allow_provisional: bool = True,
) -> dict[str, Fraction]:
    """Evalúa una lista de numerales en todos los sistemas compatibles."""
    results: dict[str, Fraction] = {}
    for sys_code in systems:
        val = evaluate_numerals(numerals, sys_code, allow_provisional=allow_provisional)
        if val is not None:
            results[sys_code] = val
    return results


def has_gan2_gate(signs: list[str], numerals: list[dict[str, Any]]) -> bool:
    """Compuerta de Ronda 1: GAN2 solo se ofrece si hay signo exclusivo (N22) o GAN2 en el texto."""
    canon_nums = {_canonical_sign(str(n["sign"])) for n in numerals}
    if "N22" in canon_nums:
        return True
    return any("GAN2" in s.upper() for s in signs)


def infer_likely_systems(
    signs: list[str],
    numerals: list[dict[str, Any]],
    allow_provisional: bool = True,
) -> list[str]:
    """Sugiere sistemas compatibles por notación aplicando la compuerta de contexto para GAN2."""
    compatible = list(
        evaluate_entry_systems(
            numerals,
            systems=("SE", "S", "B", "GAN2", "S'"),
            allow_provisional=allow_provisional,
        ).keys()
    )
    if not compatible:
        return []

    if "GAN2" in compatible and not has_gan2_gate(signs, numerals):
        compatible.remove("GAN2")

    canon_nums = {_canonical_sign(str(n["sign"])) for n in numerals}
    sign_upper = {s.upper() for s in signs}
    prioritized: list[str] = []

    if "S'" in compatible and (canon_nums & EXCLUSIVE_SYSTEM_SIGNS["S'"]):
        prioritized.append("S'")
    if "SE" in compatible and (
        (canon_nums & EXCLUSIVE_SYSTEM_SIGNS["SE"])
        or any(s.startswith(("SZE", "NINDA2", "KAS", "GUR", "|SZE")) for s in sign_upper)
    ):
        prioritized.append("SE")
    if "GAN2" in compatible and has_gan2_gate(signs, numerals):
        prioritized.append("GAN2")
    if "B" in compatible and (canon_nums & EXCLUSIVE_SYSTEM_SIGNS["B"]):
        prioritized.append("B")
    if "S" in compatible and (canon_nums & {"N48", "N45", "N50"}):
        prioritized.append("S")

    for sys_code in ("SE", "S", "B", "GAN2", "S'"):
        if sys_code in compatible and sys_code not in prioritized:
            prioritized.append(sys_code)
    return prioritized


def format_fraction(val: Fraction) -> str:
    """Formatea una Fraction de manera legible (entero o fracción irreducible)."""
    if val.denominator == 1:
        return str(val.numerator)
    return f"{val.numerator}/{val.denominator}"
