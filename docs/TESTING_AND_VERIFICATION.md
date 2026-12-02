# Testing and Verification Report

**Production Model Lock Verified:** `checkpoints/crnn/best_model.pt`  
**SHA-256 Verified Before & After Cleanup:** `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`  
**Active Test Files:** 22 Python test modules under `tests/`

---

## 1. Latest Verified Active Test Suite Results

The test counts below reflect the **historical reported results** from the post-cleanup verification run across all **22 active test modules** (`antigravity_files/reports/verification/FINAL_POST_CLEANUP_VERIFICATION.md`). *(These suites were not re-executed during this documentation consistency audit.)*

| Test Command / Scope | Reported Result | Duration | Notes |
|---|---|---:|---|
| Broad active suite (`pytest tests/ --ignore=tests/test_render_ocr_production.py -v`) | **133 passed**, 5 skipped, 0 failed | 143.10 s | Covers 21 active modules (`test_app.py`, `test_augmentation.py` [9 passed], `test_bounded_padding.py`, `test_crnn_dataset.py`, `test_dataset.py`, `test_experiments.py`, M1 OCR/segmentation suites) |
| Production integration suite (`pytest tests/test_render_ocr_production.py -v`) | **10 passed**, 0 failed | 80.09 s | Includes preflight 8-sample test (after `setUpClass` warm-up), full-page OCR across 8 user samples, TXT/DOCX/PDF export, concurrency |
| **Combined Active Test Suites (All 22 Files)** | **143 passed, 5 skipped, 0 failed** | — | **`133 + 10 = 143 passed` (`test_augmentation.py`'s 9 passed tests are already included inside the 133 broad-suite count and must not be added again)** |

> [!NOTE]
> These figures are historical reported results from the previously executed post-cleanup verification run, not a new test run from the documentation audit.
>
> Likewise, any CER/WER word-crop benchmarks (`1.0057%` val CER / `92.6539%` val exact word match; `1.1254%` test CER / `91.9736%` test exact word match) evaluate **isolated word recognition** on IIIT-INDIC-HW splits and are **not** full-page OCR, line/word segmentation, or Unicode reconstruction accuracy measurements.

---

## 2. Explanation of the 5 Skipped Tests

None of the 5 skips represent silent failure suppression; each has an explicit skip guard for isolated or opt-in heavy datasets:

1. **4 Skipped Tests in `tests/test_dataset.py`:**
   - Guarded on `os.path.exists("data/hdf5_uTHCD_compressed.h5")`.
   - During the M1 production lock cleanup, the non-production uTHCD HDF5 datasets were intentionally relocated out of active `data/` into `isolated_files/datasets/data_uthcd/`. Consequently, the active HDF5 dataset test cases skip explicitly when `data/hdf5_uTHCD_compressed.h5` is absent.
2. **1 Skipped Test in `tests/test_crnn_dataset.py` (`test_real_dataset_loader`):**
   - Explicitly gated by `@unittest.skipUnless(os.environ.get("RUN_SLOW_ZIP_TEST") == "1", ...)` so standard fast test runs do not stream the 4.77 GB `datasets/raw/tamil_word_dataset.zip` archive on slow HDDs unless requested via `RUN_SLOW_ZIP_TEST=1`.

---

## 3. Preflight Latency Profiling & Warm-Up Distinction

During post-cleanup verification (`profile_preflight_passes.py`), `/api/ocr/preflight` latency was measured to diagnose why the un-warmed first sample exceeded `10.0 s`:

| Measured Phase / Sample | Recorded Duration | Observed Cause |
|---|---:|---|
| Python import of `app.main` | **~47.940 s** | Cold CPU import of PyTorch, Matplotlib, PIL, Flask stacks on Windows Pentium host |
| `GET /api/health` (M1 initialization) | **~5.580 s** | Loading `TamilCRNN` weights (`checkpoints/crnn/best_model.pt`) and vocabulary |
| Pass 1 cold `POST /api/ocr/preflight` (`sample_1.jpg`) | **~18.205 s** | First-call lazy `from scipy.ndimage import label as sp_label` inside `_label_components()` (`src/ocr/page_segmentation.py`) plus SciPy initialization |
| Pass 2 warm `POST /api/ocr/preflight` (`sample_1..sample_8`) | **0.064 s – 0.764 s** per sample | Individually measured: `0.190s`, `0.232s`, `0.064s`, `0.120s`, `0.764s`, `0.415s`, `0.744s`, `0.064s` |

*Disclaimer:* These timings are observed measurements from one diagnostic profiling run on the project's local Windows Pentium test machine and are **not** universal latency guarantees across other hardware or containers.

### What `test_preflight_all_eight_samples` Actually Measures
- `TestPreflightRoute.setUpClass()` in `tests/test_render_ocr_production.py` performs a one-time `/api/health` check and one synthetic JPEG `POST /api/ocr/preflight` warm-up before timed assertions begin.
- The `< 10.0 s` assertion inside `test_preflight_all_eight_samples` therefore validates **steady-state warm preflight execution** across all 8 benchmark fixtures (`outputs/verification/sample_testing_after_pdf_change/sample_1.jpg` through `sample_8.jpeg`), rather than one-time cold SciPy/PyTorch module import latency.
- `src/ocr/page_segmentation.py` itself was left unmodified to preserve production code immutability.

---

## 4. Production Model Lock Verification

Executed `python -u antigravity_files/reports/verification/verify_production_lock.py` (Exit Code `0`, **ALL DIRECT PRODUCTION LOCK CHECKS PASSED**):
- Confirmed `checkpoints/crnn/best_model.pt` size = `17,421,557 bytes`, SHA-256 = `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`.
- Verified `TamilCRNN` architecture (`4,350,153` trainable params, `4,352,077` state_dict elements) and epoch `21` checkpoint metadata.
- Confirmed `reports/tamil_ctc_char_vocab.json` & `checkpoints/crnn/tamil_ctc_char_vocab.json` (`73` classes, blank `0`).
- Confirmed `/`, `/health`, and `/api/health` Flask test-client health and `TamilFullPageOCR` synthetic image processing.

---

## 5. How to Run Verification Locally

```bash
# Run M1 production lock checks
python antigravity_files/reports/verification/verify_production_lock.py

# Run active unit & integration suites
pytest tests/ --ignore=tests/test_render_ocr_production.py -v
pytest tests/test_render_ocr_production.py -v

# Optional: include slow 4.77 GB zip loader test in tests/test_crnn_dataset.py
RUN_SLOW_ZIP_TEST=1 pytest tests/test_crnn_dataset.py -v
```
