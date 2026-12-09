"""Ronda 5 — Pre-registro de predicciones antes de mirar fotografías (H-detector / P08).

Para cada discrepancia seleccionada de `outputs/errata_cdli.csv`:
  1. reconstruye la ecuación con la lógica congelada de P01 v2.0;
  2. enumera TODAS las ediciones de un solo signo numérico (cuenta ±1, ±2, o un signo
     nuevo con cuenta 1–2 en una línea existente) que harían cerrar la ecuación;
  3. registra cada edición como "locus predicho": línea, signo, cuenta ATF y cuenta esperada en arcilla.

Las fotos se descargan DESPUÉS de sellar este archivo (SHA-256 + commit git).
La regla de selección es determinista y se registra aquí:
  - las 5 tablillas Tier A pendientes de foto de la Ronda 2b (orden fijo);
  - luego filas de errata_cdli.csv con damage_tier == A, uses_provisional == False,
    error_category en {off_by_one_wedge, small_unit_error, missing_or_extra_entry, carry_or_base_error},
    excluyendo las 12 tablillas ya inspeccionadas en la Ronda 4 y las 5 pendientes,
    ordenadas por (prioridad de categoría, |diff|, p_number), tomando una fila por tablilla,
    y saltando las que no tienen fotografía en cdli.earth (HEAD /dl/photo/<P>.jpg != 200),
    hasta completar 20 tablillas. La comprobación HEAD no descarga ni muestra la imagen.

Uso: python analisis/04_prediccion_ciega/registrar_predicciones.py
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from run_pipeline import _load_parsed_tablets  # noqa: E402
from src.arithmetic_audit import (  # noqa: E402
    _check_tablet_structures,
    _eval_with_table,
    audit_intracase_groups,
    audit_tablet,
)
from src.atf_parser import CaseEntry, extract_subcase_groups  # noqa: E402
from src.metrology import METROLOGY_SYSTEMS, PROVISIONAL_SIGNS, format_fraction, normalize_numeral_sign  # noqa: E402

OUT = Path(__file__).resolve().parent
PENDING = ["P003706", "P003761", "P464165", "P387736", "P005422"]
RONDA4 = {"P005476", "P006429", "P325217", "P325487", "P003531", "P003587", "P231788",
          "P257531", "P006279", "P006395", "P006198", "P006250"}
CAT_PRIORITY = {"off_by_one_wedge": 0, "small_unit_error": 1, "missing_or_extra_entry": 2, "carry_or_base_error": 3}
N_TARGET = 20


def has_photo(p: str) -> bool:
    req = urllib.request.Request(f"https://cdli.earth/dl/photo/{p}.jpg", method="HEAD",
                                 headers={"User-Agent": "proto-cuneiforme-research/2.1"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


def numerals_str(e: CaseEntry) -> str:
    return " ".join(f'{n["count"]}({n["sign"]})' for n in e.numerals)


def closes_tablet(obv, rev, table) -> bool:
    struct, *_ = _check_tablet_structures(obv, rev, table)
    return struct is not None


def closes_case(header, leaves, table) -> bool:
    h = _eval_with_table(header.numerals, table)
    ls = [_eval_with_table(x.numerals, table) for x in leaves]
    return h is not None and all(v is not None for v in ls) and h == sum(ls, Fraction(0))


def enumerate_edits(entries: list[CaseEntry], check, table: dict[str, Fraction], prov: frozenset):
    """Devuelve ediciones de un solo signo que cierran la ecuación. check(entries_mod) -> bool."""
    edits = []
    addable = [s for s in table if s not in prov]
    for i, e in enumerate(entries):
        # (a) cambiar la cuenta de un token existente
        for j, n in enumerate(e.numerals):
            for delta in (-2, -1, 1, 2):
                new = int(n["count"]) + delta
                if new < 0:
                    continue
                mod = copy.deepcopy(entries)
                if new == 0:
                    mod[i].numerals.pop(j)
                    if not mod[i].numerals:
                        continue
                else:
                    mod[i].numerals[j]["count"] = new
                if check(mod):
                    edits.append({"entry_index": i, "kind": "count_change", "sign": n["sign"],
                                  "atf_count": int(n["count"]), "predicted_clay_count": new,
                                  "delta": delta, "cost": abs(delta)})
        # (b) un signo omitido en la transliteración (o en la arcilla)
        present = {normalize_numeral_sign(str(n["sign"]))[0] for n in e.numerals}
        for s in addable:
            if s in present:
                continue
            for c in (1, 2):
                mod = copy.deepcopy(entries)
                mod[i].numerals.append({"count": c, "sign": s, "raw": f"{c}({s})"})
                if check(mod):
                    edits.append({"entry_index": i, "kind": "missing_sign", "sign": s,
                                  "atf_count": 0, "predicted_clay_count": c, "delta": c, "cost": c + 0.5})
    edits.sort(key=lambda d: (d["cost"], d["entry_index"]))
    return edits


def describe(e: CaseEntry) -> dict:
    return {"surface": e.surface, "column": e.column, "line_id": e.line_id,
            "raw_text": e.raw_text, "numerals_atf": numerals_str(e)}


def build_record(t, row) -> dict | None:
    sysc = row["primary_system"]
    table = METROLOGY_SYSTEMS[sysc]
    prov = PROVISIONAL_SIGNS.get(sysc, frozenset())
    if row["structure"] == "intra_case":
        recs = [r for r in audit_intracase_groups(t) if r["status"] == "discrepancy"
                and r["case_id"] == row["case_id"] and r["diff"] == row["diff"]]
        if not recs:
            return None
        r = recs[0]
        grp = [(h, lv) for h, lv in extract_subcase_groups(t.entries)
               if h.surface == r["surface"] and h.column == r["column"] and h.case_id == r["case_id"]]
        header, leaves = grp[0]
        entries = [header, *leaves]
        roles = ["total_de_caso"] + ["partida"] * len(leaves)
        edits = enumerate_edits(entries, lambda m: closes_case(m[0], m[1:], table), table, prov)
        equation = f"{r['surface']} col {r['column']} caso {r['case_id']}: total = suma de {len(leaves)} partidas"
    else:
        a = audit_tablet(t)
        if a.get("status") != "discrepancy":
            return None
        obv = [e for e in t.obverse_entries if e.numerals]
        rev = [e for e in t.reverse_entries if e.numerals]
        entries = obv + rev
        roles = ["anverso"] * len(obv) + ["reverso"] * len(rev)
        no = len(obv)
        edits = enumerate_edits(entries, lambda m: closes_tablet(m[:no], m[no:], table), table, prov)
        equation = "Σ anverso = Σ reverso (o L1c/L2/L3 de P01 v2.0)"
    loci = []
    for d in edits:
        e = entries[d["entry_index"]]
        loci.append({**d, "role": roles[d["entry_index"]], **describe(e)})
    n_tokens = sum(len(e.numerals) for e in entries)
    covered = {(d["entry_index"], d["sign"]) for d in edits if d["kind"] == "count_change"}
    return {
        "p_number": t.p_number, "designation": t.designation, "provenience": t.provenience,
        "period": t.period, "cdli_url": t.cdli_url, "system": sysc,
        "structure": row["structure"], "error_category": row["error_category"],
        "atf_sums": {"lado_1": row["obverse_sum"], "lado_2": row["reverse_sum"], "diff_rev_menos_anv": row["diff"]},
        "equation": equation,
        "lines": [{"index": i, "role": roles[i], **describe(e)} for i, e in enumerate(entries)],
        "n_numeral_tokens": n_tokens,
        "n_tokens_covered_by_predictions": len(covered),
        "chance_coverage": round(len(covered) / n_tokens, 4) if n_tokens else None,
        "predicted_loci": loci,
    }


def main() -> None:
    tablets = {t.p_number: t for t in _load_parsed_tablets()}
    rows = list(csv.DictReader((ROOT / "outputs" / "errata_cdli.csv").open(encoding="utf-8")))
    by_p: dict[str, list[dict]] = {}
    for r in rows:
        by_p.setdefault(r["p_number"], []).append(r)

    selected: list[tuple[str, dict]] = []
    for p in PENDING:
        cands = [r for r in by_p.get(p, []) if r["error_category"] in CAT_PRIORITY]
        cands.sort(key=lambda r: (CAT_PRIORITY[r["error_category"]], abs(float(Fraction(r["diff"])))))
        selected.append((p, cands[0]))

    pool = [r for r in rows if r["damage_tier"] == "A" and r["uses_provisional"] == "False"
            and r["error_category"] in CAT_PRIORITY and r["p_number"] not in RONDA4 | set(PENDING)]
    pool.sort(key=lambda r: (CAT_PRIORITY[r["error_category"]], abs(float(Fraction(r["diff"]))), r["p_number"]))
    seen = set(PENDING)
    skipped_no_photo = []
    for r in pool:
        if len(selected) >= N_TARGET:
            break
        if r["p_number"] in seen:
            continue
        seen.add(r["p_number"])
        if not has_photo(r["p_number"]):
            skipped_no_photo.append(r["p_number"])
            continue
        selected.append((r["p_number"], r))

    records, failed = [], []
    for p, row in selected:
        rec = build_record(tablets[p], row)
        (records.append(rec) if rec else failed.append(p))

    payload = {
        "ronda": 5,
        "titulo": "Pre-registro de predicciones aritméticas antes de la inspección fotográfica",
        "registrado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "protocolo_base": "v2.0.0 (SHA-256 7d5959a1…), lógica P01 sin cambios",
        "regla_de_seleccion": __doc__.split("La regla de selección es determinista y se registra aquí:")[1].split("Uso:")[0].strip(),
        "hipotesis": {
            "H_detector_localizacion": "Entre las tablillas donde la lectura ciega de la foto difiere del ATF en algún numeral de la ecuación, la diferencia cae en un locus predicho (misma línea, mismo signo, misma dirección) en >= 70 % de los casos, y esa tasa supera la cobertura por azar (proporción de tokens cubiertos).",
            "H_detector_cierre": "Cuando la lectura ciega difiere del ATF en un locus predicho, la ecuación cierra exactamente con la lectura de la foto.",
            "descriptivo": "Proporción de discrepancias que son errata de transliteración (la foto cierra la cuenta) frente a error del escriba (la foto coincide con el ATF) frente a ilegible.",
        },
        "criterio_de_lectura": "Un lector ciego (agente sin acceso a este archivo ni a las cuentas ATF) cuenta las cuñas de cada signo numérico en cada línea de la ecuación a partir de la fotografía oficial de CDLI. Se compara su lectura con el ATF. 'ilegible' cuenta como no evaluable, nunca como acierto.",
        "skipped_no_photo": skipped_no_photo,
        "build_failed": failed,
        "tablillas": records,
    }
    out_json = OUT / "predicciones_registradas.json"
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    digest = hashlib.sha256(out_json.read_bytes()).hexdigest()
    (OUT / "predicciones_registradas.sha256").write_text(f"{digest}  predicciones_registradas.json\n", encoding="utf-8")
    print(f"{len(records)} tablillas registradas; sin foto: {skipped_no_photo}; fallidas: {failed}")
    print("SHA-256:", digest)
    for r in records:
        print(r["p_number"], r["system"], r["structure"], r["atf_sums"]["diff_rev_menos_anv"],
              "loci:", len(r["predicted_loci"]), "cobertura:", r["chance_coverage"])


if __name__ == "__main__":
    main()
