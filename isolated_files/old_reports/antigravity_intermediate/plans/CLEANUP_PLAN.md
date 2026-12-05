# Final M1 Production Lock & Project Cleanup Plan

**Date:** 2026-12-02  
**Objective:** Establish TamilCRNN M1 (`checkpoints/crnn/best_model.pt`) as the sole locked production model, retain `datasets/raw/tamil_word_dataset.zip` as the only active training dataset, isolate all inactive datasets/experiments/obsolete files under `isolated_files/`, and centralize all Antigravity documents/prompts/reports under `antigravity_files/`.

---

## Execution Phases

1. **Pre-Cleanup Verification & Snapshot:**
   - Verify Git HEAD (`3160358614d2203c15ccf8d73a2293dd1a883796`), clean tree, and M1 checkpoint SHA-256 (`CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`).
   - Archive complete pre-cleanup file manifest (`antigravity_files/backups/pre_cleanup_manifest.json`) and Git state (`antigravity_files/backups/pre_cleanup_git_state.txt`).
2. **Dataset Provenance & Isolation:**
   - Prove `datasets/raw/tamil_word_dataset.zip` matches `src/training/train_crnn.py`, `checkpoints/crnn/best_model.pt`, `vocab.txt` (13,294 words, 73 CTC classes), and `val.txt`/`test.txt` ground truth.
   - Move `datasets/extracted/`, `datasets/iiit_indic_hw_uc/`, `datasets/raw/tamil_hw_uc.zip`, `datasets/synthetic_tamil_lines/`, `datasets/u20c_numeral_benchmark/`, `data/` (`hdf5_uTHCD_*.h5`), and `scratch/` extracted splits to `isolated_files/datasets/`.
3. **Experimental Code, Checkpoints & Obsolete File Isolation:**
   - Move non-production checkpoints (`checkpoints/crnn/best_model_u14_indic_hw_uc.pt`, `latest_checkpoint.pt`, `poc_crnn_overfit.pt`, `model/checkpoints/augmented_*`, `model/checkpoints/experiments/*/*.pt`, `outputs/experiments/*/*.pt`, `outputs/verification/phase_u16_smoke/`) to `isolated_files/checkpoints/` and `.bak`/`.zip` backups to `isolated_files/backups/`.
   - Move `experiments/`, untracked `src/inference/candidate_exposure.py` & `language_rescoring/`, untracked `tests/test_u21*`, untracked experimental `scripts/`, untracked `notebooks/`, and untracked diagnostic `outputs/` to `isolated_files/experiments/`.
   - Move `documentation/`, root `PHASE09_*`, and untracked `reports/` (keeping `reports/tamil_ctc_char_vocab.json`, `dataset_audit.*`, `phase_u13_render_ocr_production_verification_report.md`) to `isolated_files/old_reports/`.
   - Move `temp_u20a_master_prompt.txt` into `antigravity_files/prompts/u20a_master_prompt.txt`.
4. **Antigravity Documentation & Governance Setup:**
   - Author `README.md`, `PRODUCTION_MODEL_LOCK.md`, `DATASET_INVENTORY.md`, `PROJECT_FILE_INVENTORY.md`, `CLEANUP_REPORT.md`, `PRODUCTION_PROTECTION_RULES.md`, `FUTURE_WORK_GUIDELINES.md`, `PROJECT_STATUS.md`, `prompts/*`, and `reports/cleanup/FINAL_PROJECT_CLEANUP_REPORT.md`.
5. **Post-Cleanup Production Regression Verification:**
   - Re-verify M1 checkpoint SHA-256, model loading, forward pass, CTC decoding, `TamilFullPageOCR`, Flask routes (`/`, `/health`, `/api/health`, `/api/ocr/preflight`, `/api/ocr/document`, `/api/predict`, `/api/export/*`), `pytest tests/test_render_ocr_production.py -v`, full `unittest` regression suite, and verify zero active imports/paths depend on `isolated_files/` or `antigravity_files/`.
6. **Git Review Preparation (No Auto-Push):**
   - Update `.gitignore` for `isolated_files/` and verify clean, reviewable Git status.
