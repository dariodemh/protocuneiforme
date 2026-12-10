"""P08c (v2.3): evaluador pre-registrado del experimento confirmatorio de lectura ciega.

Se congela (hash en `protocolos/protocolos_v2_3.json`) ANTES de que exista ninguna lectura.

Definiciones (token = un signo numérico en una línea de la ecuación):
- Un token es *evaluable* para un lector si la línea está `localizada` y el lector da una cuenta con
  confianza `alta` o `media` (una cuenta 0 explícita también vale). `baja`/`ilegible` no son evaluables.
- *Desviación*: token evaluable cuya cuenta difiere del ATF. Los signos que el lector ve y el ATF no
  tiene (`otros_numerales`) son tokens con cuenta ATF 0.
- *Desviación concordante* (DC): ambos lectores evaluables, ambos difieren del ATF y coinciden entre sí.

Puntos finales:
- E1 exactitud de cada lector frente al ATF en los CONTROLES (allí el ATF cierra la cuenta, así que es
  correcto con probabilidad muy alta): proporción de tokens evaluables con cuenta = ATF, IC de Wilson 95 %.
- E2 acuerdo entre lectores: kappa de Cohen sobre tokens evaluables por ambos (categorías = cuentas).
- COMPUERTA de validez: κ ≥ 0.6, exactitud E1 ≥ 0.80 en ambos lectores y cobertura evaluable en controles
  ≥ 0.50 en ambos. Si no se cumple, E3 se informa como `no_interpretable` y E4 como exploratorio.
- E3 (prueba primaria, una sola): Fisher exacta unilateral (mayor) sobre la proporción de tablillas con
  ≥ 1 DC, discrepancias frescas frente a controles. α = 0.05.
- E4 clasificación de cada discrepancia:
  `errata_candidata` — hay DC y, sustituyendo todas las DC, la ecuación cierra exacta;
  `error_de_escriba_respaldado` — ambos lectores evaluables en ≥ 80 % de los tokens ATF y ninguna
  desviación de ninguno de los dos (la foto reproduce el error aritmético del ATF);
  `indeterminado` — lo demás.
- E5 (secundario) replicación de afirmaciones previas en el brazo `discrepancia_previa` (ver REPLICAS).
- Auditoría de fuga: si la transcripción de un lector contiene rutas o URLs prohibidas, ese lector se
  excluye; con un solo lector válido, κ no existe y la compuerta falla.

Uso: --selftest | --run --sealed <verdad_sellada.json> --readings <carpeta lecturas> [--transcripts <glob>]
"""

from __future__ import annotations

import argparse
import copy
import glob
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent

CONFIDENT = {"alta", "media"}
KAPPA_MIN = 0.6
ACCURACY_MIN = 0.80
COVERAGE_MIN = 0.50
SCRIBAL_COVERAGE_MIN = 0.80
ALPHA = 0.05

# Cadenas cuya aparición en la transcripción de un lector indica acceso a información prohibida.
FORBIDDEN = (
    "cdli_uruk_raw",
    "cdli_uruk_cat",
    "parsed_tablets",
    "errata_cdli",
    "arithmetic_audit",
    "verdad_sellada",
    "p08b_registro",
    "predicciones_registradas",
    "seleccion_publica",
    "cdli.earth",
    "cdli.ucla",
    "cdli.mpiwg",
)

