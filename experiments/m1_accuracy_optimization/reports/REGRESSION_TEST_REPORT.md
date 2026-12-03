# Phase 11 — Integration and Regression Test Report

- **Execution Date:** 2026-12-02
- **Branch:** `experiment/m1-accuracy-optimization`
- **Production Model Verified Intact:** `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`)

---

## 1. Executed Test Commands & Observed Results

*(All suites were freshly executed during this session.)*

| Command | Exit Code | Passed | Skipped | Failed | Duration |
|---|---:|---:|---:|---:|---:|
| `pytest tests/ --ignore=tests/test_render_ocr_production.py -v` | `0` | `133` | `5` | `0` | `176.72 s` |
| `pytest tests/test_render_ocr_production.py -v` | `0` | `10` | `0` | `0` | `58.03 s` |
| `pytest experiments/m1_accuracy_optimization/tests/test_m1_optimization_suite.py -v` | `0` | `3` | `0` | `0` | `3.25 s` |
| **Total Combined Fresh Run (Active + Experiment)** | **`0`** | **`146`** | **`5`** | **`0`** | **`238.00 s`** |

---

## 2. Coverage Verified

- **Core App & Legacy `/api/predict` (`tests/test_app.py`):** `/`, `/health`, legacy `uTHCDNet` multipart/JSON/corrupted/empty upload handling, TXT/DOCX/PDF export endpoints (`100% pass`).
- **Production Full-Page OCR (`tests/test_render_ocr_production.py`):** `/api/ocr/preflight` across all 8 Render samples, `/api/ocr/document` schema/serialization, concurrency lock, end-to-end 8-sample export fidelity (`10/10 pass`).
- **Segmentation, Padding, Ruling, Word Refusion, Augmentation & CTC Vocab Suites (`tests/`):** Included in `133 passed` (`test_augmentation.py` passed `9/9`).
- **Experiment Suite (`test_m1_optimization_suite.py`):** Beam search sharp-logit collapse consistency, all 6 full-page benchmark image SHA-256 hashes, and M1 checkpoint SHA-256 immutability (`3/3 pass`).
- **Explicit Skips (`5`):** `4` tests in `tests/test_dataset.py` skipped explicitly because legacy `data/hdf5_uTHCD_compressed.h5` is stored under `isolated_files/datasets/data_uthcd/`; `1` slow test in `tests/test_crnn_dataset.py` skipped unless `RUN_SLOW_ZIP_TEST=1`.
