"""P02c (v2.5): ¿qué podía detectar P02? Potencia de la prueba de cadenas entre tablillas y calibración de su nulo.

P02 (v2.0) informó un negativo con dos partes: "0 pares tras BH" y un exceso global ausente (12 enlaces frente a
21,96 esperados). P02c no busca cadenas nuevas: mide qué habría podido ver esa prueba, congelada como estaba.

**A. Compuerta de los pares (exacta, sin azar).** P02 impone a la p de cada par un suelo de 1/n, con n = nodos de
reverso del estrato. Con BH sobre m pares compatibles, para que k pares sean significativos hace falta
p_(k) <= alfa·k/m. `min_simultaneous_pairs` da el menor k alcanzable aun si todos esos pares tuvieran la p mínima
posible. Si ese k supera el 10 % de m, la prueba por pares no era evaluable y "0 pares" no informa.

**Cota por recuento (sin estadística).** Toda cadena del tipo que busca P02 (total idéntico y signo compartido) es
un enlace de P02. Hay 12 enlaces, luego hay como mucho 12 cadenas de ese tipo.

**B. Potencia por inyección.** Se plantan K cadenas verdaderas (el valor de un reverso se copia en una partida
compatible de otra tablilla del mismo estrato) y se aplica el criterio congelado de P02 sin cambiarlo. Decide la
base nula (reversos barajados dentro del estrato: cero cadenas por construcción). La base observada es solo
descriptiva: ya contiene las cadenas que haya y su propio déficit de enlaces, y sería potencia post hoc.
K80 es el menor K de la rejilla con potencia >= 0,80, y con potencia >= 0,80 en todos los K mayores. Si K80 no
supera los enlaces observados, P02 habría visto un número así de cadenas añadidas al fondo que predice su nulo. Eso
no excluye que algunos de los enlaces observados sean cadenas: hay menos coincidencias que ese fondo, y P02 no puede
distinguirlas.

**C. Calibración del nulo (descriptiva).** Lo observado quedó por debajo de la media nula (p = 0,994 en la cola
superior). ¿Se debe a que valor y conectividad están asociados? Estadístico: enlaces esperados si los valores se
barajan solo entre reversos de conectividad parecida (cuatro clases por estrato: los que no tienen partidas
compatibles y los terciles de los demás). Un valor bajo dice que los reversos bien conectados llevan totales que
no coinciden con sus vecinos. Pero elegir un corpus porque tiene déficit ya produce valores bajos sin asociación
alguna, así que se compara con permutaciones de P02 que dan exactamente los mismos enlaces que el corpus: bajo el
nulo, la disposición real es intercambiable con ellas. El resultado puede ser "compatible con", nunca "explica".

No modifica `src/consolidation.py`.

Uso: python -m src.p02c [--selftest] [--out-dir analisis/17_v2_5/p02c]
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import json
import math
import os
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Iterator

from config import FDR_ALPHA, RANDOM_SEED
from src import consolidation as c

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "analisis" / "17_v2_5" / "p02c"
K_GRID: tuple[int, ...] = (0, 2, 5, 8, 10, 12, 14, 16, 20, 30, 40, 60)
REPLICATES = 200
PERMS = 1000  # las de P02 v2.0
CALIBRATION_PERMS = 5000
REF_TARGET = 1999  # permutaciones de referencia con los mismos enlaces que el corpus
REF_CAP = 400_000
MIN_REFERENCE = 100
POWER_TARGET = 0.80
MAX_PAIR_FRACTION = 0.10
BASES = ("observada", "nula")


# --------------------------------------------------------------------------- A. compuerta


def min_simultaneous_pairs(strata: list[tuple[int, int]], alpha: float = FDR_ALPHA) -> int | None:
    """Menor número de pares simultáneamente significativos que BH permite, dado el suelo 1/n de cada estrato.

    `strata`: (nodos de reverso n, pares compatibles). Devuelve None si ninguna cantidad de pares lo logra."""
    m = sum(pairs for _, pairs in strata)
    best = None
    for n, _ in strata:
        floor = 1.0 / n
        available = sum(p for nn, p in strata if 1.0 / nn <= floor + 1e-12)
        need = math.floor(floor * m / alpha + 1e-9) + 1  # P02 exige q < alfa, estricto
        if need <= available and (best is None or need < best):
            best = need
    return best


# --------------------------------------------------------------------------- B. inyección


def compatible_edges(bucket: dict[str, Any], min_shared: int = 1) -> list[tuple[int, int]]:
    return [(i, j) for i, r in enumerate(bucket["rev_nodes"]) for j, o in enumerate(bucket["obv_nodes"])
            if r["p_number"] != o["p_number"] and len(r["signs"] & o["signs"]) >= min_shared]


def shuffle_reverses(strata: dict, rng: random.Random) -> None:
    for key in sorted(strata):
        nodes = strata[key]["rev_nodes"]
        vals = [(n["value_str"], n["value_float"]) for n in nodes]
        rng.shuffle(vals)
        for n, (vs, vf) in zip(nodes, vals):
            n["value_str"], n["value_float"] = vs, vf


def inject(strata: dict, k: int, rng: random.Random) -> int:
    """Copia el valor de k reversos en k partidas compatibles de otras tablillas (pares y partidas distintos)."""
    pool = [(key, i, j) for key in sorted(strata) for i, j in compatible_edges(strata[key])
            if strata[key]["rev_nodes"][i]["value_str"] != strata[key]["obv_nodes"][j]["value_str"]]
    rng.shuffle(pool)
    used_pairs: set = set()
    used_targets: set = set()
    done = 0
    for key, i, j in pool:
        if done == k:
            break
        r, o = strata[key]["rev_nodes"][i], strata[key]["obv_nodes"][j]
        pair = (key, r["p_number"], o["p_number"])
        if pair in used_pairs or (key, j) in used_targets:
            continue
        used_pairs.add(pair)
        used_targets.add((key, j))
        o["value_str"], o["value_float"] = r["value_str"], r["value_float"]
        done += 1
    return done


@contextlib.contextmanager
def _strata_as_input(strata: dict) -> Iterator[None]:
    prev = c._extract_stratum_nodes
    c._extract_stratum_nodes = lambda *_a, **_k: strata
    try:
        yield
    finally:
        c._extract_stratum_nodes = prev


def frozen_p02(strata: dict, n_perms: int, seed: int) -> dict[str, Any]:
    """El P02 congelado (criterio completo) sobre unos estratos dados."""
    with _strata_as_input(strata):
        return c.run_consolidation_audit([], n_permutations=n_perms, seed=seed, out_dir=None)


_W: dict[str, Any] = {}


def _init(strata) -> None:
    _W["strata"] = strata


def _one(task: tuple[str, int, int, int]) -> dict[str, Any]:
    base, k, rep, perms = task
    rng = random.Random(f"{RANDOM_SEED}:{base}:{k}:{rep}")
    strata = copy.deepcopy(_W["strata"])
    if base == "nula":
        shuffle_reverses(strata, rng)
    planted = inject(strata, k, rng)
    r = frozen_p02(strata, perms, rng.randrange(2**31))
    return {"base": base, "k": k, "planted": planted, "detecta": r["passes_protocol"],
            "global": r["global_summary"]["global_significant"], "pares_fdr": r["significant_pairs_fdr"]}


def wilson(x: int, n: int, z: float = 1.959964) -> list[float]:
    p = x / n
    d = 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, mid - half), 4), round(min(1.0, mid + half), 4)]


def k80(curve: list[dict[str, Any]]) -> int | None:
    """Menor K > 0 con potencia >= 0,80 en él y en todos los K mayores de la rejilla."""
    best = None
    for row in sorted((r for r in curve if r.get("alcanzable", True)), key=lambda r: -r["k"]):
        if row["k"] == 0 or row["potencia"] < POWER_TARGET:
            break
        best = row["k"]
    return best


def power(strata: dict, k_grid=K_GRID, reps: int = REPLICATES, perms: int = PERMS, workers: int | None = None) -> dict[str, Any]:
    tasks = [(b, k, r, perms) for b in BASES for k in k_grid for r in range(reps)]
    workers = workers or min(os.cpu_count() or 1, 8)
    if workers == 1:
        _init(strata)
        rows = [_one(t) for t in tasks]
    else:
        with ProcessPoolExecutor(workers, initializer=_init, initargs=(strata,)) as ex:
            rows = list(ex.map(_one, tasks, chunksize=10))
    out: dict[str, Any] = {}
    for b in BASES:
        curve = []
        for k in k_grid:
            g = [x for x in rows if x["base"] == b and x["k"] == k]
            hit = sum(x["detecta"] for x in g)
            planted = [x["planted"] for x in g]
            curve.append({"k": k, "alcanzable": min(planted) == k, "plantadas_min": min(planted), "replicas": len(g),
                          "potencia": round(hit / len(g), 4),
                          # Con K = 0 la base observada es siempre el mismo corpus: un IC no tendría sentido.
                          "ic95": None if b == "observada" and k == 0 else wilson(hit, len(g)),
                          "solo_criterio_global": round(sum(x["global"] for x in g) / len(g), 4),
                          "con_algun_par_fdr": sum(x["pares_fdr"] > 0 for x in g)})
        out[b] = {"curva": curve, "K80": k80(curve)}
    return out


# --------------------------------------------------------------------------- C. calibración


def link_count(edges: list[list[tuple[str, str]]], rev_p: list[str], vals: list[str]) -> int:
    return len({(rev_p[i], p, vals[i]) for i, es in enumerate(edges) for p, v in es if v == vals[i]})


def degree_classes(edges: list[list]) -> list[int]:
    """Tercil del número de vecinos compatibles (0 = sin vecinos, clase propia: no puede enlazar)."""
    deg = sorted(len(e) for e in edges if e)
    if not deg:
        return [0] * len(edges)
    lo, hi = deg[(len(deg) - 1) // 3], deg[(2 * (len(deg) - 1)) // 3]
    return [0 if not e else 1 if len(e) <= lo else 2 if len(e) <= hi else 3 for e in edges]


def _prepare(strata: dict) -> tuple[list, list[list[int]], list[list[str]]]:
    """(vecinos y tablilla de cada reverso, clases de conectividad, valores) de cada estrato, en orden."""
    prepared, classes, values = [], [], []
    for key in sorted(strata):
        b = strata[key]
        edges: list[list] = [[] for _ in b["rev_nodes"]]
        for i, j in compatible_edges(b):
            edges[i].append((b["obv_nodes"][j]["p_number"], b["obv_nodes"][j]["value_str"]))
        prepared.append((edges, [r["p_number"] for r in b["rev_nodes"]], [Counter(v for _p, v in set(e)) for e in edges]))
        classes.append(degree_classes(edges))
        values.append([r["value_str"] for r in b["rev_nodes"]])
    return prepared, classes, values


def total_links(prepared: list, values: list[list[str]]) -> int:
    return sum(link_count(edges, rev_p, vals) for (edges, rev_p, _), vals in zip(prepared, values))


def within_class_links(prepared: list, classes: list[list[int]], values: list[list[str]]) -> float:
    """Enlaces esperados si los valores se barajan solo dentro de cada clase de conectividad (cálculo directo, sin sorteo)."""
    total = 0.0
    for (_edges, _rev_p, wanted), cls, vals in zip(prepared, classes, values):
        for q in (1, 2, 3):
            idx = [i for i, x in enumerate(cls) if x == q]
            if idx:
                have = Counter(vals[i] for i in idx)
                total += sum(have[v] * k for i in idx for v, k in wanted[i].items() if v in have) / len(idx)
    return total


def calibration(strata: dict, n: int = CALIBRATION_PERMS, seed: int = RANDOM_SEED, target: int = REF_TARGET, cap: int = REF_CAP) -> dict[str, Any]:
    rng = random.Random(seed)
    prepared, classes, values = _prepare(strata)
    observed = total_links(prepared, values)
    stat = within_class_links(prepared, classes, values)
    totals, reference, tries = [], [], 0
    while tries < max(n, cap) and (tries < n or len(reference) < target):
        shuffled = [v[:] for v in values]
        for v in shuffled:
            rng.shuffle(v)
        t = total_links(prepared, shuffled)
        if tries < n:
            totals.append(t)
        if t == observed and len(reference) < target:
            reference.append(within_class_links(prepared, classes, shuffled))
        tries += 1
    out: dict[str, Any] = {
        "observado": observed, "permutaciones": n,
        "nulo_P02": {"media": round(sum(totals) / n, 3), "p_superior": round((sum(t >= observed for t in totals) + 1) / (n + 1), 5),
                     "p_inferior": round((sum(t <= observed for t in totals) + 1) / (n + 1), 5)},
        "tamanos_de_clase": [[c.count(q) for q in range(4)] for c in classes],
        "enlaces_esperados_dentro_de_clase": round(stat, 3),
        "referencia": {"sorteos": tries, "con_los_mismos_enlaces": len(reference),
                       "media": round(sum(reference) / len(reference), 3) if reference else None},
    }
    if len(reference) < MIN_REFERENCE:
        return {**out, "p": None, "lectura": "no_evaluable"}
    p = (sum(x <= stat + 1e-9 for x in reference) + 1) / (len(reference) + 1)
    return {**out, "p": round(p, 5), "lectura": "compatible_con_asociacion_valor_conectividad" if p <= 0.05 else "sin_explicacion"}


# --------------------------------------------------------------------------- informe


def run(tablets, k_grid=K_GRID, reps=REPLICATES, perms=PERMS, cal=CALIBRATION_PERMS, workers=None) -> dict[str, Any]:
    strata = c._extract_stratum_nodes(tablets)
    sizes = []
    for key in sorted(strata):
        b = strata[key]
        pairs = {(b["rev_nodes"][i]["p_number"], b["obv_nodes"][j]["p_number"]) for i, j in compatible_edges(b)}
        if pairs:
            sizes.append((len(b["rev_nodes"]), len(pairs)))
    m = sum(p for _, p in sizes)
    kmin = min_simultaneous_pairs(sizes)
    pw = power(strata, k_grid, reps, perms, workers)
    cal_c = calibration(strata, cal)
    bound, null80 = cal_c["observado"], pw["nula"]["K80"]
    fpr = next(r for r in pw["nula"]["curva"] if r["k"] == 0)
    return {
        "protocolo": "P02c (v2.5)",
        "A_compuerta_pares": {"pares_compatibles": m, "estratos_nodos_pares": sizes, "suelo_p": round(1 / max(n for n, _ in sizes), 6),
                              "minimo_de_pares_simultaneos": kmin,
                              "veredicto": "no_evaluable_potencia" if kmin is None or kmin > MAX_PAIR_FRACTION * m else "evaluable"},
        "cota_por_recuento": {"cadenas_maximas": bound, "motivo": "toda cadena con total idéntico y signo compartido es un enlace de P02"},
        "B_potencia": {**pw, "decide": "nula", "tasa_de_falsos_positivos": {"valor": fpr["potencia"], "ic95": fpr["ic95"]},
                       "veredicto_del_negativo_global": "negativo_informativo" if null80 is not None and null80 <= bound else "no_evaluable_potencia"},
        "C_calibracion": cal_c,
        "parametros": {"K": list(k_grid), "replicas": reps, "permutaciones_por_replica": perms, "potencia_objetivo": POWER_TARGET,
                       "K80_maximo_para_negativo_informativo": "enlaces observados", "semilla": RANDOM_SEED},
    }


def synthetic_strata(rng: random.Random, n_tab: int = 60) -> dict:
    """Corpus sintético sin cadenas: valores casi todos distintos y cinco signos de producto."""
    signs = ["P1", "P2", "P3", "P4", "P5"]
    b: dict[str, Any] = {"rev_nodes": [], "obv_nodes": [], "tablet_signs_df": Counter(), "tablets": set()}
    for t in range(n_tab):
        p = f"P{t:06d}"
        b["tablets"].add(p)
        for side, k in (("rev_nodes", 1), ("obv_nodes", 2)):
            for line in range(k):
                v, s = int(10 * 2 ** rng.uniform(0, 7)), rng.choice(signs)
                b["tablet_signs_df"][s] += 1
                b[side].append({"p_number": p, "designation": "", "provenience": "X", "period": "U", "system": "SE", "line_id": str(line),
                                "value_str": str(v), "value_float": float(v), "signs": frozenset([s]), "cdli_url": ""})
    return {("X", "U", "SE"): b}


def selftest() -> None:
    # Compuerta: un estrato de 50 nodos y 664 pares necesita ceil(664/50/0,05) = 266; con 10.000 nodos basta 1–2.
    assert min_simultaneous_pairs([(50, 664)]) == 266
    assert min_simultaneous_pairs([(50, 200), (43, 464)]) == 309, "266 no caben en los 200 pares del estrato con suelo 1/50"
    assert min_simultaneous_pairs([(20000, 664)]) == 1
    assert min_simultaneous_pairs([(40, 400)]) == 201, "con 200 la q es exactamente 0,05 y P02 la rechaza"
    assert min_simultaneous_pairs([(5, 10), (4, 10)]) is None
    # Inyección: planta exactamente k valores, no toca los reversos y no repite pares.
    rng = random.Random(1)
    base = synthetic_strata(rng)
    st = copy.deepcopy(base)
    key = next(iter(st))
    assert inject(st, 7, rng) == 7
    assert [r["value_str"] for r in st[key]["rev_nodes"]] == [r["value_str"] for r in base[key]["rev_nodes"]]
    assert sum(a["value_str"] != b["value_str"] for a, b in zip(st[key]["obv_nodes"], base[key]["obv_nodes"])) == 7
    # Potencia: sin cadenas casi no detecta; con muchas, sí. El original no se modifica.
    before = json.dumps([n["value_str"] for n in base[key]["obv_nodes"]])
    pw = power(base, k_grid=(0, 25), reps=12, perms=60, workers=1)
    assert pw["nula"]["curva"][0]["potencia"] <= 0.34 and pw["nula"]["curva"][1]["potencia"] >= 0.8, pw
    assert json.dumps([n["value_str"] for n in base[key]["obv_nodes"]]) == before
    assert k80([{"k": 0, "potencia": 1}, {"k": 2, "potencia": 0.9}, {"k": 5, "potencia": 0.5}, {"k": 10, "potencia": 0.9}]) == 10
    assert k80([{"k": 0, "potencia": 0}, {"k": 5, "potencia": 0.5}]) is None
    # Calibración: el recuento propio de enlaces es el de P02.
    r = frozen_p02(copy.deepcopy(st), 20, 1)
    cal = calibration(st, 200, target=5, cap=200)
    assert cal["observado"] == r["global_summary"]["observed_links"]
    # Asociación plantada entre valor y conectividad: el nulo de P02 espera de más y el condicional no.
    rows = synthetic_strata(random.Random(3), 60)[key]
    for i, n in enumerate(rows["rev_nodes"]):  # reversos muy conectados: valores únicos; poco conectados: valor común
        n["signs"], n["value_str"] = (frozenset(["C"]), f"u{i}") if i % 2 else (frozenset(["R"]), "30")
    for j, o in enumerate(rows["obv_nodes"]):
        o["signs"], o["value_str"] = (frozenset(["R"]), "77") if j < 3 else (frozenset(["C"]), "30")
    cal2 = calibration({key: rows}, 200, cap=200)
    assert cal2["observado"] == 0 and cal2["nulo_P02"]["media"] > 100 and cal2["enlaces_esperados_dentro_de_clase"] == 0
    assert cal2["lectura"] == "no_evaluable", "un déficit tan extremo no tiene permutaciones de referencia"
    # El valor esperado directo coincide con barajar de verdad dentro de cada clase (reversos de tablillas distintas).
    prep, cls, vals = _prepare(st)
    r2, sim = random.Random(9), 0
    for _ in range(3000):
        w = [v[:] for v in vals]
        for v, cl in zip(w, cls):
            for q in (1, 2, 3):
                idx = [i for i, x in enumerate(cl) if x == q]
                src = [v[i] for i in idx]
                r2.shuffle(src)
                for i, x in zip(idx, src):
                    v[i] = x
        sim += total_links(prep, w)
    assert abs(sim / 3000 - within_class_links(prep, cls, vals)) < 0.25
    # Lo que no cabe se informa en vez de abortar tras horas de cálculo.
    tiny = power(synthetic_strata(random.Random(5), 4), k_grid=(0, 60), reps=2, perms=10, workers=1)["nula"]
    assert tiny["curva"][1]["alcanzable"] is False and tiny["K80"] is None
    print("p02c selftest OK: compuerta exacta, inyección controlada, potencia 0→1, calibración con referencia de iguales enlaces")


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
    tablets = _load_parsed_tablets()
    published = json.loads((ROOT / "outputs/consolidation_chains.json").read_text(encoding="utf-8"))
    strata = c._extract_stratum_nodes(tablets)
    got = (sum(len({(b["rev_nodes"][i]["p_number"], b["obv_nodes"][j]["p_number"]) for i, j in compatible_edges(b)}) for b in strata.values()),
           total_links(*_prepare(strata)[::2]))
    want = (published["total_compatible_tablet_pairs"], published["total_observed_links"])
    if got != want:
        raise SystemExit(f"P02c no parte de los datos de P02: {got} pares y enlaces frente a {want} publicados")
    res = run(tablets)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    (a.out_dir / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
