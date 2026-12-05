# Final Verification & Test Report (Android Shared-Storage Root)

**Test Date:** 2026-12-05  
**Root Directory:** `/storage/emulated/0/Tamil-Handwritten-OCR`  
**Branch:** `mobile-development`  
**Environment:** Python `3.14.10`, PyTorch `2.15.0` (CPU, `TORCH_NUM_THREADS=1`), NumPy `2.5.5`, Pillow `13.0.0`, SciPy `1.18.1`, Matplotlib `3.11.2`, `lxml 6.2.1`, Flask `3.1.3`, `fonttools 4.69.1`, `python-docx 1.2.0`, `pypdfium2 5.15.2`, `pytest 9.2.0`

---

## 1. Python Syntax & Bytecode Check

- **Command:** `python3 -m py_compile app/*.py src/*.py src/*/*.py model/*.py`
- **Result:** **PASSED** (`py_compile: ALL OK`)

---

## 2. Full Runnable Automated Test Suite

- **Command:**
  ```bash
  pytest tests/ \
    --ignore=tests/test_augmentation.py \
    --ignore=tests/test_dataset.py \
    --ignore=tests/test_export_alignment.py \
    --ignore=tests/test_export_concurrency.py \
    --ignore=tests/test_pdf_unicode_rendering.py \
    --ignore=tests/test_render_ocr_production.py \
    -v --tb=short
  ```
- **Summary:** **`102 passed, 4 skipped, 5 failed` in `39.99s`** (across `16` executed test files, including `10/10` passing in `tests/test_mobile_android.py`).
- **Git Cleanliness Check:** `git diff outputs/reports/model_comparison.csv` $\to$ **clean (0 diff)** after `test_experiments.py` execution.

### Breakdown of Skipped Tests (`4`)
1. `tests/test_bounded_padding.py::test_06_real_notebook_regression_crop_boundaries` — skipped because gitignored `outputs/verification/hand-written.png` is absent.
2. `tests/test_crnn_dataset.py::test_real_dataset_loader` — skipped unless `RUN_SLOW_ZIP_TEST=1` and `datasets/raw/tamil_word_dataset.zip` (`4.77 GB`) is present.
3. `tests/test_preflight_image_quality.py::test_07_user_notebook_regression_example` — skipped because gitignored notebook image path is absent.
4. `tests/test_word_refusion.py::test_incident_image_refusion_evaluation` — skipped because gitignored incident image is absent.

### Breakdown of Failed Tests (`5`, Expected Due to Intentionally Omitted Legacy/Training Assets)
1–3. `tests/test_app.py::test_predict_multipart_valid_image`, `test_predict_base64_canvas`, `test_predict_jpeg_and_bmp` — returned `503 != 200` because legacy `model/checkpoints/best_model.pt` (`154 MiB`) intentionally remains an un-downloaded 134-byte LFS pointer on mobile. *(Note: all 3 `/api/predict` input-validation tests—empty payload, invalid extension, corrupted image—PASSED with `400`.)*
4–5. `tests/test_crnn_dataset.py::test_ctc_loss_backward_step` & `tests/test_model.py::test_cpu_loss_backward` — failed with `ModuleNotFoundError: No module named 'sympy'` triggered inside `torch.optim.Adam` by PyTorch `2.15.0`'s `torch._dynamo` (`sympy` is a training-only dependency omitted on mobile; forward inference passes without `sympy`).

### Breakdown of Excluded Collection-Error Files (`6`)
- `tests/test_augmentation.py` — requires `torchvision` (training-only, omitted on mobile).
- `tests/test_dataset.py` — requires `h5py` (legacy HDF5 dataset, omitted on mobile).
- `tests/test_export_alignment.py`, `tests/test_export_concurrency.py`, `tests/test_pdf_unicode_rendering.py`, `tests/test_render_ocr_production.py` — import `pdfplumber` $\to$ `pdfminer.six` $\to$ `cryptography` $\to$ `_cffi_backend` (`cffi` compilation avoided on Android; PDF glyph rendering, `/FontFile2`, `/ToUnicode`, and Tamil Unicode text extraction are verified directly via `pypdfium2` inside `tests/test_mobile_android.py`).

---

## 3. Live Server & Real Handwritten OCR Verification (New Shared-Storage Root)

- **Lifecycle Command:** `bash android_server.sh start && bash android_server.sh status && curl -fsS http://127.0.0.1:8000/api/health && bash android_server.sh stop`
- **Observed Result:**
  - Server started cleanly (`PID 27948`) on `http://127.0.0.1:8000` (`TORCH_NUM_THREADS=1`).
  - `GET /health`: `{"status":"ok"}`.
  - `GET /api/health`: `{"checkpoint_exists":true,"checkpoint_name":"best_model_finetuned_inference_only.pt","checkpoint_size_bytes":17425083,"enhanced_preprocessing":true,"enhanced_segmentation":true,"load_error":null,"num_classes":156,"ocr_engine_loaded":true,"status":"healthy"}`.
  - Server stopped cleanly (`Server stopped.`).
- **Real Handwritten Multi-Line & Export E2E (`tests/test_mobile_android.py`, `10/10 PASSED`):**
  - Verified both M1 checkpoints load via `weights_only=True` and SHA-256 match.
  - Verified single-line, 3-line (varied line spacing, reduced brightness `0.85`, slight `0.5°` rotation, and `1.2°` skew recovery), Grantha/vowel-sign recognition on tracked `outputs/verification/val_crops/`, sequential multi-image `/api/ocr/document`, `2200 px` oversized image downscaling, error path sanitization, offline HTML font/camera checks, and TXT/DOCX/PDF export fidelity via `python-docx` and `pypdfium2`.
