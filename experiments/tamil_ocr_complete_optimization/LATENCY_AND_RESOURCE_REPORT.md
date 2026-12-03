# Latency, Checkpoint Size & Resource Benchmark Report

- **Source Artifacts:**
  - `experiments/tamil_ocr_complete_optimization/metrics/ultimate_complete_benchmarks.json`
  - `experiments/tamil_ocr_complete_optimization/metrics/checkpoint_parity_verification.json`
  - `experiments/tamil_ocr_complete_optimization/kaggle_outputs/validation_metrics.json`

---

## 1. Fair Local CPU Inference Latency (`U17_SMP_003`, `22` Identical Word Crops, `5` Reps After Warm-Up)

*Executed cleanly on CPU after explicit warm-up, separating segmentation, crop preprocessing, CRNN forward pass, and greedy CTC + confidence + NFC decoding (`metrics/ultimate_complete_benchmarks.json`).*

| Thread Count | Configuration | Seg Median / p95 (`ms`) | Preproc Median / p95 (`ms`) | CRNN Infer Median / p95 (`ms`) | Decode+Conf+NFC Median / p95 (`ms`) | Total Page Median / p95 (`ms`) | Per-Word Infer Median (`ms/word`) |
|---:|---|---:|---:|---:|---:|---:|---:|
| **`1` Thread** *(Render Default)* | **Orig M1 (`best_model.pt`) + Enh Seg** | `18.94 / 49.38` | `12.25 / 48.35` | `1,718.75 / 1,871.14` | `17.33 / 17.46` | `1,773.58 / 1,986.32` | `78.13` |
| **`1` Thread** *(Render Default)* | **Fine-Inf (`base_prep`) + Enh Seg** | `18.56 / 24.71` | `12.22 / 12.27` | `1,718.43 / 1,723.12` | `17.09 / 17.16` | `1,766.18 / 1,771.29` | `78.11` |
| **`1` Thread** *(Render Default)* | **Fine-Inf (`C4_prep`) + Enh Seg** | `18.83 / 20.55` | `29.56 / 123.16` | `1,728.52 / 1,750.43` | `18.08 / 18.56` | `1,815.11 / 1,887.83` | `78.57` |
| **`2` Threads** | **Orig M1 (`best_model.pt`) + Enh Seg** | `18.99 / 41.81` | `12.45 / 12.69` | `1,234.19 / 1,390.73` | `17.64 / 17.80` | `1,293.32 / 1,439.73` | `56.10` |
| **`2` Threads** | **Fine-Inf (`base_prep`) + Enh Seg** | `18.52 / 18.83` | `12.46 / 12.85` | `1,244.78 / 1,269.93` | `17.60 / 18.46` | `1,294.62 / 1,319.00` | `56.58` |
| **`2` Threads** | **Fine-Inf (`C4_prep`) + Enh Seg** | `18.51 / 18.77` | `30.34 / 30.93` | `1,227.85 / 1,256.61` | `17.70 / 18.22` | `1,295.02 / 1,323.83` | `55.81` |

- **`C4` Overhead & Confidence Overhead:** `C4` Otsu-White + `LANCZOS` adds `~17 ms` over the entire `22`-word page (`< 0.8 ms/word`), and computing word confidence + margin adds `< 1 ms/word`; total 2-thread median latency is virtually identical (`1,295.02 ms` vs. `1,293.32 ms` original M1).

---

## 2. Explanation of Kaggle GPU `test_full` Latency Difference (`14.593 ms` vs. `2.348 ms`)

- `validation_metrics.json` recorded identical GPU compute times on warm `val_full` (`2.332 ms/word` original vs. `2.338 ms/word` fine-tuned) but `14.593 ms/word` (`236.17 s`) vs. `2.348 ms/word` (`38.0 s`) on `test_full`. Both models have the exact same `4,350,153`-parameter `TamilCRNN` graph; `Original M1 test_full` paid initial cold-cache remote `/kaggle/input` GCS FUSE read overhead across `16,184` files, warming the host page cache for `Fine-Tuned M1`.

---

## 3. Checkpoint Size & Isolated Single-Model Memory (`<= 512 MB` Render Target)

- **Checkpoint Inventory:**
  - Production `checkpoints/crnn/best_model.pt`: `17,421,557` bytes (`CB7147...`)
  - Kaggle full candidate `best_model_finetuned.pt`: `52,255,836` bytes (`68C07D...`, includes AdamW/scheduler/GradScaler states)
  - Exported inference-only candidate `best_model_finetuned_inference_only.pt`: `17,425,083` bytes (`04A582...`, `-34,830,753` bytes / `-66.65%`, bitwise logit parity `0.0`)
- **Isolated Subprocess Peak RSS (`U17_SMP_003`):**
  - `orig_m1_t1`: Working Set `263.04 MB`, **Peak RSS `268.12 MB`** (`process_ms = 4,086.2 ms` baseline seg)
  - `fine_inf_enh_t1` (`Enh Seg + C4`): Working Set `266.38 MB`, **Peak RSS `271.71 MB`** (`process_ms = 2,109.85 ms`, `-48.4%` faster)
  - `fine_inf_enh_t2` (`Enh Seg + C4`): Working Set `269.31 MB`, **Peak RSS `273.17 MB`** (`process_ms = 1,680.74 ms`)
  - Comfortably satisfies Render's `512 MB` memory ceiling (`~272 MB` vs. `512 MB`).
