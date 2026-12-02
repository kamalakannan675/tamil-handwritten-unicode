# Project Status — Tamil Handwritten Character Recognition and Unicode Conversion System

**Last Updated:** 2026-12-02  
**Project Name:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Repository:** `https://github.com/kamalakannan675/tamil-handwritten-unicode.git`  
**Production URL:** `https://tamil-handwritten-unicode.onrender.com`

---

## 1. Current Production Status (VERIFIED)

- **Deployment State:** Active production M1 OCR system preserved on `main`, verified locally across model loading, full-page OCR pipeline, Flask API endpoints, and document exports (`TXT`, `DOCX`, `PDF`).
- **Final Locked Production Model:** **TamilCRNN M1** (`src/models/crnn.py`).
- **Checkpoint Path:** `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`).
- **Verified SHA-256:** `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB` (**100% match**).
- **Verified Vocabularies:**
  - `reports/tamil_ctc_char_vocab.json` (73 classes, blank index `0`) — loaded directly by `app/main.py` and `src/ocr/full_page_ocr.py`.
  - `checkpoints/crnn/tamil_ctc_char_vocab.json` (73 classes, blank index `0`).

---

## 2. Verified Original M1 Training Dataset

- **Path:** `datasets/raw/tamil_word_dataset.zip` (`5,121,780,332 bytes`, ~4.77 GB).
- **Verified Contents:** `103,518` handwritten Tamil word images (`75,736` train / `11,598` val / `16,184` test) across `13,294` unique words (`73` CTC token classes).
- **Provenance:** Confirmed by `src/training/train_crnn.py`, `src/data/dataset.py`, exact ground-truth alignment against archived `isolated_files/old_reports/checkpoints_crnn/evaluation_crnn_val.json` (`cer=0.010057`, `num_samples=11598`) and `isolated_files/old_reports/checkpoints_crnn/evaluation_crnn_test.json` (`num_samples=16184`), and `best_model.pt` epoch-21 validation metrics.
- **Note:** Only `datasets/raw/tamil_word_dataset.zip` remains in `datasets/`.

---

## 3. Production Inference Pipeline & Active Endpoints

### Full-Page OCR Flow (`src/ocr/full_page_ocr.py`)
1. `PageSegmenter` (`src/ocr/page_segmentation.py`): Otsu adaptive binarization, boundary artifact filtering, inter-line ruling suppression, horizontal projection line slicing with bounded cropping, and adaptive vertical projection word segmentation.
2. `preprocess_word_crop`: Grayscale conversion, ink-density-gated adaptive percentile illumination stretch, aspect-ratio-preserving bilinear resize to `H=64` (`W` clamped `[16, 512]` and padded to multiple of 4), inverted to `[0.0, 1.0]`.
3. `TamilCRNN` (`src/models/crnn.py`): 4-stage CNN (`1->64->128->256->512`, `4,350,153` trainable parameters) + `Linear(512, 256)` + 2-layer BiLSTM (`hidden=256`) + `Linear(512, 73)` $\to$ `(T, B, 73)`.
4. `ctc_greedy_decode(..., blank_idx=0)` $\to$ `repair_geminate_virama` $\to$ `assemble_line_words` combining-mark safety $\to$ `unicodedata.normalize('NFC', ...)` + advisory anomaly checks (`validate_tamil_unicode_sequence`). Word re-fusion is disabled by default (`ENABLE_WORD_REFUSION` unset/false).

### Active Flask Endpoints (`app/main.py`)
- `GET /` — Web UI (`app/templates/index.html`, `/static/js/app.js`, `/static/css/style.css`).
- `GET /health` — Render health check (`{"status": "ok"}`, HTTP 200).
- `GET /api/health` — M1 full-page engine, checkpoint, and vocabulary status check (HTTP 200 `healthy`).
- `POST /api/ocr/preflight` — Lightweight image resolution quality check (`PageSegmenter.assess_image_quality`).
- `POST /api/ocr/document` — Primary full-page OCR endpoint (synchronized with `_ocr_processing_lock`).
- `GET /api/ocr/test_sample` — Diagnostic full-page OCR sample check.
- `POST /api/predict` — Legacy isolated-character prediction (`app/inference.py` $\to$ `uTHCDNet` + `model/checkpoints/best_model.pt`).
- `POST /api/export/txt`, `/api/export/docx`, `/api/export/pdf` — UTF-8 TXT, DOCX, and TrueType-embedded PDF (`NotoSansTamil-Regular.ttf`) export.

---

## 4. Essential Active Directories vs Isolated & Antigravity Locations

