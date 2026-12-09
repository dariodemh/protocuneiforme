"""Ronda 0 — Diagnóstico empírico del ATF crudo de CDLI (Uruk V/IV/III).

Solo LEE `data/raw/cdli_api/*` y usa `src/atf_parser.py` (v0.1) como caja negra para medir
sus pérdidas; no modifica nada en `src/`. Produce:
    analisis/00_corpus_crudo/resumen.json
    analisis/00_corpus_crudo/informe.md
    analisis/SINTESIS.md   (solo si no existe todavía; la bitácora no se sobrescribe)

Uso:  python analisis/00_corpus_crudo/diagnostico_atf.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "cdli_api"
OUT = Path(__file__).resolve().parent
SINTESIS = ROOT / "analisis" / "SINTESIS.md"
sys.path.insert(0, str(ROOT))

from src.atf_parser import RE_LINE_ENTRY, RE_NUMERAL, _clean_token, parse_atf_file  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ATF = RAW / "cdli_uruk_raw.atf"
CAT = RAW / "cdli_uruk_cat.csv"
MANIFEST = RAW / "MANIFEST.json"

RE_ANY_ID = re.compile(r"^(\S+?)\.(?:\s+(.*))?$")
RE_NUMTOK = re.compile(r"(\d+/\d+|\d+|n)\(([^()\s]+)\)")
RE_NSIGN = re.compile(r"^N\d+")
RE_BARE_N = re.compile(r"^\[?N\]?[#?!*]*$")
RE_HEADER = re.compile(r"^&(P\d{6})")
TARGET_SIGNS = ["N45", "N48", "N50", "N51", "N54", "N56"]
METRO_SIGNS = ["N01", "N14", "N34", "N39", "N45", "N48", "N50", "N51", "N54", "N56"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pct(a: int, b: int) -> float:
    return round(100.0 * a / b, 3) if b else 0.0


def id_shape(line_id: str) -> str:
    s = re.sub(r"\d+", "N", line_id)
    return re.sub(r"[a-z]+", "a", s)


def classify(tok: str) -> str:
    if tok == ",":
        return "comma"
    if "..." in tok:
        return "ellipsis"
    if RE_NUMTOK.search(tok):
        return "numeral"
    if RE_BARE_N.match(tok):
        return "numeral_unknown"
    if "|" in tok:
        return "compound"
    if tok.strip("[]#?!*") in {"x", "X"}:
        return "unknown_sign"
    return "sign"


def fail_reason(cleaned: str) -> str:
    m = RE_NUMTOK.search(cleaned)
    qty, sign = m.group(1), m.group(2)
    if "/" in qty:
        return "fraccion_en_cantidad"
    if re.search(r"~[a-z]", sign):
        return "variante_~minuscula"
    if "@" in sign:
        return "modificador_@"
    if re.search(r"[#?!*]", sign):
        return "marca_epigrafica_dentro_del_signo"
    if not re.match(r"^[A-Z]\d+", sign):
        return "signo_no_N_o_irregular"
    return "otro"


def scan_line(content: str):
    """Devuelve lista de (tok, clase, en_corchetes) para una línea de contenido."""
    inside = False
    out = []
    for tok in content.split():
        in_br = inside or "[" in tok or "]" in tok
        for ch in tok:
            if ch == "[":
                inside = True
            elif ch == "]":
                inside = False
        out.append((tok, classify(tok), in_br))
    return out


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    hashes = {}
    for name, meta in manifest["files"].items():
        actual = sha256(RAW / name)
        hashes[name] = {"sha256": actual, "coincide_manifest": actual == meta["sha256"], "bytes": (RAW / name).stat().st_size}
    snapshot_hash = hashlib.sha256(
        "".join(hashes[n]["sha256"] for n in sorted(hashes)).encode()
    ).hexdigest()

    # ---------------- a) catálogo ----------------
    with CAT.open(encoding="utf-8", newline="") as fh:
        cat_rows = list(csv.DictReader(fh))
    cat = {r["p_number"]: r for r in cat_rows}
    n_art = len(cat_rows)
    def has_atf(r): return str(r.get("has_atf", "")).strip() in {"1", "True", "true"}
    periodo_c = Counter(re.sub(r"\s*\(.*\)", "", r["period"]) for r in cat_rows)
    prov_c = Counter(r["provenience"] for r in cat_rows)
    genero_c = Counter(r["genre"] for r in cat_rows)
    atf_por_periodo = Counter(re.sub(r"\s*\(.*\)", "", r["period"]) for r in cat_rows if has_atf(r))
    atf_por_genero = Counter(r["genre"] for r in cat_rows if has_atf(r))
    n_cat_atf = sum(1 for r in cat_rows if has_atf(r))

    # ---------------- lectura del ATF ----------------
    tablets: dict[str, list[tuple[str, str, str, str]]] = {}  # p -> [(surface, line_id, content, raw)]
    dollar_c: Counter = Counter()
    n_dollar = n_q = n_hash = 0
    q_tablets: set[str] = set()
    tags_c: Counter = Counter()
    shapes: Counter = Counter()
    shape_ex: dict[str, str] = {}
    no_id_lines: list[str] = []
    cur = None
    surface = "obverse"
    with ATF.open(encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.strip()
            if not line:
                continue
            mh = RE_HEADER.match(line)
            if mh:
                cur = mh.group(1)
                tablets[cur] = []
                surface = "obverse"
                continue
            if cur is None:
                continue
            c0 = line[0]
            if c0 == "#":
                n_hash += 1
            elif c0 == "$":
                n_dollar += 1
                dollar_c[re.sub(r"\d+", "N", line.lower())[:40]] += 1
            elif c0 == ">":
                if line.startswith(">>Q"):
                    n_q += 1
                    q_tablets.add(cur)
            elif c0 == "@":
                tag = line[1:].lower().strip()
                tags_c[tag.split()[0] if tag else ""] += 1
                for s in ("obverse", "reverse", "left", "right", "top", "bottom", "edge"):
                    if tag.startswith(s):
                        surface = s
                        break
            else:
                m = RE_ANY_ID.match(line)
                if not m:
                    no_id_lines.append(f"{cur}: {line[:60]}")
                    continue
                lid, content = m.group(1), (m.group(2) or "").strip()
                sh = id_shape(lid)
                shapes[sh] += 1
                shape_ex.setdefault(sh, f"{cur} {lid}. {content[:50]}")
                tablets[cur].append((surface, lid, content, line))

    n_blocks = len(tablets)
    all_lines = [(p, *e) for p, es in tablets.items() for e in es]
    n_content = len(all_lines)

    # ---------------- b) pérdidas de líneas v0.1 ----------------
    lost_lines = []
    n_numeral_lines = 0
    lost_numeral_lines = 0
    shape_lost: Counter = Counter()
    shape_total: Counter = Counter()
    for p, surf, lid, content, raw in all_lines:
        has_num = bool(RE_NUMTOK.search(content))
        captured = bool(RE_LINE_ENTRY.match(raw))
        sh = id_shape(lid)
        shape_total[sh] += 1
        if has_num:
            n_numeral_lines += 1
        if not captured:
            shape_lost[sh] += 1
            lost_lines.append((p, lid))
            if has_num:
                lost_numeral_lines += 1

    # parser v0.1 real (para banderas de rotura y verificación cruzada)
    v01 = {t.p_number: t for t in parse_atf_file(ATF)}
    v01_entries = sum(len(t.entries) for t in v01.values())
    consistente = v01_entries == n_content - len(lost_lines)

    shapes_tabla = []
    for sh, n in shapes.most_common():
        shapes_tabla.append({
            "forma": sh, "lineas": n, "perdidas_v01": shape_lost[sh],
            "pct_perdidas": pct(shape_lost[sh], n), "ejemplo": shape_ex[sh],
        })

    # ---------------- c) y d) tokens ----------------
    inv_sign_base: Counter = Counter()      # N\d+ sin variante
    inv_sign_full: Counter = Counter()      # con variante, sin marcas
    inv_qty: Counter = Counter()
    n_numtok_total = 0
    n_numtok_nfam = 0
    n_numtok_other_fam = Counter()
    n_numtok_in_lost = 0
    n_numtok_captured = 0
    n_numtok_fail = 0
    n_numtok_n_qty = 0
    fail_reasons: Counter = Counter()
    fail_examples: dict[str, list[str]] = defaultdict(list)
    fail_forms: Counter = Counter()
    class_c_captured: Counter = Counter()   # clase de token en líneas capturadas
    class_c_all: Counter = Counter()
    n_compound_all = n_comma_all = 0
    compound_forms: Counter = Counter()
    lost_by_v01_tok: Counter = Counter()

    captured_ids = {(p, lid, raw) for p, _, lid, _, raw in all_lines if RE_LINE_ENTRY.match(raw)}

    for p, surf, lid, content, raw in all_lines:
        captured = (p, lid, raw) in captured_ids
        for tok, cls, _ in scan_line(content):
            class_c_all[cls] += 1
            if captured:
                class_c_captured[cls] += 1
            if cls == "compound":
                compound_forms[re.sub(r"[\[\]#?!*]", "", tok)] += 1
            if cls == "numeral":
                for m in RE_NUMTOK.finditer(tok):
                    qty, sg = m.group(1), m.group(2)
                    n_numtok_total += 1
                    inv_qty[qty if qty == "n" else ("frac" if "/" in qty else "entero")] += 1
                    base = RE_NSIGN.match(sg)
                    if base:
                        n_numtok_nfam += 1
                        inv_sign_base[base.group(0)] += 1
                        inv_sign_full[re.sub(r"[#?!*]+$", "", sg)] += 1
                    else:
                        n_numtok_other_fam[sg] += 1
                if not captured:
                    n_numtok_in_lost += 1
                else:
                    n_numtok_captured += 1
                    cleaned, _ = _clean_token(tok)
                    m0 = RE_NUMERAL.match(cleaned)
                    if not m0:
                        n_numtok_fail += 1
                        r = fail_reason(cleaned)
                        fail_reasons[r] += 1
                        fail_forms[cleaned] += 1
                        if len(fail_examples[r]) < 3:
                            fail_examples[r].append(f"{p} {lid}: {tok}")
                    elif m0.group(1) == "n":
                        n_numtok_n_qty += 1
            if captured and cls in {"compound", "comma"}:
                lost_by_v01_tok[cls] += 1

    # tokens de signo textual que v0.1 descarta (no empiezan por [A-Z0-9])
    n_comma_all = class_c_all["comma"]
    n_compound_all = class_c_all["compound"]

    # ---------------- e) daño por tablilla ----------------
    damage = {}   # p -> dict
    for p, es in tablets.items():
        num_dmg = txt_dmg = False
        any_bracket = False
        for surf, lid, content, raw in es:
            if "[" in content or "]" in content:
                any_bracket = True
            for tok, cls, in_br in scan_line(content):
                marks = bool(re.search(r"[#?]", tok))
                if cls == "numeral":
                    if in_br or marks or any(m.group(1) == "n" for m in RE_NUMTOK.finditer(tok)):
                        num_dmg = True
                elif cls == "numeral_unknown":
                    num_dmg = True
                elif cls in {"sign", "compound", "unknown_sign", "ellipsis"}:
                    if in_br or marks or cls in {"unknown_sign", "ellipsis"}:
                        txt_dmg = True
        v = v01.get(p)
        damage[p] = {
            "v01_broken": bool(v and v.has_broken_numerals),
            "corchete_en_cualquier_parte": any_bracket,
            "num_dmg": num_dmg, "txt_dmg": txt_dmg,
            "n_lineas": len(es),
        }
    with_lines = {p for p, d in damage.items() if d["n_lineas"] > 0}
    broken_v01 = {p for p in with_lines if damage[p]["v01_broken"]}
    dn = {p for p in with_lines if damage[p]["num_dmg"]}
    dt = {p for p in with_lines if damage[p]["txt_dmg"] and not damage[p]["num_dmg"]}
    intact = {p for p in with_lines if not damage[p]["num_dmg"] and not damage[p]["txt_dmg"]}
    only_text_marked_broken = {p for p in broken_v01 if p in dt}
    broken_but_numerals_ok = {p for p in broken_v01 if p not in dn}
    broken_but_intact = {p for p in broken_v01 if p in intact}
    numdmg_not_flagged = {p for p in dn if p not in broken_v01}

    # ---------------- f) ejemplos ----------------
    def surf_nums(p):
        res = {"obverse": Counter(), "reverse": Counter()}
        for surf, lid, content, raw in tablets[p]:
            if surf in res:
                for m in RE_NUMTOK.finditer(content):
                    b = RE_NSIGN.match(m.group(2))
                    if b and m.group(1) not in {"n"} and "/" not in m.group(1):
                        res[surf][b.group(0)] += int(m.group(1))
        return res

    admin_intact = []
    sums_target: dict[str, list[dict]] = {s: [] for s in TARGET_SIGNS}
    sums_target_count = Counter()
    for p in sorted(with_lines):
        sn = surf_nums(p)
        ob, rv = sn["obverse"], sn["reverse"]
        is_admin = cat.get(p, {}).get("genre") == "Administrative"
        if is_admin and p in intact and sum(ob.values()) and sum(rv.values()):
            signs = sorted(set(ob) | set(rv))
            admin_intact.append({"p": p, "signos": signs, "n_signos": len(signs),
                                 "periodo": re.sub(r"\s*\(.*\)", "", cat[p]["period"]),
                                 "obv": dict(ob), "rev": dict(rv)})
        if p in dn:   # sumas solo con numerales no dañados
            continue
        for s in TARGET_SIGNS:
            if ob.get(s) and rv.get(s):
                sums_target_count[s] += 1
                sums_target[s].append({"p": p, "genero": cat.get(p, {}).get("genre", ""),
                                       "obv": ob[s], "rev": rv[s], "suma_directa_coincide": ob[s] == rv[s]})
    admin_intact.sort(key=lambda d: (-d["n_signos"], d["p"]))
    sums_examples = {s: sorted(v, key=lambda d: (not d["suma_directa_coincide"], d["p"]))[:8]
                     for s, v in sums_target.items()}
    n_sums_match = {s: sum(1 for d in v if d["suma_directa_coincide"]) for s, v in sums_target.items()}

    subcase_tablets = []
    for p in sorted(with_lines):
        ids = [lid for _, lid, _, _ in tablets[p] if re.search(r"\d[a-z]+\d*'?$|^\d+'?\.[a-z]", lid) or "." in lid]
        if ids:
            subcase_tablets.append({"p": p, "ids": ids[:6], "n": len(ids)})
    subcase_tablets.sort(key=lambda d: -d["n"])

    # ---------------- resumen ----------------
    resumen = {
        "snapshot": {"manifest": manifest, "hashes_verificados": hashes, "snapshot_sha256": snapshot_hash},
        "a_catalogo": {
            "n_artefactos": n_art, "n_con_atf_catalogo": n_cat_atf, "n_bloques_atf": n_blocks,
            "n_bloques_con_lineas": len(with_lines),
            "por_periodo": dict(periodo_c.most_common()),
            "con_atf_por_periodo": dict(atf_por_periodo.most_common()),
            "proveniencia_top15": prov_c.most_common(15),
            "genero": dict(genero_c.most_common()),
            "con_atf_por_genero": dict(atf_por_genero.most_common()),
        },
        "b_lineas": {
            "lineas_contenido": n_content, "lineas_con_numeral": n_numeral_lines,
            "perdidas_v01": len(lost_lines), "pct_perdidas_v01": pct(len(lost_lines), n_content),
            "numerales_perdidas_v01": lost_numeral_lines,
            "pct_numerales_perdidas_v01": pct(lost_numeral_lines, n_numeral_lines),
            "capturadas_v01": n_content - len(lost_lines), "entradas_v01_parser_real": v01_entries,
            "consistencia_conteo": consistente, "lineas_sin_id_reconocible": len(no_id_lines),
            "formas_id": shapes_tabla, "marcas_estructurales": dict(tags_c.most_common()),
        },
        "c_numerales": {
            "tokens_numerales": n_numtok_total, "tokens_familia_N": n_numtok_nfam,
            "tokens_otra_familia": dict(n_numtok_other_fam.most_common(15)),
            "cantidades": dict(inv_qty),
            "signos_N_distintos": len(inv_sign_base), "variantes_distintas": len(inv_sign_full),
            "top50_signos_N": inv_sign_base.most_common(50),
            "top20_variantes": inv_sign_full.most_common(20),
            "en_lineas_perdidas_v01": n_numtok_in_lost,
            "en_lineas_capturadas": n_numtok_captured,
            "fallan_RE_NUMERAL": n_numtok_fail,
            "pct_fallan_sobre_capturadas": pct(n_numtok_fail, n_numtok_captured),
            "pct_perdidos_total_v01": pct(n_numtok_fail + n_numtok_in_lost, n_numtok_total),
            "cantidad_n_marcada_rota": n_numtok_n_qty,
            "razones_fallo": dict(fail_reasons.most_common()),
            "ejemplos_fallo": fail_examples,
            "top20_formas_fallidas": fail_forms.most_common(20),
        },
        "d_otros": {
            "clases_token_todas": dict(class_c_all.most_common()),
            "compuestos_total": n_compound_all,
            "compuestos_perdidos_v01_en_lineas_capturadas": lost_by_v01_tok["compound"],
            "compuestos_distintos": len(compound_forms), "top20_compuestos": compound_forms.most_common(20),
            "comas_total": n_comma_all, "comas_en_lineas_capturadas": lost_by_v01_tok["comma"],
            "dolar_total": n_dollar, "dolar_top": dollar_c.most_common(25),
            "single_ruling": sum(v for k, v in dollar_c.items() if "single ruling" in k),
            "double_ruling": sum(v for k, v in dollar_c.items() if "double ruling" in k),
            "blank": sum(v for k, v in dollar_c.items() if "blank" in k),
            "lineas_Q": n_q, "tablillas_con_Q": len(q_tablets), "lineas_hash_comentario": n_hash,
        },
        "e_dano": {
            "tablillas_con_lineas": len(with_lines),
            "marcadas_broken_v01": len(broken_v01),
            "pct_broken_v01": pct(len(broken_v01), len(with_lines)),
            "con_numeral_danado": len(dn), "pct_numeral_danado": pct(len(dn), len(with_lines)),
            "solo_signo_textual_danado": len(dt), "pct_solo_textual": pct(len(dt), len(with_lines)),
            "intactas": len(intact), "pct_intactas": pct(len(intact), len(with_lines)),
            "broken_v01_pero_numerales_sanos": len(broken_but_numerals_ok),
            "broken_v01_pero_totalmente_intactas": len(broken_but_intact),
            "broken_v01_solo_texto": len(only_text_marked_broken),
            "numeral_danado_no_marcadas_v01": len(numdmg_not_flagged),
            "corchete_en_cualquier_parte": sum(1 for p in with_lines if damage[p]["corchete_en_cualquier_parte"]),
        },
        "f_ejemplos": {
            "admin_intactas_obv_rev_total": len(admin_intact),
            "admin_intactas_top15": admin_intact[:15],
            "subcasos_total_tablillas": len(subcase_tablets),
            "subcasos_ejemplos": subcase_tablets[:10],
            "sumas_obv_rev_por_signo_n": dict(sums_target_count),
            "sumas_obv_rev_coinciden_por_signo": n_sums_match,
            "sumas_ejemplos": sums_examples,
        },
        "advertencias": [
            "Daño numérico = [..] sobre el numeral, # o ? en el token, n(N..) o N desnudo; heurística por línea (no cruza líneas).",
            "Sumas anverso->reverso: solo cantidades enteras en signos N sin convertir (sin metrología); 'coincide' = igualdad directa de conteos por signo base.",
            "Tablillas 'intactas' excluyen cualquier X, [...], [], # o ? en signos o numerales.",
        ],
    }
    (OUT / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "informe.md").write_text(render_informe(resumen), encoding="utf-8")
    if not SINTESIS.exists():
        SINTESIS.write_text(render_sintesis(resumen), encoding="utf-8")
        print("SINTESIS.md creado")
    else:
        print("SINTESIS.md ya existe: no se sobrescribe (revisar manualmente)")
    k = resumen
    print(f"artefactos={n_art} con_atf_cat={n_cat_atf} bloques_atf={n_blocks}")
    print(f"lineas contenido={n_content} perdidas_v01={len(lost_lines)} ({pct(len(lost_lines), n_content)}%) "
          f"numerales perdidas={lost_numeral_lines}/{n_numeral_lines} ({pct(lost_numeral_lines, n_numeral_lines)}%) consistente={consistente}")
    print(f"tokens numerales={n_numtok_total} fallan_RE={n_numtok_fail} en_lineas_perdidas={n_numtok_in_lost} "
          f"perdida_total={pct(n_numtok_fail + n_numtok_in_lost, n_numtok_total)}%")
    print(f"broken_v01={len(broken_v01)} numeral_danado={len(dn)} solo_texto={len(dt)} intactas={len(intact)} de {len(with_lines)}")


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def render_informe(r: dict) -> str:
    a, b, c, d, e, f = (r[k] for k in ("a_catalogo", "b_lineas", "c_numerales", "d_otros", "e_dano", "f_ejemplos"))
    L = ["# Ronda 0 — Diagnóstico empírico del ATF crudo (CDLI, Uruk V/IV/III)", "",
         f"Snapshot SHA-256 (combinado): `{r['snapshot']['snapshot_sha256']}`", "",
         md_table(["archivo", "bytes", "sha256", "coincide MANIFEST"],
                  [(n, h["bytes"], f"`{h['sha256']}`", h["coincide_manifest"]) for n, h in r["snapshot"]["hashes_verificados"].items()]), "",
         "## a) Artefactos", "",
         f"- Artefactos en catálogo: **{a['n_artefactos']}**; con ATF (catálogo): **{a['n_con_atf_catalogo']}**; bloques `&P` en ATF: **{a['n_bloques_atf']}** (con ≥1 línea de contenido: {a['n_bloques_con_lineas']}).", "",
         "### Periodo", "",
         md_table(["periodo", "artefactos", "con ATF"], [(k, v, a["con_atf_por_periodo"].get(k, 0)) for k, v in a["por_periodo"].items()]), "",
         "### Proveniencia (top 15)", "", md_table(["proveniencia", "artefactos"], a["proveniencia_top15"]), "",
         "### Género", "", md_table(["género", "artefactos", "con ATF"], [(k, v, a["con_atf_por_genero"].get(k, 0)) for k, v in a["genero"].items()]), "",
         "## b) Sintaxis de IDs de línea y pérdida del parser v0.1", "",
         f"- Líneas de contenido: **{b['lineas_contenido']}**; con numeral: **{b['lineas_con_numeral']}**.",
         f"- Perdidas por `RE_LINE_ENTRY` v0.1: **{b['perdidas_v01']} ({b['pct_perdidas_v01']}%)** de las líneas de contenido; "
         f"**{b['numerales_perdidas_v01']} ({b['pct_numerales_perdidas_v01']}%)** de las líneas con numerales.",
         f"- Verificación cruzada con el parser real: entradas v0.1 = {b['entradas_v01_parser_real']}, capturadas por regex = {b['capturadas_v01']} → consistente: **{b['consistencia_conteo']}**.",
         f"- Líneas sin ID reconocible: {b['lineas_sin_id_reconocible']}.", "",
         md_table(["forma (N=dígitos, a=letras)", "líneas", "perdidas v0.1", "% perdidas", "ejemplo"],
                  [(x["forma"], x["lineas"], x["perdidas_v01"], x["pct_perdidas"], f"`{x['ejemplo']}`") for x in b["formas_id"]]), "",
         "## c) Tokens numéricos", "",
         f"- Tokens numerales: **{c['tokens_numerales']}** (familia N: {c['tokens_familia_N']}; cantidades: {c['cantidades']}). Signos N distintos: {c['signos_N_distintos']}; con variante: {c['variantes_distintas']}.",
         f"- Otras familias (no N): {c['tokens_otra_familia']}.",
         f"- En líneas capturadas: {c['en_lineas_capturadas']}; **fallan `RE_NUMERAL`: {c['fallan_RE_NUMERAL']} ({c['pct_fallan_sobre_capturadas']}% de las capturadas)**.",
         f"- En líneas perdidas (inalcanzables): {c['en_lineas_perdidas_v01']}. **Pérdida total v0.1 de tokens numéricos: {c['pct_perdidos_total_v01']}%.**",
         f"- Cantidad `n` (aceptada por regex pero marcada rota): {c['cantidad_n_marcada_rota']}.", "",
         "### Razones de fallo de `RE_NUMERAL`", "",
         md_table(["razón", "tokens", "ejemplos"], [(k, v, "; ".join(f"`{x}`" for x in c["ejemplos_fallo"].get(k, []))) for k, v in c["razones_fallo"].items()]), "",
         "### Top 20 formas fallidas", "", md_table(["token limpio", "n"], c["top20_formas_fallidas"]), "",
         "### Top 50 signos N", "", md_table(["signo", "frecuencia"], c["top50_signos_N"]), "",
         "## d) Compuestos, comas, reglas, léxicas", "",
         f"- Clases de token: {d['clases_token_todas']}.",
         f"- Compuestos `|...|`: **{d['compuestos_total']}** ({d['compuestos_distintos']} distintos); descartados silenciosamente por v0.1 en líneas capturadas: **{d['compuestos_perdidos_v01_en_lineas_capturadas']}**.",
         f"- Coma `,`: **{d['comas_total']}** (descartada por v0.1 en {d['comas_en_lineas_capturadas']}).",
         f"- Líneas `$`: {d['dolar_total']} (single ruling: **{d['single_ruling']}**, double ruling: **{d['double_ruling']}**, blank: **{d['blank']}**).",
         f"- Líneas `>>Q...`: **{d['lineas_Q']}** en {d['tablillas_con_Q']} tablillas.", "",
         "### Top `$`", "", md_table(["línea normalizada", "n"], d["dolar_top"]), "",
         "### Top 20 compuestos", "", md_table(["compuesto", "n"], d["top20_compuestos"]), "",
         "## e) Rotura: v0.1 vs. daño real", "",
         md_table(["categoría", "tablillas", "%"], [
             ("con líneas", e["tablillas_con_lineas"], 100),
             ("`broken` v0.1 (cualquier `[`,`]`,`...`,x,n)", e["marcadas_broken_v01"], e["pct_broken_v01"]),
             ("numeral realmente dañado", e["con_numeral_danado"], e["pct_numeral_danado"]),
             ("solo signo textual dañado", e["solo_signo_textual_danado"], e["pct_solo_textual"]),
             ("intactas", e["intactas"], e["pct_intactas"])]), "",
         f"- `broken` v0.1 pero numerales sanos: **{e['broken_v01_pero_numerales_sanos']}** (solo texto: {e['broken_v01_solo_texto']}; totalmente intactas: {e['broken_v01_pero_totalmente_intactas']}).",
         f"- Numeral dañado no marcado por v0.1: {e['numeral_danado_no_marcadas_v01']}. Tablillas con `[`/`]` en cualquier parte: {e['corchete_en_cualquier_parte']}.", "",
         "## f) Ejemplos", "",
         f"### Administrativas intactas con anverso+reverso numéricos: {f['admin_intactas_obv_rev_total']} (top 15 por variedad de signos)", "",
         md_table(["P", "periodo", "signos", "anverso", "reverso"],
                  [(x["p"], x["periodo"], " ".join(x["signos"]), x["obv"], x["rev"]) for x in f["admin_intactas_top15"]]), "",
         f"### Sub-casos (`1.a`, `1.b1`...): {f['subcasos_total_tablillas']} tablillas (top 10)", "",
         md_table(["P", "n IDs", "IDs"], [(x["p"], x["n"], " ".join(x["ids"])) for x in f["subcasos_ejemplos"]]), "",
         "### Sumas anverso→reverso con signos de metrología (tablillas sin numeral dañado)", "",
         md_table(["signo", "tablillas con el signo en ambas caras", "con suma directa idéntica"],
                  [(s, f["sumas_obv_rev_por_signo_n"].get(s, 0), f["sumas_obv_rev_coinciden_por_signo"].get(s, 0)) for s in TARGET_SIGNS]), ""]
    for s in TARGET_SIGNS:
        ex = f["sumas_ejemplos"].get(s, [])
        if ex:
            L += [f"**{s}**", "", md_table(["P", "género", "Σ anverso", "Σ reverso", "coincide"],
                                         [(x["p"], x["genero"], x["obv"], x["rev"], x["suma_directa_coincide"]) for x in ex]), ""]
    L += ["## Advertencias metodológicas", ""] + [f"- {w}" for w in r["advertencias"]]
    return "\n".join(L) + "\n"


def render_sintesis(r: dict) -> str:
    a, b, c, e = r["a_catalogo"], r["b_lineas"], r["c_numerales"], r["e_dano"]
    return f"""# SINTESIS — Bitácora de proto_cuneiforme

