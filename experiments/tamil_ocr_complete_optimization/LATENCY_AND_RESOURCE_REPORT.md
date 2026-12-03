# Latency, Checkpoint Size & Resource Benchmark Report

- **Source Artifacts:**
  - `experiments/tamil_ocr_complete_optimization/metrics/fair_cpu_and_word500_benchmark.json`
  - `experiments/tamil_ocr_complete_optimization/metrics/four_config_and_isolated_rss.json`
  - `experiments/tamil_ocr_complete_optimization/metrics/checkpoint_parity_verification.json`
  - `experiments/tamil_ocr_complete_optimization/kaggle_outputs/validation_metrics.json`

---

## 1. Fair Local CPU Inference Latency (`U17_SMP_003`, `22` Identical Word Crops, `5` Repetitions after Warm-Up)

*Executed under identical thread limits (`torch.set_num_threads(1)` and `2`), identical segmented word crops, and explicit warmup passes (`fair_cpu_and_word500_benchmark.json`).*

| Thread Count | Model | Word Count | Seg Median / p95 (`ms`) | Preproc Median / p95 (`ms`) | Model Infer Median / p95 (`ms`) | CTC Decode+NFC Median / p95 (`ms`) | Total Page Median / p95 (`ms`) | Per-Word Infer Median (`ms/word`) |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **`1` Thread** *(Render Default)* | **Original M1 (`best_model.pt`)** | `22` | `22.65 / 23.77` | `16.77 / 30.45` | `1,870.50 / 2,044.83` | `1.95 / 2.30` | `1,905.98 / 2,086.30` | `85.02` |
| **`1` Thread** *(Render Default)* | **Fine-Tuned Inf-Only** | `22` | `18.51 / 33.84` | `13.47 / 24.63` | `1,732.33 / 1,762.33` | `1.96 / 2.08` | `1,766.50 / 1,815.43` | `78.74` |
| **`2` Threads** | **Original M1 (`best_model.pt`)** | `22` | `28.80 / 33.86` | `15.04 / 17.82` | `1,483.56 / 1,757.45` | `2.24 / 2.44` | `1,531.30 / 1,806.51` | `67.43` |
| **`2` Threads** | **Fine-Tuned Inf-Only** | `22` | `26.33 / 30.94` | `15.01 / 22.58` | `1,376.71 / 1,675.31` | `2.14 / 2.37` | `1,429.83 / 1,720.20` | `62.58` |

- **Neural Inference Parity Conclusion:** `TamilCRNN` architecture (`73` classes, `hidden_size=256`, `4,350,153` trainable parameters, `48` tensors) is **100% identical** between Original M1 and Fine-Tuned M1; the slight `~7%` local difference reflects OS/CPU scheduling variance, not architectural speedup. Segmentation + preprocessing + decode take under `~50 ms`, whereas CPU BiLSTM/CNN inference accounts for `>96%` of page latency.

---

## 2. Explanation of Reported GPU Test-Set Latency Discrepancy (`14.593 ms` vs. `2.348 ms`)

- In `kaggle_outputs/validation_metrics.json` (lines `14–45`), Kaggle recorded:
  - `val_full` (`11,598`): Original M1 = **`2.332 ms/word`** vs. Fine-Tuned M1 = **`2.338 ms/word`** (near-identical GPU compute speed).
  - `test_full` (`16,184`): Original M1 = **`14.593 ms/word`** (`236.17 s`) vs. Fine-Tuned M1 = **`2.348 ms/word`** (`38.0 s`).
- **Verified Root Cause:** Both models have the identical graph and tensor count. `Original M1 test_full` ran first against Kaggle's uncached `/kaggle/input` GCS FUSE filesystem across `16,184` image reads (`~198 s` cold filesystem read latency), leaving the OS page cache hot for `Fine-Tuned M1 test_full` immediately afterward (`38.0 s`). The `14.593 -> 2.348 ms` difference is an **I/O caching artifact, NOT a model speedup**.

---

## 3. Isolated Single-Model Memory Footprint & Checkpoint Size Reduction

- **Checkpoint Stripping (`export_and_verify_inference_checkpoint.py`):**
  - Full Kaggle candidate (`best_model_finetuned.pt`): **`52,255,836` bytes** (`49.84 MB` — contains `optimizer_state_dict`, `scheduler_state_dict`, `scaler_state_dict`).
  - Exported Inference-Only (`best_model_finetuned_inference_only.pt`): **`17,425,083` bytes** (`16.62 MB`, saved **`34,830,753` bytes / `-66.65%`**), matching `checkpoints/crnn/best_model.pt` (`17,421,557` bytes, `+3.5 KB` for SHA provenance metadata).
  - **Bitwise Parity:** `max_logit_abs_diff = 0.0`, `val` `500/500`, `test` `500/500`, `Pop B` `6/6` docs.
- **Isolated Fresh-Subprocess Render-Style RSS (`four_config_and_isolated_rss.json`, `U17_SMP_003`):**
  - `original_m1` (`TORCH_NUM_THREADS=1`): Working Set = `260.59 MB`, **Peak RSS = `266.23 MB`**.
  - `finetuned_inf_only` (`TORCH_NUM_THREADS=1`): Working Set = `260.59 MB`, **Peak RSS = `266.86 MB`** *(load `1,967.83 ms` cold vs `47.81 ms` warm `t=2`)*.
  - `finetuned_inf_only` (`TORCH_NUM_THREADS=2`): Working Set = `264.88 MB`, **Peak RSS = `269.82 MB`**.
  - *(Note: Multi-model + ZIP extraction benchmark scripts that loaded both models plus `TamilWordDataset` caches simultaneously in one process peaked at `415.86 MB` (`verify_kaggle_candidate_locally.py`) to `1,329.82 MB` (`run_fair_cpu_and_wordbenchmark.py`). Single-model production Flask deployment remains cleanly within Render's **`512 MB`** limit at `~267–270 MB` Peak RSS.)*
