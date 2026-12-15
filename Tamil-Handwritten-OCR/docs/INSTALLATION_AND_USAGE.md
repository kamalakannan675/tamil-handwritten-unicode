# Installation and Usage Guide

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Target Runtime:** Python 3.10+ (verified on Python 3.11.7 on Windows, Python 3.10.12 on Render Linux, and Python 3.14.10 on Android ARM64)  
**Production Model Checkpoints:** `checkpoints/crnn/best_model_finetuned_inference_only.pt` (active default, `17,425,083 bytes`) & `checkpoints/crnn/best_model.pt` (base M1, `17,421,557 bytes`, Git LFS)

---

## 1. Prerequisites

- **Python:** 3.10+ (for Android ARM64 setup, see [ANDROID_MOBILE_SETUP.md](ANDROID_MOBILE_SETUP.md))
- **Git & Git LFS:** Required to pull binary M1 PyTorch checkpoints (`checkpoints/crnn/best_model_finetuned_inference_only.pt` and `checkpoints/crnn/best_model.pt`) instead of 130-byte pointer stubs.
- **Hardware:** Works on CPU-only machines (developed and verified on an Intel Pentium CPU, 4 GB RAM, HDD, Windows OS; single-worker Flask/Gunicorn footprint; also verified on Redmi Note 10 Lite 6 GB RAM Android ARM64).

---

## 2. Environment Setup & Dependency Installation

```bash
# 1. Clone the repository and pull Git LFS model checkpoints
git clone https://github.com/kamalakannan675/tamil-handwritten-unicode.git
cd tamil-handwritten-unicode
git lfs install
git lfs pull

# 2. Verify checkpoints are full binary weights (not small Git LFS pointer files)
# Expected checkpoints/crnn/best_model_finetuned_inference_only.pt size: 17,425,083 bytes
# Expected checkpoints/crnn/best_model.pt size: 17,421,557 bytes
```

Create and activate a virtual environment, then install dependencies:

### Runtime Environment (`requirements.txt`)
```bash
python -m pip install -r requirements.txt
```
Installs only the dependencies required by active M1 inference, Flask routes, and TXT/DOCX/PDF exports (`torch`, `numpy`, `Pillow`, `scipy`, `matplotlib`, `fonttools`, `python-docx`, `Flask`, `gunicorn`). On Android Termux/Antigravity, follow [ANDROID_MOBILE_SETUP.md](ANDROID_MOBILE_SETUP.md) instead of overwriting Termux's prebuilt ARM64 `python-torch` / `python-numpy` packages.

### Training Environment (`requirements-training.txt`)
```bash
python -m pip install -r requirements.txt -r requirements-training.txt
```
Adds training/offline evaluation packages (`sympy`, `torchvision`, `scikit-learn`, `h5py`).

### Development & Test Environment (`requirements-dev.txt`)
```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
```

### Runtime vs. Training Datasets
- **Runtime Inference (Required):** Only Git-tracked source files, `reports/tamil_ctc_char_vocab.json`, and the Git LFS M1 checkpoints (`checkpoints/crnn/best_model_finetuned_inference_only.pt` active default; `checkpoints/crnn/best_model.pt` base checkpoint used by M1 test suites) are needed.
- **M1 Training Dataset (Not Required for Inference):** `datasets/raw/tamil_word_dataset.zip` (IIIT-INDIC-HW Tamil Word Dataset) is excluded from GitHub (`datasets/` in `.gitignore`), is **not** included in a fresh clone, and is only needed if retraining `src/training/train_crnn.py`, running `src/inference/evaluate_crnn.py`, or running opt-in `RUN_SLOW_ZIP_TEST=1` dataset loader tests.
- **Legacy `/api/predict`:** The legacy 154 MB `uTHCDNet` model has been removed from this M1-only repository; `POST /api/predict` intentionally returns HTTP `503` (`LEGACY_MODEL_REMOVED`).

---

## 3. Runtime Configuration

- **Port & Entry Point:** `app/main.py` is the local entrypoint (`run.py` and `wsgi.py` do not exist) and defaults to `HOST=127.0.0.1`, `PORT=8000` (`http://127.0.0.1:8000`), overridable via environment variables.
- **PyTorch CPU Threads:** Bounded inside `app/main.py` via `torch.set_num_threads(1)` and `torch.set_num_interop_threads(1)` for memory stability on constrained containers.
- **Gunicorn Production WSGI (`Procfile`, `render.yaml`, `gunicorn.conf.py`):** Launches `gunicorn app.main:app --config gunicorn.conf.py` (`0.0.0.0:$PORT`, `PORT` defaults to `10000`, `workers = 1`, `threads = 2`, `timeout = 120`, `keepalive = 5`, `max_requests = 0`).
- **Optional Feature Flag:** `ENABLE_WORD_REFUSION` defaults to disabled (`False`); leave unset in standard production runs.
- **Upload Limits:** Maximum request size `10 MB`; allowed image extensions `.png`, `.jpg`, `.jpeg`, `.bmp`.

