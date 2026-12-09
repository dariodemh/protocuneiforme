"""Suite de pruebas unitarias y de regresión deterministas para proto_cuneiforme (v2.0)."""

from __future__ import annotations

import re
import tempfile
from fractions import Fraction
from pathlib import Path

import pytest

from config import RAW_DIR
from src.arithmetic_audit import audit_intracase_groups, audit_tablet, run_arithmetic_audit
from src.atf_parser import (
    CaseEntry,
    extract_subcase_groups,
    parse_atf_file,
    parse_atf_stream,
    parse_case_tokens,
)
from src.cdli_ingest import load_cdli_catalogue
from src.consolidation import run_consolidation_audit
from src.copies_audit import run_copies_audit
from src.metrology import (
    METROLOGY_SYSTEMS,
    evaluate_numerals,
    evaluate_numerals_detailed,
    infer_likely_systems,
)
from src.protocol_lock import freeze_protocols, verify_protocols
from src.sign_networks import run_sign_network_analysis

SAMPLE_ATF = """\
&P000001 = MSVO 1, 001
@tablet
@obverse
@column 1
1. 2(N14) 5(N01) , SZE~a EN~a
2. 1(N14) 5(N01) , SZE~a GAR
@reverse
@column 1
1. 4(N14) , SZE~a

&P000002 = MSVO 1, 002
@tablet
@obverse
@column 1
1. 1(N14) 2(N01) , GAR
2. 1(N14) 3(N01) , GAR
@reverse
@column 1
1. 2(N14) 4(N01) , GAR
"""


