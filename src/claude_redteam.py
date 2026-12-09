"""Wrapper determinista para Claude Code CLI (Haiku en lote -> Opus Abogado del Diablo).

Uso CLI (cuando haya cuota disponible de Claude Code CLI):
  python -m src.claude_redteam --step triage   # Haiku clasifica discrepancias Tier A
  python -m src.claude_redteam --step audit    # Opus audita como Abogado del Diablo los top hallazgos
  python -m src.claude_redteam --step all      # Ejecuta ambos y guarda outputs/redteam/
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import CLAUDE_HAIKU_MODEL, CLAUDE_OPUS_MODEL, OUT_DIR

try:
    from pydantic import BaseModel, Field  # type: ignore

    class RedTeamVerdict(BaseModel):
        verdict: str = Field(description="ACEPTAR | RECHAZAR | REVISAR_MANUAL")
        alternative_explanations: list[str] = Field(default_factory=list)
        statistical_risks: list[str] = Field(default_factory=list)
        epigraphic_caveats: list[str] = Field(default_factory=list)
        summary_es: str = Field(description="Resumen técnico breve en español")

    HAS_PYDANTIC = True
except ImportError:  # pragma: no cover
    HAS_PYDANTIC = False

    @dataclass
    class RedTeamVerdict:  # type: ignore[no-redef]
        verdict: str
        alternative_explanations: list[str]
        statistical_risks: list[str]
        epigraphic_caveats: list[str]
        summary_es: str

        def model_dump(self) -> dict[str, Any]:
            return {
                "verdict": self.verdict,
                "alternative_explanations": self.alternative_explanations,
                "statistical_risks": self.statistical_risks,
                "epigraphic_caveats": self.epigraphic_caveats,
                "summary_es": self.summary_es,
            }


def is_claude_cli_available() -> bool:
    """Verifica si `claude` está instalado en el PATH."""
    return shutil.which("claude") is not None


def _invoke_claude(prompt: str, model: str, timeout_sec: int = 180) -> str:
    """Invoca Claude Code CLI en modo no interactivo (`-p`) pasando stdin vacío para evitar espera en Windows."""
    if not is_claude_cli_available():
        raise RuntimeError("Claude Code CLI (`claude`) no se encontró en el PATH.")

    cmd = ["claude", "-p", prompt, "--model", model, "--output-format", "text"]
    proc = subprocess.run(
        cmd,
        input="",
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_sec,
        check=True,
    )
    return proc.stdout.strip()


def run_devils_advocate_review(
    finding_payload: dict[str, Any],
    model: str = CLAUDE_OPUS_MODEL,
) -> dict[str, Any]:
    """Envía un hallazgo cuantitativo al modo Abogado del Diablo (Opus) con validación estricta."""
    prompt = (
        "Actúa como un asiriólogo computacional y estadístico escéptico (Abogado del Diablo). "
        "Analiza el siguiente hallazgo del proyecto proto-cuneiforme e intenta refutarlo buscando "
        "artefactos del parser ATF, sesgo de selección, colisiones triviales, cuotas redondas o errores del catálogo CDLI. "
        "Devuelve EXCLUSIVAMENTE un JSON válido con las claves: "
        "verdict (ACEPTAR | RECHAZAR | REVISAR_MANUAL), alternative_explanations (lista de strings), "
        "statistical_risks (lista de strings), epigraphic_caveats (lista de strings), summary_es (string).\n\n"
        f"HALLAZGO:\n{json.dumps(finding_payload, ensure_ascii=False, indent=2)}"
    )
    raw = _invoke_claude(prompt, model=model)
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

    data = json.loads(cleaned)
    if HAS_PYDANTIC:
        validated = RedTeamVerdict.model_validate(data)
        return validated.model_dump()
    validated = RedTeamVerdict(**data)
    return validated.model_dump()


def triage_discrepancies_batch(
    discrepancies: list[dict[str, Any]],
    model: str = CLAUDE_HAIKU_MODEL,
    max_items: int = 25,
) -> str:
    """Usa Haiku para clasificar rápidamente un lote de discrepancias aritméticas."""
    subset = discrepancies[:max_items]
    prompt = (
        "Clasifica estas discrepancias aritméticas de tablillas proto-cuneiformes (Tier A/H) en cuatro categorías: "
        "(1) posible error de escriba antiguo (off-by-one o acarreo), (2) posible errata de transliteración ATF/CDLI, "
        "(3) cuenta multi-producto / reverso no sumatorio, (4) posible cambio de sistema metrológico. "
        "Para cada P-number indica prioridad visual en cdli.earth (ALTA/MEDIA/BAJA). Responde en Markdown compacto.\n\n"
        f"{json.dumps(subset, ensure_ascii=False, indent=2)}"
    )
    return _invoke_claude(prompt, model=model)


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Red-Teaming automatizado con Claude Code CLI (Haiku -> Opus).")
    parser.add_argument("--step", choices=["triage", "audit", "all"], default="all")
    parser.add_argument("--max-items", type=int, default=20)
    args = parser.parse_args()

    out_rt = OUT_DIR / "redteam"
    out_rt.mkdir(parents=True, exist_ok=True)

    p01 = _load_json(OUT_DIR / "arithmetic_audit.json")
    p02 = _load_json(OUT_DIR / "consolidation_chains.json")
    p04 = _load_json(OUT_DIR / "copies_audit.json")

    if args.step in {"triage", "all"}:
        if not p01:
            raise FileNotFoundError("Falta outputs/arithmetic_audit.json. Ejecuta P01 primero.")
        discs = (p01.get("discrepancy_records", []) + p01.get("intracase_discrepancy_records", []))
        tier_a = [d for d in discs if d.get("damage_tier") == "A"]
        batch = tier_a[: args.max_items] if tier_a else discs[: args.max_items]
        print(f"[Haiku] Triaje de {len(batch)} discrepancias prioritarias...")
        md = triage_discrepancies_batch(batch, max_items=args.max_items)
        triage_file = out_rt / "haiku_triage_discrepancies.md"
        triage_file.write_text(md + "\n", encoding="utf-8")
        print(f"        Guardado en {triage_file}")

    if args.step in {"audit", "all"}:
        verdicts: dict[str, Any] = {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "model": CLAUDE_OPUS_MODEL,
            "reviews": {},
        }
        if p01:
            print("[Opus] Abogado del Diablo sobre resumen P01...")
            payload_p01 = {
                k: p01.get(k)
                for k in (
                    "protocol", "evidence_level", "auditable_complete", "auditable_tier_A",
                    "exact_matches", "exact_matches_tier_A", "intracase_exact",
                    "total_nontrivial_equations", "null_mean_equations", "null_max_equations",
                    "p_value", "exact_by_structure", "exact_by_system", "error_taxonomy",
                )
            }
            payload_p01["top_discrepancies_tier_A"] = [
                d for d in (p01.get("discrepancy_records", []) + p01.get("intracase_discrepancy_records", []))
                if d.get("damage_tier") == "A"
            ][:15]
            verdicts["reviews"]["P01"] = run_devils_advocate_review(payload_p01)
        if p02:
            print("[Opus] Abogado del Diablo sobre resumen P02...")
            payload_p02 = {
                k: p02.get(k)
                for k in (
                    "protocol", "evidence_level", "total_compatible_tablet_pairs",
                    "total_observed_links", "total_multi_entry_pairs", "significant_pairs_fdr",
                    "global_summary", "passes_protocol",
                )
            }
            payload_p02["top_chains"] = p02.get("chains", [])[:15]
            verdicts["reviews"]["P02"] = run_devils_advocate_review(payload_p02)
        if p04:
            print("[Opus] Abogado del Diablo sobre resumen P04...")
            payload_p04 = {
                k: p04.get(k)
                for k in (
                    "protocol", "evidence_level", "eligible_tablets_min_entries",
                    "total_same_period_pairs_tested", "significant_pairs_fdr",
                    "significant_by_category", "passes_protocol",
                )
            }
            payload_p04["top_significant_pairs"] = p04.get("significant_pairs", [])[:15]
            verdicts["reviews"]["P04"] = run_devils_advocate_review(payload_p04)

        audit_file = out_rt / "opus_devils_advocate.json"
        audit_file.write_text(json.dumps(verdicts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"        Guardado en {audit_file}")


if __name__ == "__main__":
    main()
