# Data dictionary and provenance

Rows are aggregates, not examples from the benchmarks. All CSVs use a header row and UTF-8. `seed` is an integer; identifiers such as `qwen15` are study aliases, not checkpoint revisions. `live` means updated and `frozen` means no student updates. Model aliases and upstream links are in [SOURCES.md](SOURCES.md).

## `calibration_pairs.csv` (Table 1)

- `model`, `seed`: paired-run identity. The 0.5B Qwen has seeds 42–50; the other four models use 42–46. No seed is shared across models as a substitute for an independent question panel.
- `probe_n`: size of the separate fixed probe (100 or 48). **Not** the denominator of the calibration change; all arrival stream batches contained 48 questions.
- `live_shock`, `frozen_shock`: for each arm, arrival-batch expected calibration error (ECE) at cycle 7 minus the unweighted mean of batch ECE at cycles 1 through 6. ECE values are on the 0–1 scale; a change can be negative. Table 1 averages shocks by model, subtracts within seed, then reports mean, minimum and maximum of those differences. The extrema are an observed seed range, not a confidence interval.
- Export provenance: the study's validated FP16/MPS paired-run readout, using complete original 0.5B runs and the matched cross-family run resolver. Some historical runs have no item-level stream logs; paired question identity cannot retrospectively be checked for those batches. These data permit recalculation of the model summaries, not the underlying ECE bins.

## `smollm2_arrival.csv` (Table 2)

- `seed`, `arm`: one cycle-7 batch of SmolLM2-1.7B, after stripping prediction whitespace, in the **historical question-only** condition.
- `nonempty_n`, `nonempty_credit`: number with a nonempty reference and number receiving the historical binary containment credit. `empty_n`, `empty_credit`: corresponding counts for empty-reference items. An empty reference is not independently established unanswerability without the passage.
- `blanks`: number of blank predictions across both strata. `mean_confidence`: mean of stored token-derived answer confidences across both strata. `brier`: mean squared difference between that confidence and the binary containment-credit label. These are averages on a 0–1 scale, not percentages. Each frozen seed is retained even though its displayed values are identical.
- Export provenance: the validated cycle-7 stream batch, not the post-update fixed probe. The collector aggregated the source rows before writing this CSV. Per-item text, scores, and IDs are not included.

## `passage_blocks.csv` (Table 3)

- `model`, `seed`, `arm`, `stratum` (`answerable` or `unanswerable`) identify a block. Each of four seeds (101–104) is paired with a different article-disjoint panel; each panel has 24 questions per stratum per arm. Use the complete stratum as the denominator, not just nonblank responses.
- `n`: total outputs. `substantive`, `semantic_refusal`, `malformed`, `blank`, `explicit_abstention`: mutually exclusive counts summing to `n`. Ratings reflect the entire response; a substantive label is not an assertion that the answer is correct. Blanks and exact `NO_ANSWER` outputs were identified automatically; 494 other ratings retained rule proposals and 23 were assigned manually. No second independent rating is implied.
- `exact_matches`: number of normalized first-line exact matches on answerable items; intentionally empty for the unanswerable stratum. A frozen SmolLM2 blank matched a punctuation-only reference alternative under normalization. Its credit is preserved, as in the paper.
- Export provenance: projection of the validated single-ballot aggregate; no ratings, ballot order, reviewer identity, or private join key is needed to reproduce Table 3. Sum counts within model, arm and stratum. Use substantive counts on unanswerable items and exact matches on answerable items. Multiply the updated rate minus the frozen rate by 100 for percentage points. Equal block sizes here make the pooled rate difference equal the mean of paired block differences.
