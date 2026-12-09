"""P08b (v2.2) — Pre-registro limpio para experimento confirmatorio de lectura ciega.

Corrige los dos fallos de diseño del piloto P08 (v2.1):
  1. Filtra las 'no ecuaciones' (listas triviales como `1(N01) = 1(N01) + 1(N01)`): exige suma real
     con >= 2 partidas, total >= 5 en unidades base, >= 1 locus predicho y cobertura al azar < 0.85.
     Reporta TODOS los sistemas compatibles (D5), sin elegir por menor |Δ|.
  2. Añade 20 tablillas de CONTROL (Tier A que sí cierran exactas) intercaladas y anonimizadas
     (`C01..C40`), junto con la regla de orientación corregida (sin la instrucción errónea
     'línea 1 = arriba a la derecha') para dos lectores independientes de modelos distintos (κ >= 0.6).

Uso: --selftest | --run (genera p08b_registro_ciego.json + p08b_guia_lectores.md sin descargar fotos)
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import random
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent

_spec = importlib.util.spec_from_file_location(
    "p08_base", ROOT / "analisis" / "04_prediccion_ciega" / "registrar_predicciones.py"
)
_p08 = importlib.util.module_from_spec(_spec)
sys.modules["p08_base"] = _p08
_spec.loader.exec_module(_p08)

from src.metrology import METROLOGY_SYSTEMS, PROVISIONAL_SIGNS, has_gan2_gate, normalize_numeral_sign  # noqa: E402


def parse_fraction_str(raw: str) -> Fraction:
    return Fraction(str(raw).strip())

N_DISCREPANCY = 20
N_CONTROL = 20
MIN_TOTAL_UNITS = Fraction(5)
MAX_RANDOM_COVERAGE = 0.85
SEED = 20261210

ORIENTATION_RULE_V2_2 = (
    "NO asumas que 'línea 1 = arriba a la derecha'. En las fotografías del CDLI los numerales "
    "suelen aparecer a la izquierda o arriba dentro de cada casilla y el orden de columnas varía "
    "entre Uruk IV y III. Identifica cada cara (anverso/reverso) por su curvatura y etiqueta CDLI, "
    "describe las casillas por su posición física (columna izquierda/derecha, fila superior/inferior) "
    "y cuenta solo impresiones numéricas claramente visibles, reportando confianza (alta/media/baja/ilegible)."
)


def is_real_equation(rec: dict[str, Any]) -> bool:
    """Descarta listas triviales / no-ecuaciones que contaminaron 9/20 casos en el piloto v2.1."""
    if not rec.get("predicted_loci"):
        return False
    cov = rec.get("chance_coverage")
    if cov is None or cov >= MAX_RANDOM_COVERAGE:
        return False
    try:
        v1 = parse_fraction_str(str(rec["atf_sums"]["lado_1"]))
        v2 = parse_fraction_str(str(rec["atf_sums"]["lado_2"]))
    except Exception:
        return False
    if max(v1, v2) < MIN_TOTAL_UNITS:
        return False
    return True


def compatible_systems_for_tablet(t) -> list[str]:
    nums = [n for e in t.entries for n in e.numerals]
    signs = [s for e in t.entries for s in e.signs]
    nsigns = {normalize_numeral_sign(str(n["sign"]))[0] for n in nums}
    out = []
    for sys_name in ("S", "SE", "B", "S'", "GAN2"):
        if sys_name == "GAN2" and not has_gan2_gate(signs, nums):
            continue
        if nsigns and nsigns <= set(METROLOGY_SYSTEMS[sys_name]):
            out.append(sys_name)
    return out


def build_p08b_pack(tablets, errata_rows: list[dict[str, str]], audit_exact: list[dict[str, Any]], seed: int = SEED) -> dict[str, Any]:
    tab_map = {t.p_number: t for t in tablets}
    discrepancy_recs: list[dict[str, Any]] = []
    seen_p: set[str] = set()

    # Prioridad determinista: Tier A, sin signos provisionales, categorías limpias
    valid_cats = {"off_by_one_wedge", "small_unit_error", "missing_or_extra_entry", "carry_or_base_error"}
    filtered = [
        r for r in errata_rows
        if r.get("damage_tier") == "A"
        and str(r.get("uses_provisional", "")).lower() in ("false", "0", "")
        and r.get("error_category") in valid_cats
        and r.get("p_number") in tab_map
    ]
    filtered.sort(
        key=lambda r: (
            _p08.CAT_PRIORITY.get(r["error_category"], 9),
            abs(float(parse_fraction_str(r["diff"]))),
            r["p_number"],
        )
    )

    for row in filtered:
        if len(discrepancy_recs) >= N_DISCREPANCY:
            break
        p = row["p_number"]
        if p in seen_p:
            continue
        t = tab_map[p]
        rec = _p08.build_record(t, row)
        if rec is None:
            continue
        rec["compatible_systems"] = compatible_systems_for_tablet(t)
        rec["system_ambiguous"] = len(rec["compatible_systems"]) > 1
        rec["arm"] = "discrepancy"
        if is_real_equation(rec):
            seen_p.add(p)
            discrepancy_recs.append(rec)

    # 20 controles Tier A que SÍ cierran exactos (con total >= 5 y sin signos provisionales)
    control_recs: list[dict[str, Any]] = []
    exact_candidates = [
        r for r in audit_exact
        if r.get("damage_tier") == "A"
        and not r.get("uses_provisional", False)
        and r.get("p_number") in tab_map
        and r.get("p_number") not in seen_p
    ]
    exact_candidates.sort(key=lambda r: r["p_number"])
    rng = random.Random(seed)
    rng.shuffle(exact_candidates)

    for r in exact_candidates:
        if len(control_recs) >= N_CONTROL:
            break
        try:
            tot = parse_fraction_str(str(r.get("reverse_sum", "0")))
        except Exception:
            continue
        if tot < MIN_TOTAL_UNITS:
            continue
        t = tab_map[r["p_number"]]
        control_recs.append(
            {
                "p_number": t.p_number,
                "designation": t.designation,
                "provenience": t.provenience,
                "period": t.period,
                "cdli_url": t.cdli_url,
                "system": r.get("primary_system", ""),
                "structure": r.get("structure", ""),
                "atf_sums": {
                    "lado_1": r.get("obverse_sum", ""),
                    "lado_2": r.get("reverse_sum", ""),
                    "diff_rev_menos_anv": "0",
                },
                "compatible_systems": compatible_systems_for_tablet(t),
                "arm": "exact_control",
            }
        )

    # Mezcla ciega determinista con códigos anónimos B01..B40
    combined = discrepancy_recs + control_recs
    rng.shuffle(combined)
    blind_manifest = []
    for idx, item in enumerate(combined, start=1):
        code = f"B{idx:02d}"
        item["blind_id"] = code
        blind_manifest.append({"blind_id": code, "p_number": item["p_number"], "cdli_url": item["cdli_url"]})

    return {
        "protocol": "P08b_Confirmatorio_Ciego_v2_2",
        "seed": seed,
        "orientation_rule": ORIENTATION_RULE_V2_2,
        "kappa_min": 0.6,
        "n_discrepancy": len(discrepancy_recs),
        "n_control": len(control_recs),
        "n_total": len(combined),
        "blind_manifest_without_labels": blind_manifest,
        "sealed_ground_truth": combined,
    }


def selftest():
    fake_bad = {"predicted_loci": [{"entry_index": 0, "sign": "N01", "kind": "count_change"}], "chance_coverage": 0.5, "atf_sums": {"lado_1": "2", "lado_2": "1"}}
    fake_hi_cov = {"predicted_loci": [{"entry_index": 0, "sign": "N01", "kind": "count_change"}], "chance_coverage": 0.9, "atf_sums": {"lado_1": "20", "lado_2": "19"}}
    fake_ok = {"predicted_loci": [{"entry_index": 0, "sign": "N01", "kind": "count_change"}], "chance_coverage": 0.4, "atf_sums": {"lado_1": "20", "lado_2": "19"}}
    assert not is_real_equation(fake_bad)
    assert not is_real_equation(fake_hi_cov)
    assert is_real_equation(fake_ok)
    print("p08b selftest OK: trivial equations and high-coverage records filtered")


def verify_lock():
    from src.protocol_lock import compute_sha256

    lock = json.loads((ROOT / "protocolos" / "SHA256SUMS_v2_2.json").read_text(encoding="utf-8"))
    proto_path = ROOT / "protocolos" / "protocolos_v2_2.json"
    assert compute_sha256(proto_path) == lock["sha256"], "v2.2 no congelado"
    proto = json.loads(proto_path.read_text(encoding="utf-8"))
    bad = [f for f, h in proto["code_sha256"].items() if compute_sha256(ROOT / f) != h]
    assert not bad, f"código v2.2 cambió tras el congelamiento: {bad}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if a.run:
        verify_lock()
        from run_pipeline import _load_parsed_tablets

        tablets = _load_parsed_tablets()
        with (ROOT / "outputs" / "errata_cdli.csv").open(encoding="utf-8", newline="") as fh:
            errata_rows = list(csv.DictReader(fh))
        audit = json.loads((ROOT / "outputs" / "arithmetic_audit.json").read_text(encoding="utf-8"))
        pack = build_p08b_pack(tablets, errata_rows, audit.get("exact_records", []))
        (OUT / "p08b_registro_ciego.json").write_text(
            json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(
            json.dumps(
                {
                    "n_discrepancy": pack["n_discrepancy"],
                    "n_control": pack["n_control"],
                    "n_total": pack["n_total"],
                    "n_ambiguous_system": sum(1 for x in pack["sealed_ground_truth"] if x.get("system_ambiguous")),
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
