"""P08c (v2.3): preparación del experimento confirmatorio de lectura ciega.

Sustituye a P08b (v2.2), que nunca se ejecutó porque su manifiesto "ciego" incluía el P-number y la URL
de CDLI de cada tablilla (D15), incluía una tablilla sin foto (D16) y 11 tablillas ya inspeccionadas
visualmente en rondas anteriores (D16), y sus controles no traían las líneas de la ecuación (D17).

Qué hace (todo determinista salvo la sal de anonimización, que es secreta hasta la revelación):

0. Usa la auditoría corregida P01c (`analisis/12_p01c/`, con la estructura L2g): las tablillas que P01 v2.0
   llamaba discrepancia pero cierran en L2g ya no son discrepancias y no entran (D18).
1. Brazo DISCREPANCIA: aplica la regla de selección de P08b (Nivel A, sin signos provisionales, categorías
   off_by_one_wedge / small_unit_error / missing_or_extra_entry / carry_or_base_error, ecuación real,
   orden por prioridad de categoría, |Δ| y P-number) a TODA la población, sin tope de 20.
   - `fresca`: nunca inspeccionada visualmente (ni Ronda 4 ni piloto P08 ni Ronda 5c) y con foto.
   - `previa`: ya inspeccionada; entra solo al análisis secundario de replicación.
2. Brazo CONTROL: 20 tablillas que cierran exactas (Nivel A, sin provisionales, no triviales, total ≥ 5,
   estructura de tablilla completa), frescas y con foto, por barajado con semilla fija.
3. Descarga la foto oficial (`https://cdli.earth/dl/photo/<P>.jpg`) FUERA del repositorio, re-codifica
   solo los píxeles (sin EXIF/XMP/IPTC) y la renombra con un código derivado de una sal secreta.
4. Escribe, fuera del repositorio: paquetes de lectura por lector (imagen + esqueleto de líneas sin
   cuentas) y `verdad_sellada.json` (sal, correspondencia código→P-number, brazo y tokens ATF).
   Dentro del repositorio solo escribe `verdad_sellada.sha256` y `seleccion_publica.json` (qué
   P-numbers participan y en qué brazo, sin correspondencia con los códigos).

Uso:
  python analisis/11_p08c_confirmatorio/p08c_preparar.py --selftest
  python analisis/11_p08c_confirmatorio/p08c_preparar.py --run --out-dir <carpeta fuera del repo>
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import random
import secrets
import sys
import time
import urllib.request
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

from src.metrology import METROLOGY_SYSTEMS  # noqa: E402
from src import p01c  # noqa: E402

P01C_DIR = ROOT / "analisis" / "12_p01c"


@__import__("contextlib").contextmanager
def v23_structures():
    """Estructuras P01c (con L2g) también dentro del módulo del piloto, que importó la función por nombre."""
    old = _p08._check_tablet_structures
    _p08._check_tablet_structures = p01c.check_structures_v23
    try:
        with p01c.structures_v23():
            yield
    finally:
        _p08._check_tablet_structures = old

SEED = 20261211
N_CONTROL = 20
BATCH_SIZE = 12
READERS = ("A", "B")
MIN_TOTAL_UNITS = Fraction(5)
PHOTO_URL = "https://cdli.earth/dl/photo/{p}.jpg"
USER_AGENT = "proto-cuneiforme-research/2.3"

# Tablillas inspeccionadas visualmente antes de v2.3 (cualquier ronda, ciega o no).
RONDA4_TRIAJE_VISUAL = frozenset(
    "P003531 P003587 P005476 P006198 P006250 P006279 P006395 P006429 P231788 P257531 P325217 P325487".split()
)
# El orquestador vio una miniatura (270×900) de esta foto para comprobar que las fotos de CDLI no llevan
# etiquetas impresas, antes del congelamiento y sin contar numerales. Se declara; no se excluye.
ORQUESTADOR_VIO_MINIATURA = frozenset({"P004248"})


def previously_inspected() -> frozenset[str]:
    pilot = {
        p.stem.split("_")[0]
        for p in (ROOT / "analisis" / "04_prediccion_ciega").glob("lectura*/*.json")
    }
    return frozenset(RONDA4_TRIAJE_VISUAL | pilot)


# --------------------------------------------------------------------------- ecuaciones


def entries_and_check(t, structure: str, system: str, case: dict | None):
    """Reconstruye las líneas de la ecuación y su función de cierre a partir de la tablilla parseada."""
    table = METROLOGY_SYSTEMS[system]
    if structure == "intra_case":
        grp = [
            (h, lv)
            for h, lv in _p08.extract_subcase_groups(t.entries)
            if h.surface == case["surface"] and h.column == case["column"] and h.case_id == case["case_id"]
        ]
        header, leaves = grp[0]
        entries = [header, *leaves]
        roles = ["total_de_caso"] + ["partida"] * len(leaves)
        return entries, roles, (lambda m: _p08.closes_case(m[0], m[1:], table))
    obv = [e for e in t.obverse_entries if e.numerals]
    rev = [e for e in t.reverse_entries if e.numerals]
    no = len(obv)
    return obv + rev, ["anverso"] * no + ["reverso"] * len(rev), (lambda m: p01c.closes_tablet_v23(m[:no], m[no:], table))


def tokens_of(entries) -> list[dict[str, Any]]:
    out = []
    for i, e in enumerate(entries):
        for n in e.numerals:
            out.append({"line": i, "sign": str(n["sign"]), "count": int(n["count"])})
    return out


def skeleton(entries, roles) -> list[dict[str, Any]]:
    """Lo que ve el lector: posición y signos acompañantes; tipos de numeral SIN cuentas."""
    lines = []
    for i, e in enumerate(entries):
        lines.append(
            {
                "index": i,
                "cara": {"obverse": "anverso", "reverse": "reverso"}.get(e.surface, e.surface),
                "columna": e.column,
                "linea": e.line_id,
                "signos_acompanantes": " ".join(e.signs) or "(ninguno)",
                "numerales_a_contar": sorted({str(n["sign"]) for n in e.numerals}),
            }
        )
    return lines


# --------------------------------------------------------------------------- selección


def select(tablets, errata_rows, exact_rows, has_photo) -> dict[str, list[dict[str, Any]]]:
    tm = {t.p_number: t for t in tablets}
    excluded = previously_inspected()
    valid = {"off_by_one_wedge", "small_unit_error", "missing_or_extra_entry", "carry_or_base_error"}
    rows = [
        r
        for r in errata_rows
        if r.get("damage_tier") == "A"
        and str(r.get("uses_provisional", "")).lower() in ("false", "0", "")
        and r.get("error_category") in valid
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
            dropped.append({"p_number": p, "motivo": "sin_foto"})
            continue
        case = None
        if row["structure"] == "intra_case":
            case = {"surface": rec["lines"][0]["surface"], "column": rec["lines"][0]["column"], "case_id": row["case_id"]}
        item = {
            "p_number": p,
            "designation": tm[p].designation,
            "period": tm[p].period,
            "provenience": tm[p].provenience,
            "system": row["primary_system"],
            "structure": row["structure"],
            "case": case,
            "error_category": row["error_category"],
            "diff_atf": row["diff"],
            "predicted_loci": [
                {k: d[k] for k in ("entry_index", "kind", "sign", "atf_count", "predicted_clay_count")}
                for d in rec["predicted_loci"]
            ],
        }
        (prior if p in excluded else fresh).append({**item, "arm": "discrepancia_previa" if p in excluded else "discrepancia_fresca"})

    cands = [
        r
        for r in exact_rows
        if r.get("damage_tier") == "A"
        and not r.get("uses_provisional", False)
        and r.get("is_nontrivial", False)
        and r.get("structure") in ("L1", "L1c", "L2", "L3")
        and r.get("p_number") in tm
        and r["p_number"] not in excluded
        and r["p_number"] not in seen
        and Fraction(str(r.get("reverse_sum", "0"))) >= MIN_TOTAL_UNITS
    ]
    cands.sort(key=lambda r: r["p_number"])
    random.Random(SEED).shuffle(cands)
    controls = []
    for r in cands:
        if len(controls) >= N_CONTROL:
            break
        p = r["p_number"]
        if not has_photo(p):
            dropped.append({"p_number": p, "motivo": "control_sin_foto"})
            continue
        entries, _, check = entries_and_check(tm[p], r["structure"], r["primary_system"], None)
        if not check(entries):  # la estructura de tablilla completa debe cerrar con el ATF
            dropped.append({"p_number": p, "motivo": "control_no_cierra_en_reconstruccion"})
            continue
        controls.append(
            {
                "p_number": p,
                "designation": tm[p].designation,
                "period": tm[p].period,
                "provenience": tm[p].provenience,
                "system": r["primary_system"],
                "structure": r["structure"],
                "case": None,
                "arm": "control",
            }
        )
    return {"discrepancia_fresca": fresh, "discrepancia_previa": prior, "control": controls, "descartadas": dropped}


# --------------------------------------------------------------------------- fotos


def http_has_photo(p: str) -> bool:
    req = urllib.request.Request(PHOTO_URL.format(p=p), method="HEAD", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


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
    return {"bytes_original": len(raw), "sha256_original": hashlib.sha256(raw).hexdigest(), "size": list(im.size)}


# --------------------------------------------------------------------------- empaquetado


def build_packets(selection, tm, salt: str) -> tuple[dict, dict]:
    """Devuelve (verdad_sellada, paquetes por lector)."""
    def code(p: str) -> str:
        return "T" + hashlib.sha256((salt + p).encode()).hexdigest()[:6].upper()

    truth = []
    for arm in ("discrepancia_fresca", "discrepancia_previa", "control"):
        for item in selection[arm]:
            t = tm[item["p_number"]]
            entries, roles, _ = entries_and_check(t, item["structure"], item["system"], item["case"])
            truth.append({**item, "code": code(item["p_number"]), "lines": skeleton(entries, roles), "roles": roles, "atf_tokens": tokens_of(entries)})
    codes = [x["code"] for x in truth]
    assert len(set(codes)) == len(codes), "colisión de códigos"
    packets: dict[str, list[list[dict]]] = {}
    for r in READERS:
        order = sorted(truth, key=lambda x: hashlib.sha256((salt + r + x["code"]).encode()).hexdigest())
        items = [{"code": x["code"], "imagen": f"{x['code']}.png", "lineas": x["lines"]} for x in order]
        packets[r] = [items[i : i + BATCH_SIZE] for i in range(0, len(items), BATCH_SIZE)]
    return {"protocol": "P08c_v2_3", "seed": SEED, "salt": salt, "tablets": truth}, packets


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_lock() -> None:
    from src.verify import match_eol

    lock = json.loads((ROOT / "protocolos" / "SHA256SUMS_v2_3.json").read_text(encoding="utf-8"))
    proto_path = ROOT / "protocolos" / "protocolos_v2_3.json"
    assert match_eol(proto_path.read_bytes(), lock["sha256"]), "v2.3 no congelado"
    proto = json.loads(proto_path.read_text(encoding="utf-8"))
    bad = [f for f, h in proto["code_sha256"].items() if not match_eol((ROOT / f).read_bytes(), h)]
    assert not bad, f"código v2.3 cambió tras el congelamiento: {bad}"


# --------------------------------------------------------------------------- CLI


def selftest() -> None:
    assert "P387744" in previously_inspected() and "P006250" in previously_inspected()
    assert "P004248" not in previously_inspected()
    from src.atf_parser import CaseEntry

    e1 = CaseEntry(surface="obverse", column="1", line_id="1", raw_text="3(N14) 2(N01) , SZE",
                   numerals=[{"sign": "N14", "count": 3}, {"sign": "N01", "count": 2}], signs=["SZE"])
    sk = skeleton([e1], ["anverso"])
    assert sk[0]["numerales_a_contar"] == ["N01", "N14"] and "3" not in json.dumps(sk[0]["numerales_a_contar"])
    assert "count" not in json.dumps(sk)
    print("p08c_preparar selftest OK: exclusiones, esqueleto sin cuentas")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--out-dir", type=Path, help="carpeta FUERA del repositorio para fotos, paquetes y verdad sellada")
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
    (out / "imagenes").mkdir(parents=True, exist_ok=True)

    from run_pipeline import _load_parsed_tablets

    tablets = _load_parsed_tablets()
    tm = {t.p_number: t for t in tablets}
    with (P01C_DIR / "errata_cdli.csv").open(encoding="utf-8", newline="") as fh:
        errata = list(csv.DictReader(fh))
    audit = json.loads((P01C_DIR / "arithmetic_audit.json").read_text(encoding="utf-8"))
    photo_cache: dict[str, bool] = {}

    def has_photo(p: str) -> bool:
        if p not in photo_cache:
            photo_cache[p] = http_has_photo(p)
            time.sleep(0.2)
        return photo_cache[p]

    with v23_structures():
        selection = select(tablets, errata, audit.get("exact_records", []), has_photo)
    salt = secrets.token_hex(16)
    truth, packets = build_packets(selection, tm, salt)
    for x in truth["tablets"]:
        x["foto"] = fetch_anonymized(x["p_number"], out / "imagenes" / f"{x['code']}.png")
        time.sleep(0.3)
    for r, batches in packets.items():
        for i, b in enumerate(batches, start=1):
            (out / f"lote_{r}{i}.json").write_text(json.dumps(b, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    truth["descartadas"] = selection["descartadas"]
    sealed = out / "verdad_sellada.json"
    sealed.write_text(json.dumps(truth, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    digest = sha256_file(sealed)
    (HERE / "verdad_sellada.sha256").write_text(f"{digest}  verdad_sellada.json\n", encoding="utf-8")
    public = {
        "protocol": "P08c_v2_3",
        "nota": "Qué tablillas participan y en qué brazo. La correspondencia con los códigos anónimos está en verdad_sellada.json, sellado por hash y revelado tras las lecturas.",
        **{arm: sorted(x["p_number"] for x in selection[arm]) for arm in ("discrepancia_fresca", "discrepancia_previa", "control")},
        "descartadas": selection["descartadas"],
        "lotes": {r: [len(b) for b in bs] for r, bs in packets.items()},
    }
    (HERE / "seleccion_publica.json").write_text(json.dumps(public, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in public.items() if k != "nota"}, ensure_ascii=False))
    print("verdad_sellada.json sha256:", digest)


if __name__ == "__main__":
    main()
