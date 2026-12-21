"""El conversor y el lector web dicen lo mismo que el código, y el despliegue no envía credenciales a ciegas."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import deploy_hostinger as dep  # noqa: E402
from src import build_reader, cdli_ingest  # noqa: E402


def _data(name):
    return json.loads((ROOT / "docs" / "data" / name).read_text(encoding="utf-8"))


def test_web_converter_uses_the_published_tables():
    web = _data("corpus_summary.json")["metrology"]
    assert web == build_reader.web_metrology()
    assert web["SE"]["N26"] == [1, 15] and web["SE"]["N30~c"] == [1, 50] and "N16" not in web["SE"]


def test_web_reader_matches_the_current_audit():
    audit = build_reader.current_audit()
    status = {r["p_number"]: "exact_match" for r in audit["exact_records"]} | {r["p_number"]: "discrepancy" for r in audit["discrepancy_records"]}
    web = {t["p_number"]: t["audit_status"] for t in _data("tablets_sample.json") if t["audit_status"] != "not_auditable"}
    assert web == status
    assert web["P005379"] == "exact_match"


def test_essay_null_figure_uses_the_real_values():
    html = (ROOT / "docs" / "ensayo.html").read_text(encoding="utf-8")
    real = json.loads((ROOT / "analisis/16_nulo_p01d/resultados.json").read_text(encoding="utf-8"))
    for key, name in (("AH", "A_y_H"), ("A", "Nivel_A")):
        m = re.search(rf"\b{key}:\s*\{{[^}}]*?nulo:\s*\[([\d,\s]+)\]", html)
        assert m and [int(x) for x in m[1].split(",")] == real[name]["nulo"]
    assert "Math.random" not in html


def test_env_example_names_are_the_ones_the_script_reads(monkeypatch):
    names = re.findall(r"^HOSTINGER_SFTP_(\w+)=", (ROOT / ".env.example").read_text(encoding="utf-8"), re.M)
    assert {"HOST", "PORT", "USER", "PASSWORD", "KEY", "FINGERPRINT"} == set(names)
    for n in names:
        monkeypatch.setenv(f"HOSTINGER_SFTP_{n}", f" v-{n} ")
        assert dep._env(n) == f"v-{n}"
    monkeypatch.delenv("HOSTINGER_SFTP_HOST")
    monkeypatch.setenv("HOSTINGER_HOST", "antiguo")
    assert dep._env("HOST") == "antiguo"


def test_deploy_never_authenticates_against_an_unverified_server():
    with pytest.raises(RuntimeError, match="sin verificar"):
        dep.check_host_key("SHA256:abc", "")
    with pytest.raises(RuntimeError, match="no es la esperada"):
        dep.check_host_key("SHA256:abc", "SHA256:xyz")
    dep.check_host_key("SHA256:abc", "SHA256:abc")
    dep.check_host_key("SHA256:abc", "abc")


def test_snapshot_is_written_with_the_sealed_line_endings(tmp_path, monkeypatch):
    class Resp:
        headers: dict = {}

        def raise_for_status(self):
            pass

        def json(self):
            return [{"id": 1, "inscription": {"atf": "&P000001 = X\r\n1. 1(N01)"}}]

    monkeypatch.setattr(cdli_ingest.requests, "get", lambda *a, **k: Resp())
    d = cdli_ingest.fetch_cdli_api(tmp_path, periods=("Uruk V",), delay_sec=0)["cdli_api_dir"]
    assert (d / "cdli_uruk_raw.jsonl").read_bytes().endswith(b"}\r\n")
    # El ATF del CDLI trae CRLF propios: el modo texto de Windows los dejó como CR CR LF, y así están sellados.
    assert (d / "cdli_uruk_raw.atf").read_bytes() == b"&P000001 = X\r\r\n1. 1(N01)\r\n\r\n"


def test_figures_script_imports():
    spec = importlib.util.spec_from_file_location("figuras", ROOT / "paper" / "figuras.py")
    spec.loader.exec_module(importlib.util.module_from_spec(spec))


def test_html_pages_are_well_nested():
    from html.parser import HTMLParser

    class P(HTMLParser):
        VOID = {"meta", "link", "br", "hr", "img", "input", "col", "source"}

        def __init__(self):
            super().__init__()
            self.stack, self.bad = [], []

        def handle_starttag(self, tag, attrs):
            if tag not in self.VOID:
                self.stack.append((tag, self.getpos()))

        def handle_startendtag(self, tag, attrs):
            pass

        def handle_endtag(self, tag):
            if self.stack and self.stack[-1][0] == tag:
                self.stack.pop()
            else:
                self.bad.append((tag, self.getpos()))

    for name in ("index.html", "ensayo.html"):
        p = P()
        p.feed((ROOT / "docs" / name).read_text(encoding="utf-8"))
        assert not p.bad and not p.stack, (name, p.bad[:3], p.stack[:3])
