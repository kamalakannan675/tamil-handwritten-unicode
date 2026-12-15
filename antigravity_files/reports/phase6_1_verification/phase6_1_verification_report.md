# Phase 6.1 — Independent Verification Report (Kaggle x86_64 + Android ARM64)

- **Generated (UTC):** 2026-12-11T17:28:17.102528+00:00
- **Formal Decision:** **`CONDITIONALLY VERIFIED — limitations remain`** *(all 159 desktop tests passed; private 4-page benchmark ran on Android and was intentionally withheld from public Kaggle)*
- **Candidate Branch:** `candidate/phase6-p0-fixes` (`HEAD=c7e8b139294cb34c8208c106e1cba188d8c33b40`)
- **Published `main`:** `c7e8b139294cb34c8208c106e1cba188d8c33b40` (untouched: `True`, no commits/pushes)
- **Verified 4-File Diff SHA-256:** `8065674a42ca31ddecf7ecd0c561f08ff4f4fdb609fe5b8fb90c90d6adb21b0f` (`src/ocr/full_page_ocr.py`, `src/ocr/punctuation.py`, `tests/test_punctuation_and_layout.py`, `tests/test_unicode_validator.py`; `+207 / -10` lines)

## 1. Environments Verified

| Environment | OS / Arch | Python | Matplotlib | PyTorch | `pdfplumber` | `sympy` |
|---|---|---|---|---|---|---|
| **Kaggle CPU Desktop** | Ubuntu 24.04.5 LTS `x86_64` | `3.13.18` | `3.10.0` | `2.11.0+cpu` | `0.11.11` | `1.14.0` |
| **Android Termux** | Android Linux 4.14.190 `aarch64` | `3.14.10` | `3.11.2` | `2.15.0` | — (desktop-only) | — |

## 2. Production Asset Integrity (`VERIFIED` on Both Environments)

- `checkpoints/crnn/best_model_finetuned_inference_only.pt`: `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`
- `checkpoints/crnn/best_model.pt`: `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb`
- `reports/tamil_ctc_char_vocab.json` & `checkpoints/crnn/tamil_ctc_char_vocab.json`: `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7`

## 3. Automated Test Suites

### Kaggle CPU (`Ubuntu 24.04.5 LTS x86_64`, `Python 3.13.18`, `Matplotlib 3.10.0`, `pdfplumber 0.11.11`)
- **Desktop PDF & Concurrency Suites (3 modules):** **`24 passed, 0 skipped, 0 failed, 0 errors`**
  - `tests/test_export_alignment.py`: **10 passed**
  - `tests/test_export_concurrency.py`: **4 passed**
  - `tests/test_pdf_unicode_rendering.py`: **10 passed**
- **Core OCR, Unicode, Hardening & Regression Suites (16 modules):** **`135 passed, 4 skipped, 0 failed, 0 errors`**
  - Includes `test_punctuation_and_layout.py` (**13 passed**), `test_unicode_validator.py` (**9 passed**), `test_hardening_and_ux_fixes.py` (**9 passed**), `test_mobile_android.py` (**10 passed**), `test_security_and_hardening.py` (**17 passed**), `test_app.py` (**12 passed**), `test_crnn_dataset.py` (**6 passed, 1 skipped**, incl. `test_ctc_loss_backward_step` PASSED under `sympy 1.14.0`), `test_kaggle_pipeline.py` (**4 passed**).
  - 4 skips are exclusively missing optional local datasets/images (`test_incident_image_refusion_evaluation`, `test_06_real_notebook_regression_crop_boundaries`, `test_07_user_notebook_regression_example`, `test_real_dataset_loader`).
- **Combined Kaggle CPU Total:** **`159 passed, 4 skipped, 0 failed, 0 errors`**.
- **Cell 8 Virama Guard Positive & Negative Controls:** **PASS** (`11` valid Tamil words + `'பழைெய்ககு'`, `'ஒு'` preserved; weak duplicate `ன்்` repaired; confident `ன்்` untouched).

### Android ARM64 Local Verification (`Python 3.14.10`, `Matplotlib 3.11.2`)
- **8 locally runnable suites:** **`75 passed, 0 failed, 0 skipped, 0 errors`** (14-suite broader run previously recorded `125 passed, 3 skipped`).

## 4. Four-Page Private Benchmark Verification

- **Kaggle CPU Desktop:** **`BLOCKED`** *(private `Full_page_sample_test_newest.zip` and `gt_sample_1..4.txt` intentionally withheld from Kaggle to comply with private-data non-redistribution rules).*
- **Android Candidate (verified on exact SHA `8065674a...` vs Phase 4 Baseline):**

| Metric (`enhanced_text`) | Phase 4 Baseline | Phase 6 Candidate (Android) |
|---|---:|---:|
| **Normalized CER** | 4.79% (115/2399) | **4.46%** (107/2399) |
| **Normalized WER** | 31.05% (95/306) | **29.74%** (91/306) |
| **Punctuation-Insensitive CER / WER** | 3.82% / 26.47% | **3.77% / 26.14%** |
| **Word Exact Match** | 222/306 (72.55%) | **226/306** (73.86%) |
| **Line Exact Match** | 14/65 | **16/65** |
| **Sample 4 `CONSECUTIVE_VIRAMA` / PDF** | 1 (`ன்்`) / `95/96` | **0** / **96/96** |

## 5. Decision & Merge Readiness

- **Formal Classification:** **`CONDITIONALLY VERIFIED — limitations remain`** (sole remaining limitation is that the 4-page private benchmark ran on Android ARM64 rather than Kaggle CPU due to strict private-data protection).
- **Engineering Assessment:** Zero test failures (`159 passed` on Kaggle Ubuntu `x86_64` Python `3.13` + Matplotlib `3.10.0` + `pdfplumber 0.11.11`, `75 passed` on Android ARM64), exact asset integrity, and verified 4-page gains (`-0.33 pp` CER, `-1.31 pp` WER, `0` consecutive viramas, `96/96` Sample 4 PDF fidelity). **Candidate is ready for your manual review and merge authorization into `main`.**