def test_metrology_exact_fractions_and_synthetic_controls() -> None:
    # Sexagesimal (S): N01=1, N14=10, N34=60, N48=600, N45=3600, N50=36000
    assert evaluate_numerals(
        [{"count": 1, "sign": "N34"}, {"count": 2, "sign": "N14"}, {"count": 3, "sign": "N01"}],
        "S",
    ) == Fraction(83, 1)
    assert evaluate_numerals([{"count": 1, "sign": "N48"}], "S") == Fraction(600, 1)
    assert evaluate_numerals([{"count": 1, "sign": "N45"}], "S") == Fraction(3600, 1)
    assert evaluate_numerals([{"count": 1, "sign": "N50"}], "S") == Fraction(36000, 1)
    assert evaluate_numerals([{"count": 1, "sign": "N54"}], "S") is None  # N54 pertenece a B, no a S

    # Bisexagesimal (B): N51=120, N54=1200, N56=7200; N46 pertenece a SE', no a B
    assert evaluate_numerals(
        [{"count": 1, "sign": "N51"}, {"count": 1, "sign": "N14"}],
        "B",
    ) == Fraction(130, 1)
    assert evaluate_numerals([{"count": 1, "sign": "N54"}], "B") == Fraction(1200, 1)
    assert evaluate_numerals([{"count": 1, "sign": "N56"}], "B") == Fraction(7200, 1)
    assert evaluate_numerals([{"count": 1, "sign": "N46"}], "B") is None

    # Capacidad/Cebada (SE) unificada (ŠE + ŠE′ + ŠE″ + ŠE*)
    assert evaluate_numerals(
        [{"count": 1, "sign": "N14"}, {"count": 1, "sign": "N39~a"}, {"count": 1, "sign": "N24"}],
        "SE",
    ) == Fraction(63, 10)
    # Alias legado N39B -> N39~b
    assert evaluate_numerals([{"count": 5, "sign": "N39~a"}], "SE") == Fraction(1, 1)
    assert evaluate_numerals([{"count": 5, "sign": "N39B"}], "SE") == Fraction(1, 1)
    # 1(N34) != 6(N14) en S (60 vs 60? ojo: en S 1 N34 = 6 N14 = 60, en SE 1 N34 = 180 = 3 N45 != 6 N14=36)
    assert evaluate_numerals([{"count": 1, "sign": "N34"}], "S") == evaluate_numerals([{"count": 6, "sign": "N14"}], "S")
    assert evaluate_numerals([{"count": 1, "sign": "N34"}], "SE") == evaluate_numerals([{"count": 3, "sign": "N45"}], "SE")
    assert evaluate_numerals([{"count": 1, "sign": "N34"}], "SE") != evaluate_numerals([{"count": 6, "sign": "N14"}], "SE")
    # 1(N48) = 10(N34) en S y en SE
    assert evaluate_numerals([{"count": 1, "sign": "N48"}], "S") == evaluate_numerals([{"count": 10, "sign": "N34"}], "S")
    assert evaluate_numerals([{"count": 1, "sign": "N48"}], "SE") == evaluate_numerals([{"count": 10, "sign": "N34"}], "SE")
    # Mezcla ŠE′ + ŠE (1:1): 1(N46) + 1(N45) = 2(N45) = 120
    det = evaluate_numerals_detailed(
        [{"count": 1, "sign": "N46"}, {"count": 1, "sign": "N45"}],
        "SE",
    )
    assert det is not None
    assert det.value == Fraction(120, 1)
    assert det.subsystems == ["ŠE", "ŠE′"]
    assert det.uses_provisional is False

    # Fracciones finas de SE propagan bandera provisional
    det_prov = evaluate_numerals_detailed([{"count": 1, "sign": "N29~a"}], "SE", allow_provisional=True)
    assert det_prov is not None and det_prov.uses_provisional is True
    assert evaluate_numerals_detailed([{"count": 1, "sign": "N29~a"}], "SE", allow_provisional=False) is None

    # Área (GAN2): N01=1 iku, N22=6 eše, N14=18 bur, N50=180 bur'u, N45=1080 šar
    # N08 no resuelto queda fuera; N34 y N48 no pertenecen a GAN2
    assert evaluate_numerals(
        [{"count": 1, "sign": "N50"}, {"count": 1, "sign": "N14"}, {"count": 1, "sign": "N22"}, {"count": 2, "sign": "N01"}],
        "GAN2",
    ) == Fraction(206, 1)
    assert evaluate_numerals([{"count": 1, "sign": "N34"}], "GAN2") is None
    assert evaluate_numerals([{"count": 1, "sign": "N08"}], "GAN2") is None
    assert "U4" not in METROLOGY_SYSTEMS

    # Compuerta de contexto para GAN2: sin GAN2 ni N22, no debe sugerirse GAN2
    assert "GAN2" not in infer_likely_systems(["UDU~a"], [{"count": 2, "sign": "N14"}])
    assert infer_likely_systems(["GAN2"], [{"count": 2, "sign": "N14"}])[0] == "GAN2"


def test_atf_parser_real_regression_lines() -> None:
    sample = """\
&P000735 = regression_subcase
@obverse
@column 1
1.a. 2(N39~a) , HI@g~a EN~a SZIM~a
1.b1A. [...] 2(N01) , |U4x1(N57)| TUR
1.b1.b01. , NIN NAB DI |GAL~a.SZE|
6-7. 1(N01) , SANGA~a [UMUN2]
2.a. 5(N14)# 1(N22) , GAN2
3. 1(N57) 2(N01) , |U4x(1(N14).2(N01))| 3(N04)
"""
    tabs = parse_atf_stream(sample.splitlines())
    assert len(tabs) == 1
    entries = tabs[0].entries
    assert len(entries) == 6

    # 1.a con fracción variante ~a
    e0 = entries[0]
    assert (e0.case_id, e0.sub_id) == ("1", "a")
    assert e0.numerals == [{"count": 2, "sign": "N39~a", "raw": "2(N39~a)"}]
    assert e0.numeral_damage == "none"

    # 1.b1A con daño duro [...] antes del numeral y compuesto U4 tras la coma
    e1 = entries[1]
    assert (e1.case_id, e1.sub_id) == ("1", "b1A")
    assert e1.numeral_damage == "hard"
    assert e1.is_broken is True
    assert len(e1.u4_qualifiers) == 1 and e1.u4_qualifiers[0]["raw"] == "|U4x1(N57)|"
    assert not any(n["sign"] == "N57" for n in e1.numerals)

    # 1.b1.b01 con compuesto |GAL~a.SZE| preservado
    e2 = entries[2]
    assert (e2.case_id, e2.sub_id) == ("1", "b1.b01")
    assert "|GAL~a.SZE|" in e2.compounds
    assert "|GAL~a.SZE|" in e2.signs

    # 6-7 con daño SOLO textual [UMUN2]: numeral_damage debe seguir en 'none'
    e3 = entries[3]
    assert e3.line_id == "6-7"
    assert e3.numeral_damage == "none"
    assert e3.text_damage == "hard"
    assert e3.is_broken is False

    # 2.a con '#' (legible, nivel H) -> no hard broken
    e4 = entries[4]
    assert e4.numeral_damage == "hash_legible"
    assert e4.is_broken is False
    assert [n["sign"] for n in e4.numerals] == ["N14", "N22"]

    # 3: N57 en cantidad va a non_metrological_counts; 3(N04) tras coma va a qualifier_numerals; U4 no se suma
    e5 = entries[5]
    assert [n["sign"] for n in e5.numerals] == ["N01"]
    assert [n["sign"] for n in e5.non_metrological_counts] == ["N57"]
    assert [n["sign"] for n in e5.qualifier_numerals] == ["N04"]
    assert len(e5.u4_qualifiers) == 1 and e5.u4_qualifiers[0]["raw"] == "|U4x(1(N14).2(N01))|"


