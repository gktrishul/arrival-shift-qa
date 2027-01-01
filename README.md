# Shift or Updates?

**A Frozen Control for Calibration Under Shift in Continually Distilled Language Models** · Gaurang Kher (Atlassian). Reproduction artifact for the 31 December 2026 preprint. Earlier drafts were titled *When the Questions Change: Separating Shift from Adaptation in Short-Answer Language Models*.

## Quick start

From the candidate folder, using Python 3.9 or later:

```sh
python3 -B verify_release.py                  # compare the clean snapshot to its reviewed manifest
python3 -B reproduce.py                        # render all three manuscript tables as Markdown
python3 -B reproduce.py --table 3              # just the passage pilot
python3 -B reproduce.py --figure               # values plotted in Figure 1
python3 -B reproduce.py --evidence             # check and render the supporting results
python3 -B -m unittest discover -s tests -v    # run regression, validation, and CLI tests
```

The runtime and tests use only the standard library. No pip install, training, dataset download, network, GPU, or credentials are required. `-B` keeps bytecode caches out of the release tree. Redirect output **outside this folder** to save a report without changing the manifest check. The checksums are a snapshot for review, not a signature.

**What is reproducible?** The three numbered tables, the values plotted in Figure 1, historical calibration levels and seed signs, blank/credit counts, SmolLM2 blanks per cycle and teacher-answer counts, paired passage-pilot transitions, rule-assisted scoring counts and EM sensitivity, plus the auxiliary NQ-Open and A10 results. Start with the [claim-to-evidence map](docs/CLAIMS.md). Nine CSVs contain aggregated counts or calibration measures. The historical panel uses five models; the passage pilot compares two models on the same four seed/article blocks. Do not treat each question as an independent training history.

| Directory or file | Purpose |
|---|---|
| `analysis/` | Table calculations and cross-file validation for historical and pilot evidence |
| `data/` | Numeric aggregates plus study category labels. See the [table data dictionary](DATA.md), [historical schemas](docs/HISTORICAL.md), and [pilot schemas](docs/PILOT.md). |
| `docs/` | Claim coverage, provenance, experimental scope, and evidence limitations |
| `tests/` | Paper regressions, negative cases for malformed inputs, end-to-end CLI and integrity checks |
| `.github/workflows/test.yml` | Runs the same checks on pushes and pull requests with read-only repository permissions |
| `SOURCES.md`, `CITATION.cff` | [Upstream access and terms](SOURCES.md), plus citation metadata |
| `MANIFEST.sha256`, `verify_release.py` | Reviewed file list, content integrity, and rejection of unexpected files or symlinks |

**What is not included?** Raw questions, passages, reference answers, generations, item-level IDs, ballots, reviewer keys, weights, and the training harness. This is a result-reproduction artifact, not an end-to-end training release. It cannot establish independent adjudication or evaluate a different response-labeling rule.

**Release status:** local candidate only. No software or data license is granted in this snapshot. Confirm rights-holder approval for the specific files and a separate artifact license before publishing. The proposed arXiv license applies to the article only.
