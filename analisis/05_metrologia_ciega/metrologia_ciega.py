"""P07 (v2.1) — Metrología sin valores: el corpus resuelve sus propios factores de conversión.

Cada ecuación contable es lineal y homogénea en los valores desconocidos de los signos:
    Σ_s c_s · v_s = 0,   c_s = cuenta en el lado "total" − cuenta en el lado "partidas".
Fijada la unidad de cada clase, los signos se resuelven por "pelado": las ecuaciones con un único
signo desconocido votan su valor; vota cada UNIDAD INDEPENDIENTE (clúster de tablillas unidas
por pares de copia de P04), no cada ecuación.

Dato previo admitido: la asignación de signos a sistemas (Englund/Damerow) y la unidad de cada
clase. NO se usa ninguna tabla de valores. ("sin valores numéricos", no "ciego" en sentido fuerte.)

Revisión pre-congelamiento (auditoría adversarial, v2.1): voto por unidad; L1 solo con anverso de
primer nivel y reverso de una línea; incógnitas restringidas por clase; tablillas con signos
exclusivos de dos clases, descartadas; nulo condicional por ronda; BH sobre los 31 objetivos;
N_NULL = 10 000; controles por clase; control semi-sintético para clases sin control; control
negativo con tablillas EN; hold-out por clúster y por objetivo; estabilidad deja-uno-fuera.

Uso: --selftest (sintético) | --run (corpus; exige v2.1 congelado y hashes de código)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent

# ---------------------------------------------------------------- parámetros pre-registrados
MIN_SUPPORT = 3          # unidades independientes mínimas
MIN_SHARE = 0.5
DOMINANCE = 2.0
N_NULL = 10_000          # nulo condicional por ronda
N_NULL_HOLDOUT = 1000
N_SEMISYN = 100
SEMISYN_MIN_RECOVERY = 0.8
ALPHA = 0.01             # q_BH sobre la familia de 31 objetivos
SEED = 20261209
HOLDOUT_MOD, HOLDOUT_CUT = 10, 7
ALT_FACTORS = (2, 3, 4, 5, 6, 10, 12)
ROUND = 9                # redondeo de valores en el nulo (float)

UNITS = {"S": "N01", "SE": "N01", "GAN2": "N01", "B": "N01", "S'": "N02"}
CONTROL = {
    "S": {"N14": Fraction(10), "N34": Fraction(60), "N48": Fraction(600), "N45": Fraction(3600)},
    "SE": {"N39~a": Fraction(1, 5), "N24": Fraction(1, 10), "N14": Fraction(6), "N45": Fraction(60),
           "N34": Fraction(180), "N48": Fraction(1800), "N04": Fraction(1), "N05": Fraction(1),
           "N03": Fraction(1), "N19": Fraction(6), "N20": Fraction(6), "N18": Fraction(6)},
    "B": {"N14": Fraction(10), "N34": Fraction(60)},
}
TARGETS = {
    "S": ["N50"], "B": ["N51", "N54", "N56"], "S'": ["N15", "N35"],
    "GAN2": ["N22", "N14", "N50", "N45", "N08"],
    "SE": ["N16", "N26", "N27", "N28", "N29~a", "N29~b", "N29~c", "N30~a", "N30~c", "N37", "N24~b",
           "N41", "N42~a", "N25", "N24~a", "N40", "N46", "N47", "N36", "N49"],
}
ALLOWED = {c: {UNITS[c]} | set(CONTROL.get(c, {})) | set(TARGETS[c]) for c in UNITS}
SEMISYN_CLASSES = ("B", "S'", "GAN2")   # clases sin control completo


@dataclass
class Eq:
    key: str
    p_number: str
    cls: str
    kind: str
    tier: str
    period: str
    side_items: Counter = field(default_factory=Counter)
    side_total: Counter = field(default_factory=Counter)
    unit: str = ""

    def coef(self) -> dict[str, int]:
        c = Counter(self.side_total)
        c.subtract(self.side_items)
        return {s: v for s, v in c.items() if v != 0}


# ---------------------------------------------------------------- votación por unidad
def _single_unknown_votes(eqs, known, only: str | None = None):
    """votes[u][valor] = nº de unidades cuyo voto mayoritario es ese valor (empate -> abstención)."""
    per = defaultdict(lambda: defaultdict(Counter))
    for e in eqs:
        c = e.coef()
        unk = [s for s in c if s not in known]
        if len(unk) != 1 or (only and unk[0] != only):
            continue
        u = unk[0]
        k = sum((Fraction(v) * known[s] for s, v in c.items() if s in known), Fraction(0))
        if k == 0:
            continue
        val = -k / c[u]
        if val > 0:
            per[u][e.unit or e.p_number][val] += 1
    votes: dict[str, Counter] = defaultdict(Counter)
    for u, units in per.items():
        for _, cnt in units.items():
            top = cnt.most_common(2)
            if len(top) > 1 and top[0][1] == top[1][1]:
                continue
            votes[u][top[0][0]] += 1
    return votes


def peel(eqs: list[Eq], unit: str, init: dict | None = None):
    known: dict[str, Fraction] = dict(init or {unit: Fraction(1)})
    history = []
    while True:
        votes = _single_unknown_votes(eqs, known)
        best = None
        for u, cnt in votes.items():
            top = cnt.most_common(2)
            n1, n2, tot = top[0][1], (top[1][1] if len(top) > 1 else 0), sum(cnt.values())
            if n1 >= MIN_SUPPORT and n1 / tot >= MIN_SHARE and n1 >= DOMINANCE * n2:
                cand = ((n1, n1 / tot, u), u, top[0][0], n1, tot, n2)  # desempate: apoyo, cuota, nombre
                if best is None or cand[0] > best[0]:
                    best = cand
        if best is None:
            unresolved = {u: [(str(v), n) for v, n in cnt.most_common(4)] for u, cnt in votes.items()}
            return known, history, unresolved
        _, u, v, n1, tot, n2 = best
        history.append({"round": len(history) + 1, "sign": u, "value": str(v), "support_units": n1,
                        "votes_units_total": tot, "runner_up_units": n2,
                        "known_before": {s: str(x) for s, x in known.items()}})
        known[u] = v


# ---------------------------------------------------------------- nulo condicional por ronda (numpy)
class NullEngine:
    def __init__(self, eqs: list[Eq], seed: int):
        self.signs = sorted({s for e in eqs for s in list(e.side_items) + list(e.side_total)})
        self.idx = {s: i for i, s in enumerate(self.signs)}
        n, m = len(eqs), len(self.signs)
        self.I = np.zeros((n, m), dtype=np.int64)
        self.T = np.zeros((n, m), dtype=np.int64)
        for i, e in enumerate(eqs):
            for s, v in e.side_items.items():
                self.I[i, self.idx[s]] = v
            for s, v in e.side_total.items():
                self.T[i, self.idx[s]] = v
        self.p = np.array([e.p_number for e in eqs])
        self.u = np.array([e.unit or e.p_number for e in eqs])
        self.rng = np.random.default_rng(seed)
        self.n = n

    def _derangement(self):
        """Permutación sin puntos fijos de tablilla (p_number distinto)."""
        perm = self.rng.permutation(self.n)
        for _ in range(50):
            bad = np.where(self.p[perm] == self.p)[0]
            if bad.size == 0:
                return perm
            for i in bad:
                j = self.rng.integers(self.n)
                perm[i], perm[j] = perm[j], perm[i]
        return perm

    def null_support(self, u: str, known: dict[str, Fraction], n_null: int) -> np.ndarray:
        if self.n < 3 or u not in self.idx:
            return np.zeros(0)
        kcols = [self.idx[s] for s in known if s in self.idx]
        kval = np.array([float(known[s]) for s in known if s in self.idx])
        ucol = self.idx[u]
        unk_cols = [j for j in range(len(self.signs)) if j not in kcols]
        out = np.zeros(n_null, dtype=np.int64)
        for r in range(n_null):
            C = self.T[self._derangement()] - self.I
            nz = C[:, unk_cols] != 0
            rows = np.where((nz.sum(1) == 1) & (C[:, ucol] != 0))[0]
            if rows.size == 0:
                continue
            k = C[rows][:, kcols] @ kval if kcols else np.zeros(rows.size)
            val = np.round(-k / C[rows, ucol], ROUND)
            ok = val > 0
            per: dict = defaultdict(Counter)
            for unit, v in zip(self.u[rows][ok], val[ok]):
                per[unit][v] += 1
            votes = Counter()
            for cnt in per.values():
                top = cnt.most_common(2)
                if len(top) > 1 and top[0][1] == top[1][1]:
                    continue
                votes[top[0][0]] += 1
            out[r] = max(votes.values()) if votes else 0
        return out


def bh(pvals: dict[str, float]) -> dict[str, float]:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    q, prev = {}, 1.0
    for rank in range(m, 0, -1):
        k, p = items[rank - 1]
        prev = min(prev, p * m / rank)
        q[k] = prev
    return q


def fully_determined(eqs, table):
    out = []
    for e in eqs:
        c = e.coef()
        if c and all(s in table for s in c):
            out.append(sum((Fraction(v) * table[s] for s, v in c.items()), Fraction(0)) == 0)
    return out


def count_exact(eqs, table, restrict: set | None = None) -> int:
    n = 0
    for e in eqs:
        c = e.coef()
        if not c or any(s not in table for s in c) or (restrict is not None and any(s not in restrict for s in c)):
            continue
        n += sum((Fraction(v) * table[s] for s, v in c.items()), Fraction(0)) == 0
    return n


def stability(eqs, known, unit):
    """Deja-uno-fuera: re-vota cada signo con los demás fijos."""
    out = {}
    for s in known:
        if s == unit:
            continue
        others = {k: v for k, v in known.items() if k != s}
        votes = _single_unknown_votes(eqs, others, only=s).get(s, Counter())
        top = votes.most_common(1)
        out[s] = {"winner": str(top[0][0]) if top else None, "units": top[0][1] if top else 0,
                  "stable": bool(top) and top[0][0] == known[s]}
    return out


# ---------------------------------------------------------------- semi-sintético
def canonical_total(value: Fraction, table: dict[str, Fraction]):
    tot, rem = Counter(), value
    for s, v in sorted(table.items(), key=lambda kv: -kv[1]):
        q = rem // v
        if q:
            tot[s] = int(q)
            rem -= q * v
    return tot if rem == 0 else None


def semisynthetic(eqs, cls, unit, planted_tables, corrupt_frac, rng: random.Random):
    """Totales reescritos con una tabla plantada; fracción corrupta como en S/SE. Devuelve tasa de recuperación."""
    rec, tried, wrong = 0, 0, 0
    for tb in planted_tables:
        sim = []
        for e in eqs:
            if any(s not in tb for s in e.side_items):
                continue
            val = sum((tb[s] * c for s, c in e.side_items.items()), Fraction(0))
            tot = canonical_total(val, tb)
            if tot:
                sim.append(Eq(e.key, e.p_number, cls, e.kind, e.tier, e.period, e.side_items, tot, e.unit))
        if len(sim) < 3:
            continue
        k = int(round(corrupt_frac * len(sim)))
        for i in rng.sample(range(len(sim)), k):
            j = rng.randrange(len(sim))
            sim[i] = Eq(sim[i].key, sim[i].p_number, cls, "corrupt", "A", "", sim[i].side_items,
                        sim[j].side_total, sim[i].unit)
        known, _, _ = peel(sim, unit)
        for s in TARGETS[cls]:
            if s in tb and any(s in e.side_items or s in e.side_total for e in sim):
                tried += 1
                if s in known:
                    rec += known[s] == tb[s]
                    wrong += known[s] != tb[s]
    return {"tried": tried, "recovered_exact": rec, "recovered_wrong": wrong,
            "rate": (rec / tried) if tried else None}


# ---------------------------------------------------------------- corpus
def _union_find(pairs):
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in pairs:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    return find


def copy_pairs():
    d = json.loads((ROOT / "outputs" / "copies_audit.json").read_text(encoding="utf-8"))
    return [(r["p_number_a"], r["p_number_b"]) for r in d.get("significant_pairs", []) + d.get("top_candidate_pairs", [])]


def classify(nsigns: set[str], all_signs, all_numerals):
    from src.metrology import SE_SUBSYSTEMS, has_gan2_gate
    excl = {"SE": set(SE_SUBSYSTEMS) - {"N01", "N14", "N34", "N45", "N48"},
            "B": {"N51", "N54", "N56"}, "S'": {"N02", "N15", "N35"}, "GAN2": {"N22"}}
    hit = {c for c, ex in excl.items() if nsigns & ex}
    if has_gan2_gate(all_signs, all_numerals):
        hit.add("GAN2")
    if len(hit) >= 2:
        return None
    return hit.pop() if hit else "S"


def build_equations(tablets, en_only: bool = False):
    from src.arithmetic_audit import _entries_tier
    from src.atf_parser import extract_subcase_groups
    from src.metrology import EN_CLUSTER_SIGNS, normalize_numeral_sign

    def canon(n):
        return normalize_numeral_sign(str(n["sign"]))[0]

    def side(entries):
        c = Counter()
        for e in entries:
            for n in e.numerals:
                c[canon(n)] += int(n["count"])
        return c

    find = _union_find(copy_pairs())
    eqs: list[Eq] = []
    for t in tablets:
        if not t.is_administrative:
            continue
        nums = [n for e in t.entries for n in e.numerals]
        nsigns = {canon(n) for n in nums}
        is_en = bool(nsigns & (EN_CLUSTER_SIGNS - {"N08"}))
        if en_only != is_en:
            continue
        cls = "EN" if en_only else classify(nsigns, [s for e in t.entries for s in e.signs], nums)
        if cls is None:
            continue
        if not en_only and cls != "GAN2" and "N08" in nsigns:
            continue
        unit = find(t.p_number)
        groups = extract_subcase_groups(t.entries)
        leaf_ids = {id(lf) for h, lvs in groups if h.numerals for lf in lvs}
        obv = [e for e in t.obverse_entries if e.numerals and id(e) not in leaf_ids]
        rev = [e for e in t.reverse_entries if e.numerals]
        if obv and len(rev) == 1:
            tier = _entries_tier(t.obverse_entries + t.reverse_entries, t.surface_lacunae, ("obverse", "reverse"))
            if tier != "broken":
                eqs.append(Eq(f"{t.p_number}:L1", t.p_number, cls, "L1", tier, t.period, side(obv), side(rev), unit))
        if en_only:
            continue
        for header, leaves in groups:
            if len(leaves) < 2 or not header.numerals or not all(lf.numerals for lf in leaves):
                continue
            grp = [header, *leaves]
            if _entries_tier(grp, {}, ()) == "broken":
                continue
            eqs.append(Eq(f"{t.p_number}:{header.surface}:{header.column}:{header.case_id}", t.p_number, cls,
                          "intra_case", _entries_tier(grp, {}, ()), t.period, side(leaves), side([header]), unit))
    if en_only:
        return [e for e in eqs if e.coef()]
    return [e for e in eqs if e.coef() and set(e.side_items) | set(e.side_total) <= ALLOWED[e.cls]]


def is_test(e: Eq) -> bool:
    return int(hashlib.sha256(e.unit.encode()).hexdigest(), 16) % HOLDOUT_MOD >= HOLDOUT_CUT


def control_check(cls, known):
    ctrl = CONTROL.get(cls, {})
    rec = {s: known[s] for s in ctrl if s in known}
    wrong = [f"{s}={rec[s]} (verificado {ctrl[s]})" for s in rec if rec[s] != ctrl[s]]
    exact = [s for s in rec if rec[s] == ctrl[s]]
    if cls == "S":
        ok = {"N14", "N34"} <= set(exact) and not wrong
    elif cls == "SE":
        ok = len(set(exact) & {"N39~a", "N24", "N14", "N45", "N34", "N48"}) >= 5 and not wrong
    elif cls == "B":
        ok = not wrong
    else:
        ok = None
    return {"recovered": {s: str(v) for s, v in rec.items()}, "exact": exact, "wrong": wrong, "pass": ok}


def analyse(eqs, eqs_en, random_tables, n_null=N_NULL, seed=SEED):
    res = {"params": {k: globals()[k] for k in ("MIN_SUPPORT", "MIN_SHARE", "DOMINANCE", "N_NULL", "N_NULL_HOLDOUT",
                                                 "N_SEMISYN", "SEMISYN_MIN_RECOVERY", "ALPHA", "SEED")},
           "classes": {}}
    rng = random.Random(seed)
    closure_SSE = []
    for cls, unit in UNITS.items():
        ce = [e for e in eqs if e.cls == cls]
        known, hist, unresolved = peel(ce, unit)
        eng = NullEngine(ce, seed)
        for h in hist:
            kb = {s: Fraction(v) for s, v in h["known_before"].items()}
            ns = eng.null_support(h["sign"], kb, n_null)
            h["p_null"] = (int((ns >= h["support_units"]).sum()) + 1) / (ns.size + 1) if ns.size else None
            h["null_mean_units"] = round(float(ns.mean()), 3) if ns.size else None
            h["null_max_units"] = int(ns.max()) if ns.size else None
            del h["known_before"]
        fd = fully_determined(ce, known)
        if cls in ("S", "SE"):
            closure_SSE += fd
        train = [e for e in ce if not is_test(e)]
        test = [e for e in ce if is_test(e)]
        k_train, _, _ = peel(train, unit)
        common = set(k_train)
        ho = {"n_train_eqs": len(train), "n_test_eqs": len(test),
              "test_exact_train_table": count_exact(test, k_train, common)}
        rt = [count_exact(test, tb.get(cls, {}), common) for tb in random_tables[:N_NULL_HOLDOUT]]
        if rt:
            ho.update({"test_exact_null_mean": round(sum(rt) / len(rt), 3), "test_exact_null_max": max(rt),
                       "p_holdout": (sum(x >= ho["test_exact_train_table"] for x in rt) + 1) / (len(rt) + 1)})
        per_target = {}
        for s in TARGETS[cls]:
            if s not in k_train:
                continue
            v = k_train[s]
            rel = [e for e in test if s in e.coef() and all(x in k_train for x in e.coef())]
            def closes(val):
                tb = {**k_train, s: val}
                return sum(fully_determined(rel, tb))
            alts = {str(v * f): closes(v * f) for f in ALT_FACTORS} | {str(v / f): closes(v / f) for f in ALT_FACTORS}
            n_ok = closes(v)
            per_target[s] = {"value_train": str(v), "test_eqs": len(rel), "closes": n_ok,
                             "best_alternative": max(alts.values()) if alts else 0,
                             "pass": n_ok >= 2 and n_ok > max(alts.values(), default=0)}
        ho["per_target"] = per_target
        by_period = {}
        for per in sorted({e.period for e in ce}):
            kp, _, _ = peel([e for e in ce if e.period == per], unit)
            by_period[per] = {s: str(v) for s, v in kp.items()}
        res["classes"][cls] = {
            "n_equations": len(ce), "n_units": len({e.unit for e in ce}), "n_tier_A": sum(e.tier == "A" for e in ce),
            "unit": unit, "solved": {s: str(v) for s, v in known.items()}, "history": hist,
            "unresolved_votes": unresolved, "control": control_check(cls, known),
            "closure_rate_fully_determined": (sum(fd) / len(fd)) if fd else None, "n_fully_determined": len(fd),
            "stability": stability(ce, known, unit), "holdout": ho, "by_period": by_period,
        }
    corrupt = 1 - (sum(closure_SSE) / len(closure_SSE)) if closure_SSE else 0.5
    res["corrupt_fraction_used_in_semisynthetic"] = round(corrupt, 4)
    for cls in SEMISYN_CLASSES:
        ce = [e for e in eqs if e.cls == cls]
        planted = [{k: v for k, v in tb.get(cls, {}).items()} for tb in random_tables[:N_SEMISYN]]
        if cls == "GAN2":  # N08 no está en el generador: valor plantado aleatorio coherente
            for tb in planted:
                tb["N08"] = Fraction(rng.choice((2, 3, 4, 5, 6)), 1) if rng.random() < 0.5 else Fraction(1, rng.choice((2, 3, 4)))
        r = semisynthetic(ce, cls, UNITS[cls], planted, corrupt, rng)
        r["evaluable"] = bool(r["rate"] is not None and r["rate"] >= SEMISYN_MIN_RECOVERY)
        res["classes"][cls]["semisynthetic"] = r
    # control negativo: tablillas EN (el reverso no es un total)
    en_unit = Counter(s for e in eqs_en for s in list(e.side_items) + list(e.side_total)).most_common(1)
    neg = {"n_equations": len(eqs_en)}
    if en_unit:
        u0 = en_unit[0][0]
        kn, hi, _ = peel(eqs_en, u0)
        eng = NullEngine(eqs_en, seed + 1)
        ps = {}
        for h in hi:
            kb = {s: Fraction(v) for s, v in h["known_before"].items()}
            ns = eng.null_support(h["sign"], kb, 1000)
            ps[h["sign"]] = (int((ns >= h["support_units"]).sum()) + 1) / (ns.size + 1) if ns.size else 1.0
            del h["known_before"]
        q = bh(ps) if ps else {}
        neg.update({"unit": u0, "accepted": hi, "q": q, "n_q_le_alpha": sum(v <= ALPHA for v in q.values()),
                    "pass": sum(v <= ALPHA for v in q.values()) == 0})
    res["negative_control_EN"] = neg
    # familia BH: 31 objetivos
    pv = {}
    for cls, signs in TARGETS.items():
        hist = {h["sign"]: h for h in res["classes"][cls]["history"]}
        for s in signs:
            pv[f"{cls}:{s}"] = hist[s]["p_null"] if s in hist and hist[s]["p_null"] is not None else 1.0
    q = bh(pv)
    tg = {}
    for cls, signs in TARGETS.items():
        C = res["classes"][cls]
        hist = {h["sign"]: h for h in C["history"]}
        ctrl_ok = C["control"]["pass"]
        semi_ok = C.get("semisynthetic", {}).get("evaluable", True)
        for s in signs:
            key = f"{cls}:{s}"
            h = hist.get(s)
            if not semi_ok or ctrl_ok is False or len([e for e in eqs if e.cls == cls]) < 3:
                estado = "no_evaluable"
            elif h is None:
                estado = "no_resuelto"
            else:
                stable = C["stability"].get(s, {}).get("stable", False)
                ho_ok = C["holdout"]["per_target"].get(s, {}).get("pass", False)
                estado = ("resuelto" if q[key] <= ALPHA and stable and ho_ok and neg.get("pass", False)
                          else "candidato_no_confirmado")
            tg[key] = {"estado": estado, "value": h["value"] if h else None,
                       "support_units": h["support_units"] if h else 0, "p_null": pv[key], "q_bh": round(q[key], 6),
                       "votos_si_no_aceptado": None if h else C["unresolved_votes"].get(s)}
    res["targets"] = tg
    return res


# ---------------------------------------------------------------- prueba sintética
def _synthetic(rng, truth, n_ok, n_bad, maxc):
    signs = list(truth)
    eqs = []
    for i in range(n_ok):
        items = Counter()
        for _ in range(rng.randint(2, 6)):
            s = rng.choice(signs[: rng.randint(1, len(signs))])
            items[s] += rng.randint(1, maxc[s])
        val = sum(truth[s] * c for s, c in items.items())
        tot = canonical_total(val, truth)
        eqs.append(Eq(f"ok{i}", f"T{i}", "S", "L1", "A", "x", items, tot, f"T{i}"))
    for i in range(n_bad):
        eqs.append(Eq(f"bad{i}", f"B{i}", "S", "L1", "A", "x", Counter({rng.choice(signs): rng.randint(1, 5)}),
                      Counter({rng.choice(signs): rng.randint(1, 5)}), f"B{i}"))
    return [e for e in eqs if e.coef()]


def selftest():
    rng = random.Random(1)
    truth = {"N01": Fraction(1), "N14": Fraction(10), "N34": Fraction(60), "N48": Fraction(600)}
    eqs = _synthetic(rng, truth, 60, 40, {"N01": 9, "N14": 5, "N34": 9, "N48": 5})
    known, hist, _ = peel(eqs, "N01")
    assert known == truth, (known, hist)
    eng = NullEngine(eqs, 2)
    for h in hist:
        ns = eng.null_support(h["sign"], {s: Fraction(v) for s, v in h["known_before"].items()}, 300)
        assert h["support_units"] > ns.max(), (h["sign"], h["support_units"], ns.max())
    k2, h2, _ = peel(eqs[60:], "N01")
    assert len(h2) <= 1, h2
    # el mismo error repetido en 3 sub-casos de UNA tablilla no debe resolverse (voto por unidad)
    rep = [Eq(f"r{i}", "P1", "S", "intra_case", "A", "x", Counter({"N34": 7}), Counter({"N50": 1}), "P1") for i in range(3)]
    k3, h3, _ = peel(rep + [Eq("o", "P2", "S", "L1", "A", "x", Counter({"N01": 60}), Counter({"N34": 1}), "P2")] * 1,
                     "N01", init={"N01": Fraction(1), "N34": Fraction(60)})
    assert "N50" not in k3, h3
    print("selftest OK:", {s: str(v) for s, v in known.items()}, "| basura:", len(h2),
          "| error repetido en una tablilla: no aceptado")


def code_hashes():
    from src.protocol_lock import compute_sha256
    files = ["analisis/05_metrologia_ciega/metrologia_ciega.py", "analisis/06_consolidacion_items/p02b_consolidacion_items.py",
             "analisis/07_p01b_l2b/l2b.py", "analisis/04_prediccion_ciega/registrar_predicciones.py",
             "analisis/04_prediccion_ciega/evaluar_lecturas.py", "src/metrology.py", "src/arithmetic_audit.py",
             "src/atf_parser.py", "run_pipeline.py", "config.py"]
    return {f: compute_sha256(ROOT / f) for f in files}


def verify_lock():
    from src.protocol_lock import compute_sha256
    lock = json.loads((ROOT / "protocolos" / "SHA256SUMS_v2_1.json").read_text(encoding="utf-8"))
    assert compute_sha256(ROOT / "protocolos" / "protocolos_v2_1.json") == lock["sha256"], "v2.1 no congelado"
    proto = json.loads((ROOT / "protocolos" / "protocolos_v2_1.json").read_text(encoding="utf-8"))
    now = code_hashes()
    bad = [f for f, h in proto["code_sha256"].items() if now.get(f) != h]
    assert not bad, f"código cambió tras el congelamiento: {bad}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if a.run:
        verify_lock()
        from run_pipeline import _load_parsed_tablets
        from src.arithmetic_audit import _generate_random_factor_tables
        tablets = _load_parsed_tablets()
        eqs = build_equations(tablets)
        eqs_en = build_equations(tablets, en_only=True)
        rng = random.Random(SEED)
        rtabs = [_generate_random_factor_tables(rng) for _ in range(max(N_NULL_HOLDOUT, N_SEMISYN))]
        res = analyse(eqs, eqs_en, rtabs)
        res["n_equations_total"] = len(eqs)
        (OUT / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        print(json.dumps({c: {"solved": v["solved"], "control": v["control"]["pass"], "n_eq": v["n_equations"],
                              "n_units": v["n_units"], "closure": v["closure_rate_fully_determined"]}
                          for c, v in res["classes"].items()}, ensure_ascii=False, indent=1))
        print(json.dumps(res["targets"], ensure_ascii=False, indent=1))
        print("control negativo EN:", {k: v for k, v in res["negative_control_EN"].items() if k != "accepted"})


if __name__ == "__main__":
    main()
