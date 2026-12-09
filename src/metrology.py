"""Sistemas metrológicos exactos del proto-cuneiforme (Robert K. Englund) con fractions.Fraction."""

from __future__ import annotations

from fractions import Fraction
from typing import Any

# Tablas exactas de equivalencia en unidades base de N01 (sin errores de punto flotante).
# Fuente académica: Englund (1998, 2004) / CDLI Proto-Cuneiform Sign List.
METROLOGY_SYSTEMS: dict[str, dict[str, Fraction]] = {
    # Sistema Sexagesimal (S): conteo discreto estándar (personas, ganado, objetos)
    "S": {
        "N01": Fraction(1, 1),
        "N14": Fraction(10, 1),
        "N34": Fraction(60, 1),
        "N48": Fraction(600, 1),
        "N45": Fraction(3600, 1),
        "N54": Fraction(36000, 1),
    },
    # Sistema Bisexagesimal (B): raciones discretas (pan, pescado, queso)
    "B": {
        "N01": Fraction(1, 1),
        "N14": Fraction(10, 1),
        "N34": Fraction(60, 1),
        "N51": Fraction(120, 1),
        "N56": Fraction(1200, 1),
        "N46": Fraction(7200, 1),
    },
    # Sistema de Capacidad / Cebada (SE): expresado en unidades de N01 (1 bariga = 6 N01)
    "SE": {
        "N30C": Fraction(1, 30),
        "N29A": Fraction(1, 20),
        "N24": Fraction(1, 10),
        "N39B": Fraction(1, 5),
        "N01": Fraction(1, 1),
        "N14": Fraction(6, 1),
        "N45": Fraction(60, 1),
        "N48": Fraction(180, 1),
    },
    # Sistema de Área (GAN2): expresado en unidades de N01 (= 1 iku)
    "GAN2": {
        "N08": Fraction(1, 4),
        "N01": Fraction(1, 1),
        "N14": Fraction(6, 1),     # 1 ese = 6 iku
        "N34": Fraction(18, 1),    # 1 bur = 3 ese = 18 iku
        "N48": Fraction(180, 1),   # 1 bur'u = 10 bur
        "N45": Fraction(1080, 1),  # 1 sar = 60 bur
    },
    # Sistema de Tiempo (U4): expresado en días (1 mes = 30 días)
    "U4": {
        "N01": Fraction(1, 1),
        "N14": Fraction(10, 1),
        "N34": Fraction(30, 1),
    },
}

SYSTEM_LABELS: dict[str, str] = {
    "S": "Sexagesimal (conteo general)",
    "B": "Bisexagesimal (raciones)",
    "SE": "Capacidad / Cebada (SE)",
    "GAN2": "Área / Campos (GAN2)",
    "U4": "Calendario / Tiempo (U4)",
}


def evaluate_numerals(
    numerals: list[dict[str, Any]],
    system: str,
) -> Fraction | None:
    """Evalúa una lista de numerales [{'count': k, 'sign': 'N14'}, ...] bajo un sistema exacto.

    Devuelve None si algún signo numérico no pertenece al sistema solicitado.
    """
    if not numerals:
        return None
    table = METROLOGY_SYSTEMS.get(system)
    if table is None:
        raise ValueError(f"Sistema metrológico desconocido: {system}")

    total = Fraction(0, 1)
    for item in numerals:
        sign = item["sign"]
        count = int(item["count"])
        if sign not in table:
            return None
        total += table[sign] * count
    return total


def evaluate_entry_systems(
    numerals: list[dict[str, Any]],
    systems: tuple[str, ...] = ("S", "B", "SE", "GAN2", "U4"),
) -> dict[str, Fraction]:
    """Evalúa una lista de numerales en todos los sistemas compatibles y devuelve sus valores exactos."""
    results: dict[str, Fraction] = {}
    for sys_code in systems:
        val = evaluate_numerals(numerals, sys_code)
        if val is not None:
            results[sys_code] = val
    return results


def infer_likely_systems(signs: list[str], numerals: list[dict[str, Any]]) -> list[str]:
    """Sugiere los sistemas más probables usando pistas de signos y compatibilidad numérica."""
    compatible = list(evaluate_entry_systems(numerals).keys())
    if not compatible:
        return []

    sign_set = {s.upper() for s in signs}
    prioritized: list[str] = []

    if any(s.startswith("GAN2") for s in sign_set) and "GAN2" in compatible:
        prioritized.append("GAN2")
    if any(s.startswith(("SZE", "NINDA2", "KAS", "GUR")) for s in sign_set) and "SE" in compatible:
        prioritized.append("SE")
    if any(s.startswith("U4") for s in sign_set) and "U4" in compatible:
        prioritized.append("U4")
    if any(n["sign"] in {"N51", "N56", "N46"} for n in numerals) and "B" in compatible:
        prioritized.append("B")

    for sys_code in ("S", "SE", "B", "GAN2", "U4"):
        if sys_code in compatible and sys_code not in prioritized:
            prioritized.append(sys_code)
    return prioritized


def format_fraction(val: Fraction) -> str:
    """Formatea una Fraction de manera legible (entero o fracción irreducible)."""
    if val.denominator == 1:
        return str(val.numerator)
    return f"{val.numerator}/{val.denominator}"
