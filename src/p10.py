"""P10 (v2.6): ¿qué explica las cuentas que no cierran?

P01e deja 72 tablillas cuyo reverso no iguala al anverso. Hasta v2.5 se repartían por una taxonomía sin nulo
("error de una cuña", "reverso que no totaliza"…). El problema: un descuadre de 1 unidad es "de una cuña" en casi
cualquier tablilla con un N01. P10 pregunta, para cada tipo de explicación, a cuántas tablillas explica y a cuántas
explicaría por azar, y solo cuenta como hallazgo el exceso.

**Reglas.** El sistema de cada tablilla es el que le asigna P01e (`primary_system`), con las tablas de v2.4.

- **K. `BA KI`** (Monaco 2005, §7): las partidas con BA y KI en la misma casilla no entran en el total.
- **F. Fracción de referencia** (Monaco 2005, §8): en una casilla de ŠE con parte entera, los signos que valen
  menos de 1 son un valor de referencia por ración y no se suman. Es más estrecha que Monaco, que también trata así
  algún 1(N04); puede no explicar ni la tablilla de la que él la dedujo (P005386, MSVO 3, 75).
- **N. Niveles** (Monaco 2005, §§5–7): un caso con subcasos da la misma cantidad varias veces (total y uno o dos
  desgloses: X.a, X.b…, X.c…). Se suma un solo nivel por cara, el mismo en todos los casos de esa cara.
- **E1. Una cuña**: la cuenta cierra si una sola notación tiene una impresión más o menos.
- **E2. Una línea**: la cuenta cierra si se quita una línea del anverso o del reverso (partida omitida o repetida).
- **L. Totales parciales**: cada línea del reverso con numerales es la suma de las partidas del anverso que
  comparten con ella un signo, o de una columna del anverso, o de todo el anverso, o de las demás líneas del
  reverso; y al menos una lo es por signo o por columna, con dos partidas o más.

"Cierra" significa que la suma del anverso es uno de los totales que admite el reverso por L1, L2, L2g o L3
(`targets`), las mismas igualdades que P01c.

**Nulos.**
- N, E1 y E2 (nulo del descuadre): el descuadre Δ de una tablilla es la distancia de la suma de su anverso al total
  admisible más próximo. Los Δ se intercambian entre tablillas del mismo sistema, de la misma clase de unidades (con
  fracciones, con unidades o solo con signos de N14 en adelante) y de suma parecida (terciles). El Δ ajeno se aplica a
  la suma del anverso y el reverso no se toca: cambiarlo rompería los reversos con subtotales y total, y fabricaría
  excesos falsos de E1 y E2. 10.000 permutaciones.
- L (nulo de etiquetas): se barajan los valores entre las partidas del anverso, con los signos y las columnas fijos.
  2.000 permutaciones por tablilla.
- p = (permutaciones con recuento >= observado + 1) / (n + 1); BH sobre las reglas evaluables. Una regla es evaluable
  si su p mínima alcanzable es <= 0,05. El máximo alcanzable se calcula con un emparejamiento: cada Δ sirve a una sola
  tablilla.
- K y F no tienen prueba: son recuentos. F se da con su tasa por azar.

**Cómo leerlo.** El exceso (explicadas − esperadas) es una estimación baja de cuántas tablillas explica la regla. No
dice cuáles. E1 casi no se puede poner a prueba así, porque un descuadre de una unidad es "de una cuña" en casi
cualquier tablilla: que no tenga exceso no es un argumento contra los errores de una cuña.

Uso: python -m src.p10 [--selftest] [--out-dir analisis/18_v2_6/p10]
"""

from __future__ import annotations

import argparse
import json
import random
import re
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from typing import Any

