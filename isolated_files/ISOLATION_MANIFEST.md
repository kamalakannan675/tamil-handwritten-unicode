# File Isolation Manifest

This file documents assets moved into `isolated_files/` during Phase 2 cleanup of the extracted workspace (`/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR`).

## Isolated Files

| Original Path | New Path | File Size (bytes) | SHA-256 | Reason for Isolation | Evidence Not Required by Active Code | Date of Isolation |
|---|---|---:|---|---|---|---|
| `Tamil_OCR_Kaggle_Training_Package.zip` | `isolated_files/old_exports/Tamil_OCR_Kaggle_Training_Package.zip` | `34,187` | `b019e2c2a082929c5e663cfbac9f53fe0808fea2276742c4bac8241fc9949497` | Redundant manual Kaggle upload ZIP archive duplicating `training/kaggle/` and `tests/test_kaggle_pipeline.py` already present in the repository | Zero references across `app/`, `src/`, `tests/`, `docs/`, `README.md`, `android_server.sh`, `render.yaml`, `Procfile`, and `gunicorn.conf.py`; ignored by `*.zip` in `.gitignore` | `2026-12-10` |

## Items Intentionally Retained (Conservative Preservation)

- `experiments/m1_accuracy_improvement/` (error analysis reports, probe logs, and scripts): Retained for experiment provenance; zero active runtime dependencies.
- `notebooks/kaggle_tamil_crnn_training.ipynb`: Historical notebook referenced by `README.md` and `docs/MODEL_DOCUMENTATION.md`.
- `research/uTHCD_A_New_Benchmarking_for_Tamil_Handwritten_OCR.pdf`: Research reference PDF retained in `research/`.
- `outputs/verification/ocr_verification_report.json` and `outputs/verification/val_crops/`: Actively tested by `tests/test_mobile_android.py` and `tests/test_security_and_hardening.py`.
- `tests/fixtures/real_world_600dpi/*.zip` and `ground_truth/gt_sample_*.txt`: Benchmark archives and ground-truth references required by evaluation workflows.
