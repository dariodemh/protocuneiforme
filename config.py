from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
OUT_DIR = BASE_DIR / "outputs"
PROTO_DIR = BASE_DIR / "protocolos"
DOCS_DIR = BASE_DIR / "docs"
DOCS_DATA_DIR = DOCS_DIR / "data"
STATE_FILE = BASE_DIR / "pipeline_state.json"

for d in (RAW_DIR, OUT_DIR, PROTO_DIR, DOCS_DATA_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Periodos objetivo en el catálogo oficial del CDLI
TARGET_PERIODS = (
    "Uruk IV",
    "Uruk III",
    "Uruk V",
    "ED I-II",  # Control comparativo opcional
)

# Parámetros estadísticos congelables
RANDOM_SEED = 20261208
NULL_PERMUTATIONS = 1000
FDR_ALPHA = 0.05
MIN_CONSOLIDATION_VALUE = 10  # Evita colisiones triviales en números pequeños (1, 2, 3...)
MIN_SHARED_SIGNS = 1          # Exige al menos 1 signo de producto/institución compartido

# Repositorios oficiales abiertos del CDLI
CDLI_DATA_REPO = "https://github.com/cdli-gh/data.git"
CDLI_SIGNS_REPO = "https://github.com/cdli-gh/proto-cuneiform_signs.git"

# Modelos CLI verificados en `claude` (Claude Code CLI)
CLAUDE_HAIKU_MODEL = "haiku"
CLAUDE_SONNET_MODEL = "sonnet"
CLAUDE_OPUS_MODEL = "opus"