# Afirmaciones previas que el brazo `discrepancia_previa` permite replicar (secundario, E5).
REPLICAS: list[dict[str, Any]] = [
    {"p_number": "P387744", "cara": "anverso", "linea": "2", "sign": "N45", "afirmacion": "errata: arcilla 1(N45), ATF 2(N45) (piloto P08 + Ronda 5c)", "espera": {"tipo": "dc", "count": 1}},
    {"p_number": "P006250", "cara": "anverso", "linea": "3", "sign": "N01", "afirmacion": "Ronda 4 (no ciega): arcilla 8(N01), ATF 6(N01)", "espera": {"tipo": "dc", "count": 8}},
    {"p_number": "P006250", "cara": "anverso", "linea": "3", "sign": "N01", "afirmacion": "piloto P08 (ciego): arcilla 6(N01) = ATF", "espera": {"tipo": "atf"}},
    {"p_number": "P006279", "afirmacion": "Ronda 4: error de escriba visto en arcilla intacta", "espera": {"tipo": "clase", "clase": "error_de_escriba_respaldado"}},
    {"p_number": "P257531", "afirmacion": "Ronda 4: error de escriba visto en arcilla intacta", "espera": {"tipo": "clase", "clase": "error_de_escriba_respaldado"}},
    {"p_number": "P006395", "afirmacion": "Ronda 4: error de escriba visto en arcilla intacta", "espera": {"tipo": "clase", "clase": "error_de_escriba_respaldado"}},
]


# --------------------------------------------------------------------------- estadística


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float | None, float | None]:
    if n == 0:
        return None, None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 4), round(c + h, 4)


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
    """P(X >= a) hipergeométrica: a de n1 en el grupo 1, c de n2 en el grupo 2."""
    from math import comb

    total, k = n1 + n2, a + c
    denom = comb(total, k)
    return round(sum(comb(n1, x) * comb(n2, k - x) for x in range(a, min(n1, k) + 1)) / denom, 6)


# --------------------------------------------------------------------------- lecturas


def reader_values(reading: dict | None) -> dict[tuple[int, str], int]:
    """(línea, signo) -> cuenta, solo para lecturas evaluables."""
    out: dict[tuple[int, str], int] = {}
    if not reading:
        return out
    for ln in reading.get("lineas", []):
        if not ln.get("localizada"):
            continue
        i = int(ln["index"])
        for lec in list(ln.get("lecturas", [])) + list(ln.get("otros_numerales", []) or []):
            if not isinstance(lec, dict) or lec.get("confianza") not in CONFIDENT:
                continue
            try:
                out[(i, str(lec["sign"]))] = int(lec["count"])
            except (KeyError, TypeError, ValueError):
                continue
    return out


def tablet_analysis(t: dict, ra: dict | None, rb: dict | None, closes: Callable[[dict, dict], bool]) -> dict[str, Any]:
    atf = {(tk["line"], tk["sign"]): tk["count"] for tk in t["atf_tokens"]}
    va, vb = reader_values(ra), reader_values(rb)
    keys = sorted(set(atf) | set(va) | set(vb))
    dev = {"A": 0, "B": 0}
    evaluable = {"A": 0, "B": 0}
    correct = {"A": 0, "B": 0}
    concordant: dict[tuple[int, str], int] = {}
    kappa_pairs: list[tuple[str, str]] = []
    for k in keys:
        truth = atf.get(k, 0)
        for r, v in (("A", va), ("B", vb)):
            if k in v and k in atf:
                evaluable[r] += 1
                correct[r] += v[k] == truth
            if k in v and v[k] != truth:
                dev[r] += 1
        if k in va and k in vb:
            kappa_pairs.append((str(va[k]), str(vb[k])))
            if va[k] == vb[k] and va[k] != truth:
                concordant[k] = va[k]
    n_atf = len(atf)
    closes_after = bool(concordant) and closes(t, concordant)
    cov_a = evaluable["A"] / n_atf if n_atf else 0.0
    cov_b = evaluable["B"] / n_atf if n_atf else 0.0
    if closes_after:
        cls = "errata_candidata"
    elif cov_a >= SCRIBAL_COVERAGE_MIN and cov_b >= SCRIBAL_COVERAGE_MIN and dev["A"] == 0 and dev["B"] == 0:
        cls = "error_de_escriba_respaldado"
    else:
        cls = "indeterminado"
    return {
        "code": t["code"],
        "p_number": t["p_number"],
        "arm": t["arm"],
        "n_tokens_atf": n_atf,
        "evaluable": evaluable,
        "correct": correct,
        "deviations": dev,
        "concordant_deviations": [{"line": k[0], "sign": k[1], "atf": atf.get(k, 0), "lectores": v} for k, v in concordant.items()],
        "has_dc": bool(concordant),
        "closes_with_dc": closes_after,
        "clase": cls,
        "_kappa_pairs": kappa_pairs,
    }