from src import arithmetic_audit as aa
from src import p01d, p01e
from src.atf_parser import CaseEntry, Tablet
from src.consolidation import benjamini_hochberg
from src.metrology import normalize_numeral_sign

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "analisis" / "18_v2_6" / "p10"
AUDIT = ROOT / "analisis" / "17_v2_5" / "p01e" / "arithmetic_audit.json"
SEED = 20261222
N_DELTA = 10_000
N_LABEL = 2_000
ALPHA = 0.05
SOURCE_OF_F = "P005386"
DELTA_RULES = ("N", "E1", "E2")
TESTED = ("N", "L", "E1", "E2")
ORDER = ("K", "F", "N", "L", "E1", "E2")  # de lo documentado a lo que sería un error
# Inspeccionadas a mano en rondas anteriores y propuestas como error de una cuña o una línea: sensibilidad sin ellas.
INSPECTED = frozenset({"P006279", "P003706", "P003504", "P387744", "P006250"})
LABELS = {
    "K": "partida BA KI fuera del total", "F": "fracción de referencia", "N": "niveles de desglose",
    "L": "totales parciales por signo o columna", "E1": "una cuña de más o de menos", "E2": "una línea de más o de menos",
}
Values = list[Fraction]


def table_for(system: str) -> dict[str, Fraction]:
    return p01d.se_table_v24() if system == "SE" else aa.METROLOGY_SYSTEMS[system]


def canon(sign: str) -> str:
    return normalize_numeral_sign(str(sign))[0]


def value(e: CaseEntry, table: dict[str, Fraction]) -> Fraction:
    v = aa._eval_with_table(e.numerals, table)
    assert v is not None, "P01e solo asigna un sistema que cubre todos los numerales"
    return v


def targets(rev: Values) -> list[Fraction]:
    """Sumas de anverso con las que el reverso cuadra: L1; L2 y L2g si una línea es la suma de las demás; y L3."""
    sr = sum(rev, Fraction(0))
    out = [sr]
    if len(rev) > 1:
        if any(2 * v == sr for v in rev):
            out += rev
        out += [2 * v - sr for v in rev if 2 * v > sr]
    return out


def closes(obv: Values, rev: Values, off: Fraction = Fraction(0)) -> bool:
    """¿Cuadran las dos caras si la suma del anverso fuera `off` menor? (off = 0: los datos tal como están)"""
    if not obv or not rev:
        return False
    so = sum(obv, Fraction(0)) - off
    return so > 0 and so in targets(rev)


