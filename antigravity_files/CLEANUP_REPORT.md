# Project Cleanup Execution Report

**Date:** 2026-12-02  
**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Action Type:** Production M1 Model Lock, Dataset & Workspace Cleanup, Antigravity Governance Setup

---

## 1. Executive Summary

The workspace was systematically audited and reorganized to establish **TamilCRNN M1** (`checkpoints/crnn/best_model.pt`) as the final, locked production OCR model and `datasets/raw/tamil_word_dataset.zip` as the sole active training dataset.

- **458 top/directory items** (encompassing ~25+ GB of non-production datasets, experimental checkpoints, obsolete phase documentation, diagnostic outputs, and scratch files) were safely moved to `isolated_files/` (plus `temp_u20a_master_prompt.txt` to `antigravity_files/prompts/`).
- **Zero production files, source modules, vocabularies, or required test fixtures were broken or deleted.**
- Pre-cleanup Git and filesystem manifests were recorded before any move under `antigravity_files/backups/`.

---

## 2. Key Structural Improvements

1. **Datasets Consolidated:**
   - Removed 25+ GB of inactive/duplicate datasets (`datasets/extracted/`, `datasets/iiit_indic_hw_uc/`, `datasets/raw/tamil_hw_uc.zip`, `datasets/synthetic_tamil_lines/`, `datasets/u20c_numeral_benchmark/`, `data/` HDF5 uTHCD datasets, `scratch/` extracted splits) into `isolated_files/datasets/`.
   - **Only `datasets/raw/tamil_word_dataset.zip` remains inside `datasets/`.**
2. **Checkpoints Cleaned:**
   - Removed U14, U16, U20, overfit PoC, intermediate training checkpoints (`latest_checkpoint.pt`), and duplicate 161 MB uTHCD experimental checkpoints into `isolated_files/checkpoints/` and `isolated_files/backups/`.
   - `checkpoints/crnn/` now contains **only** `best_model.pt` (`CB714704...`) and `tamil_ctc_char_vocab.json`.
3. **Experimental Code, Scripts & Notebooks Isolated:**
   - Moved `experiments/` (Phase07/08/09, U14–U20), `src/inference/candidate_exposure.py`, `src/inference/language_rescoring/`, `tests/test_u21*`, untracked experimental `scripts/`, untracked experimental `notebooks/` (3 files moved to `isolated_files/notebooks/`; Git-tracked canonical M1 notebook `notebooks/kaggle_tamil_crnn_training.ipynb` intentionally retained active as the training record), and diagnostic `outputs/` into `isolated_files/experiments/` and `isolated_files/notebooks/`.
4. **Root Directory Cleaned:**
   - Moved `PHASE09_*` reports, `phase09.zip`, `documentation/`, `scratch/`, and `temp_u20a_master_prompt.txt` out of the project root.
   - Root now holds only canonical config, entrypoints, `README.md`, `LICENSE`, `antigravity_files/`, and active project directories.
5. **Protected Test Fixtures Preserved:**
   - Identified and explicitly preserved `outputs/verification/sample_testing_after_pdf_change/` (used by `tests/test_render_ocr_production.py`) and `outputs/verification/hand-written.png` (used by `tests/test_bounded_padding.py`).
6. **Git Safety Maintained:**
   - `.gitignore` updated with `isolated_files/` so ~25+ GB of archived material is never accidentally staged.
   - Existing commits (`7577229`, `3160358`) untouched; no automatic `git push` performed.

---

## 3. Files That Could Not / Should Not Be Moved

- `reports/tamil_ctc_char_vocab.json`: Hardcoded default path in `app/main.py` (lines 80, 191) and `src/ocr/full_page_ocr.py` (line 130). Retained in place alongside `checkpoints/crnn/tamil_ctc_char_vocab.json`.
- `model/` core files & `model/checkpoints/best_model.pt`: Directly imported by `app/main.py`, `app/inference.py`, `app/preprocessing.py`, and `app/unicode_converter.py` (`/api/predict` legacy route & `NUM_CLASSES`). Retained in place.
- `outputs/verification/sample_testing_after_pdf_change/` & `outputs/verification/hand-written.png`: Direct test fixtures for tracked regression tests. Retained in place.
- `outputs/reports/model_comparison.csv` & tracked baseline outputs: Required by `tests/test_experiments.py`. Retained in place.
- `data/` (`hdf5_uTHCD_*.h5`): Moved to `isolated_files/datasets/data_uthcd/` as required by Section 3; because these 4 files were previously tracked in Git, their removal from active `data/` is staged/committed to keep the active repository aligned with M1 while preserving the files locally under `isolated_files/datasets/data_uthcd/`.
- Final documentation package (`docs/` — 9 new project docs + updated `README.md`) and verification records (`antigravity_files/`) synchronized cleanly without touching `checkpoints/crnn/best_model.pt`.