def leak_audit(transcripts: dict[str, list[Path]]) -> dict[str, list[str]]:
    hits: dict[str, list[str]] = {}
    for reader, paths in transcripts.items():
        found = set()
        for p in paths:
            text = Path(p).read_text(encoding="utf-8", errors="replace")
            found |= {s for s in FORBIDDEN if s in text}
        hits[reader] = sorted(found)
    return hits


def evaluate(truth: dict, readings: dict[str, dict[str, dict]], closes: Callable[[dict, dict], bool], leaks: dict[str, list[str]] | None = None) -> dict[str, Any]:
    leaks = leaks or {"A": [], "B": []}
    valid = {r: not leaks.get(r) for r in ("A", "B")}
    rows = []
    for t in truth["tablets"]:
        ra = readings.get("A", {}).get(t["code"]) if valid["A"] else None
        rb = readings.get("B", {}).get(t["code"]) if valid["B"] else None
        rows.append(tablet_analysis(t, ra, rb, closes))

    controls = [r for r in rows if r["arm"] == "control"]
    fresh = [r for r in rows if r["arm"] == "discrepancia_fresca"]
    prior = [r for r in rows if r["arm"] == "discrepancia_previa"]

    e1 = {}
    for rd in ("A", "B"):
        ev = sum(r["evaluable"][rd] for r in controls)
        ok = sum(r["correct"][rd] for r in controls)
        n_tok = sum(r["n_tokens_atf"] for r in controls)
        e1[rd] = {
            "valido": valid[rd],
            "tokens_control": n_tok,
            "evaluables": ev,
            "cobertura": round(ev / n_tok, 4) if n_tok else None,
            "aciertos": ok,
            "exactitud": round(ok / ev, 4) if ev else None,
            "ic95": wilson(ok, ev),
        }
    pairs = [p for r in rows for p in r["_kappa_pairs"]]
    kappa = cohen_kappa(pairs) if all(valid.values()) else None
    gate = (
        kappa is not None
        and kappa >= KAPPA_MIN
        and all((e1[r]["exactitud"] or 0) >= ACCURACY_MIN and (e1[r]["cobertura"] or 0) >= COVERAGE_MIN for r in ("A", "B"))
    )
    a, n1 = sum(r["has_dc"] for r in fresh), len(fresh)
    c, n2 = sum(r["has_dc"] for r in controls), len(controls)
    p = fisher_greater(a, n1, c, n2) if n1 and n2 else None
    e3 = {
        "dc_frescas": f"{a}/{n1}",
        "dc_controles": f"{c}/{n2}",
        "p_fisher_unilateral": p,
        "alpha": ALPHA,
        "veredicto": ("no_interpretable" if not gate else ("apoyado" if p is not None and p <= ALPHA else "no_apoyado")),
    }

    def classes(rs):
        return dict(Counter(r["clase"] for r in rs))

    by_p = {r["p_number"]: r for r in rows}
    e5 = []
    for claim in REPLICAS:
        r = by_p.get(claim["p_number"])
        if r is None:
            e5.append({**claim, "resultado": "no_incluida"})
            continue
        t = next(x for x in truth["tablets"] if x["p_number"] == claim["p_number"])
        esp = claim["espera"]
        if esp["tipo"] == "clase":
            res = "replica" if r["clase"] == esp["clase"] else f"no_replica ({r['clase']})"
        else:
            idx = [ln["index"] for ln in t["lines"] if ln["cara"] == claim["cara"] and ln["linea"] == claim["linea"]]
            key = (idx[0], claim["sign"]) if idx else None
            va = reader_values(readings.get("A", {}).get(t["code"])) if valid["A"] else {}
            vb = reader_values(readings.get("B", {}).get(t["code"])) if valid["B"] else {}
            atf = {(tk["line"], tk["sign"]): tk["count"] for tk in t["atf_tokens"]}
            ga, gb = va.get(key), vb.get(key)
            target = atf.get(key) if esp["tipo"] == "atf" else esp["count"]
            if key is None:
                res = "linea_no_encontrada"
            elif ga is None or gb is None:
                res = f"no_evaluable (A={ga}, B={gb})"
            elif ga == gb == target:
                res = "replica"
            else:
                res = f"no_replica (A={ga}, B={gb}, ATF={atf.get(key)})"
        e5.append({"p_number": claim["p_number"], "afirmacion": claim["afirmacion"], "resultado": res})

    for r in rows:
        r.pop("_kappa_pairs", None)
    return {
        "protocol": "P08c_v2_3",
        "auditoria_fuga": leaks,
        "lectores_validos": valid,
        "E1_exactitud_en_controles": e1,
        "E2_kappa_entre_lectores": {"kappa": kappa, "tokens_pareados": len(pairs), "umbral": KAPPA_MIN},
        "compuerta_validez": gate,
        "E3_prueba_primaria": e3,
        "E4_clasificacion": {"discrepancia_fresca": classes(fresh), "discrepancia_previa": classes(prior), "control": classes(controls)},
        "E5_replicacion": e5,
        "tablillas": rows,
    }


