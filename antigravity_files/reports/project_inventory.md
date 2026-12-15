# Project Inventory Report — Phase 1

- **Source Archive:** `/storage/emulated/0/Movies/Telegram/Tamil-Handwritten-OCR.zip`
- **Archive Size:** `246,618,628` bytes (`zipfile.testzip()` = `None`, zero CRC errors, `755` total entries)
- **Clean Extracted Workspace:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR`
- **Nested Duplicate Project Directories:** `0` (`Tamil-Handwritten-OCR/` single root)
- **Non-`.git` Files Extracted:** `221` files (`89,209,726` bytes total)
- **Git Branch & Commit (`HEAD`):** `* main` at `9374be2dd017949cc81d1ad260ed4fe36327c09c` (matches `origin/main`; `mobile-development` at `4d674e0`)
- **Hash Manifest:** `antigravity_files/reports/initial_project_hashes.json`

---

## 1. Protected Production Model & Benchmark Checksums

| Asset | Size (bytes) | SHA-256 |
|---|---:|---|
| `checkpoints/crnn/best_model_finetuned_inference_only.pt` | `17,425,083` | `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392` |
| `checkpoints/crnn/best_model.pt` | `17,421,557` | `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb` |
| `reports/tamil_ctc_char_vocab.json` | `2,427` | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` |
| `checkpoints/crnn/tamil_ctc_char_vocab.json` | `2,427` | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` |
| `tests/fixtures/real_world_600dpi/ground_truth/gt_sample_1.txt` | `1,517` | `34305a4ffb5ef234111c8268fc035faa0644020abd7a139813b6877176420e86` |
| `tests/fixtures/real_world_600dpi/ground_truth/gt_sample_2.txt` | `1,519` | `43023ce54ed510c44aa16c2042ef08119fcb9a82bbf00a237bed47af8750a43a` |
| `tests/fixtures/real_world_600dpi/ground_truth/gt_sample_3.txt` | `1,540` | `11428936615d517bdee6c0771d5e151ebcd29a60f00fae1e10d7322c09fa2f5f` |
| `tests/fixtures/real_world_600dpi/ground_truth/gt_sample_4.txt` | `1,911` | `6ccaf210ace9c1c37574fdd54e7c9db58f52abe125f2b51bfd66175a687307ad` |

*(Note: `git status --short` shows `M` on `checkpoints/crnn/*.pt` solely due to Android FUSE timestamp/stat metadata; `git diff -- checkpoints/` is empty.)*

---

## 2. Subsystem Inventory

- **Frontend (`app/templates/`, `app/static/`):**
  - `app/templates/index.html` (single-page responsive workspace, single upload/replace/remove picker, editable `#tamil-editor`, TXT/DOCX/PDF export controls)
  - `app/static/js/app.js` (token-scoped `AbortController` requests, pre-flight advisory, single source of truth `#tamil-editor`, clipboard copy, blob exports)
  - `app/static/css/style.css` & `app/static/fonts/NotoSansTamil-Regular.ttf`
- **Backend (`app/`):**
  - `app/main.py` (Flask app, memory-aware JPEG `Image.draft()` pre-decode, pre-flight, full-page OCR, exports, retired `/api/predict`, health probes)
  - `app/unicode_converter.py` (NFC paragraph formatter, TXT, A4 DOCX `Nirmala UI`, A4 Matplotlib PDF + OpenType `ToUnicode` CMap patch)
- **OCR Engine & Model (`src/`):**
  - `src/models/crnn.py` (`TamilCRNN`, 73 CTC classes)
  - `src/ocr/page_segmentation.py` (Otsu binarization, horizontal ruling-line removal, border filtering, line/word segmentation)
  - `src/ocr/punctuation.py` (Stage A geometric handwritten punctuation + Stage B contextual restoration)
  - `src/ocr/full_page_ocr.py` (`TamilFullPageOCR`, C4 gated preprocessing, combining mark attachment, Unicode validation)
  - `src/inference/ctc_decoder.py`, `src/inference/evaluate_crnn.py`, `src/data/vocab.py`, `src/data/dataset.py`, `src/training/train_crnn.py`
- **Training Infrastructure (`training/kaggle/`, `notebooks/`):**
  - `training/kaggle/*` (untracked Kaggle GPU pipeline + notebook + guide)
  - `notebooks/kaggle_tamil_crnn_training.ipynb` (historical notebook referenced in `README.md` / `docs/MODEL_DOCUMENTATION.md`)
- **Tests & Fixtures (`tests/`, `outputs/verification/`):**
  - `19` test modules under `tests/`, `tests/evaluate_real_world_ocr.py`
  - `4` historical 600 DPI benchmark archives (`tests/fixtures/real_world_600dpi/*.zip`) + `4` ground truth files (`ground_truth/gt_sample_1..4.txt`)
  - `outputs/verification/ocr_verification_report.json` & `val_crops/` (10 word crops actively tested by `test_mobile_android.py` and `test_security_and_hardening.py`)
- **Experiments, Reports, Research, Docs, Config & Runtime:**
  - `requirements.txt`, `requirements-dev.txt`, `requirements-training.txt`, `android_server.sh`, `gunicorn.conf.py`, `render.yaml`, `Procfile`, `LICENSE`, `.gitignore`, `.gitattributes`
  - `docs/` (`12` Markdown documentation files)
  - `research/uTHCD_A_New_Benchmarking_for_Tamil_Handwritten_OCR.pdf` (`3,360,777` bytes, UTHCD reference paper)
  - `experiments/m1_accuracy_improvement/` (untracked local error analysis/probe reports & scripts)
  - `antigravity_files/` (prior session reports/inventories; pre-existing)
  - `__pycache__/` (`~57` compiled `.pyc` bytecode files captured inside the supplied ZIP)
  - `Tamil_OCR_Kaggle_Training_Package.zip` (`34,187` bytes, untracked local export copy of `training/kaggle/` + `tests/test_kaggle_pipeline.py`)

---

## 3. Initial Uncommitted Files / Artifacts Observed

- `training/kaggle/` (`9` files, untracked)
- `tests/test_kaggle_pipeline.py` (untracked)
- `tests/fixtures/real_world_600dpi/*` (ignored `.zip` archives + untracked `ground_truth/gt_sample_*.txt`)
- `Tamil_OCR_Kaggle_Training_Package.zip` (ignored by `*.zip`)
- `experiments/m1_accuracy_improvement/` & `antigravity_files/` & compiled `__pycache__/*.pyc`
