# Complete Project File Inventory (Post-Cleanup)

**Audit Date:** 2026-12-02  
**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Active Production Model:** TamilCRNN M1 (`checkpoints/crnn/best_model.pt`)

---

## 1. Summary Overview

- **Active Root Files:** 8 essential configuration/documentation files (`.gitattributes`, `.gitignore`, `LICENSE`, `Procfile`, `README.md`, `gunicorn.conf.py`, `render.yaml`, `requirements.txt`).
- **Active Project Directories:** 13 directories (`app/`, `checkpoints/`, `datasets/`, `docs/`, `model/`, `notebooks/`, `outputs/`, `reports/`, `research/`, `scripts/`, `src/`, `tests/`, plus `antigravity_files/`).
- **Isolated Items Moved to `isolated_files/`:** 457 items (+1 prompt moved from project root into `antigravity_files/prompts/u20a_master_prompt.txt` = **458 total items moved**, 0 skipped).
- **Deleted Temporary Directory:** `scratch/` (pre-existing scratch contents archived to `isolated_files/temporary_files/scratch/` & `isolated_files/datasets/`; empty `scratch/` directory removed).

---

## 2. Files & Directories Retained in Active Production Workspace

### A. Root Configuration & Entry Files (8 files)
- `.gitattributes` — Git LFS pointer configuration (`*.pt`)
- `.gitignore` — Exclusion rules (updated to ignore `isolated_files/`)
- `LICENSE` — Project license
- `Procfile` — Render / WSGI startup (`web: gunicorn app.main:app --config gunicorn.conf.py`)
- `gunicorn.conf.py` — Single-worker Gunicorn server configuration
- `render.yaml` — Render deployment blueprint (`/health` health check)
- `requirements.txt` — Production Python dependencies
- `README.md` — Project overview and production backup guide links

### B. Flask Web Application (`app/`, 11 files, 410,626 bytes)
- `app/__init__.py`
- `app/main.py` — Flask routes (`/`, `/health`, `/api/health`, `/api/ocr/preflight`, `/api/ocr/document`, `/api/ocr/test_sample`, `/api/predict`, `/api/export/{txt,docx,pdf}`)
- `app/inference.py` — Singleton loader for `/api/predict` (`uTHCDNet`)
- `app/preprocessing.py` — Preprocessing wrapper re-exporting `model.preprocessing`
- `app/unicode_converter.py` — Tamil Unicode formatting & TXT/DOCX/PDF exporters
- `app/templates/index.html`, `app/templates/result.html` — Web frontend HTML
- `app/static/css/style.css`, `app/static/js/app.js` — Web frontend CSS & JS controller
- `app/static/fonts/NotoSansTamil-Regular.ttf` — Bundled TrueType font for PDF export
- `app/static/uploads/.gitkeep`

### C. Production OCR Source (`src/`, 14 files, 99,653 bytes)
- `src/__init__.py`
- `src/models/__init__.py`, `src/models/crnn.py` (`TamilCRNN` architecture)
- `src/ocr/__init__.py`, `src/ocr/full_page_ocr.py` (`TamilFullPageOCR`), `src/ocr/page_segmentation.py` (`PageSegmenter`)
- `src/data/__init__.py`, `src/data/vocab.py` (`TamilCTCCharacterVocabulary`, `repair_geminate_virama`), `src/data/dataset.py` (`TamilWordCRNNDataset`, `pad_collate_fn`)
- `src/inference/__init__.py`, `src/inference/ctc_decoder.py` (`ctc_greedy_decode`, metrics), `src/inference/evaluate_crnn.py`
- `src/training/__init__.py`, `src/training/train_crnn.py`

