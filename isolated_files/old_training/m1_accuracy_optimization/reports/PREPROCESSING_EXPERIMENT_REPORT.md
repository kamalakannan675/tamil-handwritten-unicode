# Phase 8 — Preprocessing Experiment Report

- **Date:** 2026-12-02
- **Model:** TamilCRNN M1 (`checkpoints/crnn/best_model.pt`, `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, unchanged)
- **Artifacts:** `metrics/full_page_benchmark_results.json`, `metrics/word_preproc_ablation_500.json`

---

## 1. Variants Evaluated

1. **`baseline_m1_greedy` (`candidate_d_bilinear`):** Ink-density-gated `(2,98)`/`(5,95)` contrast stretch + `Image.Resampling.BILINEAR` resize to `H=64` (matches `src/ocr/full_page_ocr.py`).
2. **`preproc_pad_x4`:** Adds `4 px` white horizontal margins on both sides prior to height scaling.
3. **`preproc_bicubic` (`candidate_d_bicubic`):** Replaces `BILINEAR` downsampling with `Image.Resampling.BICUBIC`.
4. **`preproc_gentle_1_99`:** Replaces Candidate D with uniform `(1, 99)` percentile stretch + `BILINEAR`.
5. **`preproc_bicubic_gentle` (`gentle_1_99_bicubic`):** Combines `(1, 99)` stretch + `BICUBIC` resize.
6. **`word_loader_bilinear_none`:** Training loader transform (`none` contrast stretch + `BILINEAR`) tested on word splits for control comparison.

---

## 2. Full-Page Benchmark Results (`Population A` 5 Docs & `Population B` 6 Docs)

| Variant | Pop A CER | Pop A WER | Pop B CER | Pop B WER | Pop A Exact Lines | Latency (`ms`) | Peak RSS |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Baseline (`candidate_d_bilinear`)** | `16.85%` | `78.95%` | `16.15%` | `73.85%` | `2 / 18` | `9,492` | `463.9 MB` |
| `preproc_pad_x4` | `27.65%` | `80.70%` | `33.85%` | `83.08%` | `1 / 18` | `7,638` | `530.3 MB` |
| `preproc_bicubic` | `15.98%` | **`75.44%`** | `15.19%` | **`69.23%`** | `2 / 18` | `7,707` | `540.1 MB` |
| `preproc_gentle_1_99` | `16.20%` | `77.19%` | `15.77%` | `73.85%` | `2 / 18` | `7,721` | `542.4 MB` |
| **`preproc_bicubic_gentle`** | **`15.77%`** | **`75.44%`** | **`15.00%`** | `70.77%` | `2 / 18` | `7,589` | `542.4 MB` |

---

## 3. Clean Word-Crop Generalization Check (`val_500` & Held-Out `test_500`)

To avoid overfitting preprocessing choices onto only 5–6 benchmark pages, all variants were evaluated identically (`batch_size=1`, multiple-of-4 scaling) on 500 `val` and 500 held-out `test` IIIT-INDIC-HW words:

| Variant | `val_500` CER | `val_500` Exact | `test_500` CER | `test_500` Exact |
|---|---:|---:|---:|---:|
| `word_loader_bilinear_none` (Training distribution) | `1.7609%` | `86.60%` | **`1.8601%`** | **`87.40%`** |
| **`candidate_d_bilinear` (Current Production)** | `1.6988%` | `87.00%` | `1.9376%` | `86.60%` |
| `candidate_d_bicubic` | **`1.6366%`** | **`87.20%`** | `2.1507%` *(worse)* | `84.60%` *(-2.00%)* |
| `gentle_1_99_bicubic` | `1.6988%` | `87.00%` | `1.9957%` *(worse)* | `85.80%` *(-0.80%)* |

---

## 4. Critical Engineering Finding & Selection Decision

1. **`preproc_pad_x4` Failed Sharply (`27.65%` CER):** Adding synthetic white border margins shrinks glyph width relative to height and drops word F1 (`79.39% -> 66.13%`), because M1 was trained on tightly cropped word boxes.
2. **`BICUBIC` Improves the 5–6 High-Res Full Pages (`-1.08%` CER) BUT Regresses Held-Out `test_500` Word Crops (`-2.00%` Exact Match):** M1's convolutional weights were trained exclusively with `Image.Resampling.BILINEAR` (`src/data/dataset.py`). Applying `BICUBIC` sharpening without fine-tuning shifts edge gradients on unseen writers, hurting clean word accuracy (`test_500`: `86.60% -> 84.60%`).
3. **Production Decision:** Reject modifying `src/ocr/full_page_ocr.py` without paired fine-tuning; retain `candidate_d_bilinear` per Promotion Criteria #2 & #3.
