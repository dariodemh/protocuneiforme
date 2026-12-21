"""Verificador de integridad de punta a punta: `python -m src.verify`.

Comprueba, sin confiar en nada de lo que el repositorio afirma de sí mismo:

1. **Snapshot del corpus**: los SHA-256 de `data/raw/cdli_api/*` contra `MANIFEST.json`, y el hash
   combinado que citan todos los protocolos (SHA-256 de los hex concatenados en orden alfabético).
2. **Sellos de protocolo**: cada `SHA256SUMS*.json` contra su archivo de protocolo. Acepta el hash con
   finales de línea LF o CRLF (ver `protocolos/HASHES_NOTA.md`).
3. **Código sellado** (`code_sha256` de v2.1 en adelante): si el archivo actual ya no coincide, busca en
   el historial de git el commit donde sí coincide. "Recuperable" significa que el código exacto que se
   congeló existe en git y se puede volver a ejecutar.
4. **Cronología en git**: el commit que sella cada protocolo debe ser ancestro estricto del commit que
   produjo sus resultados, y dentro de v2.3: P01c → selección de P08c → hash de la verdad → lecturas →
   revelación de la verdad. Si ambos están en el mismo commit, el orden no es verificable desde git
   (se informa como ADVERTENCIA, no como fallo: la afirmación descansa en marcas de tiempo internas).
5. **Registros ciegos**: hashes de predicciones selladas antes de leer fotos.
   **Evidencia externa**: git solo prueba el orden de los commits, y sus fechas las pone la máquina local.
   Lo que un tercero puede comprobar es cuándo recibió GitHub cada push (`protocolos/evidencia_externa.json`).
   Si sello y resultados llegaron en el mismo push, se informa como ADVERTENCIA.

6. **Reproducción** (`--rerun`): re-ejecuta los análisis sellados y compara byte a byte con HEAD.

Salida: tabla legible y, con `--json RUTA`, un informe máquina. Código de salida 1 si hay algún FALLO.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "protocolos"
RAW = ROOT / "data" / "raw" / "cdli_api"

# Registro de versiones de protocolo: qué archivo se sella, dónde está el sello y qué resultados produjo.
VERSIONS: list[dict] = [
    {
        "version": "2.0",
        "protocol": "protocolos/protocolos_congelados.json",
        "seal": "protocolos/SHA256SUMS.json",
        "results": [
            "outputs/arithmetic_audit.json",
            "outputs/consolidation_chains.json",
            "outputs/copies_audit.json",
            "outputs/sign_networks.json",
            "outputs/errata_cdli.csv",
        ],
    },
    {
        "version": "2.1",
        "protocol": "protocolos/protocolos_v2_1.json",
        "seal": "protocolos/SHA256SUMS_v2_1.json",
        "results": [
            "analisis/05_metrologia_ciega/resultados.json",
            "analisis/06_consolidacion_items/resultados.json",
            "analisis/07_p01b_l2b/resultados.json",
            "analisis/04_prediccion_ciega/evaluacion.json",
        ],
    },
    {
        "version": "2.2",
        "protocol": "protocolos/protocolos_v2_2.json",
        "seal": "protocolos/SHA256SUMS_v2_2.json",
        "results": [
            "analisis/09_v2_2/p04b_resultados.json",
            "analisis/09_v2_2/p07b_resultados.json",
        ],
    },
    {
        "version": "2.3",
        "protocol": "protocolos/protocolos_v2_3.json",
        "seal": "protocolos/SHA256SUMS_v2_3.json",
        "results": [
            "analisis/12_p01c/arithmetic_audit.json",
            "analisis/12_p01c/errata_cdli.csv",
            "analisis/11_p08c_confirmatorio/seleccion_publica.json",
            "analisis/11_p08c_confirmatorio/verdad_sellada.sha256",
            "analisis/11_p08c_confirmatorio/evaluacion.json",
        ],
        "optional": True,
    },
    {
        "version": "2.4",
        "protocol": "protocolos/protocolos_v2_4.json",
        "seal": "protocolos/SHA256SUMS_v2_4.json",
        "results": [
            "analisis/14_v2_4/p01d/arithmetic_audit.json",
            "analisis/14_v2_4/p01d/errata_cdli.csv",
            "analisis/14_v2_4/p01d/comparacion_v2_3.json",
            "analisis/14_v2_4/p01d/nivel_A.json",
            "analisis/14_v2_4/p09/resultados.json",
        ],
        "optional": True,
    },
    {
        "version": "2.5",
        "protocol": "protocolos/protocolos_v2_5.json",
        "seal": "protocolos/SHA256SUMS_v2_5.json",
        "results": [
            "analisis/17_v2_5/p01e/arithmetic_audit.json",
            "analisis/17_v2_5/p01e/errata_cdli.csv",
            "analisis/17_v2_5/p01e/comparacion_v2_4.json",
            "analisis/17_v2_5/p01e/nulo_10000.json",
            "analisis/17_v2_5/p02c/resultados.json",
        ],
        "optional": True,
    },
    {
        "version": "2.6",
        "protocol": "protocolos/protocolos_v2_6.json",
        "seal": "protocolos/SHA256SUMS_v2_6.json",
        "results": [
            "analisis/18_v2_6/p10/resultados.json",
            "analisis/18_v2_6/p08d/evaluacion.json",
        ],
        "optional": True,
    },
]

# Cuándo llegó a GitHub cada sello y cada resultado (fechas del servidor, no de los commits locales).
EXTERNAL_EVIDENCE = "protocolos/evidencia_externa.json"

# Orden interno exigido dentro de una versión: (antes, después). Se comprueba con el primer commit que
# añade cada ruta (archivo o carpeta).
ORDERING: list[tuple[str, str, str]] = [
    ("2.3", "analisis/12_p01c/errata_cdli.csv", "analisis/11_p08c_confirmatorio/seleccion_publica.json"),
    ("2.3", "analisis/11_p08c_confirmatorio/verdad_sellada.sha256", "analisis/11_p08c_confirmatorio/lecturas"),
    ("2.3", "analisis/11_p08c_confirmatorio/lecturas", "analisis/11_p08c_confirmatorio/verdad_sellada.json"),
]

# Registros sellados antes de una lectura ciega: (archivo sellado, archivo con el hash, archivos posteriores).
BLIND_REGISTRIES: list[dict] = [
    {
        "name": "P08 piloto (v2.1)",
        "registry": "analisis/04_prediccion_ciega/predicciones_registradas.json",
        "hash_file": "analisis/04_prediccion_ciega/predicciones_registradas.sha256",
        "after": ["analisis/04_prediccion_ciega/lecturas_ciegas"],
    },
    {
        "name": "P08c confirmatorio (v2.3)",
        "registry": "analisis/11_p08c_confirmatorio/verdad_sellada.json",
        "hash_file": "analisis/11_p08c_confirmatorio/verdad_sellada.sha256",
        "after": ["analisis/11_p08c_confirmatorio/lecturas"],
        "registro_revelado_despues": True,
        "optional": True,
    },
]

OK, WARN, FAIL, SKIP = "OK", "ADVERTENCIA", "FALLO", "OMITIDO"
CRLF, LF = b"\r\n", b"\n"


@dataclass
class Check:
    group: str
    name: str
    status: str
    detail: str
    data: dict = field(default_factory=dict)


# --------------------------------------------------------------------------- utilidades


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def eol_variants(b: bytes) -> dict[str, str]:
    """Hashes del contenido con finales LF y CRLF (los sellos se hicieron en Windows con autocrlf)."""
    lf = b.replace(b"\r\n", b"\n")
    crlf = lf.replace(b"\n", b"\r\n")
    return {"LF": sha256_bytes(lf), "CRLF": sha256_bytes(crlf)}


def dir_sha256(d: Path) -> str:
    """Hash de un directorio sellado: SHA-256 de las líneas '<sha256>  <nombre>' ordenadas por nombre.
    Cada archivo se normaliza a LF antes de hashear (igual en Windows con autocrlf y en Linux)."""
    lines = [f"{sha256_bytes(p.read_bytes().replace(CRLF, LF))}  {p.name}" for p in sorted(d.iterdir()) if p.is_file()]
    return sha256_bytes("\n".join(lines).encode())


def match_eol(b: bytes, expected: str) -> str | None:
    for name, h in eol_variants(b).items():
        if h == expected:
            return name
    return None


def git(*args: str) -> str | None:
    try:
        out = subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, check=True, timeout=60
        ).stdout
        return out.decode("utf-8", "replace").strip()
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return None


def git_bytes(rev: str, path: str) -> bytes | None:
    try:
        return subprocess.run(
            ["git", "show", f"{rev}:{path}"], cwd=ROOT, capture_output=True, check=True, timeout=60
        ).stdout
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return None


def first_commit_adding(path: str) -> str | None:
    out = git("log", "--diff-filter=A", "--format=%H", "--", path)
    return out.splitlines()[-1] if out else None


def seal_commit(path: str) -> str | None:
    """Primer commit en que el archivo de sello contiene el hash vigente (no el commit que lo creó:
    `SHA256SUMS.json` existía desde el andamiaje v0.1 con otro hash)."""
    current = json.loads((ROOT / path).read_text(encoding="utf-8")).get("sha256")
    revs = git("log", "--reverse", "--format=%H", "--", path)
    for rev in (revs or "").splitlines():
        b = git_bytes(rev, path)
        try:
            if b is not None and json.loads(b.decode("utf-8")).get("sha256") == current:
                return rev
        except (ValueError, UnicodeDecodeError):
            continue
    return None


def last_commit_touching(path: str) -> str | None:
    out = git("log", "-1", "--format=%H", "--", path)
    return out or None


def is_strict_ancestor(a: str, b: str) -> bool:
    if a == b:
        return False
    try:
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", a, b], cwd=ROOT, check=True, capture_output=True
        )
        return True
    except subprocess.CalledProcessError:
        return False


def short(h: str | None) -> str:
    return h[:8] if h else "—"


def find_sealed_in_history(path: str, expected: str) -> str | None:
    """Commit más reciente en que `path` tiene el hash sellado (LF o CRLF)."""
    revs = git("log", "--format=%H", "--", path)
    for rev in (revs or "").splitlines():
        b = git_bytes(rev, path)
        if b is not None and match_eol(b, expected):
            return rev
    return None


# --------------------------------------------------------------------------- comprobaciones


def check_corpus() -> list[Check]:
    out: list[Check] = []
    manifest_path = RAW / "MANIFEST.json"
    if not manifest_path.exists():
        return [Check("corpus", "MANIFEST.json", SKIP, "data/raw/ no está presente (no se versiona).")]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    hashes = {}
    for name, meta in sorted(manifest["files"].items()):
        p = RAW / name
        if not p.exists():
            out.append(Check("corpus", name, FAIL, "archivo ausente"))
            continue
        h = hashlib.sha256()
        with p.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        hashes[name] = h.hexdigest()
        ok = hashes[name] == meta["sha256"]
        out.append(Check("corpus", name, OK if ok else FAIL, f"{short(hashes[name])} vs MANIFEST {short(meta['sha256'])}"))
    if len(hashes) == len(manifest["files"]):
        combined = sha256_bytes("".join(hashes[k] for k in sorted(hashes)).encode())
        cited = {
            json.loads((ROOT / v["protocol"]).read_text(encoding="utf-8")).get("corpus_snapshot_sha256")
            for v in VERSIONS
            if (ROOT / v["protocol"]).exists()
        }
        cited.discard(None)
        ok = cited == {combined}
        out.append(
            Check(
                "corpus",
                "hash combinado del snapshot",
                OK if ok else FAIL,
                f"{short(combined)}; citado por los protocolos: {', '.join(short(c) for c in sorted(cited))}",
                {"combined": combined},
            )
        )
    return out


def check_seals() -> list[Check]:
    out: list[Check] = []
    for v in VERSIONS:
        proto, seal = ROOT / v["protocol"], ROOT / v["seal"]
        if not seal.exists():
            if not v.get("optional"):
                out.append(Check("sellos", f"v{v['version']}", FAIL, f"falta {v['seal']}"))
            continue
        expected = json.loads(seal.read_text(encoding="utf-8"))["sha256"]
        eol = match_eol(proto.read_bytes(), expected) if proto.exists() else None
        out.append(
            Check(
                "sellos",
                f"v{v['version']} {Path(v['protocol']).name}",
                OK if eol else FAIL,
                f"{short(expected)} coincide ({eol})" if eol else f"NO coincide con {short(expected)}",
            )
        )
    return out


def check_sealed_code() -> list[Check]:
    out: list[Check] = []
    for v in VERSIONS:
        proto = ROOT / v["protocol"]
        if not proto.exists():
            continue
        code = json.loads(proto.read_text(encoding="utf-8")).get("code_sha256") or {}
        for rel, expected in code.items():
            p = ROOT / rel
            if p.is_dir():
                ok = dir_sha256(p) == expected
                out.append(Check("codigo", f"v{v['version']} {rel}/", OK if ok else FAIL, "directorio = sellado" if ok else "directorio distinto del sellado"))
                continue
            eol = match_eol(p.read_bytes(), expected) if p.exists() else None
            if eol:
                out.append(Check("codigo", f"v{v['version']} {rel}", OK, f"actual = sellado ({eol})"))
                continue
            rev = find_sealed_in_history(rel, expected)
            if rev:
                out.append(
                    Check(
                        "codigo",
                        f"v{v['version']} {rel}",
                        WARN,
                        f"modificado después del sello; el código sellado es recuperable en {short(rev)}",
                        {"sealed_commit": rev},
                    )
                )
            else:
                out.append(Check("codigo", f"v{v['version']} {rel}", FAIL, "el código sellado no existe en ningún commit"))
    return out


def check_chronology() -> list[Check]:
    out: list[Check] = []
    if git("rev-parse", "--git-dir") is None:
        return [Check("cronologia", "git", SKIP, "no es un repositorio git")]
    for v in VERSIONS:
        if not (ROOT / v["seal"]).exists():
            continue
        freeze = seal_commit(v["seal"])
        if freeze is None:
            out.append(Check("cronologia", f"v{v['version']}", WARN, "sello aún no versionado en git"))
            continue
        for rel in v["results"]:
            if not (ROOT / rel).exists():
                continue
            res = last_commit_touching(rel)
            if res is None:
                out.append(Check("cronologia", f"v{v['version']} {rel}", WARN, "resultado aún no versionado"))
            elif res == freeze:
                out.append(
                    Check(
                        "cronologia",
                        f"v{v['version']} {rel}",
                        WARN,
                        f"sello y resultado en el MISMO commit {short(freeze)}: el orden no es verificable desde git",
                    )
                )
            elif is_strict_ancestor(freeze, res):
                out.append(Check("cronologia", f"v{v['version']} {rel}", OK, f"sello {short(freeze)} → resultado {short(res)}"))
            else:
                out.append(
                    Check("cronologia", f"v{v['version']} {rel}", FAIL, f"resultado {short(res)} NO es posterior al sello {short(freeze)}")
                )
    for version, before, after in ORDERING:
        if not ((ROOT / before).exists() and (ROOT / after).exists()):
            continue
        a, b = first_commit_adding(before), first_commit_adding(after)
        if not a or not b:
            continue
        ok = is_strict_ancestor(a, b)
        out.append(Check("cronologia", f"v{version} {Path(before).name} → {Path(after).name}", OK if ok else FAIL,
                         f"{short(a)} → {short(b)}" if ok else f"{short(b)} no es posterior a {short(a)}"))
    return out


def check_blind_registries() -> list[Check]:
    out: list[Check] = []
    for reg in BLIND_REGISTRIES:
        rp, hp = ROOT / reg["registry"], ROOT / reg["hash_file"]
        if not hp.exists():
            if not reg.get("optional"):
                out.append(Check("ciego", reg["name"], FAIL, f"falta {reg['hash_file']}"))
            continue
        expected = hp.read_text(encoding="utf-8").split()[0]
        if not rp.exists():
            # El registro puede vivir fuera del repo hasta que terminen las lecturas: solo se versiona el hash.
            out.append(Check("ciego", reg["name"], WARN, f"registro aún no revelado; hash sellado {short(expected)}"))
            continue
        eol = match_eol(rp.read_bytes(), expected)
        out.append(Check("ciego", f"{reg['name']}: hash", OK if eol else FAIL, f"{short(expected)} {'coincide (' + eol + ')' if eol else 'NO coincide'}"))
        seal_commit = first_commit_adding(reg["hash_file"])
        for rel in reg["after"]:
            readings = git("log", "--diff-filter=A", "--format=%H", "--", rel)
            if not seal_commit or not readings:
                continue
            first_reading = readings.splitlines()[-1]
            if is_strict_ancestor(seal_commit, first_reading):
                out.append(Check("ciego", f"{reg['name']}: orden", OK, f"hash {short(seal_commit)} → primeras lecturas {short(first_reading)}"))
            else:
                out.append(Check("ciego", f"{reg['name']}: orden", FAIL, "las lecturas no son posteriores al sello"))
    return out


def check_external_evidence() -> list[Check]:
    p = ROOT / EXTERNAL_EVIDENCE
    if not p.exists():
        return []
    out = []
    entries = json.loads(p.read_text(encoding="utf-8"))["versiones"]
    known = {e["version"] for e in entries}
    for v in VERSIONS:
        if (ROOT / v["seal"]).exists() and v["version"] not in known:
            out.append(Check("externo", f"v{v['version']}", WARN, f"sin registro en {EXTERNAL_EVIDENCE}"))
    for e in entries:
        seal, res = e["push_del_sello_utc"], e["push_de_resultados_utc"]
        if seal and res and seal < res:
            out.append(Check("externo", f"v{e['version']}", OK, f"GitHub recibió el sello {seal} y los resultados {res}"))
        else:
            out.append(Check("externo", f"v{e['version']}", WARN, f"sello y resultados llegaron a GitHub en el mismo push ({res}): "
                                                                  "el orden descansa en las fechas de los commits locales"))
    return out


# Análisis sellados que se pueden re-ejecutar sobre el corpus: (script, archivos de resultado).
RERUNNABLE: list[tuple[list[str], list[str]]] = [
    (["analisis/05_metrologia_ciega/metrologia_ciega.py", "--run"], ["analisis/05_metrologia_ciega/resultados.json"]),
    (["analisis/06_consolidacion_items/p02b_consolidacion_items.py", "--run"], ["analisis/06_consolidacion_items/resultados.json"]),
    (["analisis/07_p01b_l2b/l2b.py", "--run"], ["analisis/07_p01b_l2b/resultados.json"]),
    (["analisis/09_v2_2/p07b_metrologia_v2_2.py", "--run"], ["analisis/09_v2_2/p07b_resultados.json"]),
    (["analisis/09_v2_2/p04b_copias_v2_2.py", "--run"], ["analisis/09_v2_2/p04b_resultados.json"]),
    (["-m", "src.p01c"], ["analisis/12_p01c/arithmetic_audit.json", "analisis/12_p01c/errata_cdli.csv", "analisis/12_p01c/comparacion_v2_0.json"]),
    (["-m", "src.p01d"], ["analisis/14_v2_4/p01d/arithmetic_audit.json", "analisis/14_v2_4/p01d/errata_cdli.csv", "analisis/14_v2_4/p01d/comparacion_v2_3.json", "analisis/14_v2_4/p01d/nivel_A.json"]),
    (["-m", "src.p09"], ["analisis/14_v2_4/p09/resultados.json"]),
    (["-m", "src.p01e"], ["analisis/17_v2_5/p01e/arithmetic_audit.json", "analisis/17_v2_5/p01e/errata_cdli.csv", "analisis/17_v2_5/p01e/comparacion_v2_4.json", "analisis/17_v2_5/p01e/nulo_10000.json"]),
    (["-m", "src.p02c"], ["analisis/17_v2_5/p02c/resultados.json"]),
    (["-m", "src.p10"], ["analisis/18_v2_6/p10/resultados.json"]),
    (["-m", "src.p08d", "--evaluar"], ["analisis/18_v2_6/p08d/evaluacion.json"]),
]


def check_rerun() -> list[Check]:
    """Re-ejecuta cada análisis sellado y compara sus resultados, byte a byte (LF), con los de HEAD.
    Los archivos se restauran desde HEAD al terminar, coincidan o no."""
    out: list[Check] = []
    if not (RAW / "MANIFEST.json").exists():
        return [Check("reproduccion", "re-ejecución", SKIP, "requiere data/raw/ (corpus CDLI)")]
    env = {**__import__("os").environ, "PYTHONIOENCODING": "utf-8"}
    for argv, results in RERUNNABLE:
        script = " ".join(argv)
        if not all((ROOT / r).exists() for r in results):
            continue
        try:
            proc = subprocess.run([sys.executable, *argv], cwd=ROOT, capture_output=True, timeout=7200, env=env)
        except subprocess.TimeoutExpired:
            out.append(Check("reproduccion", script, FAIL, "tiempo agotado"))
            continue
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", "replace").strip().splitlines()[-1:] or ["?"]
            out.append(Check("reproduccion", script, FAIL, f"salida {proc.returncode}: {err[0][:120]}"))
            continue
        for rel in results:
            head = git_bytes("HEAD", rel)
            now = (ROOT / rel).read_bytes()
            same = head is not None and head.replace(b"\r\n", b"\n") == now.replace(b"\r\n", b"\n")
            out.append(Check("reproduccion", rel, OK if same else FAIL, "idéntico a HEAD" if same else "DIFIERE de HEAD"))
            if head is not None:
                git("checkout", "HEAD", "--", rel)
    return out


def run_all(rerun: bool = False) -> list[Check]:
    checks: list[Check] = []
    for fn in (check_corpus, check_seals, check_sealed_code, check_chronology, check_external_evidence, check_blind_registries):
        checks.extend(fn())
    if rerun:
        checks.extend(check_rerun())
    return checks


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", type=Path, help="escribe el informe completo en JSON")
    ap.add_argument("--rerun", action="store_true", help="re-ejecuta los análisis sellados (varios minutos) y compara con HEAD")
    args = ap.parse_args(argv)

    checks = run_all(rerun=args.rerun)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    width = max(len(c.name) for c in checks)
    group = None
    for c in checks:
        if c.group != group:
            group = c.group
            print(f"\n[{group}]")
        print(f"  {c.status:<12} {c.name:<{width}}  {c.detail}")
    counts = {s: sum(c.status == s for c in checks) for s in (OK, WARN, FAIL, SKIP)}
    print("\n" + "  ".join(f"{k}: {v}" for k, v in counts.items()))
    if args.json:
        args.json.write_text(
            json.dumps({"counts": counts, "checks": [asdict(c) for c in checks]}, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    return 1 if counts[FAIL] else 0


if __name__ == "__main__":
    raise SystemExit(main())