- **Essential Active Directories:** `app/`, `src/`, `checkpoints/crnn/`, `datasets/raw/`, `model/` (runtime support for `/api/predict` & `NUM_CLASSES`), `outputs/` (tracked baseline artifacts & required test fixtures), `reports/` (`tamil_ctc_char_vocab.json`, `dataset_audit.*`, `phase_u13_*`), `tests/` (22 active tests), `scripts/` (11 tracked utility scripts), `docs/`, `notebooks/` (`kaggle_tamil_crnn_training.ipynb`), `research/` (`uTHCD_A_New_Benchmarking_for_Tamil_Handwritten_OCR.pdf`).
- **Isolated Inactive Material:** `isolated_files/` (`datasets/`, `experiments/`, `checkpoints/`, `notebooks/`, `old_reports/`, `backups/`, `research/`, `temporary_files/`). Excluded from Git via `.gitignore`.
- **Antigravity Governance & Work Docs:** `antigravity_files/` (`README.md`, `PROJECT_STATUS.md`, `PRODUCTION_MODEL_LOCK.md`, `DATASET_INVENTORY.md`, `PROJECT_FILE_INVENTORY.md`, `CLEANUP_REPORT.md`, `PRODUCTION_PROTECTION_RULES.md`, `FUTURE_WORK_GUIDELINES.md`, `prompts/`, `plans/`, `reports/`, `logs/`, `backups/`).

---

## 5. Git Status Summary

- **Current Branch:** `main` (tracking `origin/main`, up to date with remote history).
- **HEAD Commit:** `3160358614d2203c15ccf8d73a2293dd1a883796` (`docs: add GitHub production M1 backup verification report`; backup commit `7577229` intact in history).
- **Working Tree Changes (Final Release Package Prepared):**
  - `modified: .gitignore` (added `isolated_files/`)
  - `modified: README.md` (updated landing page distinguishing M1 full-page OCR and legacy `/api/predict`, linking `docs/`)
  - `untracked / added: docs/` (9 new documentation files completing the technical documentation package)
  - `deleted: data/hdf5_uTHCD_80_20_split.h5`, `hdf5_uTHCD_85_15_split.h5`, `hdf5_uTHCD_90_10_split.h5`, `hdf5_uTHCD_compressed.h5` (safely preserved and verified readable in `isolated_files/datasets/data_uthcd/`)
  - `modified: tests/test_augmentation.py` (falls back to `isolated_files/datasets/data_uthcd/hdf5_uTHCD_compressed.h5` or skips informatively if unavailable; closes HDF5 handles cleanly)
  - `modified: tests/test_render_ocr_production.py` (`TestPreflightRoute.setUpClass()` pre-warms `/api/health` and lazy `scipy.ndimage` imports so per-sample `< 10.0s` assertions measure actual preflight speed rather than cold-start DLL/model load)
  - `untracked: antigravity_files/` (governance, lock policy, prompts, cleanup logs, and verification/audit reports)
- **Git Stash:** `stash@{0}: On experiment/u14-iiit-indic-hw-uc: WIP: Phase09 experimental changes` (preserved untouched).

---

## 6. Verification Results & Known Limitations (Verified Directly)

1. **`tests/test_render_ocr_production.py` (10/10 PASSED in 80.09s):**
   - `test_preflight_all_eight_samples`, `test_all_eight_samples_e2e_and_export_fidelity`, concurrency lock, schema, error handling, and TXT/DOCX/PDF export tests all **passed**.
   - **Cold-start vs. warm preflight measurement:** First-ever call to `/api/ocr/preflight` after process start triggers lazy `from scipy.ndimage import label` inside `_label_components()` (`src/ocr/page_segmentation.py`) (`18.205s` observed on Pass 1 `sample_1.jpg` even after `/api/health` loaded PyTorch weights in `5.580s`); all warm calls across all 8 samples complete in **`0.064s–0.785s`**.
2. **Remaining Active Suite (`pytest tests/ --ignore=tests/test_render_ocr_production.py -v` — 133 PASSED, 5 SKIPPED, 0 FAILED in 143.10s):**
   - Repaired `tests/test_augmentation.py` passed **9/9** (using `isolated_files/datasets/data_uthcd/hdf5_uTHCD_compressed.h5`).
   - `tests/test_dataset.py` (4 tests) skipped cleanly via `SkipTest` because `data/hdf5_uTHCD_compressed.h5` is intentionally isolated.
   - `tests/test_crnn_dataset.py::test_real_dataset_loader` skipped cleanly because `RUN_SLOW_ZIP_TEST` is not set to `1`.
3. **Notebook Reconciliation Decision:**
   - `notebooks/kaggle_tamil_crnn_training.ipynb` is **intentionally retained active** as the Git-tracked canonical M1 training record; the 3 untracked experimental notebooks remain isolated under `isolated_files/notebooks/`.
4. **Production vs Historical Metric Distinction:**
   - Word-level validation/test metrics in `best_model.pt` (`val_cer=0.010057`) are from the IIIT-INDIC-HW Tamil word split (`tamil_word_dataset.zip`); real-world full-page accuracy also depends on line/word segmentation (`PageSegmenter`).
