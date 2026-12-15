# 05 — MCA Documentation Readiness Audit (`Phase E` & Technical Pipeline Verification)

**Audit Date (UTC):** 2026-12-13  
**Audited Baseline:** `main` @ `2723993750d9d7a298d55abf89c1c31c570b3af3`  
**Screenshots Folder:** `antigravity_files/final_pre_documentation_audit_20261213/screenshots/`

---

## Summary Table (`Phase E1 – E5`)

| Check ID | Description | Status | Evidence / Blocker |
|---|---|---|---|
| `E1` | Genuine application screenshots | **BLOCKED** *(PDF visual render captured)* | `screenshots/exported_pdf_page_1.png` genuinely rendered from live Flask `/api/export/pdf` output via `pypdfium2`; live browser UI screenshots (`1–6`, `10` & file-explorer shots) could not be captured headlessly (`Playwright`/`Selenium`/`Chromium`/`rish_shizuku.dex` unavailable). Marked **PENDING** manual device browser capture. |
| `E2` | System diagrams feasibility | **PASS** | Inspected `app/main.py`, `app/templates/index.html`, `app/static/js/app.js`, `src/models/crnn.py`, `src/ocr/`, `src/inference/ctc_decoder.py`, `app/unicode_converter.py`. All 5 required diagrams accurately derivable with zero invented DB/auth/cloud components. |
| `E3` | Hardware & software requirements | **PASS** | Verified from `requirements*.txt`, live Python runtime, and Android hardware measurements cleanly separated across dev, Android demo, and desktop/laptop targets. |
| `E4` | Test-case matrix preparation | **PASS** | Delivered in `07_TEST_CASE_MATRIX.md` strictly from executed live HTTP, CLI, and test-suite outputs (`BLOCKED` / `HISTORICALLY VERIFIED` preserved honestly). |
| `E5` | Source-code appendix selection | **PASS** | Curated in `08_SOURCE_CODE_APPENDIX_INVENTORY.md` (`19` essential active files totaling `6,338` lines; test suites, `experiments/`, and binary files omitted from verbatim code listings). |

---

## E1. Application Screenshot Readiness Inventory

| # | Required Screenshot Item | Current Status | Available Artifact / Action Needed |
|---|---|---|---|
| 1 | Main application page (`http://127.0.0.1:8000`) | **PENDING** (`BLOCKED` headlessly) | Open `http://127.0.0.1:8000` in Chrome after `bash android_server.sh start` |
| 2 | Image upload interface (file picker / dropzone) | **PENDING** (`BLOCKED` headlessly) | Tap **Upload Image** and capture modal/dropzone |
| 3 | Uploaded handwritten Tamil sample (with preflight status) | **PENDING** (`BLOCKED` headlessly) | Select authorized sample (`artifacts/authorized_val_crops_sample_page.jpg`) |
| 4 | OCR processing / result interface | **PENDING** (`BLOCKED` headlessly) | Tap **Recognize Text** and capture spinner / result |
| 5 | Recognized Tamil output (editor + stats pills) | **PENDING** (`BLOCKED` headlessly) | Capture right panel showing lines/words/chars pills + editor |
| 6 | Edited Tamil output | **PENDING** (`BLOCKED` headlessly) | Edit text inside `#tamil-editor` and capture live updated stats |
| 7 | TXT export evidence | **PASS (artifact)** / UI toast **PENDING** | Saved `artifacts/exported_sample.txt`; optionally screenshot viewer |
| 8 | DOCX export evidence | **PASS (artifact)** / Word app shot **PENDING** | Saved `artifacts/exported_sample.docx`; optionally open in Docs/Word |
| 9 | PDF export evidence | **PASS** (rendered visual PNG captured) | Saved `artifacts/exported_sample.pdf` + `screenshots/exported_pdf_page_1.png` |
| 10 | Invalid upload / error handling alert | **PENDING** (`BLOCKED` headlessly) | Upload `.txt` or `corrupt.jpg` in browser to capture `#error-alert` |

---

## E2. Verified Technical Description & Diagram Boundaries (`Section 9`)

Inspected directly in source files (`app/main.py`, `src/models/crnn.py`, `src/ocr/full_page_ocr.py`, `src/ocr/page_segmentation.py`, `src/ocr/punctuation.py`, `src/inference/ctc_decoder.py`, `app/unicode_converter.py`, `app/templates/index.html`, `app/static/js/app.js`):

