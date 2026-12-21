"""Distribución nula completa de P01d (v2.4), que `arithmetic_audit.json` solo resume con media y máximo.

Re-ejecuta el código sellado de P01d sin modificarlo e intercepta la lista de 200 recuentos que devuelve
`_evaluate_null_specificity`. No es un análisis nuevo: son los mismos 200 valores (misma semilla, mismas
tablas) de los que salen la media 147,26 y el máximo 226 publicados, y el script falla si no coinciden.

Añade una lectura descriptiva que no altera la prueba: 116 de las 274 ecuaciones cierran con las 200 tablas
nulas, es decir, suman 116 tanto a lo observado como a cada tabla nula. Restarlas de los dos lados deja la p
igual y muestra el tamaño del efecto en las ecuaciones que sí pueden distinguir una tabla de otra.

La distribución es bimodal: el grupo alto son exactamente las tablas nulas que sortean N14 = 10 en S o en ŠE.
Es decir, los máximos del nulo no son ruido, sino tablas que aciertan por azar el factor más usado del corpus.
La separación se buscó después de ver la distribución (exploratoria).

Uso: python analisis/16_nulo_p01d/distribucion_nula.py   (requiere outputs/parsed_tablets.json)
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from src import arithmetic_audit as aa  # noqa: E402
from src import p01d  # noqa: E402


def capture() -> tuple[dict, dict, list[int], list[int]]:
    calls: list[list[int]] = []
    original = aa._evaluate_null_specificity

    def spy(*args, **kwargs):
        totals, hits = original(*args, **kwargs)
        calls.append(list(totals))
        return totals, hits

    aa._evaluate_null_specificity = spy
    try:
        summary = p01d.run(None)
        tier_a = p01d.tier_a_null(summary)
    finally:
        aa._evaluate_null_specificity = original
    return summary, tier_a, calls[0], calls[1]


def n14_is_ten(n_tables: int, seed: int = aa.RANDOM_SEED) -> list[bool]:
    """¿La tabla nula i sortea N14 = 10 en S o en ŠE? Son las mismas tablas que usa la prueba.

    10 es el valor publicado de N14 en S. Como cada tablilla se prueba en todos los sistemas cuyos signos la
    cubren, una cuenta discreta (S) también cierra si es la tabla ŠE nula la que da 10."""
    rng = random.Random(seed)
    with p01d.structures_v24():
        tabs = [aa._generate_random_factor_tables(rng) for _ in range(n_tables)]
    return [t["S"]["N14"] == 10 or t["SE"]["N14"] == 10 for t in tabs]


def split(totals: list[int], hit: list[bool]) -> dict:
    out = {}
    for label, flag in (("con_N14_igual_a_10", True), ("sin_N14_igual_a_10", False)):
        v = [t for t, h in zip(totals, hit) if h is flag]
        out[label] = {"tablas": len(v), "min": min(v), "media": round(sum(v) / len(v), 2), "max": max(v)}
    return out


def describe(observed: int, totals: list[int], always: int) -> dict:
    mean = sum(totals) / len(totals)
    return {
        "observado": observed,
        "nulo": totals,
        "nulo_media": round(mean, 3),
        "nulo_maximo": max(totals),
        "p": round((sum(t >= observed for t in totals) + 1) / (len(totals) + 1), 6),
        "cierran_con_toda_tabla": always,
        "discriminantes_observado": observed - always,
        "discriminantes_nulo_media": round(mean - always, 3),
        "discriminantes_nulo_maximo": max(totals) - always,
        "razon_discriminantes": round((observed - always) / (mean - always), 2),
    }


def main() -> None:
    summary, tier_a, totals_ah, totals_a = capture()
    published = json.loads((ROOT / "analisis/14_v2_4/p01d/arithmetic_audit.json").read_text(encoding="utf-8"))
    published_a = json.loads((ROOT / "analisis/14_v2_4/p01d/nivel_A.json").read_text(encoding="utf-8"))
    assert round(sum(totals_ah) / len(totals_ah), 3) == published["null_mean_equations"]
    assert max(totals_ah) == published["null_max_equations"]
    assert round(sum(totals_a) / len(totals_a), 3) == published_a["nulo_media"] and max(totals_a) == published_a["nulo_maximo"]

    exact = [r for r in summary["exact_records"] if r.get("is_nontrivial", True)] + summary["intracase_exact_records"]
    always = [r for r in exact if r["null_hit_rate"] == 1.0]
    out = {
        "fuente": "código sellado de P01d (v2.4), semilla y tablas nulas originales; reproduce media y máximo publicados",
        "n_tablas": len(totals_ah),
        "A_y_H": describe(summary["total_nontrivial_equations"], totals_ah, len(always)),
        "Nivel_A": describe(tier_a["observado"], totals_a, sum(r["damage_tier"] == "A" for r in always)),
    }
    hit = n14_is_ten(len(totals_ah))
    out["tabla_con_N14_igual_a_10"] = hit
    out["A_y_H"]["por_N14"], out["Nivel_A"]["por_N14"] = split(totals_ah, hit), split(totals_a, hit)
    (HERE / "resultados.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: ({a: b for a, b in v.items() if a != "nulo"} if isinstance(v, dict) else v)
                      for k, v in out.items() if k != "tabla_con_N14_igual_a_10"},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
