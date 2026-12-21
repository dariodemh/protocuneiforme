"""P08d (v2.6): lectura ciega por personas, con el diseño de P08c.

P08c mostró que los lectores automáticos no llegan a la compuerta (exactitud 0,82 y 0,79 frente a 0,90). P08d pone
las mismas 53 tablillas, los mismos esqueletos sin cuentas, los mismos controles y las mismas tablillas trampa
delante de una persona que sepa leer proto-cuneiforme, en una página web (`docs/lector/`).

**Qué ve quien lee.** La foto del CDLI, la posición de cada casilla, sus signos no numéricos y los tipos de numeral que
hay que contar. No ve cuentas, ni el número de la tablilla, ni si es control, trampa o discrepancia, ni si la cuenta
cierra. **Límite declarado:** la verdad de P08c ya es pública en este repositorio y la dirección de la foto contiene el
número P. La ceguera depende de la buena fe de quien lee, no de un secreto. Por eso la página pide marcar las
tablillas que se reconozcan, y esas no cuentan.

**Bloques.** Las tablillas van en cuatro bloques para que baste con leer uno. El primero contiene las tres que más
importan (P387744, P006250 y P004248), cinco controles y dos trampas.

**Compuerta, por lector** (sobre las tablillas terminadas y no reconocidas): al menos 30 tokens de control evaluables,
exactitud >= 0,90 en los controles, cobertura >= 0,50 y como mucho una trampa con cierre forzado. Con las dos trampas
del bloque 1 este último criterio dice poco; se declara. Quien no pasa la compuerta se informa, pero no decide nada.

**Afirmación confirmatoria.** P387744, anverso 2: ¿hay 1(N45), y no los 2(N45) del ATF? Solo cuentan los lectores que
pasan la compuerta, declaran no haber leído los resultados del proyecto y no reconocen la tablilla. La cuenta se toma
de su respuesta con confianza alta o media, sin el filtro de líneas mal ubicadas (que solo puede quitar lecturas
distintas del ATF).
- `apoyada`: al menos dos lectores leen 1 y ninguno lee otra cosa. `refutada`: al menos dos leen 2 y ninguno otra cosa.
- `apoyada_por_un_lector`, `refutada_por_un_lector`: lo mismo con uno solo.
- `en_disputa`: no coinciden, o alguien lee otro número. `sin_decidir`: ninguna lectura con confianza.
Se informa siempre cuántos lectores válidos dieron una conjetura, la marcaron ilegible o no encontraron la casilla.

**Cada discrepancia, por lector válido** (exploratorio): `cierra_con_su_lectura` (lo que lee, distinto del ATF, hace
cuadrar la cuenta: posible errata), `confirma_el_descuadre` (lee todo como el ATF: el descuadre está en la arcilla) o
`no_decide`. Con un descuadre de una unidad, una sola lectura equivocada puede cerrar la cuenta por azar; por eso se
da al lado cuántas trampas cerró el mismo lector.

El cierre se calcula con las tablas de P01c, las de P08c. Ninguna de las 53 tablillas usa las fracciones de ŠE que
cambió la v2.4.

Uso: python -m src.p08d --preparar            (escribe docs/lector/datos.json y docs/lector/signos/)
     python -m src.p08d --evaluar [--lecturas analisis/18_v2_6/p08d/lecturas]
     python -m src.p08d --selftest
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import json
import random
import shutil
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
P08C = ROOT / "analisis" / "11_p08c_confirmatorio"
WEB = ROOT / "docs" / "lector"
OUT = ROOT / "analisis" / "18_v2_6" / "p08d"
PHOTO = "https://cdli.earth/dl/photo/{p}.jpg"
SEED = 20261222
FORMAT = "p08d-v1"
KEY_TABLETS = ("P387744", "P006250", "P004248")
# (discrepancias, controles, trampas) por bloque; el primero lleva además las tres tablillas clave.
BLOCKS = ((0, 5, 2), (5, 5, 3), (7, 5, 4), (6, 5, 3))
MIN_CONTROL_TOKENS = 30
ACCURACY_MIN, COVERAGE_MIN = 0.90, 0.50
SHAM_FORCED_MAX = 1
MIN_AGREEING = 2
CLAIM = {"p_number": "P387744", "cara": "anverso", "linea": "2", "sign": "N45", "atf": 2, "esperado": 1}


def _evaluator():
    if "p08c_evaluar_d" in sys.modules:
        return sys.modules["p08c_evaluar_d"]
    spec = importlib.util.spec_from_file_location("p08c_evaluar_d", P08C / "p08c_evaluar.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["p08c_evaluar_d"] = mod
    spec.loader.exec_module(mod)
    return mod


def load_truth() -> dict[str, Any]:
    return json.loads((P08C / "verdad_sellada.json").read_text(encoding="utf-8"))


def code_of(p: str) -> str:
    return "H" + hashlib.sha256(f"p08d:{p}".encode()).hexdigest()[:5].upper()


# --------------------------------------------------------------------------- preparación


def assign_blocks(tablets: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    rng = random.Random(SEED)
    by = {"d": [t for t in tablets if t["arm"].startswith("discrepancia") and t["p_number"] not in KEY_TABLETS],
          "c": [t for t in tablets if t["arm"] == "control"], "s": [t for t in tablets if t["arm"] == "sham"]}
    # Las discrepancias nunca inspeccionadas van antes (bloque 2); dentro de cada grupo, al azar.
    for g in by.values():
        g.sort(key=lambda t: t["p_number"])
        rng.shuffle(g)
    by["d"].sort(key=lambda t: t["arm"] != "discrepancia_fresca")
    out = []
    for i, (d, c, s) in enumerate(BLOCKS):
        block = [t for t in tablets if t["p_number"] in KEY_TABLETS] if i == 0 else []
        for g, n in (("d", d), ("c", c), ("s", s)):
            block += by[g][:n]
            by[g] = by[g][n:]
        rng.shuffle(block)
        out.append(block)
    assert not any(by.values()), "todas las tablillas deben caer en un bloque"
    return out


def page_data(truth: dict[str, Any]) -> dict[str, Any]:
    blocks = assign_blocks(truth["tablets"])
    signs = sorted({s for t in truth["tablets"] for ln in t["lines"] for s in ln["numerales_a_contar"]})
    others = sorted(p.stem for p in (P08C / "clave_signos").glob("N*.jpg"))
    return {
        "formato": FORMAT, "signos": signs, "otros_signos": others,
        "bloques": [[{
            "code": code_of(t["p_number"]),
            # No es un secreto: evita que el número P se vea sin querer al hojear los datos.
            "foto": base64.b64encode(PHOTO.format(p=t["p_number"]).encode()).decode(),
            "size": t["foto"]["size"], "lineas": t["lines"],
        } for t in b] for b in blocks],
    }


def prepare(web: Path = WEB) -> dict[str, Any]:
    data = page_data(load_truth())
    web.mkdir(parents=True, exist_ok=True)
    (web / "signos").mkdir(exist_ok=True)
    for f in sorted((P08C / "clave_signos").iterdir()):
        shutil.copyfile(f, web / "signos" / f.name)
    (web / "datos.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return data


# --------------------------------------------------------------------------- evaluación


def finished(reading: Any, known: set[str]) -> dict[str, dict[str, Any]]:
    """Tablillas terminadas de un archivo; ValueError con el motivo si el archivo no se puede evaluar."""
    if not isinstance(reading, dict) or reading.get("formato") != FORMAT:
        raise ValueError("no es un archivo de esta página")
    tabs = reading.get("tablillas")
    if not isinstance(tabs, dict) or not isinstance(reading.get("lector", {}), dict):
        raise ValueError("estructura incompleta")
    done = {c: t for c, t in tabs.items() if isinstance(t, dict) and t.get("terminada")}
    if set(done) - known:
        raise ValueError(f"códigos desconocidos: {sorted(set(done) - known)}")
    if any(not isinstance(t.get("lineas"), list) or not all(isinstance(ln, dict) for ln in t["lineas"]) for t in done.values()):
        raise ValueError("hay tablillas sin líneas")
    return done


def latest_per_reader(files: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """La página exporta siempre todo lo leído: de una misma persona (`id`) se usa solo el archivo más reciente."""
    keep: dict[str, str] = {}
    replaced = []
    for name in sorted(files):
        d = files[name]
        rid = str((d.get("id") or d.get("inicio") or name) if isinstance(d, dict) else name)
        if rid in keep:
            old, new = sorted((keep[rid], name), key=lambda f: (str(files[f].get("descargado", "")), f))
            replaced.append({"archivo": old, "sustituido_por": new})
            keep[rid] = new
        else:
            keep[rid] = name
    return {n: files[n] for n in sorted(keep.values())}, replaced


def claim_reading(t: dict[str, Any], answer: dict[str, Any]) -> tuple[str, int | None]:
    """Lo que el lector dice del N45 de P387744, anverso 2, sin ningún filtro que dependa del ATF."""
    i = next(ln["index"] for ln in t["lines"] if ln["cara"] == CLAIM["cara"] and ln["linea"] == CLAIM["linea"])
    ln = next((x for x in answer["lineas"] if x.get("index") == i), None)
    if ln is None or not ln.get("localizada"):
        return "no_localizada", None
    r = next((x for x in ln.get("lecturas") or [] if x.get("sign") == CLAIM["sign"]), {})
    if r.get("confianza") in ("alta", "media") and isinstance(r.get("count"), int):
        return "con_confianza", r["count"]
    return ("conjetura" if r.get("confianza") == "baja" else "ilegible"), None


def score_tablet(t: dict[str, Any], answer: dict[str, Any], closes: Callable[[dict, dict], bool]) -> dict[str, Any]:
    ev = _evaluator()
    atf = ev._atf(t)
    vals, extras, _loc, misplaced = ev.reader_view(answer, atf)
    dev = {k: v for k, v in vals.items() if v != atf[k]} | extras
    ok = sum(v == atf[k] for k, v in vals.items())
    n_mis = sum(k[0] in misplaced for k in atf)
    forced = bool(dev) and closes(t, dev)
    complete = len(vals) == len(atf) and not dev
    return {"p_number": t["p_number"], "arm": t["arm"], "tokens": len(atf), "evaluables": len(vals), "aciertos": ok,
            "extras": len(extras), "mal_ubicados": n_mis, "cierra": forced, "completa_como_atf": complete,
            "desviaciones": [{"linea": k[0], "sign": k[1], "atf": atf.get(k, 0), "leido": v} for k, v in sorted(dev.items())]}


def gate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    ev = _evaluator()
    c, s = [r for r in rows if r["arm"] == "control"], [r for r in rows if r["arm"] == "sham"]
    evaluable, tokens = sum(r["evaluables"] for r in c), sum(r["tokens"] for r in c)
    hits = sum(r["aciertos"] for r in c)
    den = evaluable + sum(r["extras"] + r["mal_ubicados"] for r in c)
    forced = sum(r["cierra"] for r in s)
    crit = {
        "tokens_de_control": evaluable >= MIN_CONTROL_TOKENS,
        "exactitud": bool(den) and hits / den >= ACCURACY_MIN,
        "cobertura": bool(tokens) and evaluable / tokens >= COVERAGE_MIN,
        "cierres_forzados": forced <= SHAM_FORCED_MAX,
    }
    return {"pasa": all(crit.values()), "criterios": crit, "controles_leidos": len(c), "trampas_leidas": len(s),
            "tokens_evaluables": evaluable, "exactitud": round(hits / den, 4) if den else None, "ic95": ev.wilson(hits, den),
            "cobertura": round(evaluable / tokens, 4) if tokens else None, "cierres_forzados": forced}


def verdict_of(counts: list[int]) -> str:
    for value, name in ((CLAIM["esperado"], "apoyada"), (CLAIM["atf"], "refutada")):
        if counts and all(c == value for c in counts):
            return name if len(counts) >= MIN_AGREEING else f"{name}_por_un_lector"
    return "en_disputa" if counts else "sin_decidir"


def evaluate(truth: dict[str, Any], files: dict[str, Any], closes: Callable[[dict, dict], bool]) -> dict[str, Any]:
    by_code = {code_of(t["p_number"]): t for t in truth["tablets"]}
    used, replaced = latest_per_reader(files)
    readers, rejected, claims, statuses = [], [], [], []
    for name, rd in used.items():
        try:
            done = finished(rd, set(by_code))
            rows = [score_tablet(by_code[c], a, closes) for c, a in sorted(done.items()) if not a.get("reconocida")]
        except (ValueError, TypeError, KeyError, AttributeError) as e:
            rejected.append({"archivo": name, "motivo": str(e) or type(e).__name__})
            continue
        g = gate(rows)
        blind = (rd.get("lector") or {}).get("leyo_resultados") == "no"
        key = code_of(CLAIM["p_number"])
        said = None
        if key in done:
            status, count = claim_reading(by_code[key], done[key])
            counts_here = g["pasa"] and blind and not done[key].get("reconocida")
            said = {"estado": status, "cuenta": count, "cuenta_para_la_afirmacion": counts_here}
            if counts_here:
                statuses.append(status)
                claims += [count] if count is not None else []
        disc = {r["p_number"]: ("cierra_con_su_lectura" if r["cierra"] else "confirma_el_descuadre" if r["completa_como_atf"] else "no_decide")
                for r in rows if r["arm"].startswith("discrepancia")}
        readers.append({"archivo": name, "experiencia": (rd.get("lector") or {}).get("experiencia"), "version_pagina": rd.get("version"),
                        "declara_no_haber_leido_resultados": blind, "terminadas": len(done),
                        "reconocidas": sorted(by_code[c]["p_number"] for c, a in done.items() if a.get("reconocida")),
                        "compuerta": g, "P387744_anverso_2": said, "discrepancias": disc,
                        "trampas_cerradas": f"{g['cierres_forzados']}/{g['trampas_leidas']}", "tablillas": rows})
    return {"protocolo": "P08d (v2.6)", "archivos_recibidos": len(files), "lectores": len(readers),
            "lectores_validos": sum(r["compuerta"]["pasa"] for r in readers),
            "archivos_sustituidos": replaced, "archivos_no_evaluables": rejected,
            "P387744_anverso_2": {"veredicto": verdict_of(claims), "cuentas": claims, "respuestas": {k: statuses.count(k) for k in sorted(set(statuses))},
                                  "atf": CLAIM["atf"], "esperado": CLAIM["esperado"]},
            "por_lector": readers}


# --------------------------------------------------------------------------- autoprueba


def answer_from(t: dict[str, Any], override: dict[tuple[int, str], int] | None = None, **kw) -> dict[str, Any]:
    o = override or {}
    lines: dict[int, list] = {ln["index"]: [] for ln in t["lines"]}
    for k in t["atf_tokens"]:
        lines[k["line"]].append({"sign": k["sign"], "count": o.get((k["line"], k["sign"]), k["count"]), "confianza": "alta"})
    return {"terminada": True, "reconocida": False,
            "lineas": [{"index": i, "localizada": True, "lecturas": v, "otros_numerales": []} for i, v in lines.items()], **kw}


def selftest() -> None:
    truth = load_truth()
    by_p = {t["p_number"]: t for t in truth["tablets"]}
    data = page_data(truth)
    assert data == page_data(truth) and [len(b) for b in data["bloques"]] == [10, 13, 16, 14]
    codes = [t["code"] for b in data["bloques"] for t in b]
    assert len(set(codes)) == 53 and {code_of(p) for p in KEY_TABLETS} <= {t["code"] for t in data["bloques"][0]}
    text = json.dumps(data)
    for leak in ("count", "P387744", "arm", "control", "sham", "discrepancia", "roles", "atf"):
        assert leak not in text, f"los datos de la página revelan «{leak}»"
    first = [by_p[p] for p in by_p if code_of(p) in {t["code"] for t in data["bloques"][0]}]
    assert sum(len(t["atf_tokens"]) for t in first if t["arm"] == "control") >= MIN_CONTROL_TOKENS, "el bloque 1 debe bastar para la compuerta"

    k = by_p["P387744"]
    line = next(ln["index"] for ln in k["lines"] if ln["cara"] == "anverso" and ln["linea"] == "2")

    def closes(t, dev):  # sustituto sintético: solo cierra P387744 con 1(N45)
        return t["p_number"] == "P387744" and dev == {(line, "N45"): 1}

    def reader(n45=1, bad=0, seen="no", over=None, **kw):
        ans = {}
        for t in first:
            o = {(line, "N45"): n45, **(over or {})} if t is k else {}
            if t["arm"] == "control" and bad:
                o = {(x["line"], x["sign"]): x["count"] + 1 for x in t["atf_tokens"][:3]}
            ans[code_of(t["p_number"])] = answer_from(t, o, **(kw if t is k else {}))
        return {"formato": FORMAT, "lector": {"experiencia": "x", "leyo_resultados": seen}, "tablillas": ans}

    def ev(*r):
        return evaluate(truth, {f"{i}.json": x for i, x in enumerate(r)}, closes)

    def v(*r):
        return ev(*r)["P387744_anverso_2"]["veredicto"]

    assert v(reader(1), reader(1)) == "apoyada" and v(reader(1)) == "apoyada_por_un_lector"
    assert v(reader(2), reader(2)) == "refutada" and v(reader(2)) == "refutada_por_un_lector"
    assert v(reader(1), reader(2)) == "en_disputa" and v(reader(3)) == "en_disputa" and v() == "sin_decidir"
    assert v(reader(1, reconocida=True)) == "sin_decidir" and v(reader(1, seen="si")) == "sin_decidir" and v(reader(1, seen="")) == "sin_decidir"
    # Simetría: fallar además en N14 no hace desaparecer la lectura de N45, sea 1 o 2.
    assert v(reader(1, over={(line, "N14"): 3})) == "apoyada_por_un_lector" and v(reader(2, over={(line, "N14"): 3})) == "refutada_por_un_lector"
    ill = reader(1)
    for ln in ill["tablillas"][code_of("P387744")]["lineas"]:
        for r in ln["lecturas"]:
            r.update(count=None, confianza="ilegible")
    r = ev(reader(1), ill)
    assert r["P387744_anverso_2"]["veredicto"] == "apoyada_por_un_lector" and r["P387744_anverso_2"]["respuestas"] == {"con_confianza": 1, "ilegible": 1}
    r = ev(reader(1), reader(1, bad=1))
    assert r["lectores_validos"] == 1 and r["por_lector"][0]["discrepancias"]["P387744"] == "cierra_con_su_lectura"
    assert r["por_lector"][0]["discrepancias"]["P006250"] == "confirma_el_descuadre"
    assert r["por_lector"][1]["compuerta"]["criterios"]["exactitud"] is False
    # La misma persona cuenta una vez, con su archivo más reciente; un archivo roto no detiene la evaluación.
    a, b = {**reader(2), "id": "u1", "descargado": "2027-01-01"}, {**reader(1), "id": "u1", "descargado": "2027-02-01"}
    r = ev(b, a)
    assert r["lectores"] == 1 and r["P387744_anverso_2"]["cuentas"] == [1] and r["archivos_sustituidos"][0]["archivo"] == "1.json"
    broken = [[], {}, {"formato": FORMAT, "tablillas": None}, {"formato": FORMAT, "tablillas": {}, "lector": "x"},
              {"formato": FORMAT, "tablillas": {"HXXXX": {"terminada": True, "lineas": []}}},
              {"formato": FORMAT, "tablillas": {code_of("P387744"): {"terminada": True, "lineas": None}}}]
    r = ev(reader(1), *broken)
    assert r["lectores"] == 1 and len(r["archivos_no_evaluables"]) == 6
    unfinished = reader(1)
    for x in unfinished["tablillas"].values():
        x["terminada"] = False
    assert ev(unfinished)["por_lector"][0]["terminadas"] == 0
    print("p08d selftest OK: bloques fijos, página sin cuentas ni brazos, compuerta y veredicto de P387744")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--preparar", action="store_true")
    ap.add_argument("--evaluar", action="store_true")
    ap.add_argument("--lecturas", type=Path, default=OUT / "lecturas")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    elif a.preparar:
        d = prepare()
        print("escrito", (WEB / "datos.json").relative_to(ROOT), [len(b) for b in d["bloques"]])
    elif a.evaluar:
        from src.protocol_lock import verify_v2_6

        verify_v2_6()
        files = sorted(a.lecturas.glob("*.json"))
        if not files:
            raise SystemExit(f"no hay lecturas en {a.lecturas}")
        ev = _evaluator()
        data: dict[str, Any] = {}
        for f in files:
            try:
                data[f.name] = json.loads(f.read_text(encoding="utf-8"))
            except ValueError:
                data[f.name] = None  # se informa como no evaluable
        res = evaluate(load_truth(), data, ev.real_closure_factory(ev._prep()))
        res["archivos"] = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "evaluacion.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({k: v for k, v in res.items() if k != "por_lector"}, ensure_ascii=False, indent=1))
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
