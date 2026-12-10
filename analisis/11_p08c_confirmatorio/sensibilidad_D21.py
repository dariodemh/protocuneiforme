"""Sensibilidad de la enmienda D21: el evaluador sellado de P08c usando SOLO las lecturas de la primera pasada.

Las 18 lecturas completadas tras el reinicio de cuota son las que tienen transcripciones `*.429.jsonl`
(sus 3 intentos de la primera pasada murieron por HTTP 429 sin salida). Aquí se tratan como no evaluables
y se re-ejecuta `p08c_evaluar.evaluate` sin modificar el código sellado.

Uso: python analisis/11_p08c_confirmatorio/sensibilidad_D21.py --sealed <verdad_sellada.json>
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))


def _module(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def second_pass() -> dict[str, set[str]]:
    return {r: {p.name.split(".")[0] for p in (HERE / "transcripciones" / r).glob("*.429.jsonl")} for r in ("A", "B")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sealed", type=Path, required=True)
    a = ap.parse_args()
    ev = _module("p08c_eval_d21", "p08c_evaluar.py")
    prep = ev._prep()
    prep.verify_lock()
    ev.verify_sealed(a.sealed)
    truth = json.loads(a.sealed.read_text(encoding="utf-8"))
    late = second_pass()
    readings = {r: {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "lecturas" / r).glob("*.json")) if p.stem not in late[r]}
                for r in ("A", "B")}
    tdirs = {r: HERE / "transcripciones" / r for r in ("A", "B")}
    violations = ev.isolation_audit({r: sorted(tdirs[r].glob("*.jsonl")) for r in ("A", "B")}, readings, tdirs)
    labels = {p.stem: bool(json.loads(p.read_text(encoding="utf-8")).get("hay_escritura_moderna")) for p in (HERE / "etiquetas").glob("*.json")}
    res = ev.evaluate(truth, readings, ev.real_closure_factory(prep), ev.real_values_of, violations, labels)
    keep = ("compuerta", "E1_exactitud_en_controles", "E2_kappa", "E_sham", "dc_en_controles", "E3_prueba_primaria", "E4_clasificacion")
    out = {"excluidas_segunda_pasada": {r: sorted(v) for r, v in late.items()}, **{k: res[k] for k in keep}}
    (HERE / "sensibilidad_D21.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
