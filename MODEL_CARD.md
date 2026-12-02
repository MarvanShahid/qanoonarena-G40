# MODEL_CARD.md — Group G40, training type A1

## Adapter

| Item | Value |
| --- | --- |
| Download link | Pending QLoRA run in `notebooks/finetune_qlora.ipynb` |
| Base model | `Qwen/Qwen3-4B-Instruct-2507` |
| Method | QLoRA supervised fine-tuning (SFT); no DPO |
| Adapter hash | Pending adapter generation |

## Training data

| Item | Value |
| --- | --- |
| Source | `python -m harness.build_sft_data --out data_sft.jsonl` using the fixed training split |
| Number of SFT examples | 1,851 (verified from the fixed training split) |
| Leakage check | Passed: `OK: no overlap with evaluation questions.` |

## Settings (from `harness/config.yaml`)

| Setting | Value |
| --- | --- |
| Epochs | 2 |
| LoRA r / alpha / dropout | 16 / 32 / 0.05 |
| Learning rate | 0.0002 |
| Max sequence length | 2048 |
| Seed | 13 for the adapter; fixed experiment seeds are 13, 42, 2026 |

## Cost and training curves

| Item | Value |
| --- | --- |
| GPU | Pending Colab/runtime |
| Training time / GPU-hours | Pending training run |
| Loss graph | Pending `sft_loss.png` |

## Results on the practice set

Pending adapter training and the required three-seed evaluation. Do not enter mock-backend
results as model results.

## Known failure cases

Pending real adapter evaluation. Record at least three observed failures with their trace
and error code (E1–E8); do not invent examples before running the model.
