"""Experimento exploratorio post-revelación: DeepSeek V4.1 Flash (OpenCode Go CLI) sobre los 53 paquetes de P08c.

Propósito:
- Evaluar un lector multimodal de una familia distinta a Claude (`opencode-go/deepseek-v4.1-flash`)
  sobre los MISMOS 53 paquetes anónimos (imágenes + recortes + glifos + esqueletos) de P08c.
- Aislamiento estricto por invocación:
  * Carpeta temporal vacía fuera del repositorio (`cwd`).
  * `OPENCODE_CONFIG_CONTENT` con todos los MCPs deshabilitados y `permission: {"*": "deny"}`.
  * `stdin=DEVNULL`, `--standalone`, `--format json`, `--archived`.
- HONESTIDAD METODOLÓGICA: la verdad de P08c ya fue revelada en `a9ea175`; por tanto,
  este benchmark es estrictamente EXPLORATORIO (no pre-registrado), aunque el lector
  en sí sigue recibiendo las mismas entradas ciegas sin acceso al repositorio ni a la verdad.

Uso:
  python analisis/15_flash_p08c_exploratorio/p08c_flash_runner.py --limit 1
  python analisis/15_flash_p08c_exploratorio/p08c_flash_runner.py --run --workers 4
  python analisis/15_flash_p08c_exploratorio/p08c_flash_runner.py --eval
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
P08C_DIR = ROOT / "analisis" / "11_p08c_confirmatorio"
DEFAULT_OUT_DIR = Path(r"C:\Users\D\Documents\GitHub\protocuneiforme_p08c_privado")
MODEL = "opencode-go/deepseek-v4.1-flash"
OPENCODE_EXE = Path(r"C:\Users\D\AppData\Roaming\npm\node_modules\@opencode\cli\bin\opencode.exe")

MAX_ATTEMPTS = 3
RETRY_SLEEP_S = 5.0
TIMEOUT_S = 480
SERVE_PORT = 14096

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(P08C_DIR))

import p08c_evaluar as ev  # noqa: E402
import p08c_lectores as lx  # noqa: E402

_lock = threading.Lock()
_SRV_PASSWORD = secrets.token_hex(16)


def isolated_env() -> dict[str, str]:
    env = os.environ.copy()
    cfg = {
        "mcp": {
            "cala": {"enabled": False},
            "spij": {"enabled": False},
            "Neon": {"enabled": False},
            "iusgraph": {"enabled": False},
        },
        "permission": {"*": "deny"},
    }
    env["OPENCODE_CONFIG_CONTENT"] = json.dumps(cfg)
    env["OPENCODE_SERVER_PASSWORD"] = _SRV_PASSWORD
    env["OPENCODE_PASSWORD"] = _SRV_PASSWORD
    return env


def prepare_attachments(packet: dict, image_path: Path, img_dir: Path) -> tuple[list[Path], list[str], list[dict]]:
    from PIL import Image

    im = Image.open(image_path)
    im.load()
    w, h = im.size
    files: list[Path] = []
    labels: list[str] = []
    manifest: list[dict] = []

    def save_jpg(img, name: str, label_text: str, quality: int = 88) -> None:
        p = img_dir / name
        conv = img.convert("L" if img.mode in ("L", "1") else "RGB")
        conv.save(p, format="JPEG", quality=quality)
        raw = p.read_bytes()
        files.append(p)
        labels.append(f"{name}: {label_text}")
        manifest.append({"file": name, "sha256": hashlib.sha256(raw).hexdigest(), "size": list(img.size)})

    ov = im.copy()
    ov.thumbnail((lx.OVERVIEW_MAX, lx.OVERVIEW_MAX))
    save_jpg(ov, "00_vista_general.jpg", f"vista general (reducida de {w}x{h} a {ov.size[0]}x{ov.size[1]})", quality=88)

    scale, boxes = lx.tile_boxes(w, h)
    base = im if scale == 1.0 else im.resize((round(w * scale), round(h * scale)))
    for k, (x0, y0, x1, y1) in enumerate(boxes, start=1):
        note = "" if scale == 1.0 else f" (imagen escalada x{scale:.2f})"
        save_jpg(
            base.crop((x0, y0, x1, y1)),
            f"{k:02d}_recorte_{k}.jpg",
            f"recorte {k} de {len(boxes)}: x {x0}-{x1}, y {y0}-{y1} de {base.size[0]}x{base.size[1]}{note}",
            quality=90,
        )

    listed = sorted({c for ln in packet["lineas"] for c in ln["numerales_a_contar"]})
    codes = listed + [c for c in lx.BASE_GLYPHS if c not in listed]
    for c in codes:
        g = lx.GLYPHS / f"{c}.jpg"
        if g.exists():
            dst = img_dir / f"glifo_{c}.jpg"
            shutil.copy2(g, dst)
            files.append(dst)
            labels.append(f"{dst.name}: dibujo de referencia del codigo {c}")
            manifest.append({"file": dst.name, "sha256": hashlib.sha256(dst.read_bytes()).hexdigest()})
        else:
            labels.append(f"{c}: (sin dibujo de referencia disponible)")

    return files, labels, manifest


def build_prompt(packet: dict, labels: list[str]) -> str:
    return (
        lx.instructions()
        + "\n\nREQUISITOS DE FORMATO (OBLIGATORIOS):\n"
        + "- NO uses herramientas, NO invoques comandos ni bloques DSML.\n"
        + "- Devuelve UNICAMENTE un objeto JSON valido (sin texto antes ni despues, sin bloques markdown) con exactamente esta estructura:\n"
        + '{"lineas":[{"index":0,"localizada":true,"como_se_identifico":"...","lecturas":[{"sign":"N01","count":1,"confianza":"alta"}],"otros_numerales":[],"nota":""}],"comentario_general":"..."}\n'
        + "- `confianza` solo puede ser: \"alta\", \"media\", \"baja\" o \"ilegible\".\n"
        + "- `count` debe ser un entero >= 0.\n"
        + "- Incluye una entrada en `lineas` por cada linea del esqueleto, con el mismo `index`.\n\n"
        + f"Tablilla {packet['code']}. Esqueleto de las lineas que debes leer:\n"
        + json.dumps(packet["lineas"], ensure_ascii=False, indent=1)
        + "\n\nImagenes adjuntas en orden:\n"
        + "\n".join("- " + s for s in labels)
    )


def extract_json(text: str) -> dict | None:
    s = text.strip()
    if not s:
        return None
    # Quitar cercas markdown si las puso
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", s, flags=re.S)
    if m:
        s = m.group(1).strip()
    # Intentar parseo directo o primer bloque {...} balanceado
    try:
        obj = json.loads(s)
        if isinstance(obj, dict) and isinstance(obj.get("lineas"), list):
            return obj
    except ValueError:
        pass
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(s[start : end + 1])
            if isinstance(obj, dict) and isinstance(obj.get("lineas"), list):
                return obj
        except ValueError:
            pass
    return None


def validate_reading(obj: dict | None, packet: dict) -> tuple[bool, str]:
    if not isinstance(obj, dict) or not isinstance(obj.get("lineas"), list):
        return False, "sin lista lineas"
    expected_idx = {ln["index"] for ln in packet["lineas"]}
    got_idx = set()
    valid_conf = {"alta", "media", "baja", "ilegible"}
    for ln in obj["lineas"]:
        if not isinstance(ln, dict) or "index" not in ln or "localizada" not in ln:
            return False, "linea mal formada"
        got_idx.add(ln["index"])
        for key in ("lecturas", "otros_numerales"):
            items = ln.get(key, [])
            if not isinstance(items, list):
                return False, f"{key} no es lista"
            for r in items:
                if not isinstance(r, dict) or not isinstance(r.get("sign"), str):
                    return False, "item de lectura invalido"
                if not isinstance(r.get("count"), int) or r["count"] < 0:
                    return False, "count invalido"
                if r.get("confianza") not in valid_conf:
                    return False, f"confianza invalida: {r.get('confianza')}"
    if got_idx != expected_idx:
        return False, f"indices distintos: esperado {sorted(expected_idx)} vs {sorted(got_idx)}"
    return True, "ok"


def parse_opencode_stdout(stdout: str) -> tuple[str, dict]:
    texts: list[str] = []
    meta: dict[str, Any] = {"tool_uses": 0, "errors": []}
    for line in stdout.splitlines():
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        t = obj.get("type")
        if t == "text":
            texts.append(obj.get("part", {}).get("text", ""))
        elif t == "tool_use":
            meta["tool_uses"] += 1
        elif t == "error":
            meta["errors"].append(obj)
        elif t == "step_finish":
            p = obj.get("part", {})
            meta["tokens"] = p.get("tokens")
            meta["cost"] = p.get("cost")
            meta["reason"] = p.get("reason")
    return "".join(texts), meta


def log_attempt(rec: dict) -> None:
    with _lock, (HERE / "intentos.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def start_isolated_server(port: int) -> tuple[subprocess.Popen, Path]:
    """Inicia UN único servidor opencode aislado (carpeta vacía, sin MCPs, sin herramientas) para evitar contención SQLite."""
    import socket

    srv_dir = Path(tempfile.mkdtemp(prefix="oc_srv_"))
    proc = subprocess.Popen(
        [str(OPENCODE_EXE), "serve", "--hostname", "127.0.0.1", "--port", str(port)],
        cwd=str(srv_dir),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=isolated_env(),
    )
    deadline = time.time() + 30.0
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"opencode serve salió con código {proc.returncode}")
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                time.sleep(0.5)
                return proc, srv_dir
        except OSError:
            time.sleep(0.25)
    proc.terminate()
    raise TimeoutError(f"opencode serve no escuchó en 127.0.0.1:{port} tras 30s")


def read_one(code: str, out_dir: Path, server_url: str | None = None) -> str:
    dest = HERE / "lecturas" / "F" / f"{code}.json"
    if dest.exists():
        return "ya_existe"
    packet = json.loads((out_dir / "paquetes" / f"{code}.json").read_text(encoding="utf-8"))
    img_path = out_dir / "imagenes" / f"{code}.png"
    tdir = HERE / "transcripciones" / "F"
    tdir.mkdir(parents=True, exist_ok=True)

    for attempt in range(1, MAX_ATTEMPTS + 1):
        wd = Path(tempfile.mkdtemp(prefix=f"oc_wd_{code}_{attempt}_"))
        img_tmp = Path(tempfile.mkdtemp(prefix=f"oc_im_{code}_{attempt}_"))
        t0 = datetime.now(timezone.utc).isoformat()
        ts = time.time()
        try:
            files, labels, manifest = prepare_attachments(packet, img_path, img_tmp)
            prompt = build_prompt(packet, labels)
            if server_url:
                cmd = [str(OPENCODE_EXE), "run", "--server", server_url, "-m", MODEL, "--format", "json", "--archived"]
            else:
                cmd = [str(OPENCODE_EXE), "run", "--standalone", "-m", MODEL, "--format", "json", "--archived"]
            for f in files:
                cmd += ["-f", str(f)]
            cmd.append(prompt)
            try:
                proc = subprocess.run(
                    cmd,
                    cwd=str(wd),
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=TIMEOUT_S,
                    env=isolated_env(),
                )
                rc, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
            except subprocess.TimeoutExpired:
                rc, stdout, stderr = -9, "", "timeout"

            tname = f"{code}.intento{attempt}.jsonl"
            (tdir / tname).write_text(stdout, encoding="utf-8")
            raw_text, meta = parse_opencode_stdout(stdout)
            parsed = extract_json(raw_text)
            valid, reason = validate_reading(parsed, packet)
            ok = rc == 0 and valid and meta.get("tool_uses", 0) == 0 and not meta.get("errors")
            dur = round(time.time() - ts, 2)
            log_attempt({
                "lector": "F",
                "modelo": MODEL,
                "code": code,
                "intento": attempt,
                "inicio_utc": t0,
                "duracion_s": dur,
                "rc": rc,
                "ok": ok,
                "validacion": reason,
                "n_files": len(files),
                "transcripcion": tname,
                "meta": meta,
                "stderr_cola": stderr[-300:],
            })
            if ok and parsed is not None:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(
                    json.dumps(
                        {
                            "code": code,
                            "lector": "F",
                            "modelo": MODEL,
                            "intento": attempt,
                            "duracion_s": dur,
                            "transcripcion": tname,
                            "meta": meta,
                            "manifest_imagenes": manifest,
                            **parsed,
                        },
                        ensure_ascii=False,
                        indent=1,
                    )
                    + "\n",
                    encoding="utf-8",
                )
                return f"ok (intento {attempt}, {dur}s, {len(files)} imgs)"
        finally:
            shutil.rmtree(wd, ignore_errors=True)
            shutil.rmtree(img_tmp, ignore_errors=True)
        if attempt < MAX_ATTEMPTS:
            time.sleep(RETRY_SLEEP_S)
    return "fallo"


def evaluate_flash() -> dict[str, Any]:
    """Evalúa al lector F (DeepSeek V4.1 Flash) con la misma lógica exacta de p08c_evaluar.py."""
    sealed = json.loads((P08C_DIR / "verdad_sellada.json").read_text(encoding="utf-8"))
    tablets = sealed["tablets"]

    def load_reader(base: Path, letter: str) -> dict[str, dict | None]:
        out = {}
        for t in tablets:
            p = base / letter / f"{t['code']}.json"
            out[t["code"]] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
        return out

    rf = load_reader(HERE / "lecturas", "F")
    ra = load_reader(P08C_DIR / "lecturas", "A")
    rb = load_reader(P08C_DIR / "lecturas", "B")

    def single_reader_metrics(readings: dict[str, dict | None], arm: str) -> dict[str, Any]:
        hits = total_eval = extras_n = mis_tok = total_atf = mis_lines = 0
        tabs_with_dev = 0
        n_tabs = 0
        for t in tablets:
            if t["arm"] != arm:
                continue
            r = readings.get(t["code"])
            if r is None:
                continue
            n_tabs += 1
            atf = ev._atf(t)
            vals, extras, _, mis = ev.reader_view(r, atf)
            total_atf += len(atf)
            mis_lines += len(mis)
            mt = sum(1 for (i, _) in atf if i in mis)
            mis_tok += mt
            extras_n += len(extras)
            t_dev = len(extras) > 0 or mt > 0
            for k, c in atf.items():
                if k in vals:
                    total_eval += 1
                    if vals[k] == c:
                        hits += 1
                    else:
                        t_dev = True
            if t_dev:
                tabs_with_dev += 1
        denom = total_eval + extras_n + mis_tok
        acc = round(hits / denom, 4) if denom else None
        cov = round(total_eval / total_atf, 4) if total_atf else None
        return {
            "tablillas_leidas": n_tabs,
            "aciertos": hits,
            "evaluables": total_eval,
            "extras": extras_n,
            "tokens_lineas_mal_ubicadas": mis_tok,
            "lineas_mal_ubicadas": mis_lines,
            "denominador": denom,
            "total_tokens_atf": total_atf,
            "exactitud": acc,
            "ic95_exactitud": ev.wilson(hits, denom),
            "cobertura": cov,
            "tablillas_con_desviacion": tabs_with_dev,
        }

    def pairwise_kappa(r1: dict[str, dict | None], r2: dict[str, dict | None], arms: set[str] | None = None) -> dict[str, Any]:
        pairs: list[tuple[str, str]] = []
        for t in tablets:
            if arms and t["arm"] not in arms:
                continue
            if r1.get(t["code"]) is None or r2.get(t["code"]) is None:
                continue
            atf = ev._atf(t)
            v1, _, _, _ = ev.reader_view(r1[t["code"]], atf)
            v2, _, _, _ = ev.reader_view(r2[t["code"]], atf)
            for k in atf:
                if k in v1 and k in v2:
                    pairs.append((str(v1[k]), str(v2[k])))
        return {"n_tokens_comunes": len(pairs), "kappa": ev.cohen_kappa(pairs)}

    prep = ev._prep()
    closes = ev.real_closure_factory(prep)

    # Comprobar sham (si F por sí solo cierra alguna sham)
    sham_single = []
    for t in tablets:
        if t["arm"] != "sham":
            continue
        r = rf.get(t["code"])
        if not r:
            continue
        atf = ev._atf(t)
        vals, extras, _, _ = ev.reader_view(r, atf)
        devs = {}
        for k, c in atf.items():
            if k in vals and vals[k] != c:
                devs[k] = vals[k]
        for k, c in extras.items():
            devs[k] = c
        if devs:
            c_ok = closes(t, devs)
            sham_single.append({"p_number": t["p_number"], "code": t["code"], "n_devs": len(devs), "cierra_forzado": c_ok})

    # Pares A+F y B+F usando la función exacta tablet_analysis de p08c_evaluar
    def pair_summary(other: dict[str, dict | None], other_name: str) -> dict[str, Any]:
        ctrl_dc_tabs = []
        sham_forced = []
        for t in tablets:
            if rf.get(t["code"]) is None or other.get(t["code"]) is None:
                continue
            row = ev.tablet_analysis(t, rf[t["code"]], other[t["code"]], closes)
            if t["arm"] == "control" and row["dc"]:
                ctrl_dc_tabs.append({"p_number": t["p_number"], "code": t["code"], "dc": row["dc"]})
            if t["arm"] == "sham" and row["clase"] == "cierre_forzado":
                sham_forced.append(t["p_number"])
        return {
            "pareja": f"F+{other_name}",
            "kappa_global": pairwise_kappa(rf, other),
            "kappa_controles": pairwise_kappa(rf, other, {"control"}),
            "controles_con_DC": len(ctrl_dc_tabs),
            "controles_DC_detalle": ctrl_dc_tabs,
            "sham_cierre_forzado": len(sham_forced),
            "sham_forzado_detalle": sham_forced,
        }

    # Casos clave exploratorios (P387744, P006250, P004248, P006279, P257531, P006395)
    key_pids = {"P387744", "P006250", "P004248", "P006279", "P257531", "P006395"}
    key_cases = {}
    for t in tablets:
        if t["p_number"] in key_pids:
            r = rf.get(t["code"])
            atf = ev._atf(t)
            if r is None:
                key_cases[t["p_number"]] = None
                continue
            vals, extras, loc, mis = ev.reader_view(r, atf)
            raw_lines = {ln["index"]: ln for ln in r.get("lineas", [])}
            tok_rows = []
            for tk in t["atf_tokens"]:
                k = (tk["line"], tk["sign"])
                # también buscar lectura aunque confianza sea baja
                raw_r = None
                ln_obj = raw_lines.get(tk["line"], {})
                for item in ln_obj.get("lecturas", []):
                    if item.get("sign") == tk["sign"]:
                        raw_r = item
                        break
                tok_rows.append({
                    "line": tk["line"],
                    "sign": tk["sign"],
                    "atf": tk["count"],
                    "F_evaluable": vals.get(k),
                    "F_raw": raw_r,
                })
            key_cases[t["p_number"]] = {
                "code": t["code"],
                "arm": t["arm"],
                "lineas_mal_ubicadas": sorted(mis),
                "extras": {f"L{k[0]}:{k[1]}": v for k, v in extras.items()},
                "tokens": tok_rows,
                "comentario_general": r.get("comentario_general", ""),
            }

    res = {
        "tipo": "exploratorio_post_revelacion",
        "modelo_F": MODEL,
        "tablillas_leidas_F": sum(v is not None for v in rf.values()),
        "total_tablillas": len(tablets),
        "E1_controles": {
            "F_deepseek_v4_1_flash": single_reader_metrics(rf, "control"),
            "A_claude_opus_5_5": single_reader_metrics(ra, "control"),
            "B_claude_sonnet_5_5": single_reader_metrics(rb, "control"),
        },
        "por_brazo_F": {
            arm: single_reader_metrics(rf, arm)
            for arm in ("control", "sham", "discrepancia_fresca", "discrepancia_previa")
        },
        "sham_solo_F": {
            "evaluadas": sum(rf.get(t["code"]) is not None for t in tablets if t["arm"] == "sham"),
            "cierres_forzados_solo_F": sum(1 for x in sham_single if x["cierra_forzado"]),
            "detalle": sham_single,
        },
        "parejas_cross_family": {
            "F_con_Opus": pair_summary(ra, "A_Opus"),
            "F_con_Sonnet": pair_summary(rb, "B_Sonnet"),
        },
        "casos_clave": key_cases,
    }
    (HERE / "evaluacion_flash.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--limit", type=int, default=0, help="Ejecutar solo N tablillas (smoke test)")
    ap.add_argument("--run", action="store_true", help="Ejecutar todas las tablillas pendientes")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--port", type=int, default=SERVE_PORT)
    ap.add_argument("--eval", action="store_true", help="Evaluar lecturas de Flash vs verdad sellada y Opus/Sonnet")
    a = ap.parse_args()

    codes = sorted(p.stem for p in (a.out_dir / "paquetes").glob("*.json"))
    target_codes = codes[: a.limit] if a.limit > 0 else (codes if a.run else [])
    if target_codes:
        srv_proc, srv_dir = start_isolated_server(a.port)
        server_url = f"http://127.0.0.1:{a.port}"
        print(f"Servidor aislado opencode listo en {server_url} (workers={a.workers})", flush=True)
        try:
            with ThreadPoolExecutor(a.workers) as ex:
                futs = {ex.submit(read_one, c, a.out_dir, server_url): c for c in target_codes}
                done = 0
                for fut in as_completed(futs):
                    c = futs[fut]
                    done += 1
                    try:
                        status = fut.result()
                    except Exception as exc:
                        status = f"excepcion: {exc!r}"
                    print(f"[{done}/{len(target_codes)}] F {c}: {status}", flush=True)
        finally:
            srv_proc.terminate()
            try:
                srv_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                srv_proc.kill()
            shutil.rmtree(srv_dir, ignore_errors=True)
    if a.eval:
        res = evaluate_flash()
        print(json.dumps(res["E1_controles"], ensure_ascii=False, indent=2))
        print("SHAM SOLO F:", res["sham_solo_F"]["cierres_forzados_solo_F"], "/", res["sham_solo_F"]["evaluadas"])
        print("F+Opus:", {k: v for k, v in res["parejas_cross_family"]["F_con_Opus"].items() if not k.endswith("_detalle")})
        print("F+Sonnet:", {k: v for k, v in res["parejas_cross_family"]["F_con_Sonnet"].items() if not k.endswith("_detalle")})
        if res["casos_clave"].get("P387744"):
            print("P387744:", json.dumps(res["casos_clave"]["P387744"]["tokens"], ensure_ascii=False))


if __name__ == "__main__":
    main()