### D. Authoritative Checkpoints (`checkpoints/`, 2 files, 17,424,138 bytes)
- `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256 `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`)
- `checkpoints/crnn/tamil_ctc_char_vocab.json` (`2,581 bytes`, 73 classes)

### E. Active Training Dataset (`datasets/`, 1 file, 5,121,780,332 bytes)
- `datasets/raw/tamil_word_dataset.zip` (Verified original M1 dataset: 103,518 word images, 13,294 unique words)

### F. Runtime Support & Tracked Reference Assets (`model/`, `reports/`, `outputs/`, `tests/`, `scripts/`, `docs/`, `notebooks/`, `research/`)
- `model/` (18 tracked files): `model/__init__.py`, `model/model.py`, `model/preprocessing.py`, `model/unicode_mapping.py`, `model/checkpoints/best_model.pt` (required by `app/main.py` & `/api/predict`), plus tracked `augmentation.py`, `dataset.py`, `evaluate.py`, `train.py`, and tracked experiment metadata JSONs/CSVs.
- `reports/` (4 tracked files): `reports/tamil_ctc_char_vocab.json` (**critical runtime path** loaded by `app/main.py` and `TamilFullPageOCR`), `reports/dataset_audit.json`, `reports/dataset_audit.md`, `reports/phase_u13_render_ocr_production_verification_report.md`.
- `outputs/` (128 files): 87 Git-tracked baseline/multi-split JSONs/CSVs/PNGs + `outputs/verification/sample_testing_after_pdf_change/` (40 files, required by `tests/test_render_ocr_production.py`) + `outputs/verification/hand-written.png` (required by `tests/test_bounded_padding.py`).
- `tests/` (22 tracked unit/integration tests): `test_render_ocr_production.py`, `test_app.py`, `test_full_page_ocr.py`, `test_crnn_dataset.py`, `test_bounded_padding.py`, etc.
- `scripts/` (11 tracked scripts): `run_experiments.py` (used by `tests/test_experiments.py`), `inspect_dataset.py`, etc.
- `docs/` (11 tracked/final files): `PROJECT_OVERVIEW.md`, `SYSTEM_ARCHITECTURE.md`, `MODEL_DOCUMENTATION.md`, `DATASET_DOCUMENTATION.md`, `API_DOCUMENTATION.md`, `INSTALLATION_AND_USAGE.md`, `TESTING_AND_VERIFICATION.md`, `PROJECT_LIMITATIONS.md`, `FINAL_PROJECT_REPORT.md`, plus historical snapshot reports `PRODUCTION_M1_BACKUP.md` and `GITHUB_PRODUCTION_M1_BACKUP_REPORT.md`.
- `notebooks/` (1 tracked file): `kaggle_tamil_crnn_training.ipynb` (`11,360` bytes) — **intentionally retained active** as the Git-tracked canonical Kaggle M1 training record (executes `src/training/train_crnn.py` and `src/inference/evaluate_crnn.py` to produce `best_model.pt`). The 3 untracked experimental notebooks (`kaggle_m1_phase07_line_training.ipynb`, `kaggle_u20b_numeral_restoration.ipynb`, `phase7_kaggle_full_validation.ipynb`) were moved to `isolated_files/notebooks/`.
- `research/` (1 tracked file): `uTHCD_A_New_Benchmarking_for_Tamil_Handwritten_OCR.pdf` (referenced in `README.md`).

---

## 3. Summary of Files Moved to `isolated_files/` (and `antigravity_files/`)

Complete item-by-item log recorded in `antigravity_files/logs/cleanup_move_log.json` and `antigravity_files/logs/cleanup_move_log.txt`:

| Target Folder | Count Moved | Contents |
|---|---:|---|
| `isolated_files/datasets/` | 11 entries | `datasets/extracted/`, `datasets/iiit_indic_hw_uc/`, `datasets/raw/tamil_hw_uc.zip`, `datasets/synthetic_tamil_lines/`, `datasets/u20c_numeral_benchmark/`, `data/` (`data_uthcd` HDF5 files), `scratch/m1_held_out_evaluation/`, `scratch/{val.zip,val.txt,vocab.txt,test_single_dir}` |
| `isolated_files/checkpoints/` | 16 entries | `best_model_u14_indic_hw_uc.pt`, `latest_checkpoint.pt`, `poc_crnn_overfit.pt`, `model/checkpoints/augmented_{light,strong}`, 4x `model/checkpoints/experiments/*/best_model.pt`, 6x `outputs/experiments/*/*.pt`, `outputs/verification/phase_u16_smoke/` |
| `isolated_files/backups/` | 5 entries | `checkpoints/crnn/best_model.pt.bak_production_m1`, `checkpoints/tamil_crnn_artifacts.zip`, `phase09.zip`, `reports/sample_checking.zip`, `reports/sample_testing_after_pdf_change.zip` |
| `isolated_files/experiments/` | 183 entries | All 10 subdirectories of `experiments/` (`m1_phase07_line_crnn`, `m1_phase08_*`, `production_m1_phase09`, `u14_*`, `u16_*`, `u17_*`, `u19_*`, `u20_*`), `src/inference/candidate_exposure.py`, `src/inference/language_rescoring/`, 3x `tests/test_u21*`, 148 untracked `scripts/`, untracked diagnostic folders in `outputs/` (`diagnostic`, `evaluation`, `phase_u12_diagnostic`, `test_split`, diagnostic `verification/*`) |
| `isolated_files/notebooks/` | 3 entries | `kaggle_m1_phase07_line_training.ipynb`, `kaggle_u20b_numeral_restoration.ipynb`, `phase7_kaggle_full_validation.ipynb` |
| `isolated_files/old_reports/` | 92 entries | 7 root `PHASE09_*` files, `documentation/` (210 U20/U21 docs), 3 untracked JSON logs from `checkpoints/crnn/`, 81 untracked reports/folders from `reports/` |
| `isolated_files/research/` | 1 entry | `outputs/reports/paper_pages/` |
| `isolated_files/temporary_files/` | 146 entries | 8 temporary scripts/JSON dumps from `outputs/` + 138 historical scratch scripts/files from `scratch/` |
| `antigravity_files/prompts/` | 1 entry | `temp_u20a_master_prompt.txt` -> `antigravity_files/prompts/u20a_master_prompt.txt` |
| **Total Moved** | **458 entries** | **0 skipped, 0 errors** |

*(Note: Notice that directory-level moves such as `experiments/m1_phase07_line_crnn`, `documentation/`, `datasets/iiit_indic_hw_uc/`, and `datasets/synthetic_tamil_lines/` encompass over 350,000 underlying files while preserving exact directory hierarchy.)*
