# Regression & Integration Test Report (Phase 2)

- **Execution Date:** 2026-12-02
- **Branch:** `experiment/m1-cloud-finetuning-phase2`
- **Production Model Integrity Verified:** `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, verified via `certutil -hashfile ... SHA256`)

---

## 1. Executed Test Commands (After Final Code Edits)

| Test Run Command | Passed | Skipped | Failed | Duration | Notes |
|---|---:|---:|---:|---:|---|
| `RUN_SLOW_ZIP_TEST=1 pytest tests/test_crnn_dataset.py -v` | `7` | `0` | `0` | `94.04 s` | Verified disk-cached nested ZIP streaming from `datasets/raw/tamil_word_dataset.zip` |
| `pytest experiments/m1_cloud_finetuning_phase2/tests/test_phase2_improvements.py experiments/m1_accuracy_optimization/tests/test_m1_optimization_suite.py tests/ --ignore=tests/test_render_ocr_production.py -v` | `141` | `5` | `0` | `291.23 s` | `5` Phase 2 tests + `3` Phase 1 tests + `133` active suite tests; `5` explicit skips (`4` uTHCD optional tests in `tests/test_dataset.py`, `1` gated slow ZIP test in `tests/test_crnn_dataset.py`) |
| `pytest tests/test_render_ocr_production.py -v` | `10` | `0` | `0` | `204.14 s` | Verified all 8 Render production samples E2E (Preflight, OCR, TXT/DOCX/PDF export fidelity, concurrency) |
| **Combined Suite Coverage (Unignored Full Set)** | **`151`** | **`5`** | **`0`** | — | `(141 + 10)` passing across `tests/` + Phase 1 & Phase 2 suites |

## 2. Production Safety Verification

- Default behavior of `TamilFullPageOCR` (`enhanced_segmentation=False`, `ENABLE_WORD_REFUSION=false`) remains 100% backward compatible with Render production tests.
- Phase 2 enhancements (`src/data/dataset.py` disk streaming + NFC normalization; `src/ocr/page_segmentation.py` & `src/ocr/full_page_ocr.py` opt-in enhanced segmentation) are fully covered by unit tests and pass cleanly with zero failures.
