# Tamil Handwritten Character Recognition and Unicode Conversion System

An end-to-end Deep Learning, Computer Vision, and Flask Web Application for transcribing handwritten Tamil documents into standards-compliant, editable **Tamil Unicode (`UTF-8`, NFC normalized)** text with downloadable **TXT**, **DOCX**, and **PDF** exports.

- **Authoritative Production Full-Page Model:** **TamilCRNN M1** (`checkpoints/crnn/best_model_finetuned_inference_only.pt` active default in `app/main.py` & `render.yaml`; base Epoch-21 M1 preserved at `checkpoints/crnn/best_model.pt`)
- **Repository:** [https://github.com/kamalakannan675/tamil-handwritten-unicode.git](https://github.com/kamalakannan675/tamil-handwritten-unicode.git)
- **Live Web Application:** [https://tamil-handwritten-unicode.onrender.com](https://tamil-handwritten-unicode.onrender.com)
- **License:** [MIT License](./LICENSE)

---

## 1. Two Distinct Inference Paths (Production M1 vs. Legacy `/api/predict`)

This repository contains two separate OCR pipelines that load **different architectures and different model checkpoints**:

| Pipeline | Route(s) | Model Architecture | Checkpoint | Vocabulary / Classes |
|---|---|---|---|---|
| **Production Full-Page OCR** | `/api/ocr/preflight`, `/api/ocr/document`, `/api/ocr/test_sample` (and Web UI `/`) | **TamilCRNN M1** (`src/models/crnn.py`) + `PageSegmenter` | `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`17,425,083 bytes`, active default; base M1 at `checkpoints/crnn/best_model.pt`, `17,421,557 bytes`) | **73** CTC tokens (`reports/tamil_ctc_char_vocab.json`, blank index `0`) |
| **Legacy Isolated-Character API** | `POST /api/predict` | `uTHCDNet` CNN (`model/model.py`) | `model/checkpoints/best_model.pt` (`161,649,013 bytes`) | **156** static glyph classes (`model/unicode_mapping.py`) |

> [!IMPORTANT]
> **TamilCRNN M1 is the locked production full-page OCR architecture** (`app/main.py` and `render.yaml` default to `checkpoints/crnn/best_model_finetuned_inference_only.pt` with enhanced segmentation and C4 preprocessing enabled; the original Epoch-21 weights remain preserved at `checkpoints/crnn/best_model.pt`). The legacy `/api/predict` path uses the separate `model/checkpoints/best_model.pt` checkpoint for single pre-cropped character classification and does **not** share weights or segmentation with M1.

---

## 2. Key Features

- **Full-Page Handwritten Tamil OCR (`POST /api/ocr/document`):** Automatically detects and extracts text lines and words from single-page document photographs (`.png`, `.jpg`, `.jpeg`, `.bmp`, up to `10 MB`).
- **Pre-Flight Quality Advisory (`POST /api/ocr/preflight`):** Non-blocking line-height check warning users on low-resolution (`< 30 px` median height) or empty captures before transcription.
- **Ruled-Paper & Boundary Artifact Tolerance (`src/ocr/page_segmentation.py`):** Otsu binarization, horizontal ruling-line suppression, border shadow/finger filtering, bounded non-overlapping vertical line crops, and adaptive gap-based word segmentation designed not to split detached Tamil *pulli* (`்`) or vowel signs.
- **Tamil Unicode Normalization & Validation (`src/ocr/full_page_ocr.py`):** Attaches orphaned leading combining marks during line assembly, repairs geminate virama edge cases, enforces canonical Unicode `NFC`, and flags structural anomalies non-destructively.
- **Interactive Browser Editing & Multi-Format Export:** Review and edit transcribed Tamil text in the web UI, copy to clipboard, or download as:
  - **TXT:** Clean UTF-8 plain text (`/api/export/txt`)
  - **DOCX:** Word document with `Nirmala UI` & OpenXML complex-script (`w:cs`) formatting (`/api/export/docx`)
  - **PDF:** Vector paginated PDF using bundled `NotoSansTamil-Regular.ttf` and `ToUnicode` CMap repair (`/api/export/pdf`)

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

Other historical and experimental datasets (uTHCD HDF5 files under `data/`, IIIT-Indic-HW-UC, synthetic line data, and U20C benchmarks) are kept strictly locally in `isolated_files/datasets/` (gitignored) and are not used by Production M1.

---

## 6. Technology Stack

- **Backend & Server:** Python 3.10 / 3.11 (Android verified on Python 3.14.10), Flask (`>=3.0.0`), Gunicorn (`>=21.2.0`)
- **Deep Learning:** PyTorch CPU (`torch>=2.0.0`, `torchvision>=0.15.0`)
- **Image & Numerical Processing:** NumPy, Pillow, SciPy (`scipy.ndimage.label`)
- **Export & Fonts:** `python-docx`, Matplotlib (`Agg` / `PdfPages`), `fonttools`, `reportlab`, bundled `NotoSansTamil-Regular.ttf`
- **Frontend:** HTML5 Jinja2 templates, Vanilla JavaScript, CSS3

---

## 7. Installation & Running Locally

```bash
# 1. Clone and fetch Git LFS model weights
git clone https://github.com/kamalakannan675/tamil-handwritten-unicode.git
cd tamil-handwritten-unicode
git lfs pull

# 2. Install Python dependencies
python -m venv venv
# Windows PowerShell: .\venv\Scripts\Activate.ps1
# Linux / macOS:      source venv/bin/activate
pip install -r requirements.txt

# 3. Start the Flask development server (defaults to 127.0.0.1:8000; override with HOST/PORT)
python app/main.py
```

Open `http://127.0.0.1:8000` in your browser, or check `GET /health` (`{"status": "ok"}`) and `GET /api/health` (`{"status": "healthy", "ocr_engine_loaded": true}`).  
Production containers launch via `Procfile` / `render.yaml` (`gunicorn.conf.py` defaults to `0.0.0.0:$PORT`, `PORT=10000`):
```bash
gunicorn app.main:app --config gunicorn.conf.py
```

### Android Mobile Development (`mobile-development` branch)
For running and developing directly on Android ARM64 (Termux / Antigravity, 6 GB RAM) without installing training-only dependencies, see [docs/ANDROID_MOBILE_SETUP.md](docs/ANDROID_MOBILE_SETUP.md) and use:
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
3. **Transcribe Document:** Clicking **Recognize Text** invokes `POST /api/ocr/document`: page binarization & rule suppression $\to$ line/word segmentation $\to$ aspect-ratio `H=64` word crop preprocessing $\to$ `TamilCRNN M1` greedy CTC decoding $\to$ Unicode `NFC` line assembly.
4. **Edit & Export:** Refine text directly in the editor and copy or download as `.txt`, `.docx`, or `.pdf`.

---

## 9. Documentation Index

Complete technical documentation is organized under `docs/`:

- [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md) — Project goals, scope, isolated-vs-full-page comparison, and tech stack
- [docs/SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) — End-to-end architecture, Mermaid diagram, segmentation, and Unicode pipeline
- [docs/MODEL_DOCUMENTATION.md](docs/MODEL_DOCUMENTATION.md) — `TamilCRNN M1` layers, vocabulary, parameter counts, SHA-256, and metrics
- [docs/DATASET_DOCUMENTATION.md](docs/DATASET_DOCUMENTATION.md) — `tamil_word_dataset.zip` structure, provenance, loading, and isolated datasets
- [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) — Request/response specifications for all Flask endpoints
- [docs/INSTALLATION_AND_USAGE.md](docs/INSTALLATION_AND_USAGE.md) — Setup, Git LFS pull, running locally, web usage, and troubleshooting
- [docs/TESTING_AND_VERIFICATION.md](docs/TESTING_AND_VERIFICATION.md) — Test suite results (`143 passed, 5 skipped`), preflight profiling, and lock checks
- [docs/PROJECT_LIMITATIONS.md](docs/PROJECT_LIMITATIONS.md) — Handwriting/segmentation limits, greedy decoding, cold-start latency, and API separation
- [docs/FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md) — Consolidated academic & engineering report with references
- [docs/PRODUCTION_M1_BACKUP.md](docs/PRODUCTION_M1_BACKUP.md) & [docs/GITHUB_PRODUCTION_M1_BACKUP_REPORT.md](docs/GITHUB_PRODUCTION_M1_BACKUP_REPORT.md) — Historical November 15 backup snapshot records

---

## 10. Testing & Verification

Previously reported verification results across all **22 active test files** (`tests/`):

- **Broad Active Suite (`pytest tests/ --ignore=tests/test_render_ocr_production.py -v`):** `133 passed, 5 skipped, 0 failed` *(includes `tests/test_augmentation.py`'s `9 passed`)*
- **Production Integration Suite (`pytest tests/test_render_ocr_production.py -v`):** `10 passed, 0 failed`
- **Combined Active Suites:** **`143 passed, 5 skipped, 0 failed`** (`133 + 10 = 143`)
- **Skipped Tests:** 4 tests in `tests/test_dataset.py` skip explicitly when isolated uTHCD HDF5 data (`data/hdf5_uTHCD_compressed.h5`) is absent; 1 test in `tests/test_crnn_dataset.py` skips unless `RUN_SLOW_ZIP_TEST=1`.

---

## 11. Repository Structure

```text
Tamil_Handwritten_Unicode_Project/
├── app/                         # Flask web app, UI templates, JS/CSS, Tamil font, TXT/DOCX/PDF exporters
├── checkpoints/crnn/            # Locked TamilCRNN M1 weights (best_model.pt, Git LFS) + CTC vocab copy
├── datasets/raw/                # Sole active M1 dataset (tamil_word_dataset.zip, gitignored)
├── docs/                        # Complete project documentation package (9 core docs + M1 backup snapshots)
├── model/                       # Legacy 156-class uTHCDNet CNN module & weights for POST /api/predict
├── notebooks/                   # Canonical Kaggle M1 training notebook (kaggle_tamil_crnn_training.ipynb)
├── outputs/                     # Active baseline experiment metrics & verification fixtures
├── reports/                     # Active runtime vocab (tamil_ctc_char_vocab.json), dataset audit & Render report
├── research/                    # Reference IEEE Access uTHCD paper PDF
├── scripts/                     # Experiment report compiler used by test_experiments.py
├── src/                         # Production CRNN architecture, page/line/word segmentation & dataset loaders
├── tests/                       # Active unit, API, export, and Android mobile integration tests
├── isolated_files/              # Archived historical experiments, scripts, unused assets & reports
├── antigravity_files/           # Project governance, lock rules, cleanup logs & verification reports
├── android_server.sh            # Android / Termux Flask lifecycle script (127.0.0.1:8000)
├── gunicorn.conf.py             # Single-worker Gunicorn settings
├── Procfile                     # WSGI process command
├── render.yaml                  # Render deployment blueprint
└── requirements.txt             # Python dependencies (PyTorch CPU index)
```

---

## 12. Summary of Limitations

- Sensitive to severe camera skew, heavy shadows, and closely spaced or tiny (`< 20 px`) handwritten lines.
- Uses greedy CTC decoding (`ctc_greedy_decode`) over a fixed `73`-token character inventory without production dictionary rescoring.
- Word crops are capped horizontally at `512 px` (`H = 64`).
- Cold CPU startup and first lazy `scipy.ndimage` preflight import add initial latency before warm sub-second preflight responses.

See [docs/PROJECT_LIMITATIONS.md](docs/PROJECT_LIMITATIONS.md) for the complete analysis.