- **Accurate System Architecture (Verified 9-Stage Flow):**
  1. **Image upload:** Flask `POST` multipart/form-data (`index.html` / `app.js`) or JSON base64 (`_extract_image_bytes` in `app/main.py`), `10 MB` upload cap.
  2. **Image preprocessing:** Pre-decompression dimension/format check, `Image.draft()` libjpeg DCT downsampling (`1/2`, `1/4`, `1/8`) for high-res JPEGs, `ImageOps.exif_transpose`, white-background alpha composite, `LANCZOS` resize (`max_dim=2200`), followed by Otsu thresholding in `PageSegmenter`.
  3. **Text-line detection:** Horizontal rule & boundary artifact filtering, smoothed horizontal projection & valley-split line segmentation (`segment_lines`), bounded inter-line crops (`compute_bounded_line_crop_y`).
  4. **Word segmentation:** Adaptive gap-threshold vertical projection word segmentation (`segment_words_in_line`), Stage A punctuation component isolation, and optional bounded Phase 8 adjacent-word refusion.
  5. **Word-level CRNN recognition (`TamilCRNN`, `src/models/crnn.py`):** Per-word crop normalized to height `H = 64` (`W` clamped `16..512`, multiple of `4`), 4-stage CNN (`1->64->128->256->512`), `Linear(512, 256)`, 2-layer Bidirectional LSTM (`hidden_size=256`), CTC linear head (`73` classes). *(Verified: this is a full-page pipeline using word-level recognition, NOT an end-to-end full-page neural OCR model.)*
  6. **CTC decoding:** `ctc_greedy_decode` (`blank_idx=0`, argmax + collapse + blank removal) and uncalibrated `compute_ctc_word_confidence`.
  7. **Tamil Unicode reconstruction:** Evidence-gated `guard_consecutive_virama_with_logits`, `repair_geminate_virama`, combining-mark attachment in `assemble_line_words`, canonical `unicodedata.normalize('NFC', ...)`, Stage B punctuation restoration (`enhanced_text` separate from `original_text`), non-destructive orthographic anomaly detection.
  8. **Editable output:** Browser `<textarea id="tamil-editor" lang="ta">` updating character/word/line counts and preserving user edits.
  9. **TXT, DOCX, and PDF export:** In-memory `BytesIO` exporters (`export_to_txt`, `export_to_docx` with `12.5pt Nirmala UI` OpenXML, `export_to_pdf` with Matplotlib A4 `NotoSansTamil-Regular.ttf` `/FontFile2` embedding & `/ToUnicode` CMap repair).
- **Mandatory Non-Existent Components Guard (Do NOT Draw in Diagrams):** There is **NO** database (SQL/NoSQL), **NO** user login/authentication module, **NO** external cloud OCR API, and **NO** persistent server-side document storage. All processing is stateless and in-memory.

---

## E3. Verified Hardware & Software Requirements Matrix

| Tier | Operating System & Hardware | Verified / Practical Software Stack |
|---|---|---|
| **1. Model Training / Cloud Verification Environment (Historical Evidence)** | Kaggle Ubuntu `24.04.5 LTS` (`x86_64`); GPU T4 (`14.56 GB` VRAM) for training / CPU 4-core (`31 GB` RAM) for full CI verification | Python `3.13.18`, `torch 2.11.0+cpu` (or CUDA for training), `numpy 2.1.3`, `matplotlib 3.10.0`, `pdfplumber 0.11.11`, `sympy 1.14.0`, `pypdfium2 5.15.2`, `python-docx 1.2.0`, `Flask 3.1.3`, `Pillow 13.0.0`, `pytest 8.4.2` |
| **2. Current Android Demonstration Environment (Live Audited)** | Redmi Note 10 Lite, Android 12 (`aarch64`), `6 GB` RAM (`MemTotal 5.71 GB`, `~1.55 GB` available pre-test), `105 GB` storage (`10 GB` free) | Antigravity / Termux Python `3.14.10`, `torch 2.15.0` CPU (`TORCH_NUM_THREADS=1`), `numpy 2.5.5`, `Pillow 13.0.0`, `scipy`, `matplotlib 3.11.2`, `Flask 3.1.3`, `python-docx 1.2.0`, `pypdfium2`, `pytest 9.2.0` *(Note: `pdfplumber` & `sympy` excluded)* |
| **3. Target Desktop / Laptop Local College Demonstration Environment (Recommended)** | Windows 10/11, Ubuntu Linux `22.04+`, or macOS (`x86_64`/`arm64`), Dual/Quad-core CPU, **`>= 4 GB` RAM (`8 GB` recommended)**, `>= 2 GB` free disk space (for Python/Torch CPU + LFS weights), modern Chromium/Firefox/Edge browser | Python `3.10–3.13`, `pip install -r requirements.txt` (`torch>=2.0.0` CPU, `numpy>=1.22.0`, `Pillow>=9.0.0`, `scipy>=1.9.0`, `matplotlib>=3.6.0`, `fonttools>=4.38.0`, `python-docx>=1.0.0`, `Flask>=3.0.0`, `gunicorn>=21.2.0`), `git-lfs` (`git lfs pull`) |
