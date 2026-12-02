# Documentation Consistency & Release Audit Report

- **Audit Date:** 2026-12-02
- **Project:** Tamil Handwritten Character Recognition and Unicode Conversion System
- **Repository URL:** https://github.com/kamalakannan675/tamil-handwritten-unicode
- **Production URL:** https://tamil-handwritten-unicode.onrender.com

---

## A. Baseline Verification

- **Repository Path:** `D:\Projects\Tamil_Handwritten_Unicode_Project`
- **Branch:** `main`
- **Initial Local `HEAD`:** `54e9cf7a29d75c9d94f7cca51b4e1abcae3ea00f` (`54e9cf7 docs: finalize M1 production documentation and project cleanup`)
- **Remote `origin/main` `HEAD`:** `54e9cf7a29d75c9d94f7cca51b4e1abcae3ea00f` *(verified via `git -c http.sslBackend=openssl ls-remote origin refs/heads/main`)*
- **Initial Git Status (Pre-Existing Local Files Preserved Untouched):**
  - `M antigravity_files/PROJECT_STATUS.md`
  - `?? antigravity_files/reports/verification/FINAL_GITHUB_RELEASE_REPORT.md`
- **M1 Checkpoint Baseline Integrity:**
  - `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`)
  - Checkpoint metadata: `epoch = 21`, `num_classes = 73`, `hidden_size = 256`, `vocab_size = 73`, `val_metrics = {'val_loss': 0.06332936922374827, 'val_cer': 0.010056723448926842, 'val_wer': 0.0734609415416451, 'val_acc': 0.9265390584583549, 'num_samples': 11598}`
  - Trainable parameters in `TamilCRNN`: `4,350,153` (`state_dict` elements: `4,352,077`)

---

## B. Files Inspected

### Source Code, Checkpoints & Configuration
- `app/main.py` (routes, `PORT=10000`, `_ocr_processing_lock`, `NUM_CLASSES`, error handlers, export routes)
- `app/inference.py` (legacy `OCRInferenceEngine` + `uTHCDNet` + `model/checkpoints/best_model.pt`)
- `app/unicode_converter.py` (TXT/DOCX/PDF exporters)
- `app/static/js/app.js` (`triggerExport()` client-side download filenames)
- `src/models/crnn.py` (`TamilCRNN` architecture)
- `src/ocr/full_page_ocr.py` (`TamilFullPageOCR`, `preprocess_word_crop`, `recognize_word_crop`, `assemble_line_words`, `validate_tamil_unicode_sequence`)
- `src/ocr/page_segmentation.py` (`PageSegmenter`, `assess_image_quality`)
- `src/data/vocab.py` (`TamilCTCCharacterVocabulary`) & `src/data/dataset.py` (`TamilWordCRNNDataset`, `pad_collate_fn`)
- `src/inference/ctc_decoder.py` (`ctc_greedy_decode`, `compute_cer`, `compute_wer`, `compute_exact_accuracy`)
- `model/model.py` (`uTHCDNet`) & `model/unicode_mapping.py` (`NUM_CLASSES = 156`)
- `Procfile`, `render.yaml`, `gunicorn.conf.py`, `requirements.txt`, `.gitattributes`, `.gitignore`
- `checkpoints/crnn/best_model.pt` & `reports/tamil_ctc_char_vocab.json`
- Confirmed absent: `run.py` (`False`), `wsgi.py` (`False`)

### Documentation Files
- `README.md`
- `docs/PRODUCTION_M1_BACKUP.md`
- `docs/GITHUB_PRODUCTION_M1_BACKUP_REPORT.md`
- `docs/PROJECT_OVERVIEW.md`
- `docs/SYSTEM_ARCHITECTURE.md`
- `docs/MODEL_DOCUMENTATION.md`
- `docs/DATASET_DOCUMENTATION.md`
- `docs/API_DOCUMENTATION.md`
- `docs/INSTALLATION_AND_USAGE.md`
- `docs/TESTING_AND_VERIFICATION.md`
- `docs/PROJECT_LIMITATIONS.md`
- `docs/FINAL_PROJECT_REPORT.md`

