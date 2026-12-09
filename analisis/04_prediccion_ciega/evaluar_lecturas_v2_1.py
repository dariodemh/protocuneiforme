"""P08 — análisis SECUNDARIO (v2.1), añadido tras la auditoría adversarial.

Declaración: estas reglas se fijaron DESPUÉS de que el analista leyera los resúmenes que los
lectores ciegos devolvieron (no los archivos de lectura). El análisis PRIMARIO es
evaluar_lecturas.py, sellado en el commit c52ed52 antes de cualquier lectura; ambos se reportan.

Añade (auditoría B7):
  (i)   clase 'no_ecuacion': total < Σ partidas y total <= máx(partida), o todos los tokens = 1(N01);
        sale del denominador.
  (ii)  estadístico por token: razón de momios de discrepancia lectura-ATF en tokens predichos
        (misma línea y signo, cualquier dirección) frente a no predichos; Fisher exacta, α = 0.05.
  (iv)  mínimo 8 tablillas con diferencias para evaluar H_detector; si no, 'no_concluyente'.
  (v)   estratos: 5 PENDIENTES (elegidas por humanos) frente a 15 por regla; P005279 y P005280
        (MSVO 1, 212/213) cuentan como una unidad.
Uso: python analisis/04_prediccion_ciega/evaluar_lecturas_v2_1.py <dir_lecturas>
"""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path

from scipy.stats import fisher_exact

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))

from evaluar_lecturas import OK_CONF, canon, equation_entries, evaluate  # noqa: E402
from run_pipeline import _load_parsed_tablets  # noqa: E402
from src.arithmetic_audit import _eval_with_table  # noqa: E402
from src.metrology import METROLOGY_SYSTEMS  # noqa: E402

PENDING = {"P003706", "P003761", "P464165", "P387736", "P005422"}
SAME_UNIT = {"P005279": "MSVO1_212_213", "P005280": "MSVO1_212_213"}
MIN_TABLETS_WITH_DIFF = 8


def no_ecuacion(t, rec) -> bool:
    entries, n_obv = equation_entries(t, rec)
    tb = METROLOGY_SYSTEMS[rec["system"]]
    if all(len(e.numerals) == 1 and int(e.numerals[0]["count"]) == 1 and canon(e.numerals[0]["sign"]) == "N01" for e in entries):
        return True
    vals = [_eval_with_table(e.numerals, tb) for e in entries]
    if any(v is None for v in vals):
        return False
    if n_obv is None:
        total, parts = vals[0], vals[1:]
    else:
        total, parts = sum(vals[n_obv:], Fraction(0)), vals[:n_obv]
    return total < sum(parts, Fraction(0)) and total <= max(parts)


def main():
    lect_dir = Path(sys.argv[1])
    pred = json.loads((HERE / "predicciones_registradas.json").read_text(encoding="utf-8"))
    prim = evaluate(pred, lect_dir)
    tablets = {t.p_number: t for t in _load_parsed_tablets()}
    by_p = {r["p_number"]: r for r in pred["tablillas"]}
    a = b = c = d = 0  # a: predicho&difiere, b: predicho&igual, c: no_pred&difiere, d: no_pred&igual
    rows = []
    for r in prim["tablillas"]:
        p = r["p_number"]
        rec = by_p[p]
        ne = no_ecuacion(tablets[p], rec)
        r2 = {**r, "no_ecuacion": ne, "estrato": "pendiente_humano" if p in PENDING else "regla",
              "unidad": SAME_UNIT.get(p, p)}
        rows.append(r2)
        f = lect_dir / f"{p}.json"
        if ne or not f.exists():
            continue
        lec = json.loads(f.read_text(encoding="utf-8"))
        reads = {ln["index"]: ln for ln in lec.get("lineas", [])}
        pred_tok = {(l["entry_index"], canon(l["sign"])) for l in rec["predicted_loci"] if l["kind"] == "count_change"}
        entries, _ = equation_entries(tablets[p], rec)
        for i, e in enumerate(entries):
            rl = {canon(x["sign"]): x["count"] for x in (reads.get(i, {}).get("lecturas") or [])
                  if x.get("confianza") in OK_CONF and isinstance(x.get("count"), int)}
            for n in e.numerals:
                s = canon(n["sign"])
                if s not in rl:
                    continue
                differs = rl[s] != int(n["count"])
                if (i, s) in pred_tok:
                    a += differs; b += not differs
                else:
                    c += differs; d += not differs
    odds, pval = fisher_exact([[a, b], [c, d]], alternative="greater") if (a + b) and (c + d) else (None, None)
    evaluable = [x for x in rows if not x["no_ecuacion"] and x["clase"] != "no_evaluable"]
    units_with_diff = {x["unidad"] for x in evaluable if x.get("diferencias")}
    agg = {
        "n_no_ecuacion": sum(x["no_ecuacion"] for x in rows),
        "n_evaluables": len(evaluable),
        "unidades_con_diferencias": len(units_with_diff),
        "tabla_tokens": {"predicho_difiere": a, "predicho_igual": b, "no_predicho_difiere": c, "no_predicho_igual": d},
        "fisher_odds_ratio": odds, "fisher_p_una_cola": pval,
        "H_detector_estado": ("no_concluyente" if len(units_with_diff) < MIN_TABLETS_WITH_DIFF
                              else ("apoyada" if pval is not None and pval <= 0.05 else "no_apoyada")),
        "por_estrato": {s: {"evaluables": sum(1 for x in evaluable if x["estrato"] == s),
                            "con_diferencias": sum(1 for x in evaluable if x["estrato"] == s and x.get("diferencias"))}
                        for s in ("pendiente_humano", "regla")},
    }
    out = {"primario": prim["agregado"], "secundario": agg, "tablillas": rows}
    (HERE / "evaluacion.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps({"primario": prim["agregado"], "secundario": agg}, ensure_ascii=False, indent=1, default=str))
    for x in rows:
        print(x["p_number"], x["clase"], "no_ec" if x["no_ecuacion"] else "", x.get("fraccion_legible"),
              x.get("diferencias"), x.get("cierra_con_lectura"))


if __name__ == "__main__":
    main()
