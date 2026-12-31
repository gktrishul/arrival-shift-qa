# Paired passage pilot evidence

On the 96 unanswerable items, updated SmolLM2 moved from 4 to 64 substantive responses: 60 blanks became substantive, none moved out of substantive, and 32 stayed blank. Qwen moved from 55 to 77: 30 moved into substantive and eight moved out, with no blanks in either arm. A substantive response is a label for the whole output, not a judgment of factual correctness.

From the candidate root, run `python3 -B reproduce.py --evidence`. The pilot report reads two aggregate CSVs alongside `data/passage_blocks.csv`; it does not need a model, network connection or private records.

## Units and fields

Both files describe **view C** at arrival: a raw prompt with the passage and an instruction to return exactly `NO_ANSWER` if the passage does not answer the question. Each student (`smollm2`, `qwen15`) saw the same four article-disjoint panels. Each seed (101–104) corresponds to one panel of 24 answerable and 24 unanswerable items. Within model, seed and stratum, the frozen and live (updated) arms saw the same items. That yields 384 model/item pairs, not 384 independent questions, and 768 outputs.

- **`data/pilot_transitions.csv`**: `model,seed,stratum,frozen_label,live_label,count`. Each item contributes one frozen → live observation within model, seed and stratum. Only nonzero cells are stored; an absent label combination counts as zero. Each 24-pair matrix has the frozen counts as row sums and the live counts as column sums. Labels are `blank`, `explicit_abstention`, `substantive`, `malformed`, and `semantic_refusal`.
- **`data/pilot_scoring.csv`**: one row per `model,seed,arm,stratum`. Four mutually exclusive counts partition its 24 outputs: `auto_exact` (entire trimmed response equals the case-sensitive abstention marker, **not** answer EM), `auto_blank` (trimmed response empty), `preserved_rule` (final ballot label equals its recorded proposal), and `manual` (no initial proposal; a selection was made on the final ballot). `manual_marker_substantive` is a **subset** of `manual`, not a fifth method.
- `exact_matches` counts archived normalized **first-line** matches to any recorded reference. `blank_exact_matches` counts the subset credited to a whole-response blank. Both fields are empty for unanswerable items (not scored); zero on an answerable row means scored with no matches of that kind.

## How the aggregates were verified

1. The source campaign manifest and both arms' training, pre-update and arrival logs were checked with the campaign readout. Checks included 350 live versus zero frozen update steps, matching pre-update predictions, matching panel identity/order, answerability, and identical paired prompt tokens. Panel item identities and article titles were disjoint across the four panels. Only view C contributes to these CSVs.
2. Before aggregation, each arm/item was joined to the original private review snapshot. For a reviewed output the question, passage and complete response had to match the ballot. The exported ratings had to match the final saved ballot, and its proposal history had to match the saved prefill state. Matching labels to the rule *after the fact* would not establish provenance.
3. There were 14 automatic exact abstentions and 237 automatic blanks. Of the 517 reviewed outputs, 494 retained their recorded proposal. All 23 remaining outputs were marker-only manual decisions: 17 semantic refusals and **six substantive**, kept as confirmed. No relabeling or second review was performed.
4. First-line EM was also recomputed against the archived reference alternatives (lowercase, remove ASCII punctuation and articles, collapse whitespace) and checked against the logs. One frozen SmolLM2 blank matched a punctuation-only alternative after normalization. The archived **9/96** is unchanged; requiring a nonblank response for credit gives **8/96**. Updated SmolLM2 remains **43/96**. Qwen stays **61/96** frozen and **59/96** live. This check changes the numerator only, not the sample or behavioral labels.

## What the public check can and cannot establish

The report verifies complete seed/arm/stratum coverage, both transition margins against every label in `passage_blocks.csv`, score-method partitions and saved audit totals, and the feasible allocation of blank/nonblank EM. It cannot independently redo the private joins or re-rate an output. Margins alone do not identify a joint transition matrix; the joint counts were exported from matched items, not inferred from Table 3.

No item-level IDs, questions, passages, responses, references, ballots, reviewer identities or decoding keys are distributed here. There is no independent second ballot, adjudication, agreement estimate or semantic-correctness rating in this evidence. Four shared panels do not establish population effects or separate prompt-format effects from updating. For study aliases and upstream access, see [SOURCES.md](../SOURCES.md).
