# Model card — Group G40, A1

## Adapter

| Item | Value |
| --- | --- |
| Download link | [Kaggle dataset `agenticassg3`](https://www.kaggle.com/datasets/abdullahbinnasir1611/agenticassg3); grant the TA access |
| Base model | `Qwen/Qwen3-4B-Instruct-2507` |
| Method | QLoRA supervised fine-tuning; no DPO |
| Adapter weights SHA-256 | `b00941943caeab205c79557bb8a6516b8ed0d96e20c0fb160ad8699093a1fa39` |
| Run-manifest adapter hash prefix | `2d53f604beeb` |

## Training data and settings

| Item | Value |
| --- | --- |
| Source | `python -m harness.build_sft_data --out data_sft.jsonl` on the fixed training split |
| SFT examples | 1,851 |
| Leakage check | Passed: `OK: no overlap with evaluation questions.` |
| Epochs | 2 |
| LoRA rank / alpha / dropout | 16 / 32 / 0.05 |
| Learning rate | 0.0002 |
| Maximum sequence length | 2,048 |
| Adapter seed | 13 |
| GPU | Tesla T4 |
| Training duration | Approximately 3 h 50 min, estimated from the recorded progress output; the final cell runtime was not retained |

## Training curve

![SFT training loss](report/sft_loss.png)

The source loss plot is included in the Kaggle adapter dataset as `sft_loss.png`.

## Practice-set results

Three-seed means; score confidence intervals are 95% bootstrap intervals over conversations.

| Version | Score | Accuracy | Citation F1 |
| --- | --- | --- | --- |
| M0+A0 | 62.36 [55.08, 69.36] | 0.65 | 0.52 |
| M0+A1 | 61.24 [55.91, 66.48] | 0.55 | 0.50 |
| M2+A0 | 86.07 [79.42, 91.62] | 0.82 | 0.88 |
| M2+A1 | 89.31 [84.29, 93.75] | 0.83 | 0.91 |

The full table, effects, and limitations are in [report/section.tex](report/section.tex).
No budget ablation was run; only the fixed 768-token memory budget was evaluated.

## Observed failure cases

- On the accession-to-mortgaged-property question, M2+A1 answered section 70 and cited
  `TPA-70`; the expected section was 63 (`TPA-63`). Both IDs were retrieved, so the
  citation monitor did not identify this semantic mismatch.
- On the section 108 amendment question, M2+A1 reported a 1975 adaptation-order note
  where the benchmark expected the 1929 insertion note.
- In a memory-dependent sedition question, M2+A1 answered section 101 instead of the
  expected section 124A, despite the prior offence fact being available in memory.

These are practice-set examples, not claims about secret-test performance. See
`ERRORS.csv` for the reviewed sample and error codes.

## Scope and limitations

This model is an academic legal-information prototype, not legal advice. It may retrieve
an irrelevant provision, state an incorrect or outdated legal detail, or fail to use a
correctly remembered fact. The citation monitor records ungrounded citation IDs but does
not verify entailment and does not rewrite, block, or abstain on an answer. The M2
relevance score uses deterministic lexical-vector cosine similarity rather than a learned
embedding.

Secret-test evaluation is incomplete in the local workspace: only M0+A0 has completed
result manifests for seeds 13 and 42; a seed-2026 trace exists without a matching result
manifest, and the other configurations are not complete. No secret-test performance claim
is made here. Keep held-out questions and their traces private.
