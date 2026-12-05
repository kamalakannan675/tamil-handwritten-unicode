# Project File Inventory (Post-Migration)

**Audit Date:** 2026-12-05  
**Authoritative Root:** `/storage/emulated/0/Tamil-Handwritten-OCR`  
**Branch:** `mobile-development`

---

## 1. Directory Summary

| Directory | Contents & Role | Status |
|---|---|---|
| `(root)` | `.gitattributes`, `.gitignore`, `LICENSE`, `Procfile`, `README.md`, `gunicorn.conf.py`, `render.yaml`, `requirements.txt`, **`android_server.sh`** | Active (`android_server.sh` added for Android) |
| `app/` | Flask app (`main.py`, `inference.py`, `preprocessing.py`, `unicode_converter.py`), Jinja2 templates (`index.html`, `result.html`), CSS/JS, local `NotoSansTamil-Regular.ttf` | Active (mobile UX, offline font & RAM optimizations applied) |
| `src/` | `models/crnn.py`, `ocr/{full_page_ocr.py,page_segmentation.py}`, `data/{vocab.py,dataset.py}`, `inference/{ctc_decoder.py,evaluate_crnn.py}`, `training/train_crnn.py` | Active (`torch.inference_mode()` + prompt crop release) |
| `checkpoints/crnn/` | `best_model.pt` (`17,421,557 B`), `best_model_finetuned_inference_only.pt` (`17,425,083 B`), `tamil_ctc_char_vocab.json` (`2,427 B`) | Active LFS binary weights verified |
| `model/` | Legacy `uTHCDNet` (`model.py`, `preprocessing.py`, `unicode_mapping.py`, `dataset.py`, `augmentation.py`, `train.py`, `evaluate.py`), `checkpoints/best_model.pt` (134 B LFS pointer), `checkpoints/experiments/` metadata | Legacy `/api/predict` support |
| `reports/` | `tamil_ctc_char_vocab.json` (runtime vocab), `dataset_audit.{json,md}`, `phase_u13_render_ocr_production_verification_report.md` | Active runtime vocab + reports |
| `outputs/` | `experiments/` (`80_20`, `85_15`, `90_10`), `reports/` (`model_comparison.csv`, baseline/augmented metrics), `predictions/`, `verification/` (`user_note_crops/`, `val_crops/`, `ocr_verification_report.json`) | Tracked metrics & test fixtures |
| `experiments/` | `m1_accuracy_optimization/`, `m1_cloud_finetuning_phase2/`, `tamil_ocr_complete_optimization/` (134 tracked experiment reports/metrics/scripts) | Tracked historical experiment evidence |
| `tests/` | 21 existing test files + new `test_mobile_android.py` (`__init__.py` = 23 files total) | Active test suite |
| `scripts/` | 11 tracked utility scripts (`run_experiments.py` fixed for LF CSV output) | Active utility/test support |
| `docs/` | 11 original docs + `ANDROID_MOBILE_SETUP.md` (`INSTALLATION_AND_USAGE.md` reconciled) | User-facing documentation |
| `notebooks/` | `kaggle_tamil_crnn_training.ipynb` | Canonical training record |
| `research/` | `uTHCD_A_New_Benchmarking_for_Tamil_Handwritten_OCR.pdf` (`3,360,777 B`) | Reference paper |
| `antigravity_files/` | Governance docs, `backups/manifests/pre_migration_manifest.json`, `reports/{branch_audit,model_audit,architecture,dependency_audit,cleanup,verification}/` | Internal Antigravity audits & logs |
| `isolated_files/` | `README.md` (gitignored archive folder) | Reserved for isolated inactive items |