---

## C. Issues Identified & Source-Code Evidence

1. **Stale Architecture & Parameter Count in Historical Backup Docs:**
   - *Evidence:* `src/models/crnn.py` defines 4 CNN blocks (`1 -> 64 -> 128 -> 256 -> 512`), `Linear(512, 256)`, 2-layer BiLSTM (`hidden_size=256`, `dropout=0.2`), and `Linear(512, 73)` with `4,350,153` trainable parameters (`4,352,077` `state_dict` elements).
   - *Conflict:* `docs/PRODUCTION_M1_BACKUP.md` (lines 86–110) and `docs/GITHUB_PRODUCTION_M1_BACKUP_REPORT.md` (lines 41–42) described 5 CNN layers starting at 32 channels (`1->32->64->128->128->256` + `AdaptiveAvgPool2d`) with `4,354,825` parameters.
2. **Incorrect Local Port, Non-Existent WSGI Entrypoint, OpenCV Claim, Machine Paths & Lock Type in `docs/PRODUCTION_M1_BACKUP.md`:**
   - `python app/main.py` defaults to `PORT=10000` (`app/main.py:443`), not `5000`; `run.py` and `wsgi.py` do not exist.
   - `Procfile` and `render.yaml` invoke `gunicorn app.main:app --config gunicorn.conf.py` (`workers=1`, `threads=2`), not `wsgi:app` or `--threads 4`.
   - `app/main.py:38` uses `threading.Lock()` (non-reentrant), not a reentrant lock.
   - `.gitattributes` uses `*.pt filter=lfs diff=lfs merge=lfs -text`, not `checkpoints/crnn/*.pt ...`.
   - `reports/tamil_ctc_char_vocab.json` uses keys `blank_token`, `blank_id`, `num_tokens`, `char2idx`, `idx2char`, whereas `PRODUCTION_M1_BACKUP.md` showed `classes`, `char_to_id`, `id_to_char`, `num_classes`.
   - Lines 84 & 116 contained Windows machine paths (`file:///d:/Projects/...`) and line 171 mentioned OpenCV dependencies (`requirements.txt` uses NumPy/Pillow/SciPy with no OpenCV).
3. **Broken Relative Links Inside `docs/GITHUB_PRODUCTION_M1_BACKUP_REPORT.md`:**
   - Linked `docs/PRODUCTION_M1_BACKUP.md` and `README.md` without adjusting for being inside `docs/`, and lacked explicit mention of `reports/tamil_ctc_char_vocab.json` as the active runtime vocabulary path.
