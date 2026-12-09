"""P02b (v2.1) — Consolidación partida por partida (hipótesis generada por el par Kushim).

Hipótesis: las consolidaciones por re-listado (B contiene todas las partidas de A y añade otras)
se concentran DENTRO de un mismo archivo (procedencia) más de lo que explica el azar.

Definiciones (pre-registradas, revisadas tras la auditoría adversarial):
  - partida: línea del ANVERSO con numerales y >= 1 signo no numérico, sin daño numérico duro;
    clave = (multiconjunto (signo numérico canónico, cuenta), signos ordenados).
  - tablilla elegible: administrativa con >= MIN_ITEMS (3) partidas.
  - frecuencia de una partida: nº de tablillas elegibles distintas que la contienen.
  - par de contención A ⊂ B: mismo periodo, multiconjunto de A contenido en B, |B| > |A|.
  - COPIA/BORRADOR (se reporta aparte): |B| − |A| <= 1, o par de P04 (significativo o candidato),
    o |A|/|B| >= 0.8, o misma designación.
  - CANDIDATO A CONSOLIDACIÓN: no es copia, |B \\ A| >= 2, |A| >= 3.
  - informativo: A aporta >= 2 partidas distintas con frecuencia <= 5.
Estadístico primario: nº de componentes conexos (unión-búsqueda) de pares candidatos informativos
con A y B de la MISMA procedencia, excluyendo la arista P005375–P005374 (generadora de la hipótesis).
Nulo primario: permutar la etiqueta de procedencia entre tablillas del mismo periodo (1000 perm.).
Nulo secundario (suelo informativo): reparto aleatorio de partidas dentro de procedencia × periodo.
Criterio: p <= 0.01, >= 3 componentes, de >= 2 grupos procedencia × periodo. Evidencia máxima:
'apoyado' (el corpus ya se exploró en la Ronda 3). Control de código: el par Kushim debe salir como
candidato; si no, P02b = 'no_evaluable' (sin re-ajustes en v2.1).
Uso: --selftest | --run (exige v2.1 congelado)
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent

MIN_ITEMS = 3
RARE_FREQ = 5
MIN_RARE = 2
MIN_EXTRA = 2
COPY_RATIO = 0.8
N_NULL = 1000
N_NULL_SHUFFLE = 200
SEED = 20261209
KUSHIM = ("P005375", "P005374")


def tablet_freq(tabs):
    f = Counter()
    for d in tabs.values():
        f.update(set(d["items"]))
    return f


def containment_pairs(tabs: dict[str, dict], freq: Counter, p04: set, by: str = "period") -> list[dict]:
    groups: dict[str, list[str]] = defaultdict(list)
    for p, d in tabs.items():
        groups[d[by]].append(p)
    out = []
    for g, ps in groups.items():
        post = defaultdict(set)
        for p in ps:
            for it in tabs[p]["items"]:
                post[it].add(p)
        for a in ps:
            ia = tabs[a]["items"]
            na = sum(ia.values())
            cands = None
            for it in ia:
                cands = set(post[it]) if cands is None else cands & post[it]
                if not cands:
                    break
            for b in (cands or set()) - {a}:
                ib = tabs[b]["items"]
                nb = sum(ib.values())
                if nb <= na or not all(ib[it] >= n for it, n in ia.items()):
                    continue
                is_copy = (nb - na <= 1 or frozenset((a, b)) in p04 or na / nb >= COPY_RATIO
                           or (tabs[a].get("designation") and tabs[a].get("designation") == tabs[b].get("designation")))
                rare = sum(1 for it in ia if freq[it] <= RARE_FREQ)
                out.append({"A": a, "B": b, "n_A": na, "n_B": nb, "extra": nb - na, "n_rare_items_A": rare,
                            "copia_o_borrador": bool(is_copy),
                            "candidato_consolidacion": bool(not is_copy and nb - na >= MIN_EXTRA),
                            "informativo": rare >= MIN_RARE})
    return out


def components(pairs, label: dict[str, str], exclude=frozenset()):
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    used = []
    for p in pairs:
        if not (p["candidato_consolidacion"] and p["informativo"]):
            continue
        if frozenset((p["A"], p["B"])) in exclude or label[p["A"]] != label[p["B"]]:
            continue
        used.append(p)
        ra, rb = find(p["A"]), find(p["B"])
        if ra != rb:
            parent[ra] = rb
    roots = {}
    for p in used:
        roots.setdefault(find(p["A"]), label[p["A"]])
    return len(roots), len(set(roots.values()))


def run_test(tabs, p04=frozenset(), n_null=N_NULL, n_shuffle=N_NULL_SHUFFLE, seed=SEED):
    freq = tablet_freq(tabs)
    pairs = containment_pairs(tabs, freq, p04)
    label = {p: d["prov"] for p, d in tabs.items()}
    excl = {frozenset(KUSHIM)}
    obs, obs_groups = components(pairs, label, excl)
    rng = random.Random(seed)
    by_period = defaultdict(list)
    for p, d in tabs.items():
        by_period[d["period"]].append(p)
    null = []
    for _ in range(n_null):
        lab = {}
        for per, ps in by_period.items():
            labs = [label[p] for p in ps]
            rng.shuffle(labs)
            lab.update(zip(ps, labs))
        null.append(components(pairs, lab, excl)[0])
    p = (sum(x >= obs for x in null) + 1) / (n_null + 1)
    # suelo informativo: reparto de partidas dentro de procedencia × periodo
    floor = []
    for _ in range(n_shuffle):
        sh = {}
        g = defaultdict(list)
        for q, d in tabs.items():
            g[(d["prov"], d["period"])].append(q)
        for key, ps in g.items():
            pool = [it for q in ps for it, n in tabs[q]["items"].items() for _ in range(n)]
            rng.shuffle(pool)
            i = 0
            for q in ps:
                k = sum(tabs[q]["items"].values())
                sh[q] = {**tabs[q], "items": Counter(pool[i:i + k])}
                i += k
        floor.append(components(containment_pairs(sh, tablet_freq(sh), p04), label, excl)[0])
    kushim = next((x for x in pairs if (x["A"], x["B"]) == KUSHIM), None)
    return {
        "observed_components": obs, "observed_groups": obs_groups,
        "null_label_mean": round(sum(null) / n_null, 3), "null_label_max": max(null), "p_value": p,
        "null_item_shuffle_mean": round(sum(floor) / max(len(floor), 1), 3), "null_item_shuffle_max": max(floor, default=0),
        "kushim_pair": kushim,
        "kushim_detected_as_candidate": bool(kushim and kushim["candidato_consolidacion"]),
        "passes": bool(p <= 0.01 and obs >= 3 and obs_groups >= 2),
        "n_pairs": len(pairs), "n_copias": sum(x["copia_o_borrador"] for x in pairs),
        "n_candidatos": sum(x["candidato_consolidacion"] for x in pairs),
        "pairs": pairs,
    }


def _synth(rng, vocab_weights, n_per_group=80, groups=("g1", "g2", "g3", "g4", "g5", "g6")):
    vocab = [((("N01", k),), (f"S{j}",)) for j in range(400) for k in (1, 2, 3)]
    tabs = {}
    for g in groups:
        for i in range(n_per_group):
            items = Counter(rng.choices(vocab, weights=vocab_weights, k=rng.randint(3, 8)))
            tabs[f"{g}_{i}"] = {"prov": g, "period": "x", "items": items}
    return tabs, vocab


def selftest():
    rng = random.Random(3)
    uni = [1.0] * 1200
    zipf = [1.0 / (r + 1) for r in range(1200)]
    for name, w in (("uniforme", uni), ("zipf", zipf)):
        tabs, vocab = _synth(rng, w)
        r0 = run_test(tabs, n_null=200, n_shuffle=20)
        assert not r0["passes"], (name, {k: v for k, v in r0.items() if k != "pairs"})
    tabs, vocab = _synth(rng, uni)
    rare = [((("N01", 9),), (f"R{j}",)) for j in range(100)]
    for g, n in (("g1", 2), ("g2", 2), ("g3", 2)):  # consolidaciones plantadas dentro del archivo
        for i in range(n):
            a = Counter(rng.sample(rare, 3)) + Counter(rng.sample(vocab, 1))
            for r in a:
                rare.remove(r) if r in rare else None
            tabs[f"{g}_A{i}"] = {"prov": g, "period": "x", "items": a}
            tabs[f"{g}_B{i}"] = {"prov": g, "period": "x", "items": a + Counter(rng.sample(vocab, 3))}
    r1 = run_test(tabs, n_null=200, n_shuffle=20)
    assert r1["passes"] and r1["observed_components"] >= 6, {k: v for k, v in r1.items() if k != "pairs"}
    # tres copias con una línea añadida NO deben contar (demo de la auditoría)
    tabs2, vocab = _synth(rng, uni)
    for i in range(3):
        a = Counter(rng.sample(vocab, 5))
        tabs2[f"g1_C{i}"] = {"prov": "g1", "period": "x", "items": a}
        tabs2[f"g1_D{i}"] = {"prov": "g1", "period": "x", "items": a + Counter(rng.sample(vocab, 1))}
    r2 = run_test(tabs2, n_null=200, n_shuffle=20)
    assert r2["observed_components"] == 0 and not r2["passes"], {k: v for k, v in r2.items() if k != "pairs"}
    print("selftest OK: nulos uniforme/zipf no pasan; plantadas ->", r1["observed_components"],
          "componentes, p =", r1["p_value"], "; copias +1 línea -> 0 componentes")


def build_tabs():
    from run_pipeline import _load_parsed_tablets
    from src.metrology import normalize_numeral_sign
    tabs = {}
    for t in _load_parsed_tablets():
        if not t.is_administrative:
            continue
        items = Counter()
        for e in t.obverse_entries:
            if e.numerals and e.signs and e.numeral_damage != "hard":
                key = (tuple(sorted((normalize_numeral_sign(str(n["sign"]))[0], int(n["count"])) for n in e.numerals)),
                       tuple(sorted(e.signs)))
                items[key] += 1
        if sum(items.values()) >= MIN_ITEMS:
            tabs[t.p_number] = {"prov": t.provenience, "period": t.period, "items": items,
                                "designation": t.designation}
    return tabs


def p04_pairs():
    d = json.loads((ROOT / "outputs" / "copies_audit.json").read_text(encoding="utf-8"))
    return {frozenset((r["p_number_a"], r["p_number_b"])) for r in d.get("significant_pairs", []) + d.get("top_candidate_pairs", [])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if a.run:
        sys.path.insert(0, str(ROOT / "analisis" / "05_metrologia_ciega"))
        from metrologia_ciega import verify_lock
        verify_lock()
        tabs = build_tabs()
        res = run_test(tabs, p04_pairs())
        if not res["kushim_detected_as_candidate"]:
            res["estado"] = "no_evaluable"
        else:
            res["estado"] = "apoyado" if res["passes"] else "negativa"
        res["n_eligible_tablets"] = len(tabs)
        for p in res["pairs"]:
            p.update({"desig_A": tabs[p["A"]]["designation"], "desig_B": tabs[p["B"]]["designation"],
                      "prov_A": tabs[p["A"]]["prov"], "prov_B": tabs[p["B"]]["prov"]})
        (OUT / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({k: v for k, v in res.items() if k != "pairs"}, ensure_ascii=False, indent=1))
        for p in sorted([x for x in res["pairs"] if x["candidato_consolidacion"]], key=lambda x: -x["n_rare_items_A"])[:30]:
            print(p)


if __name__ == "__main__":
    main()