def test_atf_parser_and_p01_audit() -> None:
    catalogue = {
        "P000001": {"period": "Uruk III", "provenience": "Jemdet Nasr"},
        "P000002": {"period": "Uruk III", "provenience": "Jemdet Nasr"},
    }
    tablets = parse_atf_stream(SAMPLE_ATF.splitlines(), catalogue=catalogue)
    assert len(tablets) == 2

    res1 = audit_tablet(tablets[0])
    assert res1["status"] == "exact_match"
    assert res1["primary_system"] == "S"
    assert res1["obverse_sum"] == "40"

    res2 = audit_tablet(tablets[1])
    assert res2["status"] == "discrepancy"
    assert res2["diff"] == "-1"
    assert res2["error_category"] == "off_by_one_wedge"

    summary = run_arithmetic_audit(tablets, n_permutations=20, out_dir=None)
    assert summary["auditable_complete"] == 2
    assert summary["exact_matches"] == 1
    assert summary["discrepancies"] == 1


def test_p01_v2_structures_l1c_l2_l3_and_lexical_exclusion() -> None:
    sample = """\
&P090001 = L2_synthetic
@obverse
1. 2(N14) , SZE~a
2. 3(N14) , SZE~a
@reverse
1. 5(N14) , SZE~a
2. 5(N14) , SZE~a
3. 1(N45) , SZE~a

&P090002 = L3_synthetic
@obverse
1. 3(N01) , SZE~a
2. 2(N01) , SZE~a
@reverse
1. 1(N01) , SZE~a
2. 1(N14) , SZE~a

&P090003 = lexical_Q_excluded
@obverse
1. 1(N01) , EN~a
>>Q000001 1
@reverse
1. 1(N01) , EN~a
"""
    tabs = parse_atf_stream(sample.splitlines())
    r_l2 = audit_tablet(tabs[0])
    assert r_l2["status"] == "exact_match" and r_l2["structure"] == "L2" and r_l2["primary_system"] == "SE"

    r_l3 = audit_tablet(tabs[1])
    assert r_l3["status"] == "exact_match" and r_l3["structure"] == "L3" and r_l3["primary_system"] == "SE"

    r_lex = audit_tablet(tabs[2])
    assert r_lex["status"] == "non_administrative"


