# How to verify the paper

This artifact reanalyzes aggregate research records. It is not a training framework. Use `python3 -B reproduce.py` for the numbered tables and `python3 -B reproduce.py --evidence` for the prose results. No credentials, hardware accelerator, package install or network call is required for either command.

| Paper location | Claim to check | Source and calculation |
|---|---|---|
| Abstract and Table 1 | Additional ECE rise and seed range for each of five checkpoints | `calibration_pairs.csv`: subtract frozen from live within seed. `ece_cycles.csv`: independently reconstruct each input shock from cycles 1–7. |
| Same shift, different contrasts | Counts of positive seed differences; SmolLM2 absolute pre/arrival levels | `ece_cycles.csv` and `calibration_pairs.csv`. Do not pool the 100- and 48-probe campaigns. |
| Table 2 and accompanying text | Hits by reference stratum, blank rate, confidence and Brier; nine credited and six uncredited frozen blanks | `smollm2_arrival.csv` and `historical_blanks.csv`. The latter preserves joint blank/credit counts by reference stratum. |
| Abstract and Table 3 | Paired blank-to-substantive movements, arm rates and accuracy | `pilot_transitions.csv` joins the two response labels **before** aggregation. `passage_blocks.csv` retains the separate margins and first-line exact matches for all four blocks. |
| Passage pilot scoring note | Automatic, rule-assisted and manual counts; nonblank-EM check | `pilot_scoring.csv` gives score and provenance counts (not an independent second ballot). The sensitivity check changes the numerator only. |
| Two narrower checks | NQ-Open source shift; A10 FP16 and in-loop int8 live changes | Separate campaign rows in `ece_cycles.csv`. No matched low-bit frozen control or precision interaction is claimed. |

## Experiment context

The historical stream used a Qwen2.5-3B-Instruct teacher, 48 questions per cycle, greedy decoding (32-token cap), and 14 teacher routes per batch. The live arm used a persistent rank-8 LoRA adapter (scale 16, dropout 0.05), 50 AdamW steps per cycle, learning rate 0.0002, and a 1,000-example replay capacity. The historical target was question-only SQuAD 2.0; the separate pilot supplied passages and an explicit abstention option. A seed varies an earlier training history; four article panels in the pilot do not justify treating individual responses as independent histories. Experimental validation ran on the private source records before aggregate export.

## What cannot be checked from this release

Aggregate data let a reader recalculate results, **not** re-run training, verify article disjointness from item IDs, re-rate answers, prove the rule measures semantic correctness, or reconstruct every original ECE bin. No doubled human ballot, native-chat comparison, or public checkpoint archive is implied. See [upstream sources](../SOURCES.md) for what can be obtained separately. Eligibility for public release of these scripts and numeric records still needs approval; a paper distribution license is not an artifact license.
