# Proto-Cuneiforme: Auditoría Computacional del Corpus de Uruk IV/III (~3350–3000 a. C.)

Análisis computacional reproducible, con **protocolos congelados SHA-256**, **modelos nulos de permutación**, **aritmética exacta en fracciones** sobre los sistemas metrológicos de Englund y un **lector web interactivo sin servidor** desplegable en Hostinger o GitHub Pages.

## Qué investiga este repositorio
Sobre las ~5,000+ tablillas administrativas más antiguas de la historia humana (corpus abierto del [CDLI](https://github.com/cdli-gh/data) + glifos CC BY 4.0 de [`cdli-gh/proto-cuneiform_signs`](https://github.com/cdli-gh/proto-cuneiform_signs)):

1. **P01 — Auditoría aritmética interna (`src/arithmetic_audit.py`):** compara sumas del anverso contra los totales del reverso en los 4 sistemas metrológicos principales (**Sexagesimal S, Bisexagesimal B, Capacidad ŠE y Área GAN2**) usando aritmética exacta (`fractions.Fraction`). Separa sumas exactas, errores de escriba de hace 5,200 años y posibles erratas de transliteración del CDLI (`outputs/errata_cdli.csv`).
2. **P02 — Cadenas de consolidación contable entre tablillas (`src/consolidation.py`):** busca si los totales del reverso de una tablilla reaparecen como entradas en otra tablilla que comparte signos de institución/producto, sometido a un **modelo nulo de permutación tablilla por tablilla** (1,000+ simulaciones aceleradas con NumPy/Numba).
3. **P03 — Redes de signos e instituciones (`src/sign_networks.py`):** grafo bipartito tablilla–signo y PMI para distinguir estadísticamente funcionarios/instituciones, bienes y operaciones sin asumir lecturas fonéticas.
4. **Red-teaming y trazabilidad (`src/protocol_lock.py` + `src/claude_redteam.py`):** cada protocolo se congela con hash SHA-256 antes de correr el corpus completo, y Claude Opus 5.5 audita los hallazgos intentando refutarlos.
5. **Lector web sin servidor (`docs/index.html` + `deploy_hostinger.py`):** explora tablillas por P-number, anverso/reverso, conversión metrológica en vivo, cadenas de consolidación y tabla de resultados, listo para subir a Hostinger en un comando.

## Instalación rápida

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux / WSL2:       source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
pytest -v
```

## Cómo obtener el corpus abierto del CDLI y correr el pipeline

```bash
# 1. Congelar protocolos antes de tocar el corpus completo
python -m src.protocol_lock freeze

# 2. Descargar / preparar el corpus Proto-Cuneiforme (clona cdli-gh/data o usa archivos locales en data/raw/)
python run_pipeline.py --step all

# 3. Auditoría escéptica vía Claude Code CLI (Haiku 5.5 -> Opus 5.5)
python -m src.claude_redteam

# 4. Publicar lector interactivo en Hostinger (sube SOLO docs/)
python deploy_hostinger.py
```

## Orquestación en Google Antigravity
Abre `AGENTS.md` para ver la matriz exacta de modelos (**Gemini 4 Hydrogen / Neon**, **Claude Opus / Sonnet / Haiku 5.5**) y el prompt maestro listo para pegar en Antigravity.
