# proto_cuneiforme

*A computational audit of the oldest surviving bookkeeping.* [Versión en español](README.md) (the full documentation is in Spanish).

We check, with exact rational arithmetic, the CDLI transliterations of all 6,642 proto-cuneiform administrative tablets from Uruk V–III (c. 3350–3000 BCE). Each analysis was written down and sealed with SHA-256 before it was run, and its results were compared with chance. AI agents did most of the work, and no Assyriologist has reviewed it yet.

**Can you read proto-cuneiform?** We need human readings of a few photographs. The [reading page](https://dariodemh.github.io/protocuneiforme/lector/) (in English and Spanish) starts with ten tablets. Please use it before reading on, because some of them are discussed below.

## Results

| Question | Result | Status |
|---|---|---|
| Does the published metrological table balance more accounts than other tables? | **274** exact non-trivial equations; none of 10,000 random order-preserving tables gets there (mean 146, max 248; p = 0.0001). Leaving out the 116 that balance under any table: **158 vs. about 30** | well supported |
| What explains the 72 accounts that do not balance? | Nothing visible in the sums. 17 fit “one impression too many or too few”, but 16 would by chance; 48 fit none of the explanations we tried | no excess over chance |
| Can the numeral values be recovered without a table? | In system S, yes: **N14 = 10, N34 = 60, N48 = 600**, matching Englund. Outside S the method fails | S only |
| Does the arithmetic confirm the published fine ŠE fractions? | Cannot be decided: in 15 of the 16 equations where they occur the outcome does not depend on their values | not evaluable |
| Are there copies and duplicates? | 4 pairs, 2 already recorded by the CDLI. Exploratory: **CUSAS 31, 005 reproduces the obverse of the Kish tablet sign for sign** (modern replica, ancient copy or data error; needs expert examination) | supported |
| Are there consolidation chains between tablets? | This test cannot tell: it would need 14 planted chains to reach 80% power. There is an upper bound of 12 chains of the type sought among 664 compatible pairs | not evaluable |
| Can blind AI readers tell transliteration errors from scribal errors? | Not yet: the validity gate failed (accuracy 0.82 and 0.79 against a required 0.90) | informative negative |
| Candidate transliteration error | **P387744** (CUSAS 31, 111): three pairs of blind AI readers see 1(N45) where the ATF has 2(N45), and the account then balances. Not confirmed by any human reader | exploratory |

## Check it yourself

```bash
pip install -r requirements.lock
python -m pytest -q
python run_pipeline.py --step fetch
python run_pipeline.py --step parse
python -m src.verify --rerun
```

The last command recomputes the seals, checks the order of seals and results in git, re-runs every sealed analysis and compares the output byte for byte. It takes about ten minutes.

**What the seals do and do not prove.** For protocols v2.0–v2.4, the seal and the results reached GitHub in the same push, so their order rests on local commits only. From v2.5 on, the seal is published first and the code refuses to run otherwise (`protocolos/evidencia_externa.json`).

## Read more

- [Interactive essay](https://dariodemh.github.io/protocuneiforme/ensayo.html), [technical report](https://dariodemh.github.io/protocuneiforme/articulo.html) (with an English abstract) and [tablet reader](https://dariodemh.github.io/protocuneiforme/), all in Spanish.
- To cite: Morales, Dario. 2026. *proto_cuneiforme*. Zenodo. https://doi.org/10.5281/zenodo.25510442 (always the latest version; v2.6.0 is https://doi.org/10.5281/zenodo.25510443).
- Code under the MIT licence. The CDLI corpus is not redistributed. Sign drawings by R. K. Englund, CC BY.

