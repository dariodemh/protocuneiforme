"""Controles de v2.3: P01c (L2g), P08c (preparación y evaluador) y el verificador de integridad."""

from __future__ import annotations

import importlib.util
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import p01c, verify  # noqa: E402
from src.atf_parser import CaseEntry  # noqa: E402


def _load(rel: str, name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


prep = _load("analisis/11_p08c_confirmatorio/p08c_preparar.py", "p08c_prep_t")
ev = _load("analisis/11_p08c_confirmatorio/p08c_evaluar.py", "p08c_eval_t")
lx = _load("analisis/11_p08c_confirmatorio/p08c_lectores.py", "p08c_lect_t")


def _e(surface, line, nums):
    return CaseEntry(surface=surface, column="1", line_id=line, raw_text="", numerals=[{"sign": s, "count": c} for s, c in nums])


def test_p01c_selftest():
    p01c.selftest()


def test_p01c_l2g_needs_both_equalities():
    t = {"N01": Fraction(1), "N14": Fraction(10)}
    obv = [_e("obverse", "1", [("N14", 1)]), _e("obverse", "2", [("N01", 5)])]  # 15
    # G = 15 = anverso, pero los subtotales suman 14: no es L2g
    rev = [_e("reverse", "1", [("N14", 1)]), _e("reverse", "2", [("N01", 4)]), _e("reverse", "3", [("N14", 1), ("N01", 5)])]
    assert p01c.check_structures_v23(obv, rev, t)[0] is None
    rev_ok = [_e("reverse", "1", [("N14", 1)]), _e("reverse", "2", [("N01", 5)]), _e("reverse", "3", [("N14", 1), ("N01", 5)])]
    assert p01c.check_structures_v23(obv, rev_ok, t)[0] == "L2g"


def test_p08c_selftests():
    prep.selftest()
    ev.selftest()
    lx.selftest()


def test_p08c_skeleton_never_carries_counts_or_roles():
    e = _e("obverse", "1.a", [("N14", 7), ("N01", 3)])
    e.signs = ["SZE~a"]
    blob = json.dumps(prep.skeleton([e]))
    assert "7" not in blob and '"count"' not in blob and "total" not in blob


def test_p08c_reader_command_is_isolated():
    cmd = lx.claude_cmd("claude-sonnet-5-5", "x", lx.SCHEMA)
    for flag in ("--setting-sources", "--tools", "--strict-mcp-config", "--no-session-persistence", "--json-schema"):
        assert flag in cmd
    assert cmd[cmd.index("--tools") + 1] == "" and cmd[cmd.index("--setting-sources") + 1] == ""
    assert "cdli" not in lx.instructions().lower()


def test_p08c_glyph_key_covers_metrology():
    from src.metrology import METROLOGY_SYSTEMS

    signs = set().union(*(METROLOGY_SYSTEMS[k] for k in ("S", "SE", "B", "GAN2", "S'")))
    have = {p.stem for p in (ROOT / "analisis" / "11_p08c_confirmatorio" / "clave_signos").glob("*.jpg")}
    assert signs - have <= {"N29~c"}  # N29~c no existe en la lista de signos de Englund


def test_verify_eol_and_runs():
    assert verify.match_eol(b"a\nb\n", verify.sha256_bytes(b"a\r\nb\r\n")) == "CRLF"
    assert verify.match_eol(b"a\r\nb\r\n", verify.sha256_bytes(b"a\nb\n")) == "LF"
    checks = verify.run_all()
    assert not [c for c in checks if c.status == verify.FAIL], [c for c in checks if c.status == verify.FAIL]
