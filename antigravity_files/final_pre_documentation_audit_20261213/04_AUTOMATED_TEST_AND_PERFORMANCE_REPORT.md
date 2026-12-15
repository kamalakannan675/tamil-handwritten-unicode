# 04 — Automated Testing & Performance Verification Report (`Phase D`)

**Audit Date (UTC):** 2026-12-13  
**Current Commit Tested (`D1`, `D3`, `D4`):** `2723993750d9d7a298d55abf89c1c31c570b3af3` (`main`)

---

## Summary Table (`Phase D1 – D4`)

| Check ID | Description | Status | Summary Evidence |
|---|---|---|---|
| `D1` | Android 15-suite regression run | **PASS** | Executed live post-commit `27239937`: **`139 passed, 3 skipped, 0 failed`** in `68.61s` (`android_pytest_27239937.log`). |
| `D2` | Kaggle full 20-suite evidence | **HISTORICALLY VERIFIED** | Retained verification report (`PHASE_8_FINAL_VERIFICATION_AND_PRODUCTION_READINESS_REPORT_v2.md`) records Kaggle CPU run on `d52d33a2`: **`183 collected -> 179 passed, 0 failed, 4 skipped, 0 errors`** (`49.48s` / `53.22s`). Not rerun on `27239937` (which modified only `.gitignore` & `README.md`). |
| `D3` | Sequential repeat-use OCR check | **PASS** | `3` sequential OCR POSTs (`val_correct_6_val_7.jpg`, `authorized_val_crops_sample_page.jpg` x2) returned isolated `request_id`s, identical outputs for identical inputs, and single model init. |
| `D4` | Live Android memory & responsiveness | **PASS** | Measured `/proc/<pid>/status`: boot `257.65 MB` RSS -> model load `279.10 MB` -> OCR `308.82 MB` -> stabilized `348.00 MB` RSS (`363.58 MB` HWM) after 3 repeat runs. |

---

## D1. Live Android Regression Execution (`27239937`)

- **Command Used:**
  ```bash
  PYTHONDONTWRITEBYTECODE=1 pytest -p no:cacheprovider -v tests \
    --ignore=tests/test_export_alignment.py \
    --ignore=tests/test_export_concurrency.py \
    --ignore=tests/test_pdf_unicode_rendering.py \
    --ignore=tests/test_render_ocr_production.py \
    --ignore=tests/test_crnn_dataset.py
  ```
- **Observed Result:** **142 collected → 139 passed, 3 skipped, 0 failed** in `68.61s` (Android Termux Python `3.14.10`).
- **Exact 3 Skipped Tests (missing optional private/local regression images):**
  1. `tests/test_bounded_padding.py::TestBoundedInterLinePadding::test_06_real_notebook_regression_crop_boundaries`
  2. `tests/test_preflight_image_quality.py::TestPreflightImageQuality::test_07_user_notebook_regression_example`
  3. `tests/test_word_refusion.py::TestWordRefusionPrototype::test_incident_image_refusion_evaluation`
- **Excluded Suites Limitation:** The 5 ignored files require `pdfplumber` (4 suites) or `sympy` (1 test in `test_crnn_dataset.py`), which are intentionally not installed on Android Termux.

---

## D2. Retained Kaggle Full-Suite Evidence (Historical vs Current Audit)

- **Classification:** **HISTORICALLY VERIFIED** (verified from retained report `antigravity_files/reports/PHASE_8_FINAL_VERIFICATION_AND_PRODUCTION_READINESS_REPORT_v2.md` against commit `d52d33a2fb063847b1f87d170fda7c3b78485532`; not re-run in this Termux session because Kaggle Linux/deps aren't present locally and `27239937` changed no source/test code).
- **Retained Kaggle Counts (`Ubuntu 24.04.5 LTS`, `x86_64`, Python `3.13.18`, `Matplotlib 3.10.0`, `pdfplumber 0.11.11`, `sympy 1.14.0`):**
  - `test_export_alignment.py`: `10 passed, 0 failed` (`5.48s`)
  - `test_export_concurrency.py`: `4 passed, 0 failed` (`7.33s`)
  - `test_pdf_unicode_rendering.py`: `10 passed, 0 failed` (`7.95s`)
  - `test_render_ocr_production.py`: `10 passed, 0 failed` (`6.52s`)
  - `test_crnn_dataset.py`: `6 passed, 1 skipped` (`5.26s`)
  - **Full `pytest -v tests`:** **`183 collected -> 179 passed, 0 failed, 4 skipped, 0 errors`** (`49.48s`).

---

## D3 & D4. Live Sequential Repeat-Use & Android Memory/Latency Measurements

Measured on Redmi Note 10 Lite (Android 12, `MemTotal: 5,714,600 kB`, `MemAvailable` pre-test `1,551,528 kB`, `/storage/emulated/0` `10 GB` free):

| Stage / Request | HTTP Status | Latency (s) | `request_id` | Output Verification | Process `VmRSS` (MB) | Process `VmHWM` (MB) |
|---|---|---:|---|---|---:|---:|
| Server boot (`/health`) | `200` | `10.123` | — | `{"status": "ok"}` | `257.65` | `257.66` |
| Model load (`/api/health`) | `200` | `0.480` | — | `73` classes loaded once | `279.10` | `295.43` |
| Initial sample page OCR (`2200x339`, 5 words) | `200` | `1.782` | `3524c273` | 2 lines, 5 words | `308.82` | `323.63` |
| Repeat 1 (`val_correct_6_val_7.jpg`, 1 word) | `200` | `0.572` | `067608a1` | `"காய்ந்த"` | `349.80` | `355.73` |
| Repeat 2 (sample page, 5 words) | `200` | `1.558` | `d580e81a` | Identical 5-word output, 0 leak | `348.94` | `363.58` |
| Repeat 3 (sample page, 5 words) | `200` | `1.875` | `72f8bea9` | Identical 5-word output, 0 leak | `348.93` | `363.58` |
| Final liveness (`/health` after exports & invalid tests) | `200` | — | — | `{"status": "ok"}` | `348.00` | `363.58` |

- **Contextual Comparison vs Historical 600-DPI Full-Page Benchmark:** Earlier 600-DPI dense-page tests (`15–19` lines, `70–97` words per page) measured `288–367 MB` RSS, `470.3 MB` peak HWM, and `8.7–10.8s`/page CPU latency. Today's 5-word authorized sample page ran in `1.56–1.88s` and plateaued at `348 MB` RSS / `363.58 MB` HWM with zero upward drift across repeats.
