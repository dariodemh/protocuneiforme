"""Compara, tablilla por tablilla, la réplica en sala limpia de P01 con P01 v2.0 (y con P01c si existe).

Uso: python analisis/10_replicacion_sala_limpia/comparar.py
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def load_ours(path: Path) -> dict[str, dict]:
    d = json.loads(path.read_text(encoding="utf-8"))
    out = {r["p_number"]: {"status": "exacta", "tier": r["damage_tier"], "estructura": r["structure"], "sistema": r["primary_system"]} for r in d["exact_records"]}
    out.update({r["p_number"]: {"status": "discrepancia", "tier": r["damage_tier"], "estructura": r["structure"], "sistema": r["primary_system"],
                                "categoria": r.get("error_category"), "anv": r["obverse_sum"], "rev": r["reverse_sum"]} for r in d["discrepancy_records"]})
    return out


def load_replica() -> dict[str, dict]:
    rows = csv.DictReader((HERE / "replica" / "p01_replica.csv").open(encoding="utf-8"))
    return {r["p_number"]: {"status": "exacta" if r["status"] == "exact_match" else "discrepancia", "tier": r["tier"], "estructura": r["structure"],
                            "sistemas": r["systems"], "anv": r["obverse_sum"], "rev": r["reverse_total"], "no_spec": r["nonspec_structures"]} for r in rows}


def compare(a: dict, b: dict) -> dict:
    keys = sorted(set(a) | set(b))
    cells = Counter((a.get(p, {}).get("status", "no_auditable"), b.get(p, {}).get("status", "no_auditable")) for p in keys)
    both = set(a) & set(b)
    detail = {
        f"{x}|{y}": sorted(p for p in keys if a.get(p, {}).get("status", "no_auditable") == x and b.get(p, {}).get("status", "no_auditable") == y)
        for x, y in cells if x != y
    }
    return {
        "auditables": {"original": len(a), "replica": len(b), "ambas": len(both)},
        "acuerdo_nivel_de_dano": f"{sum(a[p]['tier'] == b[p]['tier'] for p in both)}/{len(both)}",
        "tabla": {f"{x}|{y}": n for (x, y), n in sorted(cells.items())},
        "desacuerdos": detail,
    }


def main() -> None:
    rep = load_replica()
    res = {"v2_0_vs_replica": compare(load_ours(ROOT / "outputs" / "arithmetic_audit.json"), rep)}
    p01c = ROOT / "analisis" / "12_p01c" / "arithmetic_audit.json"
    if p01c.exists():
        res["p01c_vs_replica"] = compare(load_ours(p01c), rep)
    (HERE / "comparacion.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for k, v in res.items():
        print(k, json.dumps({x: v[x] for x in ("auditables", "acuerdo_nivel_de_dano", "tabla")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