def test_p02_no_sign_fallback_and_null_calibration() -> None:
    import random

    # 1. Sin fallback a signos de tablilla: reverso sin signos NO debe enlazar
    no_fb_atf = """\
&P800001 = SRC_NO_SIGN
@obverse
1. 3(N14) 7(N01) , RARE_INST
@reverse
1. 3(N14) 7(N01)

&P800002 = DST_WITH_SIGN
@obverse
1. 3(N14) 7(N01) , RARE_INST
"""
    cat_nf = {
        "P800001": {"period": "Uruk III", "provenience": "Uruk"},
        "P800002": {"period": "Uruk III", "provenience": "Uruk"},
    }
    res_nf = run_consolidation_audit(parse_atf_stream(no_fb_atf.splitlines(), catalogue=cat_nf), n_permutations=50, out_dir=None)
    assert res_nf["total_observed_links"] == 0

    # 2. Calibración nula: 40 tablillas aleatorias con cuotas redondas y signos comunes -> 0 pares FDR<0.05
    rng = random.Random(42)
    quotas = ["1(N14)", "2(N14)", "3(N14)", "1(N34)", "2(N34)"]
    signs = ["UDU~a", "EN~a", "GAL~a", "GAR", "GI"]
    lines: list[str] = []
    cat: dict[str, dict[str, str]] = {}
    for i in range(1, 41):
        p = f"P81{i:04d}"
        cat[p] = {"period": "Uruk III", "provenience": "Uruk"}
        lines.extend([
            f"&{p} = NULL {i}",
            "@obverse",
            f"1. {rng.choice(quotas)} , {rng.choice(signs)}",
            f"2. {rng.choice(quotas)} , {rng.choice(signs)}",
            "@reverse",
            f"1. {rng.choice(quotas)} , {rng.choice(signs)}",
            "",
        ])
    res_null = run_consolidation_audit(parse_atf_stream(lines, catalogue=cat), n_permutations=200, out_dir=None)
    assert res_null["significant_pairs_fdr"] == 0
    assert res_null["passes_protocol"] is False


def test_p03_excludes_lexical_and_preserves_compounds() -> None:
    lines: list[str] = []
    cat: dict[str, dict[str, str]] = {}
    for i in range(1, 21):
        p = f"P3100{i:02d}"
        cat[p] = {"period": "Uruk III", "provenience": "Uruk", "genre": "Administrative"}
        lines.extend([
            f"&{p} = ADMIN {i}",
            "@obverse",
            "1. |GAL~a.SZE| 2(N14) ITEM~a",
            "2. |GAL~a.SZE| 1(N14) ITEM~a",
            "",
        ])
    # Añadir 10 tablillas léxicas con señal opuesta que DEBEN quedar excluidas
    for i in range(1, 11):
        p = f"P3200{i:02d}"
        cat[p] = {"period": "Uruk III", "provenience": "Uruk", "genre": "Lexical"}
        lines.extend([
            f"&{p} = LEX {i}",
            "@obverse",
            "1. 1(N01) , |GAL~a.SZE|",
            ">>Q000010 1",
            "",
        ])
    tabs = parse_atf_stream(lines, catalogue=cat)
    res = run_sign_network_analysis(tabs, min_occ=3, out_dir=None)
    assert res["administrative_tablets"] == 20
    assert res["non_administrative_excluded"] == 10
    assert res["replicated_compound_signs"] >= 1


