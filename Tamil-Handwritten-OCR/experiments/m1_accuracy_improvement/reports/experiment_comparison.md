# M1 Checkpoint Comparison & Real-World Regression

| Checkpoint | Role | Overall 4-Page CER | Overall 4-Page WER | No-Punct CER | 10-Val-Crops Exact | 10-Val-Crops CER |
|---|---|---:|---:|---:|---:|---:|
| `best_model_finetuned_inference_only.pt` | `baseline_m1_prod_epoch6` | 4.79% | 31.05% | 3.82% | 8/10 | 3.00% |
| `best_model.pt` | `reference_m1_base_epoch21` | 5.79% | 36.27% | 4.85% | 8/10 | 3.00% |

## Per-Page Comparison (Production Epoch 6 vs Base Epoch 21)

| Sample | Prod M1 CER | Base M1 CER | Prod M1 WER | Base M1 WER | Prod Time (s) | Base Time (s) |
|---|---:|---:|---:|---:|---:|---:|
| Sample 1 | 3.94% | 4.83% | 34.29% | 40.00% | 8.90 | 8.56 |
| Sample 2 | 5.01% | 5.37% | 33.33% | 37.68% | 8.35 | 8.21 |
| Sample 3 | 6.71% | 8.83% | 39.13% | 46.38% | 7.98 | 8.10 |
| Sample 4 | 3.78% | 4.48% | 21.43% | 25.51% | 10.14 | 10.29 |

## New Fine-Tuning Experiments Status
- **Status:** `BLOCKED_ON_ANDROID` (no new checkpoint trained).
- **Blocker 1:** Insufficient local non-held-out training data (0 train samples; 10 val crops only).
- **Blocker 2:** Termux PyTorch `2.15.0` raises `ModuleNotFoundError: No module named 'sympy'` on `torch.optim.Adam`/`SGD`.