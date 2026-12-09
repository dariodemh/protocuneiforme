"""Wrapper determinista para Claude Code CLI (Haiku 5.5 en lote -> Opus 5.5 Abogado del Diablo)."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from typing import Any

from config import CLAUDE_HAIKU_MODEL, CLAUDE_OPUS_MODEL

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


def _invoke_claude(prompt: str, model: str, timeout_sec: int = 120) -> str:
    """Invoca Claude Code CLI en modo no interactivo (`-p`) devolviendo stdout limpio."""
    if not is_claude_cli_available():
        raise RuntimeError("Claude Code CLI (`claude`) no se encontró en el PATH.")

    cmd = ["claude", "-p", prompt, "--model", model, "--output-format", "text"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec, check=True)
    return proc.stdout.strip()


def run_devils_advocate_review(
    finding_payload: dict[str, Any],
    model: str = CLAUDE_OPUS_MODEL,
) -> dict[str, Any]:
    """Envía un hallazgo cuantitativo al modo Abogado del Diablo (Opus 5.5) con validación estricta."""
    prompt = (
        "Actúa como un asiriólogo computacional y estadístico escéptico (Abogado del Diablo). "
        "Analiza el siguiente hallazgo del proyecto proto-cuneiforme e intenta refutarlo buscando "
        "artefactos del parser ATF, sesgo de selección, colisiones triviales o errores del catálogo CDLI. "
        "Devuelve EXCLUSIVAMENTE un JSON válido con las claves: "
        "verdict (ACEPTAR | RECHAZAR | REVISAR_MANUAL), alternative_explanations (lista de strings), "
        "statistical_risks (lista de strings), epigraphic_caveats (lista de strings), summary_es (string).\n\n"
        f"HALLAZGO:\n{json.dumps(finding_payload, ensure_ascii=False, indent=2)}"
    )
    raw = _invoke_claude(prompt, model=model)
    # Limpia posibles cercas ```json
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
    """Usa Haiku 5.5 para clasificar rápidamente un lote de discrepancias aritméticas."""
    subset = discrepancies[:max_items]
    prompt = (
        "Clasifica estas discrepancias aritméticas de tablillas proto-cuneiformes en tres categorías: "
        "(1) posible error de escriba antiguo, (2) posible errata de transliteración ATF/CDLI, "
        "(3) cambio de sistema metrológico no detectado. Responde en Markdown compacto.\n\n"
        f"{json.dumps(subset, ensure_ascii=False, indent=2)}"
    )
    return _invoke_claude(prompt, model=model)