# --------------------------------------------------------------------------- cierre real


def real_closure_factory() -> Callable[[dict, dict], bool]:
    import importlib.util

    spec = importlib.util.spec_from_file_location("p08c_prep_eval", HERE / "p08c_preparar.py")
    prep = importlib.util.module_from_spec(spec)
    sys.modules["p08c_prep_eval"] = prep
    spec.loader.exec_module(prep)
    from run_pipeline import _load_parsed_tablets

    tm = {t.p_number: t for t in _load_parsed_tablets()}

    def closes(t: dict, subs: dict[tuple[int, str], int]) -> bool:
        with prep.v23_structures():
            return _closes(t, subs)

    def _closes(t: dict, subs: dict[tuple[int, str], int]) -> bool:
        entries, _, check = prep.entries_and_check(tm[t["p_number"]], t["structure"], t["system"], t["case"])
        assert prep.tokens_of(entries) == t["atf_tokens"], f"reconstrucción distinta del sello: {t['p_number']}"
        mod = copy.deepcopy(entries)
        for (line, sign), count in subs.items():
            nums = mod[line].numerals
            hit = [n for n in nums if str(n["sign"]) == sign]
            if hit:
                if count == 0:
                    nums.remove(hit[0])
                else:
                    hit[0]["count"] = count
            elif count > 0:
                nums.append({"sign": sign, "count": count, "raw": f"{count}({sign})"})
        return check(mod)

    return closes


# --------------------------------------------------------------------------- selftest


def _synthetic():
    """Ecuación sintética: línea 0 (total) = suma de líneas 1..n en unidades S (N01=1, N14=10)."""
    val = {"N01": 1, "N14": 10}

    def closes(t, subs):
        cnt = {(tk["line"], tk["sign"]): tk["count"] for tk in t["atf_tokens"]}
        cnt.update(subs)
        lines: dict[int, int] = {}
        for (ln, s), c in cnt.items():
            lines[ln] = lines.get(ln, 0) + c * val[s]
        return lines.get(0, 0) == sum(v for k, v in lines.items() if k != 0)

    def tab(code, arm, toks, p=None):
        return {"code": code, "p_number": p or code, "arm": arm, "structure": "x", "system": "S", "case": None,
                "lines": [{"index": i, "cara": "anverso", "linea": str(i + 1)} for i in range(3)],
                "atf_tokens": [{"line": l, "sign": s, "count": c} for l, s, c in toks]}

    good = [(0, "N14", 2), (0, "N01", 5), (1, "N14", 1), (1, "N01", 2), (2, "N14", 1), (2, "N01", 3)]  # 25 = 12 + 13
    bad = [(0, "N14", 2), (0, "N01", 4), (1, "N14", 1), (1, "N01", 2), (2, "N14", 1), (2, "N01", 3)]  # 24 ≠ 25
    truth = {"tablets": [tab(f"C{i}", "control", good) for i in range(20)] + [tab(f"D{i}", "discrepancia_fresca", bad) for i in range(10)]}

    def read(toks, override=None):
        override = override or {}
        lines = {}
        for l, s, c in toks:
            lines.setdefault(l, []).append({"sign": s, "count": override.get((l, s), c), "confianza": "alta"})
        return {"lineas": [{"index": l, "localizada": True, "lecturas": v} for l, v in lines.items()]}

    readings = {"A": {}, "B": {}}
    for i in range(20):
        readings["A"][f"C{i}"] = read(good)
        readings["B"][f"C{i}"] = read(good, {(2, "N01"): 4} if i == 0 else None)  # un error del lector B
    for i in range(10):
        fix = {(0, "N01"): 5} if i < 6 else None  # 6 erratas reales vistas por ambos
        readings["A"][f"D{i}"] = read(bad, fix)
        readings["B"][f"D{i}"] = read(bad, fix)
    return truth, readings, closes


