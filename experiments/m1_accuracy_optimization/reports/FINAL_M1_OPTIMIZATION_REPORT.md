# Phase 12 — Final M1 Optimization Summary Report

- **Date:** 2026-12-02
- **Experiment Branch:** `experiment/m1-accuracy-optimization` (branched from `main` at `cfc04cb5ab5213e2a966a6a9b6f1672133c95288`)
- **Production Checkpoint:** `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, unchanged)
- **Active Dataset:** `datasets/raw/tamil_word_dataset.zip` (`5,121,780,332 bytes`, unmodified)

---

## 1. Executive Summary

This phase executed an end-to-end empirical audit, benchmark suite, decoder/preprocessing ablation study, CPU performance benchmark, and regression test run starting cleanly from locked **TamilCRNN M1**. All non-training tasks completed and are reproducible under `experiments/m1_accuracy_optimization/`. Full neural fine-tuning across `75,736` training word images (`Phase 5`) was **blocked** due to absence of CUDA GPU or cloud GPU credentials on the local `3.83 GB` RAM Windows CPU host.

---

## 2. Key Verified Findings

1. **Dataset Quality (`DATASET_QUALITY_AUDIT.md`):** Verified all `103,518` labels (`75,736` train / `11,598` val / `16,184` test) with zero corrupt/missing images, zero unsupported characters against the 73-token vocabulary, zero val-test SHA-256 image overlap, and `41` non-NFC entries in `vocab.txt` (`13,294` raw -> `13,290` unique NFC words). Identified a critical 4 GB RAM hazard in `src/data/dataset.py::_get_zip_handles()` (loading `3.75 GB` nested `train.zip` via `io.BytesIO`).
2. **Word vs. Full-Page Baseline (`M1_BASELINE_EVALUATION.md`, `FULL_PAGE_OCR_EVALUATION.md`):**
   - Clean word slices (`n=500`): `val` `1.5745%` CER (`88.00%` exact), `test` `1.8214%` CER (`87.00%` exact), `2.68–3.05 samples/sec` on local CPU (`~778 MB` Peak RSS).
   - Verified 5-document full-page benchmark (`Population A`, `18` lines / `57` words / `450` chars): **`16.85%` Full-Page CER**, **`78.95%` Full-Page WER**, `2/18` exact lines, `79.39%` Word F1 (`FalseL=3`, `FalseW=22`).
   - Segmentation diagnostics pinpoint **spurious full-width thin rule lines (`FalseL=3`)** and **intra-word over-segmentation (`3.0x` word split on large handwriting in `SMP_001`)** as the largest real-world error multipliers.
3. **Decoding & Preprocessing Ablations (`CTC_DECODING_COMPARISON.md`, `PREPROCESSING_EXPERIMENT_REPORT.md`):**
   - Prefix beam search (`width=3, 5`) without a lexicon regressed full-page Population A CER (`16.85% -> 19.01%/19.22%`) and increased Unicode anomalies (`1 -> 9`) by amplifying blank/*virama* uncertainty on noise crops (`்்்்`).
   - `BICUBIC` resampling lowered full-page CER (`16.85% -> 15.98%` / `15.77%` with `(1,99)` stretch), **but regressed held-out `test_500` clean words by `-2.00%` exact match** (`86.60% -> 84.60%`) because M1 was trained with `BILINEAR`. Neither variant satisfies promotion criteria without paired GPU fine-tuning.
4. **CPU Optimization & Regression Safety (`LOCAL_CPU_PERFORMANCE_REPORT.md`, `REGRESSION_TEST_REPORT.md`):**
   - Single-document CPU inference stays safely at `460.63 MB` Peak RSS (`~12%` of 3.83 GB RAM); `torch.set_num_threads(4)` speeds 3-page CPU inference by `30.4%` (`7.06s -> 4.91s`) with identical Peak RSS.
   - Complete freshly executed pytest regression + experiment suites passed cleanly (**`146 passed, 5 skipped, 0 failed`**).

---

## 3. Production Decision

**`EXPERIMENT BLOCKED` (Original TamilCRNN M1 Retained in Production on `main`)**

CUDA GPU / cloud training resources are required to execute `experiments/m1_accuracy_optimization/scripts/finetune_m1.py` cleanly before any candidate checkpoint can be evaluated for promotion.