class Account:
    """Una tablilla que no cierra, con sus partidas y su sistema."""

    def __init__(self, t: Tablet, system: str, audit_diff: str = "") -> None:
        self.t, self.p, self.system, self.audit_diff = t, t.p_number, system, audit_diff
        self.table = table_for(system)
        # Todas las partidas (regla N) y las efectivas (las demás): sin las hojas de un subcaso que su cabecera ya
        # totaliza, para no contarlas dos veces. Es el colapso de P01d (dos hojas o más).
        self.all_obv = [e for e in t.obverse_entries if e.numerals]
        self.all_rev = [e for e in t.reverse_entries if e.numerals]
        with p01e.structures_v25():  # con la jerarquía corregida de D30 (b1 no es padre de b10)
            self.obv, _ = p01d.collapse_multi_leaf(self.all_obv, self.table)
            self.rev, _ = p01d.collapse_multi_leaf(self.all_rev, self.table)
        self.ov = [value(e, self.table) for e in self.obv]
        self.rv = [value(e, self.table) for e in self.rev]
        self.size = sum(self.ov, Fraction(0))
        # El descuadre se calcula sobre estas mismas listas. El de P01e puede venir de otra lectura de los subcasos o
        # de la suma bruta de un reverso con subtotales y total; se conserva solo como dato (`audit_diff`).
        self.diff = min((x - self.size for x in targets(self.rv)), key=lambda d: (abs(d), d))

    def unit_class(self) -> int:
        vals = self.ov + self.rv
        if any(v.denominator > 1 for v in vals):
            return 0
        ten = self.table.get("N14") or self.table.get("N15")
        return 1 if ten is None or any(v % ten for v in vals) else 2

    # ---- ¿cierra con la regla si la suma del anverso fuera `d` menor?

    def rule_F(self, d: Fraction = Fraction(0)) -> bool:
        if self.system != "SE":
            return False

        def whole(e: CaseEntry, v: Fraction) -> tuple[Fraction, bool]:
            big = sum((self.table[canon(n["sign"])] * int(n["count"]) for n in e.numerals if self.table[canon(n["sign"])] >= 1), Fraction(0))
            return (big, big != v) if big > 0 else (v, False)

        o = [whole(e, v) for e, v in zip(self.obv, self.ov)]
        r = [whole(e, v) for e, v in zip(self.rev, self.rv)]
        if not any(changed for _, changed in o + r):
            return False
        return closes([v for v, _ in o], [v for v, _ in r], d)

    def rule_N(self, d: Fraction) -> bool:
        o, r = (levels(es, [value(e, self.table) for e in es]) for es in (self.all_obv, self.all_rev))
        if len(o) == 1 and len(r) == 1:
            return False  # sin desgloses no hay nivel que elegir
        return any(closes(x, y, d) for x in o for y in r)

    def rule_E1(self, d: Fraction) -> bool:
        for entries, vals, front in ((self.obv, self.ov, True), (self.rev, self.rv, False)):
            for i, e in enumerate(entries):
                for u in {self.table[canon(n["sign"])] for n in e.numerals}:
                    for step in (u, -u):
                        if vals[i] + step < 0:
                            continue
                        new = [*vals[:i], vals[i] + step, *vals[i + 1:]]
                        if closes(new, self.rv, d) if front else closes(self.ov, new, d):
                            return True
        return False

    def rule_E2(self, d: Fraction) -> bool:
        def without(vals: Values):
            return (vals[:i] + vals[i + 1:] for i in range(len(vals))) if len(vals) > 1 else ()

        return any(closes(x, self.rv, d) for x in without(self.ov)) or any(closes(self.ov, x, d) for x in without(self.rv))

    # ---- regla K (recuento) y regla L (etiquetas)

    def rule_K(self) -> bool:
        def keep(entries, vals):
            return [v for e, v in zip(entries, vals) if not is_ba_ki(e)]

        o, r = keep(self.obv, self.ov), keep(self.rev, self.rv)
        return len(o) + len(r) < len(self.ov) + len(self.rv) and closes(o, r)

    def has_ba_ki(self) -> bool:
        return any(is_ba_ki(e) for e in self.obv + self.rev)

    def label_groups(self) -> list[list[tuple[int, ...]]]:
        """Para cada línea del reverso, los grupos de partidas del anverso que podría totalizar por signo o columna."""
        idx = range(len(self.obv))
        cols: dict[str, list[int]] = defaultdict(list)
        for i in idx:
            cols[self.obv[i].column].append(i)
        out = []
        for e in self.rev:
            g = {tuple(i for i in idx if s in self.obv[i].signs) for s in set(e.signs)} | {tuple(c) for c in cols.values()}
            out.append(sorted(x for x in g if 1 <= len(x) < len(idx)))
        return out

    def rule_L(self, ov: Values, groups: list[list[tuple[int, ...]]]) -> bool:
        total, sr = sum(ov, Fraction(0)), sum(self.rv, Fraction(0))
        labelled = False
        for v, gs in zip(self.rv, groups):
            sizes = [len(g) for g in gs if sum((ov[i] for i in g), Fraction(0)) == v]
            if sizes:
                labelled |= max(sizes) >= 2  # repetir una partida suelta vale, pero no basta
            elif v != total and 2 * v != sr:
                return False
        return labelled


def base(sign: str) -> str:
    return re.sub(r"~.*", "", sign)


def is_ba_ki(e: CaseEntry) -> bool:
    b = {base(s) for s in e.signs}
    return "BA" in b and "KI" in b


