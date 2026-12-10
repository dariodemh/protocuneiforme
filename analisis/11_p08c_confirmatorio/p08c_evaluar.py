"""P08c (v2.3): evaluador pre-registrado del experimento confirmatorio de lectura ciega.

Se congela (hash en `protocolos/protocolos_v2_3.json`) ANTES de que exista ninguna lectura, e incorpora las
dos rondas de revisión adversarial previas al congelamiento (`revision_adversarial.md`).

Tokens. Un token es un (línea, signo) del ATF de la ecuación; si el ATF repite un signo en una línea, las
cuentas se suman. Para cada lector:
- *evaluable*: línea `localizada` y cuenta con confianza en CONFIDENT (`alta`/`media`; `count: 0` vale);
- un signo dado dos veces en la misma línea con cuentas distintas no es evaluable;
- un signo que el lector ve y el ATF no tiene en esa línea (`otros_numerales`, cuenta > 0) es un *extra*;
- *línea mal ubicada*: si una línea tiene ≥ 2 tokens ATF, todos evaluables y todos distintos del ATF, se
  supone que el lector leyó otra casilla y la línea entera se descarta para ese lector (se informa).

Desviación concordante (DC): ambos lectores evaluables, ambos ≠ ATF e iguales entre sí (incluye extras iguales).

Puntos finales:
- E1 exactitud por lector en CONTROLES = aciertos / (tokens evaluables + extras + tokens de líneas mal
  ubicadas); extras y líneas mal ubicadas cuentan como errores.
  IC de Wilson 95 %. Cobertura evaluable y líneas mal ubicadas por brazo.
- E2 kappa de Cohen entre lectores (categorías = cuentas); IC 95 % por bootstrap de tablillas.
- COMPUERTA: aislamiento verificado en todas las transcripciones de todos los intentos y cada lectura igual
  a la salida de su transcripción; κ ≥ 0.6; exactitud E1 ≥ 0.90 en ambos; cobertura en controles ≥ 0.50
  en ambos; controles con ≥ 1 DC ≤ 2 de 20; sham con cierre forzado ≤ 1 (de 12). Si falla: E3 =
  `no_interpretable` y E4 es exploratorio.
- E3 (única prueba confirmatoria; nivel tablilla, calibrada dos veces). Para frescas y pseudo se usa la
  MISMA regla lineal de loci: un token (línea, signo) con valor v en el lado s (anverso/partida = +1,
  reverso/total de caso = −1) es locus con cuenta ATF + d si s·d·v = Δ, d ∈ {±1, ±2}. *Acierto* = DC con
  la cuenta predicha; *anti-acierto* = DC con la cuenta espejo (ATF − d) en el mismo token. Una tablilla es
  *positiva* si aciertos > anti-aciertos. Calibración 1 (dificultad y tipo de token): un error de lectura
  simétrico produce aciertos y anti-aciertos por igual. Calibración 2 (sesgo direccional): las
  **pseudo-discrepancias**, controles L1 que reciben por turno determinista el Δ de una discrepancia fresca;
  su ATF es correcto, así que todo positivo en ellas es error del lector. Fisher exacta unilateral (mayor)
  de positivas frescas frente a positivas pseudo, α = 0.05. Con < 3 frescas o < 5 pseudo: `no_evaluable`.
  Sensibilidad: frescas de tablilla completa en el sistema S frente a pseudo en S.
- E4 clasificación de cada discrepancia (sistema primario de P01c):
  `errata_candidata`: ≥ 1 acierto y, sustituyendo todas las DC, la ecuación cierra;
  `ATF_confirmado_por_foto`: todos los tokens con locus predicho de cambio de cuenta son evaluables por ambos
  e iguales al ATF, ningún lector ve un signo ausente predicho y no hay ninguna DC; `indeterminado`: lo demás.
- E-sham: tablillas sham (línea oculta de 1–2 unidades) cuyas DC hacen cerrar la ecuación reducida.
- Sensibilidad (descriptiva): E3/E4 con solo confianza `alta`; E3/E4 sin fotos con escritura moderna.
- E-memoria (descriptiva): el lector A sin foto; exactitud frente al ATF en controles y aciertos en frescas.
- E5 (descriptivo, nunca "réplica"): lo que leen ambos lectores en los loci de afirmaciones previas.

Uso: --selftest | --run --sealed <verdad_sellada.json>
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import random
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent

CONFIDENT = frozenset({"alta", "media"})
KAPPA_MIN = 0.6
ACCURACY_MIN = 0.90
COVERAGE_MIN = 0.50
CONTROL_DC_MAX = 2
SHAM_FORCED_MAX = 1
MIN_FRESH = 3
MIN_PSEUDO = 5
ALPHA = 0.05
BOOT_N = 2000
BOOT_SEED = 20261211
ALLOWED_TOOLS = {"StructuredOutput"}
EDIT_DELTAS = (-2, -1, 1, 2)

PRIOR_CLAIMS: list[dict[str, Any]] = [
    {"p_number": "P387744", "cara": "anverso", "linea": "2", "sign": "N45", "afirmacion": "piloto P08 + Ronda 5c: arcilla 1(N45), ATF 2(N45)"},
    {"p_number": "P006250", "cara": "anverso", "linea": "3", "sign": "N01", "afirmacion": "Ronda 4 (no ciega): 8(N01); piloto ciego: 6(N01) = ATF"},
    {"p_number": "P006279", "afirmacion": "Ronda 4 (no ciega): error de escriba en arcilla intacta"},
    {"p_number": "P257531", "afirmacion": "Ronda 4 (no ciega): error de escriba en arcilla intacta"},
    {"p_number": "P006395", "afirmacion": "Ronda 4 (no ciega): error de escriba en arcilla intacta"},
]


# --------------------------------------------------------------------------- estadística


def wilson(k: int, n: int, z: float = 1.959964) -> list[float | None]:
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def cohen_kappa(pairs: list[tuple[str, str]]) -> float | None:
    n = len(pairs)
    if n == 0:
        return None
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb.get(k, 0) for k in ca) / (n * n)
    if pe == 1:
        return 1.0 if po == 1 else 0.0
    return round((po - pe) / (1 - pe), 4)


def fisher_greater(a: int, n1: int, c: int, n2: int) -> float:
    """P(X >= a), hipergeométrica: a eventos de n1 en el grupo 1 y c de n2 en el grupo 2."""
    from math import comb

    k = a + c
    denom = comb(n1 + n2, k)
    return round(sum(comb(n1, x) * comb(n2, k - x) for x in range(a, min(n1, k) + 1)) / denom, 6)


# --------------------------------------------------------------------------- lecturas


def _atf(t: dict) -> dict[tuple[int, str], int]:
    return {(tk["line"], tk["sign"]): tk["count"] for tk in t["atf_tokens"]}


def reader_view(reading: dict | None, atf: dict[tuple[int, str], int], confident=CONFIDENT):
    """(valores {(línea, signo): cuenta}, extras {(línea, signo): cuenta}, líneas localizadas, líneas mal ubicadas)."""
    lines_signs: dict[int, set[str]] = {}
    for (i, s) in atf:
        lines_signs.setdefault(i, set()).add(s)
    vals: dict[tuple[int, str], int] = {}
    extras: dict[tuple[int, str], int] = {}
    localized: set[int] = set()
    misplaced: set[int] = set()
    if not reading:
        return vals, extras, localized, misplaced
    for ln in reading.get("lineas", []):
        try:
            i = int(ln["index"])
        except (KeyError, TypeError, ValueError):
            continue
        if not ln.get("localizada"):
            continue
        seen: dict[str, set[int]] = {}
        conf_ok: dict[str, bool] = {}
        for lec in list(ln.get("lecturas", []) or []) + list(ln.get("otros_numerales", []) or []):
            if not isinstance(lec, dict) or "sign" not in lec:
                continue
            s = str(lec["sign"])
            try:
                c = int(lec["count"])
            except (KeyError, TypeError, ValueError):
                continue
            seen.setdefault(s, set()).add(c)
            conf_ok[s] = conf_ok.get(s, True) and lec.get("confianza") in confident
        lv: dict[tuple[int, str], int] = {}
        lx: dict[tuple[int, str], int] = {}
        for s, counts in seen.items():
            if len(counts) != 1 or not conf_ok[s]:
                continue
            c = next(iter(counts))
            if s in lines_signs.get(i, set()):
                lv[(i, s)] = c
            elif c > 0:
                lx[(i, s)] = c
        atf_keys = [(i, s) for s in lines_signs.get(i, set())]
        if len(atf_keys) >= 2 and all(k in lv for k in atf_keys) and all(lv[k] != atf[k] for k in atf_keys):
            misplaced.add(i)  # en E1 sus tokens cuentan como errores (ver tablet_analysis)
            continue
        localized.add(i)
        vals.update(lv)
        extras.update(lx)
    return vals, extras, localized, misplaced


def predicted_count_changes(t: dict) -> dict[tuple[int, str], set[int]]:
    """{(línea, signo): {cuentas predichas}} — solo loci de cambio de cuenta (no signos ausentes)."""
    out: dict[tuple[int, str], set[int]] = {}
    for d in t.get("predicted_loci", []):
        if d.get("kind", "count_change") == "count_change":
            out.setdefault((int(d["entry_index"]), str(d["sign"])), set()).add(int(d["predicted_clay_count"]))
    return out


def predicted_absent(t: dict) -> set[tuple[int, str]]:
    return {(int(d["entry_index"]), str(d["sign"])) for d in t.get("predicted_loci", []) if d.get("kind") == "missing_sign"}


def hits_and_mirror(loci: dict[tuple[int, str], set[int]], dc: dict[tuple[int, str], int], atf: dict) -> tuple[int, int]:
    hits = anti = 0
    for k, cs in loci.items():
        if k not in dc:
            continue
        mirror = {2 * atf[k] - c for c in cs} - cs
        hits += dc[k] in cs
        anti += dc[k] in mirror
    return hits, anti


def tablet_analysis(t: dict, ra: dict | None, rb: dict | None, closes: Callable[[dict, dict], bool],
                    confident=CONFIDENT, e3_loci: dict | None = None) -> dict[str, Any]:
    atf = _atf(t)
    va, xa, la, ma = reader_view(ra, atf, confident)
    vb, xb, lb, mb = reader_view(rb, atf, confident)
    pred = predicted_count_changes(t)  # loci de P01c (para E4)
    absent = predicted_absent(t)

    dc: dict[tuple[int, str], int] = {k: va[k] for k in va if k in vb and va[k] == vb[k] != atf[k]}
    dc.update({k: xa[k] for k in xa if xb.get(k) == xa[k]})
    hits = sum(1 for k, cs in pred.items() if k in dc and dc[k] in cs)
    e3_hits, e3_anti = hits_and_mirror(e3_loci or {}, dc, atf)
    closes_after = bool(dc) and closes(t, dc)
    all_pred_confirmed = (
        bool(pred)
        and all(k in va and k in vb and va[k] == atf[k] == vb[k] for k in pred)
        and not any(k in xa or k in xb for k in absent)
    )
    if t["arm"].startswith("discrepancia"):
        cls = "errata_candidata" if hits and closes_after else ("ATF_confirmado_por_foto" if all_pred_confirmed and not dc else "indeterminado")
    elif t["arm"] == "sham":
        cls = "cierre_forzado" if closes_after else ("sin_dc" if not dc else "dc_sin_cierre")
    else:
        cls = "fiel" if not dc else "dc_en_control"
    return {
        "code": t["code"], "p_number": t["p_number"], "arm": t["arm"], "n_tokens_atf": len(atf),
        "evaluables": {"A": len(va), "B": len(vb)},
        "tokens_mal_ubicados": {"A": sum(1 for k in atf if k[0] in ma), "B": sum(1 for k in atf if k[0] in mb)},
        "aciertos_atf": {"A": sum(va[k] == atf[k] for k in va), "B": sum(vb[k] == atf[k] for k in vb)},
        "extras": {"A": len(xa), "B": len(xb)},
        "lineas_mal_ubicadas": {"A": sorted(ma), "B": sorted(mb)},
        "dc": [{"line": k[0], "sign": k[1], "atf": atf.get(k, 0), "lectores": v, "predicho": k in pred} for k, v in sorted(dc.items())],
        "aciertos_en_loci_p01c": hits, "n_loci_predichos": len(pred), "cierra_con_dc": closes_after, "clase": cls,
        "e3": {"n_loci": len(e3_loci or {}), "aciertos": e3_hits, "anti_aciertos": e3_anti, "positiva": e3_hits > e3_anti},
        "_kappa_pairs": [(str(va[k]), str(vb[k])) for k in va if k in vb],
    }


# --------------------------------------------------------------------------- pseudo-discrepancias


SIDE = {"anverso": 1, "partida": 1, "reverso": -1, "total_de_caso": -1}


def pseudo_loci(t: dict, delta: Fraction, values: dict[str, Fraction]) -> dict[tuple[int, str], set[int]]:
    """Loci lineales que cerrarían un descuadre Δ. Convención de P01: Δ = Σ reverso − Σ anverso en tablilla
    completa y Δ = total de caso − Σ partidas en intra-caso; de ahí lado +1 para anverso/partida y −1 para
    reverso/total. Se usa igual para frescas (Δ real) y pseudo (Δ ficticio)."""
    out: dict[tuple[int, str], set[int]] = {}
    for tk in t["atf_tokens"]:
        v = values.get(tk["sign"])
        if v is None:
            continue
        side = SIDE[t["roles"][tk["line"]]]
        for d in EDIT_DELTAS:
            if tk["count"] + d >= 0 and side * d * v == delta:
                out.setdefault((tk["line"], tk["sign"]), set()).add(tk["count"] + d)
    return out


def assign_pseudo(truth: dict, values_of: Callable[[str], dict[str, Fraction]]) -> list[dict[str, Any]]:
    """Turno determinista: controles L1 por código; cada uno toma el primer Δ factible de las frescas."""
    fresh = sorted((t for t in truth["tablets"] if t["arm"] == "discrepancia_fresca"), key=lambda t: t["code"])
    deltas = [Fraction(str(t["diff_atf"])) for t in fresh]
    controls = sorted((t for t in truth["tablets"] if t["arm"] == "control" and t["structure"] == "L1"), key=lambda t: t["code"])
    out = []
    for j, t in enumerate(controls):
        for k in range(len(deltas)):
            delta = deltas[(j + k) % len(deltas)]
            loci = pseudo_loci(t, delta, values_of(t["system"]))
            if loci:
                out.append({"code": t["code"], "delta": str(delta), "loci": loci})
                break
    return out


# --------------------------------------------------------------------------- auditoría


def _structured_output(path: Path) -> dict | None:
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "result" and isinstance(ev.get("structured_output"), dict):
            return ev["structured_output"]
    return None


def isolation_audit(transcripts: dict[str, list[Path]], readings: dict[str, dict[str, dict]] | None = None,
                    tdirs: dict[str, Path] | None = None) -> dict[str, list[str]]:
    """Violaciones por lector: herramientas/MCP no permitidos en cualquier intento, uso de otra herramienta,
    o una lectura que no coincide con la salida de su transcripción."""
    out: dict[str, list[str]] = {}
    for reader, paths in transcripts.items():
        v: list[str] = []
        for p in paths:
            text = Path(p).read_text(encoding="utf-8", errors="replace")
            if not text.strip():
                continue  # intento sin salida (fallo de infraestructura): no hubo sesión
            init_seen = False
            for line in text.splitlines():
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if ev.get("type") == "system" and ev.get("subtype") == "init":
                    init_seen = True
                    if set(ev.get("tools") or []) - ALLOWED_TOOLS or ev.get("mcp_servers"):
                        v.append(f"{Path(p).name}: init con tools={ev.get('tools')} mcp={ev.get('mcp_servers')}")
                if ev.get("type") == "assistant":
                    for block in (ev.get("message") or {}).get("content") or []:
                        if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") not in ALLOWED_TOOLS:
                            v.append(f"{Path(p).name}: usó {block.get('name')}")
            if not init_seen:
                v.append(f"{Path(p).name}: sin evento init")
        for code, rd in (readings or {}).get(reader, {}).items():
            tp = (tdirs or {}).get(reader, Path("/nonexistent")) / str(rd.get("transcripcion", ""))
            so = _structured_output(tp) if tp.is_file() else None
            if so is None or so.get("lineas") != rd.get("lineas"):
                v.append(f"{code}: la lectura no coincide con la salida de su transcripción")
        out[reader] = v
    return out


# --------------------------------------------------------------------------- evaluación


def _e3(fresh_rows: list[dict], pseudo_rows: list[dict]) -> dict[str, Any]:
    fr = [r for r in fresh_rows if r["e3"]["n_loci"]]
    a, n1 = sum(1 for r in fr if r["e3"]["positiva"]), len(fr)
    c, n2 = sum(1 for r in pseudo_rows if r["e3"]["positiva"]), len(pseudo_rows)
    return {"frescas_positivas": f"{a}/{n1}", "pseudo_positivas": f"{c}/{n2}",
            "frescas_sin_loci_lineales": len(fresh_rows) - len(fr),
            "aciertos_y_anti_frescas": [sum(r["e3"]["aciertos"] for r in fr), sum(r["e3"]["anti_aciertos"] for r in fr)],
            "aciertos_y_anti_pseudo": [sum(r["e3"]["aciertos"] for r in pseudo_rows), sum(r["e3"]["anti_aciertos"] for r in pseudo_rows)],
            "p_fisher_unilateral": fisher_greater(a, n1, c, n2) if n1 and n2 else None}


def evaluate(truth: dict, readings: dict[str, dict[str, dict]], closes: Callable[[dict, dict], bool],
             values_of: Callable[[str], dict[str, Fraction]], violations: dict[str, list[str]] | None = None,
             labels: dict[str, bool] | None = None, memory: dict[str, dict] | None = None) -> dict[str, Any]:
    violations = violations or {"A": [], "B": []}
    valid = {r: not violations.get(r) for r in ("A", "B")}
    labels = labels or {}
    pseudo = assign_pseudo(truth, values_of)
    by_code = {t["code"]: t for t in truth["tablets"]}

    def e3_loci_of(t: dict) -> dict | None:
        if t["arm"] != "discrepancia_fresca":
            return None
        return pseudo_loci(t, Fraction(str(t["diff_atf"])), values_of(t["system"]))

    def run(confident=CONFIDENT, exclude=frozenset()):
        rows, prow = [], []
        for t in truth["tablets"]:
            if t["code"] in exclude:
                continue
            ra = readings.get("A", {}).get(t["code"]) if valid["A"] else None
            rb = readings.get("B", {}).get(t["code"]) if valid["B"] else None
            rows.append(tablet_analysis(t, ra, rb, closes, confident, e3_loci=e3_loci_of(t)))
        for ps in pseudo:
            if ps["code"] in exclude:
                continue
            t = by_code[ps["code"]]
            ra = readings.get("A", {}).get(t["code"]) if valid["A"] else None
            rb = readings.get("B", {}).get(t["code"]) if valid["B"] else None
            r = tablet_analysis({**t, "arm": "pseudo"}, ra, rb, lambda *_: False, confident, e3_loci=ps["loci"])
            r["delta_ficticio"] = ps["delta"]
            r["system"], r["structure"] = t["system"], t["structure"]
            prow.append(r)
        return rows, prow

    rows, prows = run()
    arms = ("discrepancia_fresca", "discrepancia_previa", "control", "sham")
    by_arm = {arm: [r for r in rows if r["arm"] == arm] for arm in arms}
    controls = by_arm["control"]

    e1, cov, mis = {}, {}, {}
    for rd in ("A", "B"):
        ev = sum(r["evaluables"][rd] for r in controls)
        ok = sum(r["aciertos_atf"][rd] for r in controls)
        ex = sum(r["extras"][rd] for r in controls)
        mt = sum(r["tokens_mal_ubicados"][rd] for r in controls)
        den = ev + ex + mt
        e1[rd] = {"valido": valid[rd], "tokens_control": sum(r["n_tokens_atf"] for r in controls), "evaluables": ev,
                  "extras_falsos": ex, "tokens_mal_ubicados": mt, "aciertos": ok,
                  "exactitud": round(ok / den, 4) if den else None, "ic95": wilson(ok, den)}
        cov[rd] = {arm: (round(sum(r["evaluables"][rd] for r in rs) / max(1, sum(r["n_tokens_atf"] for r in rs)), 4) if rs else None)
                   for arm, rs in by_arm.items()}
        mis[rd] = {arm: sum(len(r["lineas_mal_ubicadas"][rd]) for r in rs) for arm, rs in by_arm.items()}

    pairs_by_tablet = [r["_kappa_pairs"] for r in rows if r["_kappa_pairs"]]
    kappa = cohen_kappa([p for ps in pairs_by_tablet for p in ps]) if all(valid.values()) else None
    boot: list[float] = []
    if kappa is not None:
        rng = random.Random(BOOT_SEED)
        for _ in range(BOOT_N):
            k = cohen_kappa([p for _ in pairs_by_tablet for p in rng.choice(pairs_by_tablet)])
            if k is not None:
                boot.append(k)
        boot.sort()
    kappa_ci = [boot[int(0.025 * len(boot))], boot[int(0.975 * len(boot)) - 1]] if boot else [None, None]

    control_dc = sum(1 for r in controls if r["dc"])
    sham_forced = sum(1 for r in by_arm["sham"] if r["clase"] == "cierre_forzado")
    criteria = {
        "aislamiento": all(valid.values()),
        "kappa": kappa is not None and kappa >= KAPPA_MIN,
        "exactitud": all((e1[r]["exactitud"] or 0) >= ACCURACY_MIN for r in ("A", "B")),
        "cobertura_controles": all((cov[r]["control"] or 0) >= COVERAGE_MIN for r in ("A", "B")),
        "dc_en_controles": control_dc <= CONTROL_DC_MAX,
        "cierre_forzado_sham": sham_forced <= SHAM_FORCED_MAX,
    }
    gate = all(criteria.values())

    fresh = by_arm["discrepancia_fresca"]
    e3 = _e3(fresh, prows)
    if len(fresh) < MIN_FRESH or len(prows) < MIN_PSEUDO:
        e3["veredicto"] = "no_evaluable"
    elif not gate:
        e3["veredicto"] = "no_interpretable"
    else:
        e3["veredicto"] = "apoyado" if e3["p_fisher_unilateral"] is not None and e3["p_fisher_unilateral"] <= ALPHA else "no_apoyado"

    def classes(rs):
        return dict(Counter(r["clase"] for r in rs))

    def sens(confident=CONFIDENT, exclude=frozenset()):
        rs, ps = run(confident, exclude)
        return {"E3": _e3([r for r in rs if r["arm"] == "discrepancia_fresca"], ps),
                "E4": {a: classes([r for r in rs if r["arm"] == a]) for a in ("discrepancia_fresca", "discrepancia_previa")}}

    labeled = frozenset(c for c, v in labels.items() if v)
    fresh_s = [r for r in fresh if by_code[r["code"]]["system"] == "S" and by_code[r["code"]]["structure"] != "intra_case"]
    pseudo_s = [r for r in prows if r["system"] == "S"]
    composition = {
        "pseudo": dict(Counter(f"{r['system']}/{r['structure']}" for r in prows)),
        "frescas": dict(Counter(f"{by_code[r['code']]['system']}/{by_code[r['code']]['structure']}" for r in fresh)),
    }

    mem = None
    if memory:
        mrows = [tablet_analysis(t, memory.get(t["code"]), memory.get(t["code"]), closes) for t in truth["tablets"] if t["code"] in memory]
        mc = [r for r in mrows if r["arm"] == "control"]
        ev, ok = sum(r["evaluables"]["A"] for r in mc), sum(r["aciertos_atf"]["A"] for r in mc)
        mem = {"exactitud_sin_foto_en_controles": round(ok / ev, 4) if ev else None, "ic95": wilson(ok, ev), "tokens": ev,
               "frescas_con_acierto_p01c_sin_foto": f"{sum(1 for r in mrows if r['arm'] == 'discrepancia_fresca' and r['aciertos_en_loci_p01c'])}/"
                                                    f"{sum(1 for r in mrows if r['arm'] == 'discrepancia_fresca')}"}

    e5 = []
    by_p = {r["p_number"]: r for r in rows}
    for claim in PRIOR_CLAIMS:
        r = by_p.get(claim["p_number"])
        if r is None:
            e5.append({"p_number": claim["p_number"], "afirmacion": claim["afirmacion"], "observado": "no_incluida"})
            continue
        t = next(x for x in truth["tablets"] if x["p_number"] == claim["p_number"])
        obs: dict[str, Any] = {"clase": r["clase"], "dc": r["dc"]}
        if "linea" in claim:
            idx = [ln["index"] for ln in t["lines"] if ln["cara"] == claim["cara"] and ln["linea"] == claim["linea"]]
            if idx:
                key = (idx[0], claim["sign"])
                for rd in ("A", "B"):
                    v, x, _, _ = reader_view(readings.get(rd, {}).get(t["code"]) if valid[rd] else None, _atf(t))
                    obs[f"lector_{rd}"] = v.get(key, x.get(key))
                obs["atf"] = _atf(t).get(key)
        e5.append({"p_number": claim["p_number"], "afirmacion": claim["afirmacion"], "observado": obs})

    for r in rows + prows:
        r.pop("_kappa_pairs", None)
    return {
        "protocol": "P08c_v2_3",
        "aislamiento": {"violaciones": violations, "lectores_validos": valid},
        "E1_exactitud_en_controles": e1,
        "cobertura_por_brazo": cov,
        "lineas_mal_ubicadas_por_brazo": mis,
        "E2_kappa": {"kappa": kappa, "ic95_bootstrap_tablillas": kappa_ci, "tokens_pareados": sum(len(p) for p in pairs_by_tablet)},
        "E_sham": {"tablillas": len(by_arm["sham"]), "cierre_forzado": sham_forced, "clases": classes(by_arm["sham"])},
        "dc_en_controles": {"tablillas_con_dc": control_dc, "de": len(controls)},
        "compuerta": {"pasa": gate, "criterios": criteria},
        "E3_prueba_primaria": e3,
        "E3_composicion": composition,
        "E3_sensibilidad_S_tablilla_completa": _e3(fresh_s, pseudo_s),
        "E4_clasificacion": {arm: classes(rs) for arm, rs in by_arm.items()},
        "sensibilidad": {"solo_alta": sens(confident=frozenset({"alta"})),
                         "sin_fotos_con_escritura_moderna": {"excluidas": len(labeled), **sens(exclude=labeled)}},
        "E_memoria_sin_foto": mem,
        "E5_descriptivo": e5,
        "tablillas": rows,
        "pseudo_discrepancias": prows,
    }


# --------------------------------------------------------------------------- cierre y valores reales


def _prep():
    import importlib.util

    spec = importlib.util.spec_from_file_location("p08c_prep_eval", HERE / "p08c_preparar.py")
    prep = importlib.util.module_from_spec(spec)
    sys.modules["p08c_prep_eval"] = prep
    spec.loader.exec_module(prep)
    return prep


class _NormalizedTable(dict):
    """Tabla metrológica que normaliza las variantes de signo al consultar, igual que P01."""

    def get(self, sign, default=None):
        from src.metrology import normalize_numeral_sign

        return super().get(normalize_numeral_sign(str(sign))[0], default)


def real_values_of(system: str) -> dict[str, Fraction]:
    from src.metrology import METROLOGY_SYSTEMS

    return _NormalizedTable(METROLOGY_SYSTEMS[system])


def real_closure_factory(prep) -> Callable[[dict, dict], bool]:
    from run_pipeline import _load_parsed_tablets

    tm = {t.p_number: t for t in _load_parsed_tablets()}

    def closes(t: dict, subs: dict[tuple[int, str], int]) -> bool:
        with prep.v23_structures():
            entries, _, check = prep.entries_and_check(tm[t["p_number"]], t["structure"], t["system"], t["case"], t.get("omit"))
            assert prep.tokens_of(entries) == t["atf_tokens"], f"reconstrucción distinta del sello: {t['p_number']}"
            mod = copy.deepcopy(entries)
            for (line, sign), count in subs.items():
                nums = [n for n in mod[line].numerals if str(n["sign"]) != sign]
                if count > 0:
                    nums.append({"sign": sign, "count": count, "raw": f"{count}({sign})"})
                if not nums:
                    return False
                mod[line].numerals = nums
            return check(mod)

    return closes


def verify_sealed(sealed: Path) -> None:
    expected = (HERE / "verdad_sellada.sha256").read_text(encoding="utf-8").split()[0]
    assert hashlib.sha256(sealed.read_bytes()).hexdigest() == expected, "verdad_sellada.json no coincide con el hash sellado"


# --------------------------------------------------------------------------- selftest


def _synthetic():
    """Línea 0 (total, reverso) = líneas 1 + 2 (anverso) en unidades S (N01 = 1, N14 = 10)."""
    val = {"N01": Fraction(1), "N14": Fraction(10), "N34": Fraction(60)}

    def closes(t, subs):
        cnt = _atf(t)
        cnt.update(subs)
        lines: dict[int, Fraction] = {}
        for (ln, s), c in cnt.items():
            lines[ln] = lines.get(ln, Fraction(0)) + c * val[s]
        return lines.get(0, 0) == sum(v for k, v in lines.items() if k != 0)

    roles = ["reverso", "anverso", "anverso"]

    def tab(code, arm, toks, loci=(), diff=None, structure="L1"):
        return {"code": code, "p_number": "P" + code, "arm": arm, "structure": structure, "system": "S", "case": None, "omit": None,
                "roles": roles, "diff_atf": diff,
                "lines": [{"index": i, "cara": roles[i], "linea": str(i + 1)} for i in range(3)],
                "atf_tokens": [{"line": l, "sign": s, "count": c} for l, s, c in toks],
                "predicted_loci": [{"entry_index": l, "sign": s, "predicted_clay_count": c, "kind": "count_change"} for l, s, c in loci]}

    good = [(0, "N14", 2), (0, "N01", 5), (1, "N14", 1), (1, "N01", 2), (2, "N14", 1), (2, "N01", 3)]  # 25 = 12 + 13
    bad = [(0, "N14", 2), (0, "N01", 4), (1, "N14", 1), (1, "N01", 2), (2, "N14", 1), (2, "N01", 3)]   # 24 ≠ 25 (Δ = −1)
    loci = [(0, "N01", 5), (1, "N01", 1), (2, "N01", 2)]
    truth = {"tablets": [tab(f"C{i:02d}", "control", good) for i in range(20)]
             + [tab(f"D{i}", "discrepancia_fresca", bad, loci, diff="-1") for i in range(8)]
             + [tab(f"S{i:02d}", "sham", bad) for i in range(12)]}

    def read(toks, override=None, extra=None):
        override = override or {}
        lines: dict[int, list] = {}
        for l, s, c in toks:
            lines.setdefault(l, []).append({"sign": s, "count": override.get((l, s), c), "confianza": "alta"})
        return {"lineas": [{"index": l, "localizada": True, "lecturas": v, "otros_numerales": (extra or {}).get(l, [])} for l, v in lines.items()]}

    readings: dict[str, dict] = {"A": {}, "B": {}}
    for i in range(20):
        readings["A"][f"C{i:02d}"] = read(good)
        readings["B"][f"C{i:02d}"] = read(good, {(2, "N01"): 4} if i == 0 else None)
    for i in range(8):
        fix = {(0, "N01"): 5} if i < 5 else None
        readings["A"][f"D{i}"] = read(bad, fix)
        readings["B"][f"D{i}"] = read(bad, fix)
    for i in range(12):
        readings["A"][f"S{i:02d}"] = read(bad)
        readings["B"][f"S{i:02d}"] = read(bad)
    return truth, readings, closes, (lambda system: val)


def selftest() -> None:
    truth, readings, closes, values_of = _synthetic()
    res = evaluate(truth, readings, closes, values_of)
    assert res["compuerta"]["pasa"], res["compuerta"]
    assert res["E3_prueba_primaria"]["frescas_positivas"] == "5/8", res["E3_prueba_primaria"]
    assert res["E3_prueba_primaria"]["pseudo_positivas"] == "0/20", res["E3_prueba_primaria"]
    assert res["E3_prueba_primaria"]["veredicto"] == "apoyado"
    assert res["E4_clasificacion"]["discrepancia_fresca"] == {"errata_candidata": 5, "ATF_confirmado_por_foto": 3}

    # Sesgo direccional de los lectores: también "aciertan" en las pseudo -> no apoyado
    biased = json.loads(json.dumps(readings))
    for i in range(20):
        for r in ("A", "B"):
            for ln in biased[r][f"C{i:02d}"]["lineas"]:
                for lec in ln["lecturas"]:
                    if ln["index"] == 0 and lec["sign"] == "N01" and i < 12:
                        lec["count"] = 6  # sobrecuentan +1 la N01 del total
    res_b = evaluate(truth, biased, closes, values_of)
    assert res_b["E3_prueba_primaria"]["veredicto"] in ("no_apoyado", "no_interpretable"), res_b["E3_prueba_primaria"]
    assert int(res_b["E3_prueba_primaria"]["pseudo_positivas"].split("/")[0]) >= 12

    # Tablillas difíciles: error simétrico (±1 en el mismo token) en las frescas -> sin positivas netas
    sym = json.loads(json.dumps(readings))
    for i in range(8):
        for r in ("A", "B"):
            for ln in sym[r][f"D{i}"]["lineas"]:
                for lec in ln["lecturas"]:
                    if ln["index"] == 0 and lec["sign"] == "N01":
                        lec["count"] = 3 if i < 5 else 4  # cuenta espejo (ATF − 1), no la predicha
    res_s = evaluate(truth, sym, closes, values_of)
    assert res_s["E3_prueba_primaria"]["frescas_positivas"] == "0/8" and res_s["E3_prueba_primaria"]["aciertos_y_anti_frescas"] == [0, 5]

    # Lectores que fuerzan sumas: los sham cierran -> la compuerta falla
    forced = json.loads(json.dumps(readings))
    for i in range(12):
        for r in ("A", "B"):
            for ln in forced[r][f"S{i:02d}"]["lineas"]:
                for lec in ln["lecturas"]:
                    if ln["index"] == 0 and lec["sign"] == "N01":
                        lec["count"] = 5
    res_f = evaluate(truth, forced, closes, values_of)
    assert not res_f["compuerta"]["criterios"]["cierre_forzado_sham"] and res_f["E3_prueba_primaria"]["veredicto"] == "no_interpretable"

    # Extras inventados cuentan como errores en E1 y nunca como aciertos
    extra = json.loads(json.dumps(readings))
    for i in range(20):
        for k in (0, 1):
            extra["A"][f"C{i:02d}"]["lineas"][k]["otros_numerales"] = [{"sign": "N34", "count": 1, "confianza": "alta"}]
    assert evaluate(truth, extra, closes, values_of)["E1_exactitud_en_controles"]["A"]["exactitud"] < 0.90

    # Línea mal ubicada: todos los tokens de la línea distintos -> se descarta, no produce DC
    # ...y en E1 cuenta como error
    mres = json.loads(json.dumps(readings))
    for i in range(20):
        for ln in mres["A"][f"C{i:02d}"]["lineas"]:
            if ln["index"] == 1:
                for lec in ln["lecturas"]:
                    lec["count"] += 3
    e1m = evaluate(truth, mres, closes, values_of)["E1_exactitud_en_controles"]["A"]
    assert e1m["tokens_mal_ubicados"] == 40 and e1m["exactitud"] < 0.90
    v, x, loc, mis = reader_view({"lineas": [{"index": 1, "localizada": True, "lecturas": [
        {"sign": "N14", "count": 3, "confianza": "alta"}, {"sign": "N01", "count": 7, "confianza": "alta"}], "otros_numerales": []}]},
        {(1, "N14"): 1, (1, "N01"): 2})
    assert mis == {1} and not v

    # Duplicado contradictorio: no evaluable
    v, _, _, _ = reader_view({"lineas": [{"index": 0, "localizada": True, "lecturas": [{"sign": "N01", "count": 3, "confianza": "alta"}],
                                           "otros_numerales": [{"sign": "N01", "count": 4, "confianza": "alta"}]}]}, {(0, "N01"): 3})
    assert (0, "N01") not in v

    # Aislamiento violado -> compuerta falla
    assert not evaluate(truth, readings, closes, values_of, {"A": ["x: usó Read"], "B": []})["compuerta"]["pasa"]

    # Menos de 3 frescas -> no evaluable
    small = {"tablets": [t for t in truth["tablets"] if t["code"] not in {f"D{i}" for i in range(2, 8)}]}
    assert evaluate(small, readings, closes, values_of)["E3_prueba_primaria"]["veredicto"] == "no_evaluable"

    # Pseudo-loci: Δ = −1 en un control L1 -> +1 en N01 del total (reverso, línea 0) o −1 en N01 de un anverso
    pl = pseudo_loci(truth["tablets"][0], Fraction(-1), values_of("S"))
    assert pl == {(0, "N01"): {6}, (1, "N01"): {1}, (2, "N01"): {2}}, pl

    # Auditoría: lectura que no coincide con su transcripción, y transcripción con herramientas
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        tdir = Path(d)
        good_t = tdir / "C00.intento1.jsonl"
        good_t.write_text("\n".join(json.dumps(e) for e in [
            {"type": "system", "subtype": "init", "tools": ["StructuredOutput"], "mcp_servers": []},
            {"type": "result", "structured_output": {"lineas": [1], "comentario_general": ""}}]) + "\n", encoding="utf-8")
        bad_t = tdir / "C01.intento1.jsonl"
        bad_t.write_text(json.dumps({"type": "system", "subtype": "init", "tools": ["Read"], "mcp_servers": []}) + "\n", encoding="utf-8")
        rd = {"A": {"C00": {"transcripcion": "C00.intento1.jsonl", "lineas": [1]}, "C02": {"transcripcion": "C00.intento1.jsonl", "lineas": [2]}}}
        out = isolation_audit({"A": [good_t, bad_t]}, rd, {"A": tdir})
        assert any("C01.intento1" in x for x in out["A"]) and any(x.startswith("C02:") for x in out["A"]) and not any(x.startswith("C00:") for x in out["A"])

    assert fisher_greater(5, 8, 0, 20) < 0.001 and abs(fisher_greater(0, 10, 0, 20) - 1.0) < 1e-9
    print("p08c_evaluar selftest OK: positivo calibrado, sesgo direccional, sham forzado, extras, línea mal ubicada, "
          "duplicados, aislamiento, n mínima, pseudo-loci")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--sealed", type=Path)
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if not a.run:
        ap.print_help()
        return
    prep = _prep()
    prep.verify_lock()
    verify_sealed(a.sealed)
    truth = json.loads(a.sealed.read_text(encoding="utf-8"))

    def load(sub: str) -> dict[str, dict[str, dict]]:
        return {r: {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / sub / r).glob("*.json"))} for r in ("A", "B")}

    readings = load("lecturas")
    tdirs = {r: HERE / "transcripciones" / r for r in ("A", "B")}
    violations = isolation_audit({r: sorted(tdirs[r].glob("*.jsonl")) for r in ("A", "B")}, readings, tdirs)
    memory = load("memoria").get("A", {})
    mdir = {"A": HERE / "transcripciones_memoria" / "A"}
    mviol = isolation_audit({"A": sorted(mdir["A"].glob("*.jsonl"))}, {"A": memory}, mdir) if memory else {"A": []}
    labels = {p.stem: bool(json.loads(p.read_text(encoding="utf-8")).get("hay_escritura_moderna")) for p in (HERE / "etiquetas").glob("*.json")}
    res = evaluate(truth, readings, real_closure_factory(prep), real_values_of, violations, labels, memory)
    res["aislamiento"]["violaciones_control_memoria"] = mviol
    (HERE / "evaluacion.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("tablillas", "pseudo_discrepancias")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
