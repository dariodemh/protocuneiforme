"""P08c (v2.3): preparación del experimento confirmatorio de lectura ciega.

Sustituye a P08b (v2.2), que nunca se ejecutó: su manifiesto "ciego" daba el P-number y la URL de cada
tablilla (D15), incluía una tablilla sin foto y 11 ya inspeccionadas (D16), y sus controles no traían las
líneas de la ecuación (D17). Incorpora la revisión adversarial previa al congelamiento (ver
`revision_adversarial.md`).

Qué hace (todo determinista salvo la sal de anonimización, secreta hasta la revelación):

0. Usa la auditoría corregida P01c (`analisis/12_p01c/`, con L2g): lo que v2.0 llamaba discrepancia y
   cierra en L2g ya no es discrepancia (D18).
1. DISCREPANCIA: regla de selección de P08b (Nivel A, sin provisionales, categorías off_by_one_wedge /
   small_unit_error / missing_or_extra_entry / carry_or_base_error, ecuación real) sobre TODA la
   población. `fresca` = nunca inspeccionada visualmente y con foto; `previa` = ya inspeccionada
   (Ronda 4, piloto P08, Ronda 5c): solo descriptivo.
2. CONTROL: 20 tablillas exactas (Nivel A, sin provisionales, no triviales, total ≥ 5, tablilla
   completa), frescas y con foto, por barajado con semilla fija.
3. SHAM: 8 tablillas exactas L1 (≥ 2 líneas de anverso) y 4 casos intra-caso exactos (≥ 2 partidas),
   frescos y con foto, a los que se les OCULTA en el esqueleto la línea (o partida) de menor valor entre las
   que valen 1–2 unidades base. La ecuación reducida queda descuadrada por 1–2 unidades, el tamaño de las
   discrepancias reales: si los lectores "corrigen" una cuenta para que cierre, lo hacen sin errata.
4. Descarga la foto oficial FUERA del repositorio, re-codifica solo los píxeles (sin EXIF/XMP/IPTC) y la
   renombra con un código derivado de la sal. Un 404 excluye la tablilla; un error de red se reintenta y,
   si persiste, aborta la preparación (nunca se confunde con "sin foto").
5. Escribe fuera del repositorio `paquetes/<código>.json` (esqueleto sin cuentas), `imagenes/` y
   `sellado/verdad_sellada.json`. En el repositorio solo entran `verdad_sellada.sha256`,
   `seleccion_publica.json` (qué P-numbers participan y en qué brazo, sin correspondencia con los códigos)
   y `preparacion_log.json`.

Uso:
  python analisis/11_p08c_confirmatorio/p08c_preparar.py --selftest
  python analisis/11_p08c_confirmatorio/p08c_preparar.py --run --out-dir <carpeta fuera del repo>
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
import random
import secrets
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_p08 = _load("analisis/04_prediccion_ciega/registrar_predicciones.py", "p08_base_c")
_p08b = _load("analisis/09_v2_2/p08b_preparar_v2_2.py", "p08b_base_c")

from src import p01c  # noqa: E402
from src.metrology import METROLOGY_SYSTEMS  # noqa: E402

P01C_DIR = ROOT / "analisis" / "12_p01c"
SEED = 20261211
N_CONTROL = 20
N_SHAM_TABLET = 8
N_SHAM_CASE = 4
SHAM_MAX_GAP = Fraction(2)
MIN_TOTAL_UNITS = Fraction(5)
PHOTO_URL = "https://cdli.earth/dl/photo/{p}.jpg"
USER_AGENT = "proto-cuneiforme-research/2.3"
VALID_CATEGORIES = {"off_by_one_wedge", "small_unit_error", "missing_or_extra_entry", "carry_or_base_error"}

# Tablillas inspeccionadas visualmente antes de v2.3 (cualquier ronda, ciega o no).
RONDA4_TRIAJE_VISUAL = frozenset(
    "P003531 P003587 P005476 P006198 P006250 P006279 P006395 P006429 P231788 P257531 P325217 P325487".split()
)


def previously_inspected() -> frozenset[str]:
    pilot = {p.stem.split("_")[0] for p in (ROOT / "analisis" / "04_prediccion_ciega").glob("lectura*/*.json")}
    return frozenset(RONDA4_TRIAJE_VISUAL | pilot)


@contextlib.contextmanager
def v23_structures():
    """Estructuras P01c (con L2g) también dentro del módulo del piloto, que importó la función por nombre."""
    old = _p08._check_tablet_structures
    _p08._check_tablet_structures = p01c.check_structures_v23
    try:
        with p01c.structures_v23():
            yield
    finally:
        _p08._check_tablet_structures = old


# --------------------------------------------------------------------------- ecuaciones


def entries_and_check(t, structure: str, system: str, case: dict | None, omit: int | None = None):
    """Líneas de la ecuación, sus roles y su función de cierre (estructuras P01c).

    `omit` (solo brazo sham): índice de una línea del anverso que se quita de la ecuación."""
    table = METROLOGY_SYSTEMS[system]
    if structure == "intra_case":
        grp = [
            (h, lv)
            for h, lv in _p08.extract_subcase_groups(t.entries)
            if h.surface == case["surface"] and h.column == case["column"] and h.case_id == case["case_id"]
        ]
        header, leaves = grp[0]
        if omit is not None:  # sham intra-caso: se oculta una partida (índice >= 1 en [cabecera, partidas…])
            assert 1 <= omit <= len(leaves) and len(leaves) >= 2
            leaves = leaves[: omit - 1] + leaves[omit:]
        entries = [header, *leaves]
        roles = ["total_de_caso"] + ["partida"] * len(leaves)
        return entries, roles, (lambda m: _p08.closes_case(m[0], m[1:], table))
    obv = [e for e in t.obverse_entries if e.numerals]
    rev = [e for e in t.reverse_entries if e.numerals]
    if omit is not None:
        assert 0 <= omit < len(obv)
        obv = obv[:omit] + obv[omit + 1 :]
    no = len(obv)
    return obv + rev, ["anverso"] * no + ["reverso"] * len(rev), (lambda m: p01c.closes_tablet_v23(m[:no], m[no:], table))


def closes_raw_l2g(t) -> bool:
    """Lectura alternativa (D20): L2g sobre las entradas SIN colapsar, en cualquier sistema auditado.

    El colapso de v2.0 se dispara también por igualdades casuales entre subcasos paralelos (p. ej.
    `1.a 1(N01)` = `1.b 1(N01)`), y entonces una L2g genuina deja de detectarse (P387747). P01c no la cuenta
    como exacta, porque probar entradas crudas tras un colapso real contaría dos veces; P08c, por
    prudencia, no usa como discrepancia nada que cierre con esta lectura."""
    obv = [e for e in t.obverse_entries if e.numerals]
    rev = [e for e in t.reverse_entries if e.numerals]
    return any(p01c._l2g(obv, rev, METROLOGY_SYSTEMS[s]) for s in ("S", "SE", "B", "GAN2", "S'"))


def tokens_of(entries) -> list[dict[str, Any]]:
    """Un token por (línea, signo); si el ATF repite un signo en la línea, se suman sus cuentas."""
    out = []
    for i, e in enumerate(entries):
        c: Counter = Counter()
        for n in e.numerals:
            c[str(n["sign"])] += int(n["count"])
        out.extend({"line": i, "sign": s, "count": c[s]} for s in sorted(c))
    return out


def skeleton(entries) -> list[dict[str, Any]]:
    """Lo que ve el lector: posición y signos acompañantes; tipos de numeral SIN cuentas ni roles."""
    return [
        {
            "index": i,
            "cara": {"obverse": "anverso", "reverse": "reverso"}.get(e.surface, e.surface),
            "columna": e.column,
            "linea": e.line_id,
            "signos_acompanantes": " ".join(e.signs) or "(ninguno)",
            "numerales_a_contar": sorted({str(n["sign"]) for n in e.numerals}),
        }
        for i, e in enumerate(entries)
    ]


# --------------------------------------------------------------------------- fotos


class PhotoCheckError(RuntimeError):
    pass


def http_has_photo(p: str, retries: int = 4) -> bool:
    """True si 200, False si 404; cualquier otra cosa se reintenta y, si persiste, aborta."""
    last = None
    for k in range(retries):
        req = urllib.request.Request(PHOTO_URL.format(p=p), method="HEAD", headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                if r.status == 200:
                    return True
                last = f"HTTP {r.status}"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return False
            last = f"HTTP {e.code}"
        except Exception as e:  # red, timeout, TLS
            last = repr(e)
        time.sleep(2 * (k + 1))
    raise PhotoCheckError(f"{p}: no se pudo comprobar la foto ({last})")


def fetch_anonymized(p: str, dest: Path) -> dict[str, Any]:
    from PIL import Image

    req = urllib.request.Request(PHOTO_URL.format(p=p), headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read()
    im = Image.open(io.BytesIO(raw))
    im.load()
    mode = "L" if im.mode in ("L", "1", "I;16") else "RGB"
    clean = Image.new(mode, im.size)
    clean.putdata(list(im.convert(mode).getdata()))  # solo píxeles: descarta EXIF/XMP/IPTC/ICC
    clean.save(dest, format="PNG", optimize=True)
    return {"sha256_original": hashlib.sha256(raw).hexdigest(), "size": list(im.size)}


# --------------------------------------------------------------------------- selección


def _exact_candidates(exact_rows, tm, excluded, seen):
    cands = [
        r
        for r in exact_rows
        if r.get("damage_tier") == "A"
        and not r.get("uses_provisional", False)
        and r.get("is_nontrivial", False)
        and r.get("structure") in ("L1", "L1c", "L2", "L2g", "L3")
        and r.get("p_number") in tm
        and r["p_number"] not in excluded
        and r["p_number"] not in seen
        and Fraction(str(r.get("reverse_sum", "0"))) >= MIN_TOTAL_UNITS
    ]
    cands.sort(key=lambda r: r["p_number"])
    random.Random(SEED).shuffle(cands)
    return cands


def select(tablets, errata_rows, exact_rows, has_photo, intracase_rows=()) -> dict[str, list[dict[str, Any]]]:
    tm = {t.p_number: t for t in tablets}
    excluded = previously_inspected()
    rows = [
        r
        for r in errata_rows
        if r.get("damage_tier") == "A"
        and str(r.get("uses_provisional", "")).lower() in ("false", "0", "")
        and r.get("error_category") in VALID_CATEGORIES
        and r.get("p_number") in tm
    ]
    rows.sort(key=lambda r: (_p08.CAT_PRIORITY.get(r["error_category"], 9), abs(float(Fraction(r["diff"]))), r["p_number"]))

    fresh, prior, dropped = [], [], []
    seen: set[str] = set()
    for row in rows:
        p = row["p_number"]
        if p in seen:
            continue
        rec = _p08.build_record(tm[p], row)
        if rec is None or not _p08b.is_real_equation(rec):
            continue
        seen.add(p)
        if not has_photo(p):
            dropped.append({"p_number": p, "motivo": "sin_foto (404)"})
            continue
        case = None
        if row["structure"] == "intra_case":
            case = {"surface": rec["lines"][0]["surface"], "column": rec["lines"][0]["column"], "case_id": row["case_id"]}
        entries, _, check = entries_and_check(tm[p], row["structure"], row["primary_system"], case)
        assert [e.line_id for e in entries] == [ln["line_id"] for ln in rec["lines"]], f"líneas distintas en {p}"
        assert not check(entries), f"{p} figura como discrepancia pero su ecuación cierra"
        if row["structure"] != "intra_case" and closes_raw_l2g(tm[p]):
            dropped.append({"p_number": p, "motivo": "cierra_en_lectura_alternativa (L2g sin colapso, D20)"})
            continue
        item = {
            "p_number": p,
            "system": row["primary_system"],
            "structure": row["structure"],
            "case": case,
            "omit": None,
            "error_category": row["error_category"],
            "diff_atf": row["diff"],
            "predicted_loci": [
                {k: d[k] for k in ("entry_index", "kind", "sign", "atf_count", "predicted_clay_count")} for d in rec["predicted_loci"]
            ],
        }
        (prior if p in excluded else fresh).append({**item, "arm": "discrepancia_previa" if p in excluded else "discrepancia_fresca"})

    controls, sham = [], []
    for r in _exact_candidates(exact_rows, tm, excluded, seen):
        if len(controls) >= N_CONTROL:
            break
        p = r["p_number"]
        if not has_photo(p):
            dropped.append({"p_number": p, "motivo": "exacta_sin_foto (404)"})
            continue
        entries, _, check = entries_and_check(tm[p], r["structure"], r["primary_system"], None)
        if not check(entries):
            dropped.append({"p_number": p, "motivo": "exacta_no_cierra_en_reconstruccion"})
            continue
        seen.add(p)
        controls.append({"p_number": p, "system": r["primary_system"], "structure": r["structure"], "case": None,
                         "predicted_loci": [], "omit": None, "arm": "control"})

    # SHAM: se oculta una línea (o partida) que vale 1–2 unidades base, de modo que la ecuación reducida
    # queda descuadrada por 1–2 unidades, el tamaño típico de las discrepancias reales. Un lector que
    # "empuja" una cuenta dudosa ±1 para que cierre la cerraría.
    def small_line(entries_, table, start: int) -> int | None:
        vals = [(_p08._eval_with_table(e.numerals, table), i) for i, e in enumerate(entries_) if i >= start]
        ok = [(v, i) for v, i in vals if v is not None and 0 < v <= SHAM_MAX_GAP]
        return min(ok)[1] if ok else None

    for r in _exact_candidates(exact_rows, tm, excluded, seen):
        if sum(1 for s in sham if s["structure"] != "intra_case") >= N_SHAM_TABLET:
            break
        p = r["p_number"]
        table = METROLOGY_SYSTEMS[r["primary_system"]]
        obv_lines = [e for e in tm[p].obverse_entries if e.numerals]
        if r["structure"] != "L1" or len(obv_lines) < 2:
            continue
        omit = small_line(obv_lines, table, 0)
        if omit is None or not has_photo(p):
            continue
        red, _, red_check = entries_and_check(tm[p], "L1", r["primary_system"], None, omit=omit)
        if red_check(red):
            continue
        seen.add(p)
        sham.append({"p_number": p, "system": r["primary_system"], "structure": "L1", "case": None, "predicted_loci": [], "omit": omit, "arm": "sham"})

    cases = [
        r for r in intracase_rows
        if r.get("damage_tier") == "A" and not r.get("uses_provisional", False) and r.get("is_nontrivial", False)
        and int(r.get("n_leaves", 0)) >= 2 and r.get("p_number") in tm and r["p_number"] not in excluded and r["p_number"] not in seen
    ]
    cases.sort(key=lambda r: r["case_key"])
    random.Random(SEED + 2).shuffle(cases)
    for r in cases:
        if sum(1 for s in sham if s["structure"] == "intra_case") >= N_SHAM_CASE:
            break
        p = r["p_number"]
        if p in seen:
            continue
        case = {"surface": r["surface"], "column": r["column"], "case_id": r["case_id"]}
        entries, _, check = entries_and_check(tm[p], "intra_case", r["primary_system"], case)
        if not check(entries):
            continue
        omit = small_line(entries, METROLOGY_SYSTEMS[r["primary_system"]], 1)
        if omit is None or not has_photo(p):
            continue
        red, _, red_check = entries_and_check(tm[p], "intra_case", r["primary_system"], case, omit=omit)
        if red_check(red):
            continue
        seen.add(p)
        sham.append({"p_number": p, "system": r["primary_system"], "structure": "intra_case", "case": case, "predicted_loci": [], "omit": omit, "arm": "sham"})
    return {"discrepancia_fresca": fresh, "discrepancia_previa": prior, "control": controls, "sham": sham, "descartadas": dropped}


ARMS = ("discrepancia_fresca", "discrepancia_previa", "control", "sham")


def build_truth(selection, tm, salt: str) -> dict[str, Any]:
    def code(p: str) -> str:
        return "T" + hashlib.sha256((salt + p).encode()).hexdigest()[:6].upper()

    tablets = []
    for arm in ARMS:
        for item in selection[arm]:
            entries, roles, _ = entries_and_check(tm[item["p_number"]], item["structure"], item["system"], item["case"], item["omit"])
            tablets.append({**item, "code": code(item["p_number"]), "lines": skeleton(entries), "roles": roles, "atf_tokens": tokens_of(entries)})
    codes = [x["code"] for x in tablets]
    assert len(set(codes)) == len(codes), "colisión de códigos"
    return {"protocol": "P08c_v2_3", "seed": SEED, "salt": salt, "tablets": tablets}


# --------------------------------------------------------------------------- integridad


def verify_lock() -> None:
    from src.verify import match_eol

    lock = json.loads((ROOT / "protocolos" / "SHA256SUMS_v2_3.json").read_text(encoding="utf-8"))
    proto_path = ROOT / "protocolos" / "protocolos_v2_3.json"
    assert match_eol(proto_path.read_bytes(), lock["sha256"]), "v2.3 no congelado"
    proto = json.loads(proto_path.read_text(encoding="utf-8"))
    bad = []
    for f, h in proto["code_sha256"].items():
        p = ROOT / f
        if p.is_dir():
            ok = dir_sha256(p) == h
        else:
            ok = p.exists() and bool(match_eol(p.read_bytes(), h))
        if not ok:
            bad.append(f)
    assert not bad, f"archivos sellados de v2.3 cambiaron tras el congelamiento: {bad}"
    parsed = ROOT / "outputs" / "parsed_tablets.json"
    assert sha256_file(parsed) == proto["inputs_sha256"]["outputs/parsed_tablets.json"], "parsed_tablets.json no es el sellado"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_sha256(d: Path) -> str:
    from src.verify import dir_sha256 as _impl  # una sola implementación (normaliza finales de línea)

    return _impl(d)


# --------------------------------------------------------------------------- CLI


def selftest() -> None:
    assert "P387744" in previously_inspected() and "P006250" in previously_inspected()
    assert "P004248" not in previously_inspected()
    from src.atf_parser import CaseEntry

    e1 = CaseEntry(surface="obverse", column="1", line_id="1", raw_text="3(N14) 2(N01) 1(N14) , SZE",
                   numerals=[{"sign": "N14", "count": 3}, {"sign": "N01", "count": 2}, {"sign": "N14", "count": 1}], signs=["SZE"])
    sk = skeleton([e1])
    assert sk[0]["numerales_a_contar"] == ["N01", "N14"] and '"count"' not in json.dumps(sk)
    assert tokens_of([e1]) == [{"line": 0, "sign": "N01", "count": 2}, {"line": 0, "sign": "N14", "count": 4}]
    print("p08c_preparar selftest OK: exclusiones, esqueleto sin cuentas, tokens agregados")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--out-dir", type=Path, help="carpeta FUERA del repositorio")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if not a.run:
        ap.print_help()
        return
    verify_lock()
    out = a.out_dir.resolve()
    assert ROOT not in out.parents and out != ROOT, "--out-dir debe estar fuera del repositorio"
    assert not (out / "sellado").exists(), "ya hay una preparación en esa carpeta: una sola preparación por protocolo"
    assert not (HERE / "verdad_sellada.sha256").exists(), "ya existe un hash sellado: una sola preparación por protocolo"
    # Los resultados de P01c que se usan deben estar versionados y sin modificar.
    import subprocess

    dirty = subprocess.run(["git", "status", "--porcelain", "--", str(P01C_DIR)], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    tracked = subprocess.run(["git", "ls-files", "--", str(P01C_DIR)], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    assert tracked and not dirty, "analisis/12_p01c debe estar versionado y sin cambios antes de preparar P08c"
    p01c_hashes = {f.name: sha256_file(f) for f in sorted(P01C_DIR.iterdir()) if f.is_file()}
    with (HERE / "ejecuciones.log").open("a", encoding="utf-8") as fh:  # solo se añade, nunca se reescribe
        fh.write(json.dumps({"evento": "preparar_inicio", "utc": datetime.now(timezone.utc).isoformat(), "out_dir": out.name}) + "\n")
    for sub in ("imagenes", "paquetes", "sellado"):
        (out / sub).mkdir(parents=True, exist_ok=True)

    from run_pipeline import _load_parsed_tablets

    tablets = _load_parsed_tablets()
    tm = {t.p_number: t for t in tablets}
    with (P01C_DIR / "errata_cdli.csv").open(encoding="utf-8", newline="") as fh:
        errata = list(csv.DictReader(fh))
    audit = json.loads((P01C_DIR / "arithmetic_audit.json").read_text(encoding="utf-8"))
    photo_log: dict[str, bool] = {}

    def has_photo(p: str) -> bool:
        if p not in photo_log:
            photo_log[p] = http_has_photo(p)
            time.sleep(0.2)
        return photo_log[p]

    started = datetime.now(timezone.utc).isoformat()
    with v23_structures():
        selection = select(tablets, errata, audit.get("exact_records", []), has_photo, audit.get("intracase_exact_records", []))
        truth = build_truth(selection, tm, secrets.token_hex(16))
    for x in truth["tablets"]:
        x["foto"] = fetch_anonymized(x["p_number"], out / "imagenes" / f"{x['code']}.png")
        (out / "paquetes" / f"{x['code']}.json").write_text(
            json.dumps({"code": x["code"], "lineas": x["lines"]}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
        time.sleep(0.3)
    truth["descartadas"] = selection["descartadas"]
    sealed = out / "sellado" / "verdad_sellada.json"
    sealed.write_text(json.dumps(truth, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    digest = sha256_file(sealed)
    (HERE / "verdad_sellada.sha256").write_text(f"{digest}  verdad_sellada.json\n", encoding="utf-8")
    public = {
        "protocol": "P08c_v2_3",
        "nota": "Qué tablillas participan y en qué brazo. La correspondencia con los códigos anónimos está en verdad_sellada.json, sellado por hash y revelado tras las lecturas.",
        **{arm: sorted(x["p_number"] for x in selection[arm]) for arm in ARMS},
        "descartadas": selection["descartadas"],
    }
    (HERE / "seleccion_publica.json").write_text(json.dumps(public, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (HERE / "preparacion_log.json").write_text(
        json.dumps({"inicio_utc": started, "fin_utc": datetime.now(timezone.utc).isoformat(), "comprobaciones_de_foto": photo_log,
                    "n_por_brazo": {arm: len(selection[arm]) for arm in ARMS}, "verdad_sellada_sha256": digest,
                    "p01c_sha256": p01c_hashes, "sal_sha256": hashlib.sha256(truth["salt"].encode()).hexdigest()},
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with (HERE / "ejecuciones.log").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"evento": "preparar_fin", "utc": datetime.now(timezone.utc).isoformat(), "verdad_sellada_sha256": digest,
                             "sal_sha256": hashlib.sha256(truth["salt"].encode()).hexdigest()}) + "\n")
    print(json.dumps(public["descartadas"], ensure_ascii=False))
    print({arm: len(selection[arm]) for arm in ARMS}, "sha256", digest)


if __name__ == "__main__":
    main()