Estilo `quipus`: una entrada por ronda; hallazgos con cifras, decisiones y negativos explícitos. Las hipótesis NO se modifican tras correr el corpus sin nueva versión de protocolo.

## Snapshot CDLI

- Fuente: {r['snapshot']['manifest']['source']}
- Descarga UTC: {r['snapshot']['manifest']['downloaded_utc']}
- SHA-256 combinado del snapshot: `{r['snapshot']['snapshot_sha256']}`
- SHA-256 `cdli_uruk_raw.atf`: `{r['snapshot']['hashes_verificados']['cdli_uruk_raw.atf']['sha256']}`
- SHA-256 `cdli_uruk_cat.csv`: `{r['snapshot']['hashes_verificados']['cdli_uruk_cat.csv']['sha256']}`
- SHA-256 `cdli_uruk_raw.jsonl`: `{r['snapshot']['hashes_verificados']['cdli_uruk_raw.jsonl']['sha256']}`
- Coinciden con MANIFEST: {all(h['coincide_manifest'] for h in r['snapshot']['hashes_verificados'].values())}

## Ronda 0 — Diagnóstico del ATF crudo (`analisis/00_corpus_crudo/`)

Script: `diagnostico_atf.py` → `resumen.json`, `informe.md`. Sin cambios en `src/`.

