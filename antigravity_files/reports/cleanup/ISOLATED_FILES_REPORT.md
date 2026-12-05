# Isolated Files Report

**Audit Date:** 2026-12-06  
**Active Root:** `/storage/emulated/0/Tamil-Handwritten-OCR`

---

## 1. M1-Only Cleanup & 154 MB Legacy Model Isolation

After tracing every Python import, API endpoint, frontend request, test file, and checkpoint reference:

1. **154 MB Model (`model/checkpoints/best_model.pt`):**
   - Verified as a `134`-byte Git LFS pointer referencing `oid sha256:9f22a8c76278dae97e2741c0267af2356d9105c03e04dad8d88189de3dd5cf4e`, `size 161649013` bytes (`~154.16 MiB`).
   - Belongs strictly to **legacy `uTHCDNet`** (156-class isolated handwritten character CNN in `model/model.py`).
   - Previously imported at startup by `app/main.py` -> `app/inference.py`, even though the active frontend (`app/templates/index.html`, `app/static/js/app.js`) and active M1 Full-Page OCR pipeline (`src/ocr/full_page_ocr.py`, `checkpoints/crnn/best_model_finetuned_inference_only.pt`, `reports/tamil_ctc_char_vocab.json`) have **zero dependency** on it.
   - Relocated cleanly via `git mv` into `isolated_files/legacy_models/uthcd_cnn_checkpoints/` alongside its `model/` source package (`isolated_files/legacy_code/uthcd_model/`), `app/inference.py`, `app/preprocessing.py`, `scripts/run_experiments.py`, legacy `uTHCDNet` evaluation reports (`outputs/reports/`), and 6 legacy uTHCDNet/HDF5 test files (`isolated_files/legacy_code/tests/`).
   - Updated `app/main.py` and `app/unicode_converter.py` so the active M1 Flask app has zero startup dependency on `model/`, reports `model_architecture='TamilCRNN'` & `vocab_classes=73` on `/api/health`, validates `/api/predict` inputs (`400`), and returns a deterministic `503` without ever attempting to load the isolated legacy model.

2. **Intermediate AI Artifacts (`antigravity_files/`):**
   - Core governance, architecture, dependency, model audit, cleanup, and test reports remain in `antigravity_files/`.
   - Large raw manifests (`backups/pre_cleanup_manifest.json` 2.1 MB, `pre_migration_manifest.json`), raw move logs, past prompt drafts, and one-off latency scratch scripts were relocated into `isolated_files/old_reports/antigravity_intermediate/`.

3. **Preserved Active M1 Components:**
   - `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`17,425,083` B, SHA256 `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`)
   - `checkpoints/crnn/best_model.pt` (`17,421,557` B, SHA256 `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb`, required by active M1 test suites `test_preflight_image_quality.py`, `test_tamil_unicode_ocr.py`, `test_unicode_validator.py`, `test_mobile_android.py`)
   - `checkpoints/crnn/tamil_ctc_char_vocab.json` & `reports/tamil_ctc_char_vocab.json` (`73` classes)
   - `app/main.py`, `app/unicode_converter.py`, `app/templates/index.html`, `app/static/*`, `src/*`, `android_server.sh`, `outputs/verification/val_crops/`, `outputs/verification/ocr_verification_report.json`, `docs/*`, `notebooks/kaggle_tamil_crnn_training.ipynb`, `research/*`, and all 16 remaining M1/API/export/Android test suites in `tests/`.

See [`isolated_files/README.md`](../../isolated_files/README.md) for the complete item-by-item relocation ledger.