def levels(entries: list[CaseEntry], vals: Values) -> list[Values]:
    """Una lista de valores por nivel. Nivel k: en cada caso con desgloses, las hojas de su k-ésima letra (o de la
    última que tenga); los casos sin subcasos cuentan igual en todos los niveles."""
    cases: dict[tuple[str, str], dict[str, list[tuple[str, Fraction]]]] = {}
    for e, v in zip(entries, vals):
        cases.setdefault((e.column, e.case_id), {}).setdefault(e.sub_id[:1], []).append((e.sub_id, v))
    depth = max(len(c) for c in cases.values())
    out = []
    for k in range(depth):
        level: Values = []
        for c in cases.values():
            letters = sorted(c)
            sub = c[letters[min(k, len(letters) - 1)]]
            level += [v for sid, v in sub if not any(p01e.is_parent(sid, o) for o, _ in sub)]
        out.append(level)
    return out


# --------------------------------------------------------------------------- nulos


def strata_of(accounts: list[Account]) -> list[list[int]]:
    """Grupos dentro de los que se intercambian los Δ: mismo sistema, misma clase de unidades y tercil de tamaño."""
    by: dict[tuple[str, int], list[int]] = defaultdict(list)
    for i, a in enumerate(accounts):
        by[(a.system, a.unit_class())].append(i)
    out = []
    for key in sorted(by):
        idx = sorted(by[key], key=lambda i: (accounts[i].size, accounts[i].p))
        n = len(idx)
        k = 3 if n >= 9 else 1
        out += [idx[n * j // k: n * (j + 1) // k] for j in range(k)]
    return out


def delta_matrix(accounts: list[Account], strata: list[list[int]], rule: str) -> list[dict[int, bool]]:
    """m[i][j]: ¿explica la regla a la tablilla i si su descuadre fuera el de la tablilla j del mismo grupo?"""
    m: list[dict[int, bool]] = [{} for _ in accounts]
    for grp in strata:
        for i in grp:
            fn = getattr(accounts[i], f"rule_{rule}")
            cache: dict[Fraction, bool] = {}
            for j in grp:
                d = accounts[j].diff - accounts[i].diff
                if d not in cache:
                    cache[d] = fn(d)
                m[i][j] = cache[d]
    return m


def permute_delta(m: list[dict[int, bool]], strata: list[list[int]], n: int, rng: random.Random, keep: frozenset[int]) -> list[int]:
    """Recuentos bajo el nulo. Todos los Δ circulan, pero solo se cuentan las tablillas de `keep`."""
    out = []
    for _ in range(n):
        hits = 0
        for grp in strata:
            sh = grp[:]
            rng.shuffle(sh)
            hits += sum(m[i][j] for i, j in zip(grp, sh) if i in keep)
        out.append(hits)
    return out


def max_attainable(m: list[dict[int, bool]], strata: list[list[int]], keep: frozenset[int]) -> int:
    """Mayor recuento posible con algún reparto de los Δ (emparejamiento máximo: cada Δ va a una sola tablilla)."""
    total = 0
    for grp in strata:
        owner: dict[int, int] = {}

        def assign(i: int, seen: set[int]) -> bool:
            for j in grp:
                if m[i][j] and j not in seen:
                    seen.add(j)
                    if j not in owner or assign(owner[j], seen):
                        owner[j] = i
                        return True
            return False

        total += sum(assign(i, set()) for i in grp if i in keep)
    return total


def test_result(observed: int, null: list[int], attainable: int) -> dict[str, Any]:
    n = len(null)
    p = (sum(x >= observed for x in null) + 1) / (n + 1)
    p_min = (sum(x >= attainable for x in null) + 1) / (n + 1)
    mean = sum(null) / n
    srt = sorted(null)
    return {
        "explicadas": observed, "esperadas_por_azar": round(mean, 2), "nulo_ic95": [srt[int(0.025 * n)], srt[int(0.975 * n) - 1]],
        "exceso": round(observed - mean, 2), "maximo_alcanzable": attainable, "p": round(p, 5), "p_minima": round(p_min, 5),
        "evaluable": attainable > 0 and p_min <= ALPHA,
    }


def label_test(accounts: list[Account], n: int, rng: random.Random) -> tuple[list[bool], list[int], int, list[float]]:
    obs, rates = [], []
    totals = [0] * n
    for a in accounts:
        groups = a.label_groups()
        obs.append(a.rule_L(a.ov, groups))
        c = 0
        if any(len(g) >= 2 for gs in groups for g in gs):
            for k in range(n):
                ov = a.ov[:]
                rng.shuffle(ov)
                if a.rule_L(ov, groups):
                    totals[k] += 1
                    c += 1
        rates.append(c / n)
    return obs, totals, sum(o or r > 0 for o, r in zip(obs, rates)), rates


def verdicts(tests: dict[str, Any]) -> None:
    ev = [r for r in TESTED if r in tests and tests[r]["evaluable"]]
    for r, q in zip(ev, benjamini_hochberg([tests[r]["p"] for r in ev])):
        tests[r]["q_bh"] = q
    for r, x in tests.items():
        x["regla"] = LABELS[r]
        x["veredicto"] = "no_evaluable_potencia" if not x["evaluable"] else ("exceso_sobre_el_azar" if x["q_bh"] <= ALPHA else "sin_exceso")


def run(accounts: list[Account], n_delta: int = N_DELTA, n_label: int = N_LABEL, seed: int = SEED) -> dict[str, Any]:
    strata = strata_of(accounts)
    everyone = frozenset(range(len(accounts)))
    fresh = frozenset(i for i, a in enumerate(accounts) if a.p not in INSPECTED)
    hits: dict[str, list[bool]] = {"K": [a.rule_K() for a in accounts]}
    chance: dict[str, list[float]] = {"K": [0.0] * len(accounts)}
    tests: dict[str, Any] = {}
    sens: dict[str, Any] = {}
    for rule in ("F", *DELTA_RULES):
        m = delta_matrix(accounts, strata, rule)
        hits[rule] = [m[i][i] for i in range(len(accounts))]
        chance[rule] = [sum(row.values()) / len(row) for row in m]
        for out, keep, tag in ((tests, everyone, ""), (sens, fresh, ":sin_inspeccionadas")):
            if rule in DELTA_RULES and keep:
                null = permute_delta(m, strata, n_delta, random.Random(f"{seed}:{rule}{tag}"), keep)
                out[rule] = test_result(sum(hits[rule][i] for i in keep), null, max_attainable(m, strata, keep))
    hits["L"], null_l, att, chance["L"] = label_test(accounts, n_label, random.Random(f"{seed}:L"))
    tests["L"] = test_result(sum(hits["L"]), null_l, att)
    verdicts(tests)
    supported = {r for r, x in tests.items() if x["veredicto"] == "exceso_sobre_el_azar"}
    rows = []
    for i, a in enumerate(accounts):
        fits = [r for r in ORDER if hits[r][i]]
        rows.append({
            "p_number": a.p, "designation": a.t.designation, "cdli_url": a.t.cdli_url, "sistema": a.system,
            "anverso": str(a.size), "reverso": [str(v) for v in a.rv], "descuadre": str(a.diff), "diff_de_P01e": a.audit_diff,
            "compatible_con": fits, "tasa_por_azar": {r: round(chance[r][i], 4) for r in fits},
            "compatible_con_regla_con_exceso": [r for r in fits if r in supported],
        })
    source = [i for i, a in enumerate(accounts) if a.p == SOURCE_OF_F]
    return {
        "protocolo": "P10 (v2.6)", "tablillas": len(accounts),
        "recuentos": {
            "K": {"regla": LABELS["K"], "con_BA_KI": sum(a.has_ba_ki() for a in accounts), "explicadas": sum(hits["K"])},
            "F": {"regla": LABELS["F"], "explicadas": sum(hits["F"]), "esperadas_por_azar": round(sum(chance["F"]), 2),
                  "tablilla_de_origen": {"p_number": SOURCE_OF_F, "incluida": bool(source), "explicada": any(hits["F"][i] for i in source)}},
        },
        "pruebas": tests, "sensibilidad_sin_inspeccionadas": {"excluidas": sorted(a.p for a in accounts if a.p in INSPECTED), "pruebas": sens},
        "estratos": [len(g) for g in strata], "sin_ninguna_regla": sum(not r["compatible_con"] for r in rows), "tablas": rows,
        "parametros": {"permutaciones_delta": n_delta, "permutaciones_etiquetas": n_label, "semilla": seed, "alfa": ALPHA},
    }


def load_accounts() -> list[Account]:
    from run_pipeline import _load_parsed_tablets

    tab = {t.p_number: t for t in _load_parsed_tablets()}
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    return sorted((Account(tab[r["p_number"]], r["primary_system"], r["diff"]) for r in audit["discrepancy_records"]), key=lambda a: a.p)


# --------------------------------------------------------------------------- autoprueba


def _e(surface, line, nums, signs=(), column="1"):
    return CaseEntry(surface=surface, column=column, line_id=line, raw_text="", signs=list(signs),
                     numerals=[{"sign": s, "count": c} for s, c in nums])


def _acc(p, obv, rev, system="SE"):
    return Account(Tablet(p_number=p, designation=p, period="Uruk III", provenience="Uruk", genre="Administrative", entries=obv + rev), system)


def selftest() -> None:
    F_, zero = Fraction, Fraction(0)
    assert closes([F_(2), F_(3)], [F_(5)]) and not closes([F_(2)], [F_(3)])
    assert closes([F_(72)], [F_(48), F_(24), F_(72)]) and closes([F_(2)], [F_(3), F_(5)]), "L2g y L3"
    assert closes([F_(3)], [F_(3), F_(4), F_(7)]), "L2: subtotal 3 y gran total 7"
    assert closes([F_(6)], [F_(5)], F_(1)) and not closes([F_(6)], [F_(5)])
    O, R = "obverse", "reverse"
    # F: 3 1/5 + 2 2/5 → 5 (las fracciones son valores de referencia)
    f = _acc("P1", [_e(O, "1", [("N01", 3), ("N39~a", 1)]), _e(O, "2", [("N01", 2), ("N39~a", 2)])], [_e(R, "1", [("N01", 5)])])
    assert f.rule_F() and not f.rule_F(F_(1)) and not f.rule_K() and f.unit_class() == 0
    # Una partida que solo tiene fracción no es un valor de referencia: se suma.
    assert not _acc("P1b", [_e(O, "1", [("N39~a", 2)]), _e(O, "2", [("N01", 2)])], [_e(R, "1", [("N01", 2)])]).rule_F()
    # K: 3 + 2 (BA KI) → 3
    k = _acc("P2", [_e(O, "1", [("N01", 3)], ["X"]), _e(O, "2", [("N01", 2)], ["BA", "KI~a"])], [_e(R, "1", [("N01", 3)])])
    assert k.rule_K() and k.has_ba_ki() and not f.has_ba_ki()
    # N: 1.a 5 y un desglose 2 + 2 que no suma 5; reverso 4: cierra en el nivel b.
    n = _acc("P3", [_e(O, "1.a", [("N01", 5)]), _e(O, "1.b1", [("N01", 2)]), _e(O, "1.b2", [("N01", 2)])], [_e(R, "1", [("N01", 4)])])
    assert levels(n.all_obv, [value(e, n.table) for e in n.all_obv]) == [[5], [2, 2]]
    assert n.rule_N(zero) and n.rule_N(F_(1)) and not n.rule_N(F_(2)) and not f.rule_N(zero), "sin subcasos no se aplica"
    # E1 y E2
    e1 = _acc("P4", [_e(O, "1", [("N14", 1), ("N01", 3)]), _e(O, "2", [("N01", 4)])], [_e(R, "1", [("N14", 2), ("N01", 2)])])
    assert e1.diff == 1 and e1.rule_E1(zero) and not e1.rule_E1(F_(1)) and not e1.rule_E2(zero)
    e2 = _acc("P5", [_e(O, "1", [("N01", 5)]), _e(O, "2", [("N01", 3)]), _e(O, "3", [("N01", 4)])], [_e(R, "1", [("N01", 8)])])
    assert e2.rule_E2(zero) and not e2.rule_E1(zero)
    # Reverso con subtotales y total: el descuadre es 1, no los 7 de la suma bruta, y un Δ ajeno no lo rompe.
    g = _acc("P5b", [_e(O, "1", [("N01", 4)]), _e(O, "2", [("N01", 5)])], [_e(R, "1", [("N01", 5)]), _e(R, "2", [("N01", 3)]), _e(R, "3", [("N01", 8)])])
    assert g.diff == -1 and g.rule_E1(zero) and g.rule_E1(F_(2)) and not g.rule_E1(F_(-1))
    # D30: diez partidas b1…b10 que suman la cabecera se colapsan.
    d = _acc("P5c", [_e(O, "1.a", [("N01", 20)])] + [_e(O, f"1.b{i}", [("N01", 2)]) for i in range(1, 11)], [_e(R, "1", [("N01", 21)])])
    assert d.size == 20 and d.diff == 1
    # L: el reverso totaliza las partidas de UDU; una línea puede repetir una partida suelta, pero eso solo no basta.
    obv = [_e(O, "1", [("N01", 3)], ["UDU"]), _e(O, "2", [("N01", 7)], ["GU4"]), _e(O, "3", [("N01", 5)], ["UDU"]), _e(O, "4", [("N01", 6)], ["X"])]
    lab = _acc("P6", obv, [_e(R, "1", [("N01", 8)], ["UDU"]), _e(R, "2", [("N01", 7)], ["GU4"])])
    assert lab.rule_L(lab.ov, lab.label_groups()) and not lab.rule_L([F_(7), F_(3), F_(5), F_(6)], lab.label_groups())
    solo = _acc("P6b", obv, [_e(R, "1", [("N01", 7)], ["GU4"])])
    assert not solo.rule_L(solo.ov, solo.label_groups())
    # El máximo alcanzable reparte cada Δ una sola vez.
    assert max_attainable([{0: True, 1: False}, {0: True, 1: False}], [[0, 1]], frozenset({0, 1})) == 1
    # Descuadres de una unidad en todas: "una cuña" las explica todas y no es un hallazgo.
    rng = random.Random(4)
    small = []
    for i in range(18):
        vals = [rng.randint(2, 9) for _ in range(4)]
        small.append(_acc(f"P7{i:02d}", [_e(O, str(j + 1), [("N01", v)]) for j, v in enumerate(vals)], [_e(R, "1", [("N01", sum(vals) + rng.choice((-1, 1)))])]))
    r = run(small, 500, 50)
    assert r["pruebas"]["E1"]["explicadas"] == 18 and r["pruebas"]["E1"]["veredicto"] == "no_evaluable_potencia", r["pruebas"]["E1"]
    # Partidas omitidas de verdad: sí lo es.
    big = []
    for i in range(18):
        vals = [v for v in rng.sample(range(20, 400), 5)]
        big.append(_acc(f"P8{i:02d}", [_e(O, str(j + 1), [(s, c) for s, c in (("N14", v // 6), ("N01", v % 6)) if c]) for j, v in enumerate(vals)],
                        [_e(R, "1", [("N01", sum(vals) - vals[i % 5])])]))
    r = run(big, 500, 50)
    assert r["pruebas"]["E2"]["explicadas"] == 18 and r["pruebas"]["E2"]["veredicto"] == "exceso_sobre_el_azar", r["pruebas"]["E2"]
    assert all("E2" in x["compatible_con_regla_con_exceso"] for x in r["tablas"]) and r == run(big, 500, 50)
    print("p10 selftest OK: seis reglas con su control negativo; una cuña corriente no es hallazgo, una línea omitida sí")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    from src.protocol_lock import verify_v2_6

    verify_v2_6()
    accounts = load_accounts()
    assert len(accounts) == 72
    res = run(accounts)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    (a.out_dir / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "tablas"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