- Artefactos {a['n_artefactos']}; con ATF {a['n_con_atf_catalogo']}; bloques ATF {a['n_bloques_atf']}.
- Líneas de contenido {b['lineas_contenido']}; v0.1 pierde {b['perdidas_v01']} ({b['pct_perdidas_v01']}%); líneas con numerales perdidas {b['numerales_perdidas_v01']} ({b['pct_numerales_perdidas_v01']}%).
- Tokens numerales {c['tokens_numerales']}; fallan `RE_NUMERAL` {c['fallan_RE_NUMERAL']} ({c['pct_fallan_sobre_capturadas']}% de capturadas); pérdida total v0.1 {c['pct_perdidos_total_v01']}%.
- Tablillas `broken` v0.1: {e['marcadas_broken_v01']} ({e['pct_broken_v01']}%) vs. numeral realmente dañado {e['con_numeral_danado']} ({e['pct_numeral_danado']}%), solo texto {e['solo_signo_textual_danado']}, intactas {e['intactas']} ({e['pct_intactas']}%).

### Implicaciones (pendientes de decisión)

- El parser v0.1 incumple el umbral del 5 % de AGENTS.md Fase 1 si el % de pérdida anterior lo supera → ajuste de `src/atf_parser.py` (Sonnet 5.5) con tests de regresión.
- La bandera `broken` v0.1 sobrestima el daño numérico: separar daño numérico de daño textual antes de P01/P02.
- Verificar la metrología (S, B, ŠE, GAN2, U4) contra las sumas reales anverso→reverso listadas en `informe.md` §f.

### Pendiente

- Congelar protocolo (Opus 5.5) solo después de revisar estas cifras; no hay protocolo congelado en esta ronda.
"""


if __name__ == "__main__":
    main()
