"""P01e (v2.5): P01d con la jerarquía de subcasos corregida (D30) y un nulo de 10.000 tablas.

**D30. Prefijos de subcaso.** `extract_subcase_groups` (v2.0, sellado) descarta como "padre" cualquier
subcaso cuyo identificador sea prefijo textual de otro. Con diez o más partidas, `b1` es prefijo de `b10`
sin ser su padre: la partida `b1` desaparece de la suma. P01e exige que lo que sigue al prefijo empiece un
nivel nuevo: ni un dígito a continuación de otro dígito (`b1` / `b10`), ni una prima (`b3` / `b3'` son dos
líneas distintas). `b` sigue siendo padre de `b1`, y `b1` de `b1.b01` y `b1a`.

**Nulo de 10.000 tablas.** `run_arithmetic_audit` limita el nulo a 500 tablas y siempre se usaron 200, así
que p = 1/201 era un suelo, no una medida. P01e evalúa 10.000 tablas del mismo generador y la misma semilla
de P01d (las 200 primeras son exactamente las de P01d) y cuenta cuántas igualan o superan lo observado.
Las que lo hagan se listan con sus factores principales: se espera que se parezcan a la tabla publicada.

Todo lo demás es P01d. No modifica ningún archivo sellado: sustituye funciones dentro de un contexto.

Uso: python -m src.p01e [--selftest] [--out-dir analisis/17_v2_5/p01e]
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import random
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Iterator

from src import arithmetic_audit as aa
from src import p01d
from src.atf_parser import CaseEntry

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "analisis" / "17_v2_5" / "p01e"
N_TABLES = 10_000
CHUNK = 125
_ORIG_GROUPS = aa.extract_subcase_groups
# Factores principales que se informan de cada tabla nula que alcanza lo observado.
KEY_SIGNS: dict[str, tuple[str, ...]] = {"S": ("N14", "N34", "N48", "N45"), "SE": ("N14", "N45", "N34", "N48", "N39~a", "N24")}


def is_parent(sid: str, other: str) -> bool:
    """¿`other` es un descendiente de `sid` en la jerarquía de subcasos? (b1 → b1.b01, b1a; no b10 ni b1')"""
    if other == sid or not other.startswith(sid):
        return False
    rest = other[len(sid):]
    if rest[0] == "'":
        return False
    return not (sid[-1].isdigit() and rest[0].isdigit())


def extract_subcase_groups_v25(entries: list[CaseEntry]) -> list[tuple[CaseEntry, list[CaseEntry]]]:
    """`extract_subcase_groups` de v2.0 con la única diferencia de `is_parent` en lugar de `startswith`."""
    by_case: dict[tuple[str, str, str], list[tuple[str, CaseEntry]]] = defaultdict(list)
    for e in entries:
        if e.sub_id:
            by_case[(e.surface, e.column, e.case_id)].append((e.sub_id, e))
    groups: list[tuple[CaseEntry, list[CaseEntry]]] = []
    for items in by_case.values():
        totals = [e for sid, e in items if sid == "a"]
        if len(totals) != 1 or not totals[0].numerals:
            continue
        sids = [sid for sid, _ in items]
        leaves = [e for sid, e in items if not sid.startswith("a") and not any(is_parent(sid, o) for o in sids)]
        num_leaves = [lf for lf in leaves if lf.numerals or lf.numeral_damage == "hard"]
        if num_leaves and all(lf.numerals for lf in num_leaves):
            groups.append((totals[0], num_leaves))
    return groups


@contextlib.contextmanager
def structures_v25() -> Iterator[None]:
    prev = aa.extract_subcase_groups
    with p01d.structures_v24():
        aa.extract_subcase_groups = extract_subcase_groups_v25
        try:
            yield
        finally:
            aa.extract_subcase_groups = prev


@contextlib.contextmanager
def _capture_null_inputs(sink: list) -> Iterator[None]:
    original = aa._evaluate_null_specificity

    def spy(tabs, groups, n_null_tables, seed):
        totals, hits = original(tabs, groups, n_null_tables=n_null_tables, seed=seed)
        sink.append((tabs, groups, totals))
        return totals, hits

    aa._evaluate_null_specificity = spy
    try:
        yield
    finally:
        aa._evaluate_null_specificity = original


def draw_tables(n: int, seed: int = aa.RANDOM_SEED) -> list[dict]:
    """Las n primeras tablas nulas de P01d (mismo generador, misma semilla, fracciones finas reiniciadas)."""
    rng = random.Random(seed)
    with structures_v25():
        return [aa._generate_random_factor_tables(rng) for _ in range(n)]


_W: dict[str, Any] = {}


def _init_worker(tabs, groups, tier_a_keys) -> None:
    _W.update(tabs=tabs, groups=groups, tier_a=tier_a_keys)


def _score_chunk(tables: list[dict]) -> list[tuple[int, int]]:
    """(recuento A+H, recuento solo Nivel A) de cada tabla, con el evaluador sellado de P01."""
    out = []
    with structures_v25():
        prev = aa._generate_random_factor_tables
        try:
            for t in tables:
                aa._generate_random_factor_tables = lambda _rng, _t=t: _t
                totals, hits = aa._evaluate_null_specificity(_W["tabs"], _W["groups"], n_null_tables=1, seed=0)
                out.append((totals[0], sum(k in _W["tier_a"] for k in hits)))
        finally:
            aa._generate_random_factor_tables = prev
    return out


def score_tables(tables, tabs, groups, tier_a_keys, workers: int | None = None) -> list[tuple[int, int]]:
    chunks = [tables[i:i + CHUNK] for i in range(0, len(tables), CHUNK)]
    workers = workers or min(os.cpu_count() or 1, 8)
    if workers == 1:
        _init_worker(tabs, groups, tier_a_keys)
        return [x for ch in chunks for x in _score_chunk(ch)]
    with ProcessPoolExecutor(workers, initializer=_init_worker, initargs=(tabs, groups, tier_a_keys)) as ex:
        return [x for r in ex.map(_score_chunk, chunks) for x in r]


def tier_a_keys(tabs, groups) -> frozenset[str]:
    """Unidades de Nivel A: tablillas por p_number y grupos intra-caso por case_key (las claves de `eq_null_hits`)."""
    keys = {t.p_number for t, _o, _r, _c in tabs if aa._entries_tier(t.obverse_entries + t.reverse_entries, t.surface_lacunae, ("obverse", "reverse")) == "A"}
    keys |= {k for k, header, leaves, _c in groups if aa._entries_tier([header, *leaves], {}, ()) == "A"}
    return frozenset(keys)


def summarize(observed: int, totals: list[int]) -> dict[str, Any]:
    n, reach = len(totals), sum(t >= observed for t in totals)
    hist: dict[int, int] = defaultdict(int)
    for t in totals:
        hist[t] += 1
    return {
        "observado": observed, "tablas": n, "nulo_media": round(sum(totals) / n, 3), "nulo_minimo": min(totals),
        "nulo_maximo": max(totals), "tablas_que_alcanzan_lo_observado": reach, "p": round((reach + 1) / (n + 1), 6),
        "pasa": (reach + 1) / (n + 1) <= 0.01, "histograma": {str(k): hist[k] for k in sorted(hist)},
    }


def run(tablets, out: Path | None = None, n_tables: int = N_TABLES, workers: int | None = None) -> dict[str, Any]:
    sink: list = []
    with structures_v25(), _capture_null_inputs(sink):
        summary = aa.run_arithmetic_audit(tablets, out_dir=out)
    tabs, groups, first = sink[0]
    keys = tier_a_keys(tabs, groups)
    tables = draw_tables(n_tables)
    scores = score_tables(tables, tabs, groups, keys, workers)
    ah, a = [s[0] for s in scores], [s[1] for s in scores]
    assert ah[:len(first)] == first[:n_tables], "las primeras tablas deben ser las de la auditoría"
    obs, obs_a = summary["total_nontrivial_equations"], summary["total_nontrivial_tier_A"]
    pub = {s: {k: str(aa.METROLOGY_SYSTEMS[s][k]) for k in ks} for s, ks in KEY_SIGNS.items()}

    def factors(i: int) -> dict[str, Any]:
        t = tables[i]
        same = [f"{s}:{k}" for s, ks in KEY_SIGNS.items() for k in ks if str(t[s][k]) == pub[s][k]]
        return {"tabla": i, "A_y_H": ah[i], "Nivel_A": a[i], "coincide_con_lo_publicado": same,
                **{s: {k: str(t[s][k]) for k in ks} for s, ks in KEY_SIGNS.items()}}

    top = sorted(range(n_tables), key=lambda i: (-ah[i], i))[:20]
    return {
        "summary": summary,
        "nulo": {
            "protocolo": "P01e (v2.5)", "A_y_H": summarize(obs, ah), "Nivel_A": summarize(obs_a, a),
            "publicado": pub,
            "tablas_que_alcanzan_lo_observado": [factors(i) for i in range(n_tables) if ah[i] >= obs],
            "veinte_tablas_mas_altas": [factors(i) for i in top],
        },
    }


def selftest() -> None:
    def E(sub, n, sign="N01"):
        return CaseEntry(surface="obverse", column="1", line_id=f"1.{sub}", raw_text="", numerals=[{"sign": sign, "count": n}])

    assert is_parent("b", "b1") and is_parent("b1", "b1.b01") and is_parent("b1", "b1a") and is_parent("b1", "b1A1")
    assert not is_parent("b1", "b10") and not is_parent("b3", "b3'") and not is_parent("b1", "b1") and not is_parent("b2", "b1")
    ten = [E("a", 10)] + [E(f"b{i}", 1) for i in range(1, 11)]
    assert len(_ORIG_GROUPS(ten)[0][1]) == 9, "es el defecto D30 documentado"
    assert len(extract_subcase_groups_v25(ten)[0][1]) == 10
    nested = [E("a", 5), E("b", 5), E("b1", 2), E("b2", 3)]
    ids = [[e.sub_id for e in g[1]] for g in (extract_subcase_groups_v25(nested)[0], _ORIG_GROUPS(nested)[0])]
    assert ids[0] == ids[1] == ["b1", "b2"], "sin prefijos ambiguos, igual que v2.0"
    assert aa.extract_subcase_groups is _ORIG_GROUPS
    with structures_v25():
        assert aa.extract_subcase_groups is extract_subcase_groups_v25
        assert aa._check_tablet_structures is p01d.check_structures_v24
    assert aa.extract_subcase_groups is _ORIG_GROUPS and aa.METROLOGY_SYSTEMS["SE"] is p01d._ORIG_SE
    s = summarize(5, [1, 2, 5, 9])
    assert s["tablas_que_alcanzan_lo_observado"] == 2 and s["p"] == 0.6 and s["pasa"] is False
    assert draw_tables(5) == draw_tables(8)[:5], "las tablas no dependen de cuántas se pidan"
    print("p01e selftest OK: jerarquía b1/b10 corregida, contexto restaurado, p con empates en contra, tablas estables")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    from run_pipeline import _load_parsed_tablets
    from src.protocol_lock import verify_v2_5

    verify_v2_5()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    tablets = _load_parsed_tablets()
    res = run(tablets, a.out_dir)
    old = json.loads((ROOT / "analisis/14_v2_4/p01d/arithmetic_audit.json").read_text(encoding="utf-8"))
    new = json.loads((a.out_dir / "arithmetic_audit.json").read_text(encoding="utf-8"))
    cmp = p01d.compare_with_v23(new, old)
    cmp = json.loads(json.dumps(cmp).replace("v2_4", "v2_5").replace("v24", "v25").replace("v2_3", "v2_4").replace("v23", "v24"))
    changed_groups = sum(
        [len(x[1]) for x in _ORIG_GROUPS(t.entries)] != [len(x[1]) for x in extract_subcase_groups_v25(t.entries)]
        for t in tablets
    )
    cmp["tablillas_con_grupos_distintos_por_D30"] = changed_groups
    (a.out_dir / "comparacion_v2_4.json").write_text(json.dumps(cmp, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (a.out_dir / "nulo_10000.json").write_text(json.dumps(res["nulo"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for k in ("A_y_H", "Nivel_A"):
        print(k, {x: y for x, y in res["nulo"][k].items() if x != "histograma"})
    print({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in cmp.items()})


if __name__ == "__main__":
    main()