def test_p04_copies_power_and_null_specificity() -> None:
    import random

    # 1. Corpus aleatorio sin copias -> 0 pares FDR<0.05
    rng = random.Random(123)
    pool_signs = [f"SG{k}" for k in range(30)]
    rand_lines: list[str] = []
    cat_r: dict[str, dict[str, str]] = {}
    for i in range(1, 31):
        p = f"P91{i:04d}"
        cat_r[p] = {"period": "Uruk III", "provenience": "Uruk"}
        rand_lines.append(f"&{p} = RAND {i}")
        rand_lines.append("@obverse")
        for ln in range(1, 6):
            n1 = rng.randint(1, 9)
            n14 = rng.randint(1, 5)
            s1, s2 = rng.sample(pool_signs, 2)
            rand_lines.append(f"{ln}. {n14}(N14) {n1}(N01) , {s1} {s2}")
        rand_lines.append("")
    res_rand = run_copies_audit(parse_atf_stream(rand_lines, catalogue=cat_r), n_null_draws=200, out_dir=None)
    assert res_rand["significant_pairs_fdr"] == 0
    assert res_rand["passes_protocol"] is False

    # 2. Plantar una copia exacta y un borrador cercano en el mismo corpus -> deben detectarse
    dup_lines = rand_lines + [
        "&P990001 = ORIG_A",
        "@obverse",
        "1. 3(N14) 4(N01) , KUSHIM~a SZE~a",
        "2. 2(N14) 7(N01) , EN~a SANGA~a",
        "3. 5(N14) 1(N01) , GAL~a TUR",
        "4. 1(N34) 2(N14) , NINDA2 KAS~a",
        "5. 4(N14) 8(N01) , UDU~a MASZ",
        "",
        "&P990002 = COPY_A",
        "@obverse",
        "1. 3(N14) 4(N01) , KUSHIM~a SZE~a",
        "2. 2(N14) 7(N01) , EN~a SANGA~a",
        "3. 5(N14) 1(N01) , GAL~a TUR",
        "4. 1(N34) 2(N14) , NINDA2 KAS~a",
        "5. 4(N14) 8(N01) , UDU~a MASZ",
        "",
    ]
    cat_r["P990001"] = {"period": "Uruk III", "provenience": "Uruk"}
    cat_r["P990002"] = {"period": "Uruk III", "provenience": "Uruk"}
    res_dup = run_copies_audit(parse_atf_stream(dup_lines, catalogue=cat_r), n_null_draws=200, out_dir=None)
    assert res_dup["passes_protocol"] is True
    assert any(
        {c["p_number_a"], c["p_number_b"]} == {"P990001", "P990002"} and c["category"] == "exact_duplicate_candidate"
        for c in res_dup["significant_pairs"]
    )


def test_p02_consolidation_chains_beat_null() -> None:
    lines: list[str] = []
    catalogue: dict[str, dict[str, str]] = {}
    for i in range(1, 11):
        p_src = f"P1000{i:02d}"
        p_dst = f"P2000{i:02d}"
        sign = f"PROD{i}"
        n14 = i + 1
        catalogue[p_src] = {"period": "Uruk IV", "provenience": "Uruk"}
        catalogue[p_dst] = {"period": "Uruk IV", "provenience": "Uruk"}
        lines.extend(
            [
                f"&{p_src} = SRC {i}",
                "@obverse",
                f"1. {n14}(N14) , {sign}",
                "@reverse",
                f"1. {n14}(N14) , {sign}",
                "",
                f"&{p_dst} = DST {i}",
                "@obverse",
                f"1. {n14}(N14) , {sign}",
                "@reverse",
                f"1. {n14}(N14) 5(N01) , {sign}",
                "",
            ]
        )

    tablets = parse_atf_stream(lines, catalogue=catalogue)
    res = run_consolidation_audit(tablets, n_permutations=200, out_dir=None)
    assert res["total_observed_links"] == 10
    assert res["passes_protocol"] is True


def test_p03_positional_asymmetry_replicates() -> None:
    lines: list[str] = []
    for i in range(1, 26):
        lines.extend(
            [
                f"&P3000{i:02d} = POS {i}",
                "@obverse",
                "1. HEAD 2(N14) ITEM",
                "2. HEAD 1(N14) ITEM",
                "",
            ]
        )
    tablets = parse_atf_stream(lines)
    res = run_sign_network_analysis(tablets, min_occ=3, out_dir=None)
    assert res["passes_protocol"] is True
    assert res["replicated_significant_signs"] >= 2


def test_protocol_lock_freeze_and_verify() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        proto = tmp_path / "proto.json"
        sha = tmp_path / "SHA256SUMS.json"
        proto.write_text('{"version": "1.0"}\n', encoding="utf-8")

        rec = freeze_protocols(proto, sha)
        assert len(rec["sha256"]) == 64

        ok, _ = verify_protocols(proto, sha)
        assert ok is True

        proto.write_text('{"version": "1.1"}\n', encoding="utf-8")
        ok_after, _ = verify_protocols(proto, sha)
        assert ok_after is False


