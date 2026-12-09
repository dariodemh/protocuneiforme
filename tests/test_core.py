"""Suite de pruebas unitarias deterministas para proto_cuneiforme."""

from __future__ import annotations

import tempfile
from fractions import Fraction
from pathlib import Path

from src.arithmetic_audit import audit_tablet, run_arithmetic_audit
from src.atf_parser import parse_atf_stream
from src.consolidation import run_consolidation_audit
from src.metrology import evaluate_numerals
from src.protocol_lock import freeze_protocols, verify_protocols
from src.sign_networks import run_sign_network_analysis

SAMPLE_ATF = """\
&P000001 = MSVO 1, 001
@tablet
@obverse
@column 1
1. 2(N14) 5(N01) SZE~a EN~a
2. 1(N14) 5(N01) SZE~a GAR
@reverse
@column 1
1. 4(N14) SZE~a

&P000002 = MSVO 1, 002
@tablet
@obverse
@column 1
1. 1(N14) 2(N01) GAR
2. 1(N14) 3(N01) GAR
@reverse
@column 1
1. 2(N14) 4(N01) GAR
"""


def test_metrology_exact_fractions() -> None:
    # Sexagesimal: 1(N34)=60 + 2(N14)=20 + 3(N01)=3 => 83
    assert evaluate_numerals(
        [{"count": 1, "sign": "N34"}, {"count": 2, "sign": "N14"}, {"count": 3, "sign": "N01"}],
        "S",
    ) == Fraction(83, 1)

    # Bisexagesimal: 1(N51)=120 + 1(N14)=10 => 130
    assert evaluate_numerals(
        [{"count": 1, "sign": "N51"}, {"count": 1, "sign": "N14"}],
        "B",
    ) == Fraction(130, 1)

    # Capacidad/Cebada (SE): 1(N14)=6 + 1(N39B)=1/5 + 1(N24)=1/10 => 63/10
    assert evaluate_numerals(
        [{"count": 1, "sign": "N14"}, {"count": 1, "sign": "N39B"}, {"count": 1, "sign": "N24"}],
        "SE",
    ) == Fraction(63, 10)

    # Área (GAN2): 1(N34)=18 + 1(N14)=6 + 2(N08)=1/2 => 49/2
    assert evaluate_numerals(
        [{"count": 1, "sign": "N34"}, {"count": 1, "sign": "N14"}, {"count": 2, "sign": "N08"}],
        "GAN2",
    ) == Fraction(49, 2)


def test_atf_parser_and_p01_audit() -> None:
    catalogue = {
        "P000001": {"period": "Uruk III", "provenience": "Jemdet Nasr"},
        "P000002": {"period": "Uruk III", "provenience": "Jemdet Nasr"},
    }
    tablets = parse_atf_stream(SAMPLE_ATF.splitlines(), catalogue=catalogue)
    assert len(tablets) == 2

    # P000001: 25 + 15 = 40 (exacto en S)
    res1 = audit_tablet(tablets[0])
    assert res1["status"] == "exact_match"
    assert res1["primary_system"] == "S"
    assert res1["obverse_sum"] == "40"

    # P000002: 12 + 13 = 25 vs reverso 24 (error de escriba o errata = -1)
    res2 = audit_tablet(tablets[1])
    assert res2["status"] == "discrepancy"
    assert res2["diff"] == "-1"

    summary = run_arithmetic_audit(tablets, n_permutations=50, out_dir=None)
    assert summary["auditable_complete"] == 2
    assert summary["exact_matches"] == 1
    assert summary["discrepancies"] == 1


def test_p02_consolidation_chains_beat_null() -> None:
    # 10 pares con valores únicos >= 10 compartiendo signos específicos (debe vencer al nulo)
    lines: list[str] = []
    catalogue: dict[str, dict[str, str]] = {}
    for i in range(1, 11):
        p_src = f"P1000{i:02d}"
        p_dst = f"P2000{i:02d}"
        sign = f"PROD{i}"
        n14 = i + 1  # valores 20, 30, ..., 110
        catalogue[p_src] = {"period": "Uruk IV", "provenience": "Uruk"}
        catalogue[p_dst] = {"period": "Uruk IV", "provenience": "Uruk"}
        lines.extend(
            [
                f"&{p_src} = SRC {i}",
                "@obverse",
                f"1. {n14}(N14) {sign}",
                "@reverse",
                f"1. {n14}(N14) {sign}",
                "",
                f"&{p_dst} = DST {i}",
                "@obverse",
                f"1. {n14}(N14) {sign}",
                "@reverse",
                f"1. {n14}(N14) 5(N01) {sign}",
                "",
            ]
        )

    tablets = parse_atf_stream(lines, catalogue=catalogue)
    res = run_consolidation_audit(tablets, n_permutations=200, out_dir=None)
    assert res["total_observed_links"] == 10
    assert res["passes_protocol"] is True


def test_p03_positional_asymmetry_replicates() -> None:
    # Construimos 25 tablillas donde HEAD siempre precede al numeral y ITEM siempre sigue al numeral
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

        # Alteración debe fallar verificación
        proto.write_text('{"version": "1.1"}\n', encoding="utf-8")
        ok_after, _ = verify_protocols(proto, sha)
        assert ok_after is False