---

## 4. Starting the Application Locally

### Development Flask Server
```bash
python app/main.py
```
Then open your browser at:
```text
http://127.0.0.1:8000
```
*(Or set `PORT=5000` in your environment before running `python app/main.py` to serve on port `5000`. On Android, `bash android_server.sh start` manages startup/logs/stop.)*

### Production WSGI Server (Linux / Render)
```bash
gunicorn app.main:app --config gunicorn.conf.py
```

### Health Check Verification
Once the server is running:
- `GET http://127.0.0.1:8000/health` returns `{"status": "ok"}`.
- `GET http://127.0.0.1:8000/api/health` initializes the `TamilFullPageOCR` engine and confirms `ocr_engine_loaded: true`, `checkpoint_exists: true`, `checkpoint_size_bytes: 17425083`, and `vocab_exists: true`.

---

## 5. Using the Web Application (Full-Page Tamil OCR)

1. **Access the Web UI:** Open `http://127.0.0.1:8000` in a modern browser.
2. **Upload a Document Image:** Drag and drop a `.png`, `.jpg`, `.jpeg`, or `.bmp` image (up to `10 MB`) onto the dropzone, or click **Browse Files**.
   - **Pre-Flight Check:** Selecting an image automatically invokes `POST /api/ocr/preflight` in the background. If text strokes are very small (`< 20 px` or `20–29 px` median line height) or no lines are detected, an advisory warning banner appears without blocking OCR.
3. **Run OCR:** Click **Recognize Text**. The browser sends the image to `POST /api/ocr/document`, segments lines and words, runs **TamilCRNN M1**, and populates:
   - Total detected **Lines** and **Words** statistics.
   - The editable **Tamil Unicode** textarea (`#tamil-editor`).
4. **Review & Edit Unicode Output:** Correct any misrecognized characters or punctuation directly inside the Tamil Unicode text editor.
5. **Copy or Export:**
   - Click **Copy Text** to copy the edited Unicode string to the clipboard.
   - Click **TXT** (`POST /api/export/txt`) to download UTF-8 plain text (browser UI saves as `tamil_handwritten_ocr.txt` via `<a download>` in `app/static/js/app.js`; direct API calls receive backend attachment name `tamil_recognized_text.txt` from `app/main.py`).
   - Click **DOCX** (`POST /api/export/docx`) to download a formatted Word document styled with `Nirmala UI` complex-script font metadata (browser download: `tamil_handwritten_ocr.docx`; direct backend attachment: `tamil_recognized_text.docx`).
   - Click **PDF** (`POST /api/export/pdf`) to download a paginated vector PDF rendered with the bundled `NotoSansTamil-Regular.ttf` font (browser download: `tamil_handwritten_ocr.pdf`; direct backend attachment: `tamil_recognized_text.pdf`).

---

## 6. Common Errors & Troubleshooting

| Symptom | Cause | Resolution |
|---|---|---|
| `Checkpoint ... is an un-downloaded Git LFS pointer (<bytes>)` | Repository cloned without downloading Git LFS binary objects | Install Git LFS (`git lfs install`) and run `git lfs pull`; verify `checkpoints/crnn/best_model.pt` is `17,421,557` bytes. |
| `413 Payload Too Large` / client size error | Uploaded file exceeds `10 MB` (`MAX_CONTENT_LENGTH`) | Compress or resize the photo under `10 MB` while keeping handwriting clear (`>= 30 px` line height). |
| `Unsupported file format` (`400`) | Uploaded `.webp`, `.heic`, or `.pdf` instead of supported image formats | Convert input to `.png`, `.jpg`, `.jpeg`, or `.bmp`. |
| First `/api/ocr/preflight` or startup takes 30–60s on CPU | Cold PyTorch/SciPy import and M1 weight loading on low-RAM CPU | Allow `/api/health` or initial request to warm up; subsequent warm preflight calls run in `< 1s` on typical hardware. |
| `"No clear text lines detected"` warning | Blank page, very low contrast lighting, or upside-down/rotated capture | Re-photograph in even lighting right-side up; you can still click **Recognize Text** since preflight is advisory. |
| PDF text looks garbled in non-Tamil viewer | Missing `fonttools` or corrupted bundled font file | Verify `app/static/fonts/NotoSansTamil-Regular.ttf` is intact and `fonttools>=4.38.0` is installed. |