# ---------------------------------------------------------------------------
# Controles reales sobre el corpus CDLI descargado (Ronda 0 + Ronda 1)
# ---------------------------------------------------------------------------
RAW_ATF = RAW_DIR / "cdli_api" / "cdli_uruk_raw.atf"


def _sum_entries(entries: list[CaseEntry], system: str) -> Fraction:
    vals = [evaluate_numerals(e.numerals, system) for e in entries if e.numerals]
    assert all(v is not None for v in vals)
    return sum((v for v in vals if v is not None), Fraction(0, 1))


@pytest.mark.skipif(not RAW_ATF.exists(), reason="Corpus CDLI crudo no descargado en data/raw/cdli_api/")
def test_real_corpus_zero_line_loss_and_18_positive_controls() -> None:
    cat = load_cdli_catalogue(RAW_DIR)
    tablets = parse_atf_file(RAW_ATF, catalogue=cat)
    assert len(tablets) == 7417

    # 1. Cero pérdida de líneas de contenido respecto al conteo crudo de Ronda 0 (42,109)
    raw_content_lines = 0
    with RAW_ATF.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            s = line.strip()
            if not s or s[0] in {"&", "#", "@", "$", ">"}:
                continue
            if re.match(r"^\S+?\.(?:\s|$)", s):
                raw_content_lines += 1
    parsed_lines = sum(len(t.entries) for t in tablets)
    assert parsed_lines == raw_content_lines == 42109

    by_p = {t.p_number: t for t in tablets}

    # 2. Controles positivos L1 (anverso = reverso exacto)
    l1_controls = [
        ("P005375", "SE", Fraction(613, 1)),
        ("P005360", "SE", Fraction(363, 1)),
        ("P005372", "SE", Fraction(5856, 5)),      # 1171 1/5
        ("P005105", "SE", Fraction(45, 1)),
        ("P005402", "SE", Fraction(1858, 1)),
        ("P519296", "SE", Fraction(132, 1)),
        ("P005326", "SE", Fraction(21, 1)),
        ("P003199", "S", Fraction(600, 1)),
    ]
    for p_num, sys_code, expected in l1_controls:
        t = by_p[p_num]
        assert not t.has_broken_numerals, p_num
        assert _sum_entries(t.obverse_entries, sys_code) == expected, p_num
        assert _sum_entries(t.reverse_entries, sys_code) == expected, p_num

    # P005314: multi-producto (las entradas compatibles con SE cuadran exactas a 21 3/10)
    t5314 = by_p["P005314"]
    obv_se_5314 = [e for e in t5314.obverse_entries if e.numerals and evaluate_numerals(e.numerals, "SE") is not None and not any(n["sign"] in {"N14", "N34", "N51"} for n in e.numerals)]
    assert _sum_entries(obv_se_5314, "SE") == Fraction(213, 10)
    assert _sum_entries(t5314.reverse_entries, "SE") == Fraction(213, 10)

    # P005366: multi-sistema (ŠE* 16 1/5 y ŠE->ŠE″ 18 + N28)
    t5366 = by_p["P005366"]
    assert _sum_entries(t5366.obverse_entries, "SE") == _sum_entries(t5366.reverse_entries, "SE")

    # 3. Controles L2 (subtotal + gran total en reverso) y L3 (gran total = anverso + resto reverso)
    # P005335: anverso=1146, rev tiene subtotal=1146, otra entrada=855 3/5, gran total=2001 3/5
    t5335 = by_p["P005335"]
    obv_5335 = _sum_entries(t5335.obverse_entries, "SE")
    rev_vals_5335 = [evaluate_numerals(e.numerals, "SE") for e in t5335.reverse_entries if e.numerals]
    assert obv_5335 == Fraction(1146, 1)
    assert obv_5335 in rev_vals_5335
    assert Fraction(10008, 5) in rev_vals_5335  # 2001 3/5 = 1146 + 855 3/5

    # P006064: anverso=310 (226 ŠE + 84 ŠE′), rev contiene gran total 310
    t6064 = by_p["P006064"]
    assert _sum_entries(t6064.obverse_entries, "SE") == Fraction(310, 1)
    assert Fraction(310, 1) in [evaluate_numerals(e.numerals, "SE") for e in t6064.reverse_entries if e.numerals]

    # P005325 (L3): anverso (15 4/5) + resto reverso (3) = gran total reverso (18 4/5)
    t5325 = by_p["P005325"]
    rev_vals_5325 = [evaluate_numerals(e.numerals, "SE") for e in t5325.reverse_entries if e.numerals]
    gt_5325 = max(v for v in rev_vals_5325 if v is not None)
    assert gt_5325 == Fraction(94, 5)
    assert _sum_entries(t5325.obverse_entries, "SE") + sum(v for v in rev_vals_5325 if v is not None and v != gt_5325) == gt_5325

    # P005573 (Umma, S/B con calificadores U4 no sumados): anverso=74, gran total rev=74
    t5573 = by_p["P005573"]
    assert _sum_entries(t5573.obverse_entries, "S") == Fraction(74, 1)
    assert Fraction(74, 1) in [evaluate_numerals(e.numerals, "S") for e in t5573.reverse_entries if e.numerals]

    # 4. Controles intra-caso (X.a = Σ X.b...) y L1c (P005353)
    t5353 = by_p["P005353"]
    groups_5353 = extract_subcase_groups(t5353.entries)
    assert len(groups_5353) >= 3
    for tot, leaves in groups_5353:
        assert evaluate_numerals(tot.numerals, "SE") == _sum_entries(leaves, "SE")

    for p_num, sys_code, target_case, expected in [
        ("P325193", "SE", "1", Fraction(12, 1)),
        ("P002821", "S", "1", Fraction(3300, 1)),
        ("P003499", "S", "1", Fraction(1380, 1)),
        ("P004884", "GAN2", "1", Fraction(180, 1)),
    ]:
        t = by_p[p_num]
        groups = [g for g in extract_subcase_groups(t.entries) if g[0].case_id == target_case]
        assert len(groups) >= 1, p_num
        tot, leaves = groups[0]
        assert evaluate_numerals(tot.numerals, sys_code) == expected, p_num
        assert _sum_entries(leaves, sys_code) == expected, p_num

    # P006389 (GAN2 intra-caso anverso 2.a: 5 N14 + 1 N22 = 96 iku)
    t6389 = by_p["P006389"]
    g_2a = [g for g in extract_subcase_groups(t6389.obverse_entries) if g[0].case_id == "2"]
    assert len(g_2a) == 1
    assert evaluate_numerals(g_2a[0][0].numerals, "GAN2") == _sum_entries(g_2a[0][1], "GAN2") == Fraction(96, 1)

    # 5. Controles NEGATIVOS reales (errores aritméticos de escriba/transliteración verificados en Ronda 1)
    # P231788: rev 1.a = 280 vs Σ 1.b = 286 (Δ = -6 = -1 N14), mientras 2.a y 3.a cuadran exactos
    t231 = by_p["P231788"]
    g231 = {tot.case_id: (tot, leaves) for tot, leaves in extract_subcase_groups(t231.reverse_entries)}
    assert evaluate_numerals(g231["1"][0].numerals, "SE") - _sum_entries(g231["1"][1], "SE") == Fraction(-6, 1)
    assert evaluate_numerals(g231["2"][0].numerals, "SE") == _sum_entries(g231["2"][1], "SE")
    assert evaluate_numerals(g231["3"][0].numerals, "SE") == _sum_entries(g231["3"][1], "SE")

    # P257531: rev 2.a = 42 3/5 vs Σ 2.b = 43 3/5 (Δ = -1 = falta acarreo 1 N05)
    t257 = by_p["P257531"]
    g257 = {tot.case_id: (tot, leaves) for tot, leaves in extract_subcase_groups(t257.reverse_entries)}
    assert evaluate_numerals(g257["2"][0].numerals, "SE") - _sum_entries(g257["2"][1], "SE") == Fraction(-1, 1)
