# Upstream access and redistribution boundaries

The included analysis needs **none** of the datasets or checkpoints below. To inspect the experimental inputs separately, obtain them from the original providers and review their terms. Public access is not permission to relicense the source text or model weights. Revision identifiers below are recorded for the **passage pilot** and do not establish which exact revisions every historical run used.

## Datasets

| Source | Pilot snapshot and split | Notes |
|---|---|---|
| [TriviaQA project](https://nlp.cs.washington.edu/triviaqa/) | [Dataset revision](https://huggingface.co/datasets/mandarjoshi/trivia_qa/tree/0f7faf33a3908546c6fd5b73a660e0f8ff173c2f); `rc.nocontext`, validation | Joshi et al. (2017). Upstream states that the University of Washington does not own the copyright in included questions and documents. This candidate does not redistribute those texts. |
| [SQuAD 2.0 project](https://rajpurkar.github.io/SQuAD-explorer/) | [Dataset revision](https://huggingface.co/datasets/rajpurkar/squad_v2/tree/3ffb306f725f7d2ce8394bc1873b24868140c412); validation | Rajpurkar, Jia and Liang (2018). The project distributes its data under CC BY-SA 4.0. Use the upstream notices and attribution if obtaining or redistributing covered material. |

Optional download example for a separate, network-enabled environment with Hugging Face `datasets` installed. Keep its cache outside any proposed public repository. This fetches data only; it does not recreate the experiment.

```python
from datasets import load_dataset
trivia = load_dataset('mandarjoshi/trivia_qa', 'rc.nocontext', split='validation',
                      revision='0f7faf33a3908546c6fd5b73a660e0f8ff173c2f')
squad = load_dataset('rajpurkar/squad_v2', split='validation',
                     revision='3ffb306f725f7d2ce8394bc1873b24868140c412')
```

The historical shifted batch used the first 48 usable SQuAD 2.0 validation items, in seed-dependent order, without passages. The pilot is distinct: article-disjoint panels with passages, 24 items per stratum, panel seed `20261230`, training seeds `101`–`104`. The example above is not a reconstruction of the panel exclusion history.

## Models

Read the upstream model card and applicable terms before retrieving a checkpoint. No weights, adapters, or bytes fetched from these repositories are part of this candidate.

| Alias | Model card or pinned pilot snapshot |
|---|---|
| `qwen05` | [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct), historical student |
| `qwen15` | [Qwen2.5-1.5B-Instruct, pilot revision](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/tree/989aa7980e4cf806f80c7fef2b1adb7bc71aa306) |
| `qwen3b` | [Qwen2.5-3B-Instruct, pilot revision](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/tree/aa8e72537993ba99e69dfaafa59ed015b17504d1), teacher and also a historical student |
| `smollm2` | [SmolLM2-1.7B-Instruct, pilot revision](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct/tree/31b70e2e869a7173562077fd711b654946d38674) |
| `olmo2` | [OLMo-2-0425-1B-Instruct](https://huggingface.co/allenai/OLMo-2-0425-1B-Instruct), historical student |

The auxiliary source-shift check uses [NQ-Open](https://huggingface.co/datasets/google-research-datasets/nq_open), derived from [Natural Questions](https://github.com/google-research-datasets/natural-questions). The artifact includes recorded batch ECE for that check and for the A10 FP16 and in-loop int8 checks, not their questions, weights, or training histories. See [historical evidence](docs/HISTORICAL.md).
