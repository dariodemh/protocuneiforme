"""Datos de la pestaña v2.3–v2.4 del lector web (`docs/data/v2_3.json`): integridad, jueces externos, P01c, P08c,
v2.4 (P01d y P09), v2.5 (P01e y P02c) y v2.6 (P10).

Uso: python -m src.build_reader_v23
Lee solo resultados versionados; si P08c aún no se evaluó, la sección queda como pendiente.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "data" / "v2_3.json"


def _load(rel: str) -> dict[str, Any] | None:
    p = ROOT / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def integrity() -> dict[str, Any]:
    from src import verify

    checks = verify.run_all()
    counts = {s: sum(c.status == s for c in checks) for s in (verify.OK, verify.WARN, verify.FAIL, verify.SKIP)}
    warnings = [f"{c.name}: {c.detail}" for c in checks if c.status == verify.WARN]
    return {"conteos": counts, "advertencias": warnings,
            "reproduccion": "Los análisis sellados re-ejecutables reproducen sus resultados byte a byte (python -m src.verify --rerun)."}


def p01c() -> dict[str, Any] | None:
    new, old = _load("analisis/12_p01c/arithmetic_audit.json"), _load("outputs/arithmetic_audit.json")
    cmp = _load("analisis/12_p01c/comparacion_v2_0.json")
    if not new or not old:
        return None
    keys = ("auditable_complete", "exact_matches", "exact_matches_tier_A", "discrepancies", "total_nontrivial_equations",
            "null_mean_equations", "null_max_equations", "p_value", "evidence_level")
    return {"v2_0": {k: old.get(k) for k in keys}, "p01c": {k: new.get(k) for k in keys},
            "cambian_a_exacta": (cmp or {}).get("disc_v20_a_exacta_v23", [])}


def replication() -> dict[str, Any] | None:
    c = _load("analisis/10_replicacion_sala_limpia/comparacion.json")
    if not c:
        return None
    return {k: {"tabla": v["tabla"], "acuerdo_nivel_de_dano": v["acuerdo_nivel_de_dano"], "desacuerdos": v["desacuerdos"]} for k, v in c.items()}


LITERATURE = [
    {"afirmacion": "S: N14 = 10, N34 = 60, N48 = 600, N45 = 3 600, N50 = 36 000", "veredicto": "CONFIRMADO", "fuente": "Englund 2004a, fig. 4a; wiki del CDLI"},
    {"afirmacion": "ŠE: N39~a = 1/5, N14 = 6, N45 = 60, N34 = 180, N48 = 1 800", "veredicto": "CONFIRMADO", "fuente": "Englund 2004a, fig. 4b"},
    {"afirmacion": "Fracciones finas provisionales de ŠE (N26, N28, N29~a, N30~a, N30~c)", "veredicto": "NO COINCIDÍAN (D22); corregidas en v2.4", "fuente": "Englund 2004a, fig. 7"},
    {"afirmacion": "ŠE′/ŠE″/ŠE* en la escala de ŠE (1:1)", "veredicto": "CONFIRMADO", "fuente": "Monaco 2005, n. 3"},
    {"afirmacion": "B: N51 = 120, N54 = 1 200, N56 = 7 200", "veredicto": "CONFIRMADO (N56 'probable')", "fuente": "Englund 2004a"},
    {"afirmacion": "GAN2: N22 = 6, N14 = 18, N50 = 180, N45 = 1 080 iku", "veredicto": "CONFIRMADO; N08 sin resolver", "fuente": "Englund 2004a; wiki del CDLI"},
    {"afirmacion": "Subtotales y gran total en el reverso", "veredicto": "YA CONOCIDO", "fuente": "Englund 2004a, 2011"},
    {"afirmacion": "P003531/P003587 casi-duplicados", "veredicto": "YA REGISTRADO", "fuente": "Englund 1998, fig. 57 (según el CDLI; no leído)"},
    {"afirmacion": "P006429 (CUSAS 31, 005) copia el anverso de la tablilla de Kish", "veredicto": "SIN PUBLICACIÓN CONOCIDA (señal de alerta)", "fuente": "—"},
]


def p08c() -> dict[str, Any]:
    ev = _load("analisis/11_p08c_confirmatorio/evaluacion.json")
    sel = _load("analisis/11_p08c_confirmatorio/seleccion_publica.json")
    base = {"seleccion": {k: len(v) for k, v in (sel or {}).items() if isinstance(v, list) and k != "descartadas"}}
    if not ev:
        return {**base, "estado": "pendiente"}
    keep = ("aislamiento", "E1_exactitud_en_controles", "cobertura_por_brazo", "lineas_mal_ubicadas_por_brazo", "E2_kappa", "E_sham",
            "dc_en_controles", "compuerta", "E3_prueba_primaria", "E3_composicion", "E3_sensibilidad_S_tablilla_completa",
            "E4_clasificacion", "sensibilidad", "E_memoria_sin_foto", "E5_descriptivo")
    out = {**base, "estado": "evaluado", **{k: ev.get(k) for k in keep}}
    truth = {t["code"]: t for t in (_load("analisis/11_p08c_confirmatorio/verdad_sellada.json") or {}).get("tablets", [])}

    def where(code: str, line: int) -> str:
        ln = truth.get(code, {}).get("lines", [])
        if line < len(ln):
            return f"{ln[line]['cara']} {ln[line]['columna']}.{ln[line]['linea']}"
        return f"línea {line}"

    out["discrepancias"] = [
        {**{k: r.get(k) for k in ("p_number", "arm", "clase", "e3", "n_tokens_atf", "evaluables")},
         "dc": [{**d, "donde": where(r["code"], d["line"])} for d in r.get("dc", [])]}
        for r in ev.get("tablillas", []) if r.get("arm", "").startswith("discrepancia")
    ]
    return out


def deviations() -> list[dict[str, str]]:
    out = []
    for rel, key in (("protocolos/protocolos_v2_3.json", "desviaciones_documentadas_de_v2_2"),
                     ("protocolos/protocolos_v2_4.json", "desviaciones_documentadas_de_v2_3"),
                     ("protocolos/protocolos_v2_5.json", "desviaciones_documentadas_de_v2_4"),
                     ("protocolos/protocolos_v2_6.json", "desviaciones_documentadas_de_v2_5")):
        proto = _load(rel) or {}
        out += [{"id": d["id"], "protocolo": d["protocolo"], "hecho": d["hecho"]} for d in proto.get(key, [])]
    return out


def v2_4() -> dict[str, Any] | None:
    new, old = _load("analisis/14_v2_4/p01d/arithmetic_audit.json"), _load("analisis/12_p01c/arithmetic_audit.json")
    if not new or not old:
        return None
    seal = _load("protocolos/SHA256SUMS_v2_4.json") or {}
    cmp = _load("analisis/14_v2_4/p01d/comparacion_v2_3.json") or {}
    p09 = _load("analisis/14_v2_4/p09/resultados.json") or {}
    keys = ("exact_matches", "exact_matches_tier_A", "discrepancies", "intracase_exact", "total_nontrivial_equations",
            "null_mean_equations", "null_max_equations", "p_value", "evidence_level")
    return {
        "sello": seal.get("sha256"),
        "p01c": {k: old.get(k) for k in keys},
        "p01d": {k: new.get(k) for k in keys},
        "nivel_A": _load("analisis/14_v2_4/p01d/nivel_A.json"),
        "cambios_de_tablilla": cmp.get("cambios_de_tablilla", {}),
        "cambios_intra_caso": cmp.get("cambios_intra_caso", {}),
        "p09": {k: p09.get(k) for k in ("ecuaciones_con_signo_fino_auditables", "ecuaciones_sensibles", "claves_sensibles",
                                         "p_minima_alcanzable", "T_publicada", "T_maximo", "veredicto")},
    }


def v2_5() -> dict[str, Any] | None:
    null, p02c = _load("analisis/17_v2_5/p01e/nulo_10000.json"), _load("analisis/17_v2_5/p02c/resultados.json")
    if not null or not p02c:
        return None
    push = next(e for e in (_load("protocolos/evidencia_externa.json") or {})["versiones"] if e["version"] == "2.5")
    gate, power = p02c["A_compuerta_pares"], p02c["B_potencia"]
    return {
        "sello": (_load("protocolos/SHA256SUMS_v2_5.json") or {})["sha256"],
        "push": {"sello": push["push_del_sello_utc"], "resultados": push["push_de_resultados_utc"]},
        "nulo": {k: {a: b for a, b in null[k].items() if a != "histograma"} for k in ("A_y_H", "Nivel_A")},
        "p02c": {"pares": gate["veredicto"], "pares_minimos": gate["minimo_de_pares_simultaneos"],
                 "cota": p02c["cota_por_recuento"]["cadenas_maximas"], "global": power["veredicto_del_negativo_global"],
                 "K80": power["nula"]["K80"], "curva": [{"k": r["k"], "potencia": r["potencia"], "ic95": r["ic95"]} for r in power["nula"]["curva"]]},
    }


def v2_6() -> dict[str, Any] | None:
    r = _load("analisis/18_v2_6/p10/resultados.json")
    if not r:
        return None
    keys = ("regla", "explicadas", "esperadas_por_azar", "p", "veredicto")
    return {"sello": (_load("protocolos/SHA256SUMS_v2_6.json") or {})["sha256"], "tablillas": r["tablillas"],
            "pruebas": [{k: r["pruebas"][x][k] for k in keys} for x in ("E1", "E2", "N", "L")], "sin_ninguna_regla": r["sin_ninguna_regla"]}


def main() -> None:
    seal = _load("protocolos/SHA256SUMS_v2_3.json") or {}
    payload = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "sello_v2_3": seal.get("sha256"),
        "v2_4": v2_4(),
        "v2_5": v2_5(),
        "v2_6": v2_6(),
        "integridad": integrity(),
        "p01c": p01c(),
        "replicacion": replication(),
        "literatura": LITERATURE,
        "p08c": p08c(),
        "desviaciones": deviations(),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("escrito", OUT.relative_to(ROOT), "· P08c:", payload["p08c"]["estado"])


if __name__ == "__main__":
    main()