def selftest() -> None:
    truth, readings, closes = _synthetic()
    res = evaluate(truth, readings, closes)
    assert res["compuerta_validez"], res["E2_kappa_entre_lectores"]
    assert res["E3_prueba_primaria"]["dc_frescas"] == "6/10" and res["E3_prueba_primaria"]["dc_controles"] == "0/20"
    assert res["E3_prueba_primaria"]["veredicto"] == "apoyado"
    assert res["E4_clasificacion"]["discrepancia_fresca"] == {"errata_candidata": 6, "error_de_escriba_respaldado": 4}
    # Nulo: los lectores reproducen el ATF -> sin DC -> no apoyado
    null_readings = {r: {k: v for k, v in readings[r].items() if k.startswith("C")} for r in readings}
    for i in range(10):
        for r in ("A", "B"):
            null_readings[r][f"D{i}"] = readings["A"]["D9"]
    res0 = evaluate(truth, null_readings, closes)
    assert res0["E3_prueba_primaria"]["veredicto"] == "no_apoyado"
    # Fuga: un lector contaminado -> compuerta falla -> no interpretable
    res_leak = evaluate(truth, readings, closes, {"A": ["cdli.earth"], "B": []})
    assert not res_leak["compuerta_validez"] and res_leak["E3_prueba_primaria"]["veredicto"] == "no_interpretable"
    # Lector ruidoso: kappa bajo -> compuerta falla
    import random

    rng = random.Random(1)
    noisy = json.loads(json.dumps(readings))
    for code, rd in noisy["B"].items():
        for ln in rd["lineas"]:
            for lec in ln["lecturas"]:
                lec["count"] = rng.randint(0, 9)
    assert not evaluate(truth, noisy, closes)["compuerta_validez"]
    assert fisher_greater(6, 10, 0, 20) < 0.001 and abs(fisher_greater(0, 10, 0, 20) - 1.0) < 1e-9
    assert cohen_kappa([("1", "1"), ("2", "2")]) == 1.0
    print("p08c_evaluar selftest OK: positivo apoyado, nulo no apoyado, fuga y ruido bloquean la compuerta")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--sealed", type=Path)
    ap.add_argument("--readings", type=Path, default=HERE / "lecturas")
    ap.add_argument("--transcripts-a", nargs="*", default=[])
    ap.add_argument("--transcripts-b", nargs="*", default=[])
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if not a.run:
        ap.print_help()
        return
    truth = json.loads(a.sealed.read_text(encoding="utf-8"))
    readings = {r: {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((a.readings / r).glob("*.json"))} for r in ("A", "B")}
    expand = lambda xs: [Path(p) for x in xs for p in glob.glob(x)]  # noqa: E731
    leaks = leak_audit({"A": expand(a.transcripts_a), "B": expand(a.transcripts_b)})
    res = evaluate(truth, readings, real_closure_factory(), leaks)
    (HERE / "evaluacion.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "tablillas"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