4. **API Documentation Clarity (`docs/API_DOCUMENTATION.md`):**
   - Clarified explicitly that `/api/health` emits `num_classes: 156` from legacy `model.unicode_mapping.NUM_CLASSES` (not M1's `73` CTC tokens).
   - Explicitly distinguished successful OCR (`200`), HTTP validation/limit errors (`400`/`413`), and application-level errors (`200` with `success: false` and `traceback` on `/api/ocr/document` and `/api/ocr/test_sample` `BaseException`), adding a security note that exposing internal `traceback` strings should be reviewed separately.
   - Explained backend attachment filenames (`tamil_recognized_text.{txt,docx,pdf}` in `app/main.py`) vs. browser download override (`tamil_handwritten_ocr.{txt,docx,pdf}` in `app/static/js/app.js`).
5. **Installation & Usage Dataset & Filename Distinction (`docs/INSTALLATION_AND_USAGE.md`):**
   - Added explicit explanation of browser vs. backend TXT/DOCX/PDF filenames and a clear separation between runtime weights (Git LFS), training dataset (`tamil_word_dataset.zip`, excluded from GitHub clones), and optional local-only research datasets (`isolated_files/datasets/`).
6. **Dataset, Metric Precision, Scope & Archived-Report Clarity (`MODEL_DOCUMENTATION.md`, `DATASET_DOCUMENTATION.md`, `FINAL_PROJECT_REPORT.md`, `PROJECT_LIMITATIONS.md`, `PROJECT_OVERVIEW.md`, `TESTING_AND_VERIFICATION.md`, `README.md`):**
   - Standardized word-crop metrics to exact 4-decimal percentages (`1.0057%` / `1.1254%` CER, `7.3461%` / `8.0264%` WER, `92.6539%` / `91.9736%` exact match, `0.063329` / `0.063609` CTC loss).
   - Added explicit 5-stage distinction separating word recognition, line segmentation, word segmentation, Unicode reconstruction, and end-to-end full-page OCR performance.
   - Clarified M1 word-level IIIT-INDIC-HW (`73` tokens) vs. legacy uTHCD isolated characters (`156` classes, non-interchangeable), noted dataset exclusion from fresh GitHub clones, explicitly labeled `isolated_files/old_reports/` as local-only, and ensured test reporting explicitly avoids double-counting `test_augmentation.py`'s 9 tests inside `133 + 10 = 143 passed, 5 skipped, 0 failed` (historical post-cleanup verification run).

---

## D. Changes Made

Modified **documentation files only** (`12` total files):
1. `docs/PRODUCTION_M1_BACKUP.md`: Reconciled 4-stage CNN (`4,350,153` trainable params / `4,352,077` `state_dict` elements), marked Nov 15 5-layer/`4,354,825` draft as superseded, fixed `.gitattributes` rule, JSON vocab schema, `app.main:app` WSGI, `PORT=10000` default, non-reentrant `threading.Lock`, repo-relative paths, no-OpenCV requirements, and clone/runtime dataset scope.
2. `docs/GITHUB_PRODUCTION_M1_BACKUP_REPORT.md`: Marked Nov 15 5-conv/`4,354,825` figure as superseded by `src/models/crnn.py`, clarified `reports/tamil_ctc_char_vocab.json`, fixed relative links (`./PRODUCTION_M1_BACKUP.md`, `../README.md`), and preserved historical Nov 15 backup commit/verification metrics.
3. `docs/API_DOCUMENTATION.md`: Clarified `num_classes: 156` legacy origin vs M1 `73` tokens, separated HTTP/app-level OCR errors and added traceback security note, and documented browser vs. backend export filenames.
4. `docs/INSTALLATION_AND_USAGE.md`: Clarified TXT/DOCX/PDF filenames across frontend/backend, explicit `run.py`/`wsgi.py` non-existence (`app.main:app` / `PORT=10000`), and runtime vs. training vs. isolated dataset requirements.
5. `docs/MODEL_DOCUMENTATION.md`: Updated to 4-decimal metrics, marked `isolated_files/old_reports/` as local-only, added 5-stage performance scope breakdown, and clarified M1 word-level role vs legacy 156-class `uTHCDNet`.
6. `docs/DATASET_DOCUMENTATION.md`: Added explicit clone-exclusion note and distinction between IIIT-INDIC-HW (`73` CTC tokens) and uTHCD (`156` isolated classes).
7. `docs/FINAL_PROJECT_REPORT.md`: Updated to 4-decimal metrics, separated 5 performance dimensions, marked `isolated_files/old_reports/` & `datasets/` as excluded from GitHub clones, clarified `133 + 10 = 143` non-double-counted historical tests.
8. `docs/TESTING_AND_VERIFICATION.md`: Reframed summary table around `133 + 10 = 143 passed, 5 skipped, 0 failed` (with `test_augmentation.py` `[9 passed]` explicitly noted inside `133`) and labeled all test/metric data as historical reported results.
9. `docs/PROJECT_OVERVIEW.md`: Clarified M1's word-level post-segmentation role, clone dataset exclusion, and historical test status wording.
10. `docs/SYSTEM_ARCHITECTURE.md`: Noted `python app/main.py` (`PORT=10000`, no `run.py`/`wsgi.py`) and `Procfile`/`render.yaml` (`gunicorn app.main:app --config gunicorn.conf.py`).
11. `docs/PROJECT_LIMITATIONS.md`: Updated 4-decimal metrics, clone dataset exclusion, and non-interchangeable taxonomy wording.
12. `README.md`: Updated validation/test metrics to 4 decimals (`1.0057%`, `7.3461%`, `92.6539%`, `1.1254%`, `8.0264%`, `91.9736%`), clarified fresh-clone dataset exclusion/runtime independence, and made the `133 + 10 = 143` historical test breakdown unambiguous.

---

## E. Unresolved Issues (Cannot Be Verified From Source Alone)

1. **Quantitative End-to-End Full-Page Accuracy, Line Segmentation Accuracy, Word Segmentation Accuracy, and Unicode Reconstruction Accuracy:** No annotated full-page ground-truth CER/WER evaluation script or benchmark result exists inside the active source or `checkpoints/crnn/best_model.pt` (`best_model.pt` records word-crop `val_metrics` only). Accordingly, no full-page percentage benchmark was invented or claimed.
2. **Production Traceback Disclosure Behavior on `/api/ocr/document` and `/api/ocr/test_sample`:** Confirmed in `app/main.py` (`lines 227–234` and `lines 366–375`) that unhandled exceptions return HTTP `200` with internal `traceback`. Documented as an operational behavior note for future security review; left unchanged per strict documentation-only task boundaries.

---

## F. Safety Verification

- **Application Source Code (`app/`, `src/`, `model/`, `scripts/`, `tests/`):** Unchanged (`0` modifications).
- **Model Checkpoints (`checkpoints/crnn/best_model.pt`, `model/checkpoints/best_model.pt`):** Unchanged (`checkpoints/crnn/best_model.pt` verified at `17,421,557 bytes`, SHA-256 `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`).
- **Datasets (`datasets/raw/tamil_word_dataset.zip` & `isolated_files/datasets/`):** Unchanged.
- **Pre-Existing Local User Modifications:** Preserved completely untouched (`antigravity_files/PROJECT_STATUS.md` and `antigravity_files/reports/verification/FINAL_GITHUB_RELEASE_REPORT.md`).
- **Deployment / Git Mutations:** Zero deployments executed; zero `git add`, `git commit`, or `git push` commands executed; zero `.env` or credential files introduced.

---

## G. Final Git Status

- **Documentation Files Modified by This Task (`12` files):**
  - `M README.md`
  - `M docs/API_DOCUMENTATION.md`
  - `M docs/DATASET_DOCUMENTATION.md`
  - `M docs/FINAL_PROJECT_REPORT.md`
  - `M docs/GITHUB_PRODUCTION_M1_BACKUP_REPORT.md`
  - `M docs/INSTALLATION_AND_USAGE.md`
  - `M docs/MODEL_DOCUMENTATION.md`
  - `M docs/PRODUCTION_M1_BACKUP.md`
  - `M docs/PROJECT_LIMITATIONS.md`
  - `M docs/PROJECT_OVERVIEW.md`
  - `M docs/SYSTEM_ARCHITECTURE.md`
  - `M docs/TESTING_AND_VERIFICATION.md`
- **Pre-Existing Local Modifications Preserved Untouched (`2` files):**
  - `M antigravity_files/PROJECT_STATUS.md`
  - `?? antigravity_files/reports/verification/FINAL_GITHUB_RELEASE_REPORT.md`
- **Newly Created Audit Report (`1` file):**
  - `?? antigravity_files/reports/verification/DOCUMENTATION_CONSISTENCY_AUDIT.md`

---

## H. Final Assessment

**Documentation consistency completed.** All identified stale architecture claims, parameter discrepancies, non-existent `wsgi:app`/`run.py`/port `5000` conflicts, machine-specific links, API/export distinctions, test arithmetic ambiguity, metric-scope conflations, and local-only archive references have been reconciled directly against verified source code and checkpoint metadata without altering application code, checkpoints, datasets, or pre-existing user changes.
