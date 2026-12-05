# Phase 9 — Consolidated Model & Configuration Comparison

- **Date:** 2026-12-02
- **Reference Production Checkpoint:** `checkpoints/crnn/best_model.pt` (`CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, unchanged)
- **Machine-Readable Tables:** `experiments/m1_accuracy_optimization/metrics/model_comparison.csv` & `model_comparison.json`

---

## 1. Consolidated Experiment Comparison Table

*(All entries reflect actual measured runs on identical CPU hardware (`n=500` deterministic word subsets; `Population A = 5 authentic complete full-page docs`, `18 lines / 57 words / 450 chars`). Cloud-GPU fine-tuning (`Phase 5`) is blocked locally by absence of CUDA GPU / cloud credentials.)*

| Experiment / Configuration | `val_500` Word CER | `test_500` Word CER | `test_500` Exact Match | Full-Page Pop A CER | Full-Page Pop A WER | Full-Page Latency | Peak RSS | Promotion Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Original M1 (`candidate_d_bilinear` + Greedy)** *(Active Prod)* | `1.5745%` *(batch loader)* / `1.6988%` *(crop)* | `1.8214%` *(batch)* / `1.9376%` *(crop)* | `87.00%` / `86.60%` | `16.85%` | `78.95%` | `9,492 ms` | `463.9 MB` | **Retain as Production Baseline** |
| **Fine-tuned M1 (AdamW, Phase 5)** | *Blocked (No CUDA GPU / cloud creds)* | *Blocked* | *Blocked* | *Blocked* | *Blocked* | N/A | N/A | Ready in `finetune_m1.py` |
| **CTC Beam Search (`width=3`)** | `1.5952%` | `1.7826%` | `87.20%` | `19.01%` *(worse, 9 anom)* | `78.95%` | `8,875 ms` *(slow on words)* | `498.1 MB` | **Rejected** (hurts noisy full-page & `val_500`) |
| **CTC Beam Search (`width=5`)** | `1.5952%` | `1.7826%` | `87.20%` | `19.22%` *(worse, 9 anom)* | `78.95%` | `7,894 ms` *(slow on words)* | `508.0 MB` | **Rejected** (no net gain over `w=3`, slower) |
| **Preproc `pad_x4`** | — | — | — | `27.65%` *(worse)* | `80.70%` | `7,638 ms` | `530.3 MB` | **Rejected** (`-13.26%` Word F1 drop) |
| **Preproc `candidate_d_bicubic`** | `1.6366%` | `2.1507%` *(worse)* | `84.60%` *(-2.00%)* | `15.98%` | `75.44%` | `7,707 ms` | `540.1 MB` | **Rejected** (regresses held-out `test_500` words) |
| **Preproc `bicubic + gentle(1,99)`** | `1.6988%` | `1.9957%` *(worse)* | `85.80%` *(-0.80%)* | `15.77%` | `75.44%` | `7,589 ms` | `542.4 MB` | **Rejected** (regresses held-out `test_500` words) |
| **CPU `torch.set_num_threads(4)` (vs `1`)** | Equivalent FP32 weights | Equivalent FP32 weights | Equivalent FP32 weights | Equivalent FP32 output | Equivalent | **`-30.4%`** (`7.06s -> 4.91s` across 3 docs) | `460.63 MB` *(no RSS growth)* | Local CLI optimization note; keep `1` thread on Render single-vCPU |

---

## 2. Archived Reference Baseline vs. Verified Full-Page Baseline

- Isolated word-crop metrics from M1 Epoch 21 (`val` `11,598`: `1.0057%` CER / `92.6539%` exact; `test` `16,184`: `1.1254%` CER / `91.9736%` exact) are **not** interchangeable with end-to-end full-page OCR performance (`16.85%` CER / `78.95%` WER on Population A), where false edge lines (`FalseL=3`) and word over-segmentation (`FalseW=22`, `3.0x` on `SMP_001`) dominate errors.
- No candidate configuration in this CPU-only session satisfied all 8 promotion criteria simultaneously; therefore **Original M1 (`checkpoints/crnn/best_model.pt`) remains the production model**.
