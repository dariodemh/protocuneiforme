"""P08c (v2.3): ejecución de los dos lectores ciegos, aislados y sin herramientas.

Cada lectura es UNA invocación nueva de Claude Code en modo `-p`, en una carpeta vacía fuera del
repositorio, con:
  --setting-sources ""        sin configuración de usuario, proyecto ni local (sin CLAUDE.md, hooks, permisos)
  --tools ""                  sin herramientas (solo StructuredOutput, que impone el esquema JSON)
  --strict-mcp-config         sin servidores MCP
  --system-prompt <instrucciones congeladas>
  --json-schema <ESQUEMA>     salida JSON válida por construcción
  --no-session-persistence
Las imágenes van dentro del mensaje (stream-json): una vista general reducida, recortes deterministas a
resolución nativa y el dibujo de referencia de cada código a contar. El lector no puede abrir archivos,
navegar por internet ni ver el repositorio. La prueba de ello está en cada transcripción: el evento `init`
registra `tools: []` y `mcp_servers: []` (lo comprueba p08c_evaluar.isolation_audit).

Lectores: A = claude-opus-5-5, B = claude-sonnet-5-5.

Política de ejecución (pre-registrada):
- Una lectura por (lector, tablilla). Una lectura con salida válida no se repite jamás.
- Solo se reintenta un fallo de infraestructura (código de salida ≠ 0, sin evento `result`, `is_error`, o
  sin `structured_output`), hasta 3 intentos en total. Todos los intentos quedan en `intentos.jsonl`.
- Si tras 3 intentos no hay lectura, la tablilla queda no evaluable para ese lector.
- Se guarda la transcripción de TODOS los intentos (`transcripciones/<lector>/<código>.intento<k>.jsonl`),
  válidos o no, y todas se auditan.
- Pase de etiquetas (`--etiquetas`): un tercer modelo (Sonnet, aislado igual) dice si la foto lleva
  escritura moderna (números de excavación o de museo, etiquetas). No cuenta numerales. Sirve para un
  análisis de sensibilidad que excluye esas fotos.
- Control de memoria (`--memoria`): el lector A recibe solo el esqueleto, sin foto, y debe adivinar las
  cuentas. Si "acierta" el ATF mucho más que el azar, los lectores podrían estar recordando ediciones.

Uso:
  python analisis/11_p08c_confirmatorio/p08c_lectores.py --selftest
  python analisis/11_p08c_confirmatorio/p08c_lectores.py --run --out-dir <carpeta de p08c_preparar> [--workers 3]
  python analisis/11_p08c_confirmatorio/p08c_lectores.py --etiquetas --out-dir <…>
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import random
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
GLYPHS = HERE / "clave_signos"
READERS = {"A": "claude-opus-5-5", "B": "claude-sonnet-5-5"}
LABEL_MODEL = "claude-sonnet-5-5"
MAX_ATTEMPTS = 3
OVERVIEW_MAX = 1500
TILE = 1000
OVERLAP = 150
MAX_TILES = 12
TIMEOUT_S = 1800
BASE_GLYPHS = ("N01", "N14", "N34", "N45", "N48", "N50")  # siempre se envían, para poder informar extras


def _metrological_signs() -> list[str]:
    sys.path.insert(0, str(ROOT))
    from src.metrology import METROLOGY_SYSTEMS

    return sorted(set().union(*(METROLOGY_SYSTEMS[k] for k in ("S", "SE", "B", "GAN2", "S'"))))


SIGNS = _metrological_signs()

CONF = {"type": "string", "enum": ["alta", "media", "baja", "ilegible"]}
READING = {
    "type": "object",
    "properties": {"sign": {"type": "string", "enum": SIGNS}, "count": {"type": "integer", "minimum": 0}, "confianza": CONF},
    "required": ["sign", "count", "confianza"],
    "additionalProperties": False,
}
SCHEMA = {
    "type": "object",
    "properties": {
        "lineas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "localizada": {"type": "boolean"},
                    "como_se_identifico": {"type": "string"},
                    "lecturas": {"type": "array", "items": READING},
                    "otros_numerales": {"type": "array", "items": READING},
                    "nota": {"type": "string"},
                },
                "required": ["index", "localizada", "como_se_identifico", "lecturas", "otros_numerales", "nota"],
                "additionalProperties": False,
            },
        },
        "comentario_general": {"type": "string"},
    },
    "required": ["lineas", "comentario_general"],
    "additionalProperties": False,
}
def schema_for(codes: list[str]) -> dict:
    """Esquema con el enum de signos ampliado con las variantes literales del esqueleto (p. ej. N39~t)."""
    sch = json.loads(json.dumps(SCHEMA))
    enum = sorted(set(SIGNS) | set(codes))
    for key in ("lecturas", "otros_numerales"):
        sch["properties"]["lineas"]["items"]["properties"][key]["items"]["properties"]["sign"]["enum"] = enum
    return sch


LABEL_SCHEMA = {
    "type": "object",
    "properties": {"hay_escritura_moderna": {"type": "boolean"}, "transcripcion": {"type": "string"}},
    "required": ["hay_escritura_moderna", "transcripcion"],
    "additionalProperties": False,
}
LABEL_PROMPT = (
    "Mira esta fotografía de un objeto de arcilla. ¿Se ve en ella alguna escritura MODERNA: números arábigos, "
    "letras latinas, etiquetas, rótulos, números de inventario o de excavación escritos con tinta, o una escala "
    "con texto? No describas ni cuentes las marcas antiguas impresas en la arcilla. Responde solo con el JSON."
)
_lock = threading.Lock()


def instructions() -> str:
    text = (HERE / "instrucciones_lector.md").read_text(encoding="utf-8")
    return text.split("\n---\n", 1)[1].strip()


# --------------------------------------------------------------------------- imágenes


def _jpeg_b64(im, quality: int = 90) -> tuple[str, str]:
    buf = io.BytesIO()
    im.convert("L" if im.mode in ("L", "1") else "RGB").save(buf, format="JPEG", quality=quality)
    raw = buf.getvalue()
    return base64.b64encode(raw).decode(), hashlib.sha256(raw).hexdigest()


def tile_boxes(w: int, h: int) -> tuple[float, list[tuple[int, int, int, int]]]:
    """Recortes TILE×TILE con solape OVERLAP; si saldrían más de MAX_TILES, se reduce la escala."""
    scale = 1.0
    while True:
        sw, sh = max(1, round(w * scale)), max(1, round(h * scale))
        step = TILE - OVERLAP
        nx = 1 if sw <= TILE else math.ceil((sw - OVERLAP) / step)
        ny = 1 if sh <= TILE else math.ceil((sh - OVERLAP) / step)
        if nx * ny <= MAX_TILES:
            break
        scale *= 0.9
    boxes = []
    for j in range(ny):
        for i in range(nx):
            x0 = 0 if nx == 1 else min(i * step, sw - TILE)
            y0 = 0 if ny == 1 else min(j * step, sh - TILE)
            boxes.append((x0, y0, min(sw, x0 + TILE), min(sh, y0 + TILE)))
    return scale, boxes


def build_message(packet: dict, image_path: Path) -> tuple[dict, dict]:
    """Mensaje stream-json del usuario y su manifiesto (sin base64, con el SHA-256 de cada imagen)."""
    from PIL import Image

    im = Image.open(image_path)
    im.load()
    w, h = im.size
    content: list[dict] = []
    manifest: list[dict] = []

    def text(t: str) -> None:
        content.append({"type": "text", "text": t})
        manifest.append({"type": "text", "text": t})

    def image(img, label: str, quality: int = 90) -> None:
        data, digest = _jpeg_b64(img, quality)
        content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": data}})
        manifest.append({"type": "image", "label": label, "sha256": digest, "size": list(img.size)})

    text(f"Tablilla {packet['code']}. Esqueleto de las líneas que debes leer:\n" + json.dumps(packet["lineas"], ensure_ascii=False, indent=1))
    ov = im.copy()
    ov.thumbnail((OVERVIEW_MAX, OVERVIEW_MAX))
    text(f"Vista general (reducida de {w}×{h} a {ov.size[0]}×{ov.size[1]} píxeles):")
    image(ov, "vista_general")
    scale, boxes = tile_boxes(w, h)
    base = im if scale == 1.0 else im.resize((round(w * scale), round(h * scale)))
    for k, (x0, y0, x1, y1) in enumerate(boxes, start=1):
        note = "" if scale == 1.0 else f" (imagen escalada ×{scale:.2f})"
        text(f"Recorte {k} de {len(boxes)}: x {x0}–{x1}, y {y0}–{y1} de la imagen de {base.size[0]}×{base.size[1]}{note}.")
        image(base.crop((x0, y0, x1, y1)), f"recorte_{k}", quality=92)
    listed = sorted({c for ln in packet["lineas"] for c in ln["numerales_a_contar"]})
    codes = listed + [c for c in BASE_GLYPHS if c not in listed]
    text("Dibujos de referencia de los códigos que debes contar y de los numerales más comunes (no están a escala):")
    for c in codes:
        g = GLYPHS / f"{c}.jpg"
        if g.exists():
            text(f"{c}:")
            image(Image.open(g), f"glifo_{c}")
        else:
            text(f"{c}: (sin dibujo de referencia disponible)")
    text("Responde con el JSON del esquema: una entrada en `lineas` por cada línea del esqueleto, con su mismo `index`.")
    return {"type": "user", "message": {"role": "user", "content": content}}, {"partes": manifest}


# --------------------------------------------------------------------------- ejecución


def claude_cmd(model: str, system_prompt: str, schema: dict) -> list[str]:
    return [
        "claude", "-p",
        "--setting-sources", "",
        "--tools", "",
        "--strict-mcp-config",
        "--no-session-persistence",
        "--model", model,
        "--system-prompt", system_prompt,
        "--json-schema", json.dumps(schema, ensure_ascii=False),
        "--input-format", "stream-json",
        "--output-format", "stream-json",
        "--verbose",
    ]


def call_isolated(model: str, system_prompt: str, schema: dict, msg: dict, workdir: Path) -> tuple[int, str, str]:
    workdir.mkdir(parents=True, exist_ok=True)
    assert not any(workdir.iterdir()), f"la carpeta de trabajo del lector debe estar vacía: {workdir}"
    proc = subprocess.run(
        claude_cmd(model, system_prompt, schema),
        input=(json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8"),
        cwd=workdir,
        capture_output=True,
        timeout=TIMEOUT_S,
    )
    return proc.returncode, proc.stdout.decode("utf-8", "replace"), proc.stderr.decode("utf-8", "replace")


def parse_result(stdout: str) -> tuple[dict | None, dict]:
    result, meta = None, {}
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            meta["init_tools"] = ev.get("tools")
            meta["init_mcp_servers"] = ev.get("mcp_servers")
            meta["model"] = ev.get("model")
        if ev.get("type") == "result":
            meta.update({"is_error": ev.get("is_error"), "subtype": ev.get("subtype"), "cost_usd": ev.get("total_cost_usd"), "num_turns": ev.get("num_turns")})
            so = ev.get("structured_output")
            if isinstance(so, dict):
                result = so
            elif isinstance(ev.get("result"), str):
                try:
                    result = json.loads(ev["result"])
                except ValueError:
                    result = None
    return result, meta


def log_attempt(path: Path, rec: dict) -> None:
    with _lock, path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _attempts(reader: str, code: str, msg: dict, manifest: dict, system_prompt: str, sub: str, workroot: Path, model: str,
              schema: dict | None = None) -> str:
    """Hasta MAX_ATTEMPTS intentos; guarda la transcripción de cada uno y la lectura del primero válido."""
    dest = HERE / sub / reader / f"{code}.json"
    if dest.exists():
        return "ya_existe"
    req_sha = hashlib.sha256(json.dumps(msg, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    tdir = HERE / f"transcripciones{'' if sub == 'lecturas' else '_' + sub}" / reader
    tdir.mkdir(parents=True, exist_ok=True)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        wd = workroot / f"{sub}_{reader}_{code}_{attempt}"
        t0 = datetime.now(timezone.utc).isoformat()
        try:
            rc, stdout, stderr = call_isolated(model, system_prompt, schema or SCHEMA, msg, wd)
        except subprocess.TimeoutExpired:
            rc, stdout, stderr = -9, "", "timeout"
        tname = f"{code}.intento{attempt}.jsonl"
        (tdir / tname).write_text(stdout, encoding="utf-8")
        result, meta = parse_result(stdout)
        ok = rc == 0 and result is not None and not meta.get("is_error")
        log_attempt(HERE / "intentos.jsonl", {"fase": sub, "lector": reader, "code": code, "intento": attempt, "inicio_utc": t0,
                                              "fin_utc": datetime.now(timezone.utc).isoformat(), "rc": rc, "ok": ok,
                                              "transcripcion": tname, "meta": meta, "stderr_cola": stderr[-300:]})
        if ok:
            (HERE / f"solicitudes{'' if sub == 'lecturas' else '_' + sub}" / reader).mkdir(parents=True, exist_ok=True)
            (HERE / f"solicitudes{'' if sub == 'lecturas' else '_' + sub}" / reader / f"{code}.json").write_text(
                json.dumps({"sha256_mensaje": req_sha, "sha256_prompt_sistema": hashlib.sha256(system_prompt.encode()).hexdigest(), **manifest},
                           ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps({"code": code, "lector": reader, "modelo": model, "intento": attempt, "transcripcion": tname,
                                        "meta": meta, **result}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            return f"ok (intento {attempt})"
    return "fallo"


def read_one(reader: str, code: str, out: Path, workroot: Path) -> str:
    packet = json.loads((out / "paquetes" / f"{code}.json").read_text(encoding="utf-8"))
    msg, manifest = build_message(packet, out / "imagenes" / f"{code}.png")
    codes = sorted({c for ln in packet["lineas"] for c in ln["numerales_a_contar"]})
    return _attempts(reader, code, msg, manifest, instructions(), "lecturas", workroot, READERS[reader], schema_for(codes))


MEMORY_NOTE = (
    "\n\nCONDICIÓN ESPECIAL: en esta sesión NO se te muestra ninguna fotografía. Da igualmente, para cada "
    "línea, tu mejor estimación de cada cuenta con su confianza, y marca localizada = true."
)


def memory_one(code: str, out: Path, workroot: Path) -> str:
    packet = json.loads((out / "paquetes" / f"{code}.json").read_text(encoding="utf-8"))
    t = f"Tablilla {packet['code']}. Esqueleto de las líneas que debes leer:\n" + json.dumps(packet["lineas"], ensure_ascii=False, indent=1)
    msg = {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": t}]}}
    codes = sorted({c for ln in packet["lineas"] for c in ln["numerales_a_contar"]})
    return _attempts("A", code, msg, {"partes": [{"type": "text", "text": t}]}, instructions() + MEMORY_NOTE, "memoria", workroot,
                     READERS["A"], schema_for(codes))


def label_one(code: str, out: Path, workroot: Path) -> str:
    from PIL import Image

    dest = HERE / "etiquetas" / f"{code}.json"
    if dest.exists():
        return "ya_existe"
    im = Image.open(out / "imagenes" / f"{code}.png")
    im.thumbnail((OVERVIEW_MAX, OVERVIEW_MAX))
    data, digest = _jpeg_b64(im)
    msg = {"type": "user", "message": {"role": "user", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": data}},
        {"type": "text", "text": LABEL_PROMPT}]}}
    for attempt in range(1, MAX_ATTEMPTS + 1):
        rc, stdout, _ = call_isolated(LABEL_MODEL, "Responde solo con el JSON pedido.", LABEL_SCHEMA, msg, workroot / f"L_{code}_{attempt}")
        result, meta = parse_result(stdout)
        if rc == 0 and result is not None and not meta.get("is_error"):
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps({"code": code, "sha256_imagen": digest, "meta": meta, **result}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            return "ok"
    return "fallo"


def selftest() -> None:
    from PIL import Image

    scale, boxes = tile_boxes(679, 2183)
    assert scale == 1.0 and len(boxes) == 3 and boxes[-1][3] == 2183 and all(b[2] == 679 for b in boxes)
    scale, boxes = tile_boxes(5000, 9000)
    assert len(boxes) <= MAX_TILES and scale < 1.0
    tmp = Path(__file__).resolve().parent / "_selftest_tmp.png"
    Image.new("L", (679, 2183), 200).save(tmp)
    try:
        packet = {"code": "TTEST0", "lineas": [{"index": 0, "cara": "anverso", "columna": "1", "linea": "1",
                                                "signos_acompanantes": "SZE", "numerales_a_contar": ["N01", "N14"]}]}
        msg, man = build_message(packet, tmp)
    finally:
        tmp.unlink()
    imgs = [p for p in man["partes"] if p["type"] == "image"]
    assert [p["label"] for p in imgs][:6] == ["vista_general", "recorte_1", "recorte_2", "recorte_3", "glifo_N01", "glifo_N14"]
    assert {p["label"] for p in imgs} >= {f"glifo_{c}" for c in BASE_GLYPHS}
    assert "N39~a" in SIGNS and "N01" in SIGNS
    assert "N39~t" in json.dumps(schema_for(["N39~t"])) and "N39~t" not in json.dumps(SCHEMA)
    assert "--tools" in claude_cmd("m", "s", SCHEMA) and "" in claude_cmd("m", "s", SCHEMA)
    assert "cdli" not in instructions().lower(), "las instrucciones no deben nombrar la fuente de las fotos"
    print("p08c_lectores selftest OK: recortes, mensaje, comando aislado")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--etiquetas", action="store_true")
    ap.add_argument("--out-dir", type=Path)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--readers", default="A,B")
    ap.add_argument("--memoria", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    import importlib.util

    spec = importlib.util.spec_from_file_location("p08c_prep_lx", HERE / "p08c_preparar.py")
    prep = importlib.util.module_from_spec(spec)
    sys.modules["p08c_prep_lx"] = prep
    spec.loader.exec_module(prep)
    prep.verify_lock()  # el código, las instrucciones y los glifos deben ser los sellados
    assert (HERE / "verdad_sellada.sha256").exists(), "primero p08c_preparar.py --run (hash de la verdad sellada)"
    with (HERE / "ejecuciones.log").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"evento": "lectores_inicio", "utc": datetime.now(timezone.utc).isoformat(),
                             "modo": "etiquetas" if a.etiquetas else ("memoria" if a.memoria else "lecturas")}) + "\n")
    out = a.out_dir.resolve()
    assert ROOT not in out.parents
    workroot = out.parent / f"lx_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
    codes = sorted(p.stem for p in (out / "paquetes").glob("*.json"))
    if a.etiquetas:
        with ThreadPoolExecutor(a.workers) as ex:
            for code, fut in [(c, ex.submit(label_one, c, out, workroot)) for c in codes]:
                print("etiqueta", code, fut.result(), flush=True)
        return
    if a.memoria:
        with ThreadPoolExecutor(a.workers) as ex:
            for code, fut in [(c, ex.submit(memory_one, c, out, workroot)) for c in codes]:
                print("memoria", code, fut.result(), flush=True)
        return
    if a.run:
        jobs = [(r, c) for r in a.readers.split(",") for c in codes]
        random.Random(hashlib.sha256("".join(codes).encode()).hexdigest()).shuffle(jobs)
        with ThreadPoolExecutor(a.workers) as ex:
            futs = {ex.submit(read_one, r, c, out, workroot): (r, c) for r, c in jobs}
            for fut in as_completed(futs):
                r, c = futs[fut]
                try:
                    print(r, c, fut.result(), flush=True)
                except Exception as e:  # se registra y sigue: nunca se relanza selectivamente
                    log_attempt(HERE / "intentos.jsonl", {"lector": r, "code": c, "excepcion": repr(e)})
                    print(r, c, "excepcion", repr(e), flush=True)


if __name__ == "__main__":
    main()
