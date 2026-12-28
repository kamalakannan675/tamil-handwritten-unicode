# Tamil Handwritten Character Recognition and Unicode Conversion System

An end-to-end Deep Learning, Computer Vision, and Flask Web Application for transcribing handwritten Tamil documents into standards-compliant, editable **Tamil Unicode (`UTF-8`, NFC normalized)** text with downloadable **TXT**, **DOCX**, and **PDF** exports.

- **Authoritative Production Full-Page Model:** **TamilCRNN M1** (`checkpoints/crnn/best_model_finetuned_inference_only.pt` active default in `app/main.py` & `render.yaml`; base Epoch-21 M1 preserved at `checkpoints/crnn/best_model.pt`)
- **Repository:** [https://github.com/kamalakannan675/tamil-handwritten-unicode.git](https://github.com/kamalakannan675/tamil-handwritten-unicode.git)
- **Target Usage:** Local Flask / Android demonstration (`http://127.0.0.1:8000`) for MCA project demonstration (not publicly deployed)
- **License:** [MIT License](./LICENSE)

---

## 1. Active Full-Page M1 OCR & Retired Legacy Endpoint

This repository ships the **TamilCRNN M1** full-page handwritten OCR pipeline (`checkpoints/crnn/best_model_finetuned_inference_only.pt`):

| Pipeline | Route(s) | Model Architecture | Checkpoint | Vocabulary / Classes |
|---|---|---|---|---|
| **Active Full-Page OCR** | `/api/ocr/preflight`, `/api/ocr/document`, `/api/ocr/test_sample`, Web UI `/` | **TamilCRNN M1** (`src/models/crnn.py`) + `PageSegmenter` | `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`17,425,083 bytes`, active default; base M1 preserved at `checkpoints/crnn/best_model.pt`, `17,421,557 bytes`) | **73** CTC tokens (`reports/tamil_ctc_char_vocab.json`, blank index `0`) |
| **Retired Character Endpoint** | `POST /api/predict` | *Legacy 156-class `uTHCDNet` removed* | *Removed from active M1 distribution* | Validates malformed payloads (`400`); returns HTTP `503` (`LEGACY_MODEL_REMOVED`) |

> [!IMPORTANT]
> **TamilCRNN M1 is the sole active OCR architecture** (`app/main.py` and `render.yaml` default to `checkpoints/crnn/best_model_finetuned_inference_only.pt` with enhanced segmentation and C4 preprocessing enabled; the base Epoch-21 M1 checkpoint remains at `checkpoints/crnn/best_model.pt` for M1 test compatibility). The legacy 154 MB `uTHCDNet` character classifier has been removed from this distribution; use `POST /api/ocr/document` for all OCR requests.

---

## 2. Key Features

- **Single `Upload Image` / `Replace Image` Mobile & Desktop Picker:** Accessible dropzone and `Upload Image` button (switching to `Replace Image` after selection) opening the device's system file/gallery/photo picker for `.png`, `.jpg`, `.jpeg`, and `.bmp` images up to `10 MB`.
- **Memory-Aware 600 DPI JPEG Decoding (`app/main.py`):** Uses libjpeg `Image.draft()` DCT downsampling (`1/2`, `1/4`, `1/8`) for high-resolution scanned JPEGs (up to `100 MP` raw pixels down into a `25 MP` decoded budget) before `LANCZOS` resizing to `2200 px`, while keeping strict pre-decompression pixel caps on PNG/BMP and decompression-bomb safeguards.
- **Pre-Flight Quality Advisory (`POST /api/ocr/preflight`):** Non-blocking line-height check warning users on low-resolution (`< 30 px` median height) or empty captures and reporting verified scan optimization stats.
- **Ruled-Paper, Tight-Line & Boundary Segmentation (`src/ocr/page_segmentation.py`):** Otsu binarization, horizontal ruling-line suppression, border shadow/finger filtering, bounded projection line splitting (`3..9 px` smoothing cap), adjacent-line stroke overhang filtering, bounded non-overlapping vertical line crops, paragraph boundary detection, and stray-speck-safe adaptive word segmentation.
- **Two-Stage Tamil Punctuation (`src/ocr/punctuation.py`):**
  - *Stage A (Handwritten Recognition):* Geometric analysis detects isolated handwritten punctuation marks (`.`, `,`, `:`, `-`, `...`, paired `"`) cleanly from word crops while keeping Tamil *pulli* (`்`) and vowel marks protected.
  - *Stage B (Optional Contextual Restoration):* Tamil predicate/interrogative rules restore missing sentence-ending punctuation into `enhanced_text` while keeping `original_text` preserved in API responses for evaluation/debugging.
- **Tamil Unicode Normalization & Validation (`src/ocr/full_page_ocr.py`):** Attaches orphaned leading combining marks during line assembly, repairs geminate virama edge cases, enforces canonical Unicode `NFC`, and flags structural anomalies non-destructively.
- **Interactive Browser Editing & Multi-Format A4 Export:** Displays the final punctuation-enhanced result directly in an editable Tamil Unicode text area, copies to clipboard, and exports cleanly formatted A4 paragraphs consistently across:
  - **TXT:** Clean UTF-8 plain text (`/api/export/txt`)
  - **DOCX:** A4 (`210 × 297 mm`), left-aligned paragraph Word document with `Nirmala UI` & OpenXML complex-script (`w:cs`) formatting (`/api/export/docx`)
  - **PDF:** A4-paginated vector PDF using bundled `NotoSansTamil-Regular.ttf`, anti-orphan heading pagination, and `ToUnicode` CMap repair (`/api/export/pdf`)

---

## 3. Production Model: TamilCRNN M1

- **Architecture (`src/models/crnn.py`):**
  - **4-Stage CNN:** `1 -> 64 -> 128 -> 256 -> 512` (`Conv2d + BatchNorm2d + ReLU + MaxPool2d`, downsampling height `64 -> 1` and width `W -> W/4`)
  - **Projection:** `Linear(512, 256)`
  - **Sequence Encoder:** 2-layer Bidirectional LSTM (`input_size=256`, `hidden_size=256`, `bidirectional=True`, `dropout=0.2`)
  - **CTC Head:** `Linear(512, 73)` decoded with greedy CTC decoding (`src/inference/ctc_decoder.py`, `blank_idx=0`)
- **Parameter Counts:** `4,350,153` trainable parameters (`4,352,077` total `state_dict` elements)
- **Base Checkpoint (`checkpoints/crnn/best_model.pt`) Metrics:** Epoch `21` of `25` on the isolated word-crop validation split (`11,598` words from `tamil_word_dataset.zip`; local archived test split `16,184` words):
  - **Word-Level Validation CER / WER / Exact Match:** `1.0057%` (`0.010057`) / `7.3461%` (`0.073461`) / `92.6539%` (`0.926539`)
  - **Word-Level Test CER / WER / Exact Match:** `1.1254%` (`0.011254`) / `8.0264%` (`0.080264`) / `91.9736%` (`0.919736`)
  *(Note: M1 recognizes segmented word crops after page layout segmentation. These are isolated word-crop dataset metrics, NOT full-page OCR accuracy measurements.)*

---

## 4. Production Model Integrity

| Check | Base M1 (`best_model.pt`) | Active Fine-Tuned Inference-Only M1 |
|---|---|---|
| **Checkpoint Path** | `checkpoints/crnn/best_model.pt` | `checkpoints/crnn/best_model_finetuned_inference_only.pt` |
| **File Size** | `17,421,557 bytes` | `17,425,083 bytes` |
| **SHA-256** | `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB` | `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392` |
| **Active Vocabularies** | `reports/tamil_ctc_char_vocab.json` & `checkpoints/crnn/tamil_ctc_char_vocab.json` (`73` classes) | Same (`73` classes) |

---

## 5. Dataset Summary

The sole active training/evaluation dataset retained locally in `datasets/` is the **IIIT-INDIC-HW Tamil Word Dataset** (`datasets/raw/tamil_word_dataset.zip`, `5,121,780,332 bytes`). It is excluded from Git via `.gitignore`, is **not** included in a fresh GitHub clone, and is **not** required to run runtime OCR inference (only to retrain/evaluate M1 or run `RUN_SLOW_ZIP_TEST=1` loader tests):

| Split / Component | Count |
|---|---:|
| **Training (`train.txt` / `train.zip`)** | `75,736` word images |
| **Validation (`val.txt` / `val.zip`)** | `11,598` word images |
| **Testing (`test.txt` / `test.zip`)** | `16,184` word images |
| **Total Labeled Word Images** | **`103,518`** |
| **Unique Tamil Words (`vocab.txt`)** | **`13,294`** |
| **CTC Classes (`<blank>` + 72 characters)** | **`73`** |

Other historical datasets are excluded from this M1-only repository and are not used by Production M1.

---

## 6. Technology Stack

- **Backend & Server:** Python 3.10+ (Android verified on Python 3.14.10), Flask (`>=3.0.0`), Gunicorn (`>=21.2.0`)
- **Deep Learning:** PyTorch CPU (`torch>=2.0.0`)
- **Image & Numerical Processing:** NumPy, Pillow, SciPy (`scipy.ndimage.label`)
- **Export & Fonts:** `python-docx`, Matplotlib (`Agg` / `PdfPages`), `fonttools`, bundled `NotoSansTamil-Regular.ttf`
- **Frontend:** HTML5 Jinja2 templates, Vanilla JavaScript, CSS3

---

## 7. Installation & Running Locally

```bash
# 1. Clone and fetch Git LFS model weights
git clone https://github.com/kamalakannan675/tamil-handwritten-unicode.git
cd tamil-handwritten-unicode
git lfs install
git lfs pull

# 2. Create virtual environment and install runtime dependencies
python -m venv venv
# Windows PowerShell: .\venv\Scripts\Activate.ps1
# Linux / macOS:      source venv/bin/activate
python -m pip install -r requirements.txt

# Optional: install training/dataset packages (sympy, torchvision, scikit-learn, h5py)
python -m pip install -r requirements.txt -r requirements-training.txt

# Optional: install test & verification packages (pytest, pypdfium2, pdfplumber)
python -m pip install -r requirements.txt -r requirements-dev.txt

# 3. Start the Flask development server (defaults to 127.0.0.1:8000; override with HOST/PORT)
python app/main.py
```

Open `http://127.0.0.1:8000` in your browser, or check `GET /health` (`{"status": "ok"}`) and `GET /api/health` (`{"status": "healthy", "model_architecture": "TamilCRNN", "vocab_classes": 73, "ocr_engine_loaded": true}`).  
Production containers launch via `Procfile` / `render.yaml` (`gunicorn.conf.py` defaults to `0.0.0.0:$PORT`, `PORT=10000`):
```bash
gunicorn app.main:app --config gunicorn.conf.py
```

### Android Runtime & Development (`main` branch)
For running and testing directly on Android ARM64 (Termux / Antigravity, 6 GB RAM) without installing training-only dependencies, see [docs/ANDROID_MOBILE_SETUP.md](docs/ANDROID_MOBILE_SETUP.md) and use:
```bash
bash android_server.sh start    # Serves on http://127.0.0.1:8000 (TORCH_NUM_THREADS=1)
bash android_server.sh status
bash android_server.sh restart
bash android_server.sh stop
```

---

## 8. OCR Workflow

1. **Upload Image:** Select or drag-and-drop a handwritten page image (`.png`, `.jpg`, `.jpeg`, `.bmp`, max `10 MB`).
2. **Pre-Flight Advisory:** UI automatically calls `POST /api/ocr/preflight` to estimate median text line height without running CRNN weights.
3. **Transcribe Document:** Clicking **Recognize Text** invokes `POST /api/ocr/document`: page binarization & rule suppression -> line/word segmentation -> aspect-ratio `H=64` word crop preprocessing -> `TamilCRNN M1` greedy CTC decoding -> Unicode `NFC` line assembly.
4. **Edit & Export:** Refine text directly in the editor and copy or download as `.txt`, `.docx`, or `.pdf`.

---

## 9. Documentation Index

Complete technical documentation is organized under `docs/`:

- [docs/ANDROID_MOBILE_SETUP.md](docs/ANDROID_MOBILE_SETUP.md) — Android/Termux ARM64 setup, Git LFS setup, and server controls
- [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md) — Project goals, scope, and M1 pipeline overview
- [docs/SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) — End-to-end architecture, segmentation, and Unicode pipeline
- [docs/MODEL_DOCUMENTATION.md](docs/MODEL_DOCUMENTATION.md) — `TamilCRNN M1` layers, vocabulary, parameter counts, SHA-256, and metrics
- [docs/DATASET_DOCUMENTATION.md](docs/DATASET_DOCUMENTATION.md) — `tamil_word_dataset.zip` structure, provenance, and loading
- [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) — Request/response specifications for all Flask endpoints
- [docs/INSTALLATION_AND_USAGE.md](docs/INSTALLATION_AND_USAGE.md) — Setup, Git LFS pull, dependency separation, and troubleshooting
- [docs/TESTING_AND_VERIFICATION.md](docs/TESTING_AND_VERIFICATION.md) — Active test suite and verification procedures
- [docs/PROJECT_LIMITATIONS.md](docs/PROJECT_LIMITATIONS.md) — Handwriting/segmentation limits, greedy decoding, and cold-start latency
- [docs/FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md) — Consolidated academic & engineering report

---

## 10. Testing & Verification

Active M1, Flask API, export, segmentation, and Android compatibility tests reside in `tests/` (**20** `test_*.py` modules, `183` test cases):
- Run desktop / CI full suite (requires `pdfplumber` and `sympy`): `pytest -v tests` (`179 passed, 4 skipped` for optional local/5.1 GB zip fixtures)
- Run mobile & E2E verification on Android: `pytest -v tests/test_mobile_android.py`
- Run Flask endpoint & retired `/api/predict` tests: `pytest -v tests/test_app.py`
- On Android Termux (without `pdfplumber` and `sympy`), run the 15 Android-compatible suites (`139 passed, 3 skipped`):
  ```bash
  pytest -v tests --ignore=tests/test_export_alignment.py --ignore=tests/test_export_concurrency.py --ignore=tests/test_pdf_unicode_rendering.py --ignore=tests/test_render_ocr_production.py --ignore=tests/test_crnn_dataset.py
  ```

---

## 11. Repository Structure

```text
Tamil-Handwritten-OCR/
├── app/                         # Flask routes (main.py), TXT/DOCX/PDF exporters (unicode_converter.py)
│   ├── static/                  # Frontend CSS/JS & bundled NotoSansTamil-Regular.ttf
│   └── templates/               # Web UI HTML template (index.html)
├── checkpoints/crnn/            # M1 weights (best_model_finetuned_inference_only.pt, best_model.pt via Git LFS) + CTC vocab copy
├── docs/                        # Technical & MCA reference documentation
├── experiments/                 # M1 accuracy improvement audit configs, scripts, logs & reports
├── notebooks/                   # Canonical Kaggle M1 training notebook (kaggle_tamil_crnn_training.ipynb)
├── outputs/
│   ├── exports/.gitkeep         # Export directory placeholder
│   └── verification/            # M1 verification word crops (val_crops/) & report fixture
├── reports/                     # Active runtime vocab (tamil_ctc_char_vocab.json), dataset audit & U13 verification report
├── research/                    # Reference IEEE Access uTHCD paper PDF
├── src/                         # Active M1 CRNN model, page/line/word segmentation, punctuation, decoding & dataset modules
├── tests/                       # Active M1 OCR, segmentation, API, export & Android regression suites (20 test modules)
├── training/kaggle/             # Kaggle GPU M1 training and evaluation infrastructure
├── android_server.sh            # Android / Termux Flask lifecycle script (127.0.0.1:8000)
├── gunicorn.conf.py             # Single-worker WSGI settings (timeout=120)
├── Procfile                     # WSGI process definition
├── render.yaml                  # Container blueprint configuration
├── requirements.txt             # Minimal runtime dependencies (M1 Flask + OCR + exports)
├── requirements-training.txt    # Optional training-only dependencies (sympy, torchvision, scikit-learn, h5py)
└── requirements-dev.txt         # Testing dependencies (pytest, pypdfium2, pdfplumber)
```

*(Note: Local-only private benchmark archives under `tests/fixtures/real_world_600dpi/`, `isolated_files/`, runtime caches `__pycache__/` / `.pytest_cache/`, and external workspace files are excluded from Git tracking via `.gitignore`.)*

---

## 12. Summary of Limitations

- Intended for human-in-the-loop digitization: greedy CTC decoding (`ctc_greedy_decode`) over a fixed `73`-token character inventory (`4.00%` CER / `24.84%` WER on private 4-page 600 DPI benchmark) without beam-search or dictionary rescoring requires review in the editable UI before export.
- Sensitive to severe camera skew, multi-column layouts, heavy shadows, and closely spaced or tiny (`< 20 px`) handwritten lines.
- Word crops are capped horizontally at `512 px` (`H = 64`), and OCR word confidence reflects uncalibrated CTC softmax margins rather than calibrated probabilities.
- Full-page OCR inference (`_ocr_processing_lock`) and PDF generation (`_pdf_export_lock`) serialize concurrent CPU requests cleanly; cold CPU startup and first lazy `scipy.ndimage` preflight import add initial latency.

See [docs/PROJECT_LIMITATIONS.md](docs/PROJECT_LIMITATIONS.md) for the complete analysis.

---

## MCA Mini Project Presentation

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System

**Presentation:** MCA Mini Project

**Authors:**
- Kamalakannan R — Register Number `25800119`
- Jeevanantham M — Register Number `25800118`

**Internal Guide:**
- Mrs. M. ANANDHI, M.C.A.

**Institution:**
- Christ College of Engineering & Technology
- Department of Computer Applications
- Moolakulam, Puducherry – 605 010
- Pondicherry University

**Academic Period:**
- July 2026 – December 2026

**Deliverables:**
- [Final PowerPoint Presentation (29 slides, PPTX)](docs/mca-presentation/Tamil_Handwritten_OCR_MCA_Presentation_Final_Redesigned.pptx)
- [Final PDF Presentation (29 pages, PDF)](docs/mca-presentation/Tamil_Handwritten_OCR_MCA_Presentation_Final_Redesigned.pdf)
- [Presentation Quality Assurance Report](docs/mca-presentation/PRESENTATION_QUALITY_REPORT.md)
- [Rendered Slide Previews (29 PNGs)](docs/mca-presentation/slide_previews/)
- [Build & Validation Scripts](docs/mca-presentation/scripts/)

---

## MCA Project Documentation

- [Final Corrected Project Report (DOCX, 76 pages)](docs/mca-report/Tamil_Handwritten_OCR_Mini_Project_Report_Final_v2.docx)
- [Final Corrected Project Report (PDF, 76 pages)](docs/mca-report/Tamil_Handwritten_OCR_Mini_Project_Report_Final_v2.pdf)
- [Documentation Quality Report (v2)](docs/mca-report/DOCUMENTATION_QUALITY_REPORT_v2.md)
- [Documentation Correction Audit](docs/mca-report/DOCUMENTATION_CORRECTION_AUDIT.md)

---

## MCA Project Documentation — V3

- [Revised Project Report v3 (DOCX, 84 pages)](docs/mca-report-v3/Tamil_Handwritten_OCR_Mini_Project_Report_Final_v3.docx)
- [Revised Project Report v3 (PDF, 84 pages)](docs/mca-report-v3/Tamil_Handwritten_OCR_Mini_Project_Report_Final_v3.pdf)
- [Documentation Quality Report (v3)](docs/mca-report-v3/DOCUMENTATION_QUALITY_REPORT_v3.md)
- [Documentation Correction Audit (v3)](docs/mca-report-v3/DOCUMENTATION_CORRECTION_AUDIT_v3.md)

---

## MCA Project Documentation — V4

- [Corrected Project Report v4 (DOCX, 84 pages)](docs/mca-report-v4/Tamil_Handwritten_OCR_Mini_Project_Report_Final_v4.docx)
- [Corrected Project Report v4 (PDF, 84 pages)](docs/mca-report-v4/Tamil_Handwritten_OCR_Mini_Project_Report_Final_v4.pdf)
- [Documentation Quality Report (v4)](docs/mca-report-v4/DOCUMENTATION_QUALITY_REPORT_v4.md)
- [Documentation Correction Audit (v4)](docs/mca-report-v4/DOCUMENTATION_CORRECTION_AUDIT_v4.md)

---

## MCA Project Documentation — V5

- [Corrected Project Report v5 (DOCX, 84 pages)](docs/mca-report-v5/Tamil_Handwritten_OCR_Mini_Project_Report_Final_v5.docx)
- [Corrected Project Report v5 (PDF, 84 pages)](docs/mca-report-v5/Tamil_Handwritten_OCR_Mini_Project_Report_Final_v5.pdf)
- [Documentation Quality Report (v5)](docs/mca-report-v5/DOCUMENTATION_QUALITY_REPORT_v5.md)
- [Documentation Correction Audit (v5)](docs/mca-report-v5/DOCUMENTATION_CORRECTION_AUDIT_v5.md)
