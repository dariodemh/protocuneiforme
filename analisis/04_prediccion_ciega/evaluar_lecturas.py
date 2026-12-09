"""P08 — Evalúa las lecturas ciegas contra las predicciones registradas (commit d680531).

Escrito antes de abrir cualquier lectura. Reglas:
  - Solo cuentan lecturas con confianza 'alta' o 'media'.
  - Diferencia = token (línea, signo) donde la lectura ciega != cuenta ATF.
  - Acierto estricto: la diferencia coincide con un locus predicho (misma línea, mismo signo y
    cuenta leída == cuenta predicha). Acierto de dirección: misma línea, signo y signo del cambio.
  - Cierre: la ecuación (lógica P01 v2.0) cierra al sustituir las cuentas ATF por las leídas.
  - Clase por tablilla: no_evaluable (sin foto o < 50 % de tokens legibles), errata_candidata
    (difiere y cierra), discrepante_no_cierra (difiere y no cierra), coincide_con_atf (todos los
    tokens legibles = ATF y >= 50 % legibles; apoya error de escriba si la cobertura es total).
Uso: python analisis/04_prediccion_ciega/evaluar_lecturas.py <dir_lecturas>
"""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from registrar_predicciones import closes_case, closes_tablet  # noqa: E402
from run_pipeline import _load_parsed_tablets  # noqa: E402
from src.atf_parser import extract_subcase_groups  # noqa: E402
from src.metrology import METROLOGY_SYSTEMS, normalize_numeral_sign  # noqa: E402

OK_CONF = {"alta", "media"}


def canon(s: str) -> str:
    return normalize_numeral_sign(str(s).strip())[0]


def equation_entries(t, rec):
    if rec["structure"] == "intra_case":
        h0 = rec["lines"][0]
        for h, lv in extract_subcase_groups(t.entries):
            if h.surface == h0["surface"] and h.column == h0["column"] and h.line_id == h0["line_id"]:
                return [h, *lv], None
        raise ValueError(rec["p_number"])
    obv = [e for e in t.obverse_entries if e.numerals]
    rev = [e for e in t.reverse_entries if e.numerals]
    return obv + rev, len(obv)


def evaluate(pred: dict, lect_dir: Path) -> dict:
    tablets = {t.p_number: t for t in _load_parsed_tablets()}
    out = []
    for rec in pred["tablillas"]:
        p = rec["p_number"]
        f = lect_dir / f"{p}.json"
        if not f.exists():
            out.append({"p_number": p, "clase": "no_evaluable", "motivo": "sin_foto_o_sin_lectura"})
            continue
        lec = json.loads(f.read_text(encoding="utf-8"))
        entries, n_obv = equation_entries(tablets[p], rec)
        table = METROLOGY_SYSTEMS[rec["system"]]
        reads = {ln["index"]: ln for ln in lec.get("lineas", [])}
        mod = copy.deepcopy(entries)
        n_tok = n_leg = 0
        diffs = []
        for i, e in enumerate(entries):
            r = reads.get(i, {})
            rl = {}
            for x in r.get("lecturas", []) or []:
                if x.get("confianza") in OK_CONF and isinstance(x.get("count"), int):
                    rl[canon(x["sign"])] = x["count"]
            for j, n in enumerate(e.numerals):
                n_tok += 1
                s = canon(n["sign"])
                if s in rl:
                    n_leg += 1
                    if rl[s] != int(n["count"]):
                        diffs.append({"index": i, "sign": s, "atf": int(n["count"]), "leida": rl[s],
                                      "linea": f'{e.surface} c{e.column} {e.line_id}'})
                        mod[i].numerals[j]["count"] = rl[s]
        legible = n_leg / n_tok if n_tok else 0
        closes = (closes_case(mod[0], mod[1:], table) if n_obv is None
                  else closes_tablet(mod[:n_obv], mod[n_obv:], table))
        loci = rec["predicted_loci"]
        strict = [d for d in diffs if any(l["entry_index"] == d["index"] and canon(l["sign"]) == d["sign"]
                                          and l["predicted_clay_count"] == d["leida"] for l in loci)]
        direc = [d for d in diffs if any(l["entry_index"] == d["index"] and canon(l["sign"]) == d["sign"]
                                         and (l["predicted_clay_count"] - l["atf_count"]) * (d["leida"] - d["atf"]) > 0
                                         for l in loci)]
        if legible < 0.5:
            clase = "no_evaluable"
        elif diffs and closes:
            clase = "errata_candidata"
        elif diffs:
            clase = "discrepante_no_cierra"
        else:
            clase = "coincide_con_atf" + ("" if legible == 1 else "_parcial")
        out.append({"p_number": p, "clase": clase, "tokens": n_tok, "legibles": n_leg,
                    "fraccion_legible": round(legible, 3), "diferencias": diffs, "cierra_con_lectura": closes,
                    "acierto_estricto": bool(strict), "acierto_direccion": bool(direc),
                    "cobertura_azar": rec["chance_coverage"], "lector": lec.get("lector")})
    with_diff = [r for r in out if r.get("diferencias")]
    agg = {
        "n_tablillas": len(out),
        "por_clase": {c: sum(r["clase"] == c for r in out) for c in sorted({r["clase"] for r in out})},
        "con_diferencias": len(with_diff),
        "aciertos_estrictos": sum(r["acierto_estricto"] for r in with_diff),
        "aciertos_direccion": sum(r["acierto_direccion"] for r in with_diff),
        "cobertura_azar_media": round(sum(r["cobertura_azar"] or 0 for r in with_diff) / len(with_diff), 3) if with_diff else None,
    }
    if with_diff:
        agg["tasa_acierto_estricto"] = round(agg["aciertos_estrictos"] / len(with_diff), 3)
        agg["H_detector_localizacion"] = bool(agg["tasa_acierto_estricto"] >= 0.7 and agg["tasa_acierto_estricto"] > agg["cobertura_azar_media"])
        hit = [r for r in with_diff if r["acierto_estricto"]]
        agg["H_detector_cierre"] = (sum(r["cierra_con_lectura"] for r in hit) / len(hit)) if hit else None
    return {"agregado": agg, "tablillas": out}


def main():
    lect_dir = Path(sys.argv[1])
    pred = json.loads((HERE / "predicciones_registradas.json").read_text(encoding="utf-8"))
    res = evaluate(pred, lect_dir)
    (HERE / "evaluacion.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res["agregado"], ensure_ascii=False, indent=1))
    for r in res["tablillas"]:
        print(r["p_number"], r["clase"], r.get("fraccion_legible"), r.get("diferencias"), r.get("cierra_con_lectura"))


if __name__ == "__main__":
    main()
