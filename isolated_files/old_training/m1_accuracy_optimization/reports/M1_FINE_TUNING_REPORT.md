# Phase 5 — M1 Fine-Tuning Report (Blocked on Cloud GPU; Pipeline Verified Ready)

- **Date:** 2026-12-02
- **Experiment Config:** `experiments/m1_accuracy_optimization/configs/finetune_config.json`
- **Training Script:** `experiments/m1_accuracy_optimization/scripts/finetune_m1.py`
- **Cloud Launch Guide:** `experiments/m1_accuracy_optimization/configs/cloud_gpu_launcher.md`
- **Base Checkpoint:** `checkpoints/crnn/best_model.pt` (`CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, unchanged)

---

## 1. Verified Execution Blocker

Full fine-tuning of **TamilCRNN M1** across `75,736` training word images (`20` max epochs) could **not** be executed during this local session because:
1. **No CUDA GPU Available:** Verified programmatically (`torch.__version__ == 2.14.0+cpu`, `torch.cuda.is_available() == False`, `CUDA_DEVICE_COUNT == 0`, no `nvidia-smi`).
2. **No Cloud GPU Credentials Available:** Neither `~/.kaggle/kaggle.json` nor `KAGGLE_USERNAME`/`KAGGLE_KEY` environment credentials exist in this environment.
3. **Measured Local CPU Throughput & RAM Constraints:** Host has a 4-core Pentium-class CPU and `3.83 GB` total RAM (`0.16 GB` available free). Measured CPU evaluation throughput on `val` (`n=500`, `batch_size=32`) is **`3.05 samples/sec`** (`777.82 MB` Peak RSS), corresponding to ~63 minutes per full `11,598`-sample validation pass and >6.9 hours per training epoch without backward/augmentation overhead.

Per non-negotiable rules, **no simulated or toy training run is presented as fine-tuning accuracy**, and `checkpoints/crnn/best_model.pt` was left 100% unmodified.

---

## 2. Implemented & Verified Fine-Tuning Pipeline

All fine-tuning code, hyperparameters, conservative handwriting augmentations, and safety guards were built and verified cleanly with `--dry_run`:

| Configuration Key | Setting | Purpose |
|---|---|---|
| **Initialization** | `checkpoints/crnn/best_model.pt` | Fine-tunes frozen M1 weights without overwriting baseline |
| **Optimizer** | `AdamW` (`lr=2e-5`, `weight_decay=1e-4`) | Low LR prevents catastrophic forgetting |
| **Scheduler & Stopping** | `ReduceLROnPlateau(mode='min', factor=0.5, patience=2)`, early stopping `5` | Validation-CER driven convergence |
| **Stability** | Gradient clip `5.0`, CUDA AMP mixed precision (`GradScaler`) | Stable CTC gradients and fast GPU execution |
| **Conservative Augmentation** | `±3°` rotation, `±2%` translation, `0.96–1.04` scale, `±10%` contrast jitter, `0.015` noise, **no flips** | Preserves Tamil glyph topology |
| **Data Separation** | Retains 100% `train` split; evaluates `val` every epoch; **never trains on `test`** | Prevents forgetting and test leakage |

### Verification Evidence (`--dry_run`)
Executed `python -u experiments/m1_accuracy_optimization/scripts/finetune_m1.py --dry_run` (exit code `0`):
- Loaded `checkpoints/crnn/best_model.pt` (`SHA-256: CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`).
- Executed 1 synthetic forward + `CTCLoss` + backward + gradient clip + `AdamW.step()` without altering the production checkpoint.

---

## 3. Next Step to Unblock Training

Execute `finetune_m1.py` on a CUDA GPU instance (Kaggle P100/T4, Colab, or RunPod) following `experiments/m1_accuracy_optimization/configs/cloud_gpu_launcher.md`, then evaluate the resulting `best_model_finetuned.pt` on both held-out word splits and `eval_full_page_benchmark.py`.
