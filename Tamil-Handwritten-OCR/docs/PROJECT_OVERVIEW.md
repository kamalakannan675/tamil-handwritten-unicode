# Project Overview — Tamil Handwritten Character Recognition and Unicode Conversion System

**Project Title:** Tamil Handwritten Character Recognition and Unicode Conversion System *(Tamil Handwritten Unicode OCR)*  
**Production Model:** TamilCRNN M1 (`checkpoints/crnn/best_model.pt`)  
**Repository:** [https://github.com/kamalakannan675/tamil-handwritten-unicode.git](https://github.com/kamalakannan675/tamil-handwritten-unicode.git)  
**Live Deployment:** [https://tamil-handwritten-unicode.onrender.com](https://tamil-handwritten-unicode.onrender.com)  
**Final Project Status:** Production M1 Locked, Repository Cleaned & Verified  

---

## 1. Abstract

This project provides an end-to-end web application and machine learning pipeline for recognizing offline handwritten Tamil text and converting it into standards-compliant, editable Tamil Unicode (`UTF-8`, normalized to Unicode `NFC`). Starting from an initial isolated-character classifier (`uTHCDNet`) grounded in the IEEE Access uTHCD benchmark, the system was extended with a sequence-to-sequence Convolutional Recurrent Neural Network (**TamilCRNN M1**) trained with Connectionist Temporal Classification (`CTCLoss`) on 75,736 handwritten Tamil word images, paired with a zero-OpenCV page/line/word layout segmenter (`PageSegmenter`) and multi-format document export (TXT, DOCX, PDF). The authoritative production full-page OCR path (`TamilCRNN M1`) is locked and preserved in the repository alongside comprehensive verification tests and Render deployment configuration.

---

## 2. Problem Statement

Vast collections of handwritten Tamil notes, classroom records, forms, and personal manuscripts remain undigitized. Unlike printed OCR, handwritten Tamil presents several distinct computer vision and encoding challenges:
- **Large compound script inventory:** Modern Tamil combines 12 vowels, 18 base consonants, *Ayudha Ezhuthu* (`ஃ`), *virama* / *pulli* (`்`), Grantha ligatures (`ஜ`, `ஷ`, `ஸ`, `ஹ`, `க்ஷ`, `ஸ்ரீ`), and dependent vowel signs (*uyirmei* diacritics, including pre-base and two-part vowel signs such as `ெ`, `ே`, `ை`, `ொ`, `ோ`, `ௌ`).
- **Stroke variability and intra-word pen lifts:** Natural handwriting exhibits slanted glyphs, touching adjacent characters or lines, faint *pulli* dots, and small pen-lift gaps inside words between consonants and detached vowel components (such as *kombu* or *kaal*).
- **Resource-constrained deployment:** Local academic development machines (e.g., Intel Pentium CPU, 4 GB RAM) and free-tier cloud web containers require bounded memory usage, single-worker CPU execution, and deterministic cleanup of intermediate arrays.

---

## 3. Motivation

Automating handwritten Tamil transcription lowers manual data-entry effort for students, educators, researchers, and digitization initiatives while ensuring that extracted text uses standard Tamil Unicode rather than legacy proprietary font encodings. Building the full pipeline in open-source Python/PyTorch with interactive editing and clean document export makes practical Tamil OCR accessible both locally and via a browser.

---

## 4. Historical System (Retired Isolated Character Recognition)

The first phase of the project implemented an isolated-character classifier (`uTHCDNet`, historically in `model/model.py`) inspired by the uTHCD benchmark (*IEEE Access*, 2021):
- Recognized a **single pre-cropped handwritten Tamil glyph** normalized into a `64 x 64` grayscale tensor across **156 fixed classes**.
- Has since been **removed** from this M1-only repository (`app/inference.py`, `model/`, and its `154 MB` checkpoint were deleted during final M1 cleanup); `POST /api/predict` validates input cleanly (`400`/`413`/`415`) and returns HTTP `503` (`LEGACY_MODEL_REMOVED`).

### Limitations of the Isolated-Character Approach
1. **Single-glyph constraint:** The isolated classifier expected exactly one handwritten character per input image and could not process multi-word lines or full-page documents.
2. **No layout analysis:** It provided no binarization cleanup, horizontal rule suppression, line segmentation, or word segmentation.
3. **Fixed class taxonomy:** Any symbol outside the 156 fixed classes—or any unsegmented word crop—could not be transcribed sequentially.

---

## 5. Active Production System (Full-Page TamilCRNN M1 Pipeline)

To move from single-character classification to practical handwritten document transcription, the production OCR system decouples **layout segmentation** from **sequence recognition**:
1. **Page & Layout Segmentation (`src/ocr/page_segmentation.py`):** Binarizes uploaded document photos using Otsu thresholding, suppresses ruled-paper horizontal lines, filters scanner/finger boundary artifacts, segments text lines via horizontal projection + valley refinement, computes bounded non-overlapping vertical crops, and segments words via height-adaptive horizontal gap thresholds that avoid splitting detached Tamil combining marks.
2. **Sequence Recognition (`src/models/crnn.py` + `checkpoints/crnn/best_model_finetuned_inference_only.pt`):** Each segmented word crop is scaled proportionally to height `64 px` (`width` clamped to `[16, 512]`, aligned to a multiple of `4`), contrast-normalized, and decoded character-by-character by **TamilCRNN M1** (4-stage CNN + `Linear(512, 256)` projection + 2-layer BiLSTM with `dropout=0.2` + CTC head over 73 character/blank tokens; **M1 operates at the word-crop level after layout segmentation, not end-to-end on unsegmented pages**). Base Epoch-21 weights remain archived at `checkpoints/crnn/best_model.pt`.
3. **Tamil Unicode Post-Processing (`src/ocr/full_page_ocr.py`):** Repairs geminate virama edge cases (`repair_geminate_virama`), prevents leading combining marks from creating orphaned spaces during line assembly (`assemble_line_words`), normalizes output to canonical Unicode `NFC`, and performs non-destructive orthographic anomaly inspection (`validate_tamil_unicode_sequence`).
4. **Interactive Web Application & Document Export (`app/main.py`, `app/unicode_converter.py`):** Users upload full-page photographs via browser drag-and-drop, receive a non-blocking preflight resolution advisory, run OCR, edit the resulting Tamil Unicode text inline, copy to clipboard, or export to UTF-8 `.txt`, `.docx` (`Nirmala UI` OpenXML complex-script metadata), and `.pdf` (bundled `NotoSansTamil-Regular.ttf` with HarfBuzz shaping and `ToUnicode` CMap repair).

### Retired Isolated-Character Path vs. Active Full-Page Handwritten Tamil OCR

| Aspect | Retired Path (`/api/predict`) | Production Full-Page M1 Path (`/api/ocr/document`) |
|---|---|---|
| **Model Architecture** | `uTHCDNet` CNN (Removed) | `TamilCRNN M1` CNN + BiLSTM + CTC (`src/models/crnn.py`, 4.35M params) |
| **Checkpoint** | Removed (`154 MB` legacy model deleted) | `checkpoints/crnn/best_model_finetuned_inference_only.pt` (base: `best_model.pt`) |
| **Output Space** | Historically 156 fixed isolated classes | Variable-length Tamil Unicode word sequences (73 CTC tokens) |
| **Input Expected** | N/A (`400`/`413`/`415` validation, then `503`) | Multi-line handwritten page/document image (`.png`, `.jpg`, `.jpeg`, `.bmp`) |
| **Layout Analysis** | None | Otsu binarization, rule removal, line & word segmentation |
| **Status in Web UI** | Retired (`503 LEGACY_MODEL_REMOVED`) | Primary web interface workflow (`/` -> `/api/ocr/preflight` & `/api/ocr/document`) |

---

## 6. Project Objectives

1. Lock and preserve the active **TamilCRNN M1** checkpoint (`checkpoints/crnn/best_model_finetuned_inference_only.pt`, plus base `checkpoints/crnn/best_model.pt`) without alteration.
2. Provide reliable full-page handwritten Tamil document OCR in an interactive Flask web application suitable for commodity CPU servers and Android ARM64 devices.
3. Maintain Tamil Unicode fidelity across recognition, interactive editing, and TXT/DOCX/PDF exports.
4. Keep the repository focused exclusively on M1 inference, training/dataset utilities (`src/`), runtime dependencies (`requirements.txt`), and active regression tests (`tests/`).
5. Maintain transparent, reproducible engineering documentation and verified automated test coverage.

---

## 7. Scope & Capabilities

### Implemented Capabilities
- Single-page handwritten Tamil document upload (`.png`, `.jpg`, `.jpeg`, `.bmp`, max `10 MB`) via web UI or REST API (`POST /api/ocr/document`).
- Non-blocking preflight image quality / median line-height advisory (`POST /api/ocr/preflight`).
- Multi-line segmentation, word bounding boxes, structured line/word JSON output, and full-text assembly (`TamilFullPageOCR`).
- Interactive browser editing, one-click clipboard copy, and `.txt`, `.docx`, `.pdf` downloads.
- Retired single-character endpoint (`POST /api/predict`): returns `400` on malformed input and intentional `503` (`LEGACY_MODEL_REMOVED`) because the legacy 154 MB `uTHCDNet` model was removed.

### Explicit Boundaries (Not Implemented in Production)
- Multi-page PDF input ingestion for OCR is **not** implemented (input is single image upload).
- Beam-search CTC decoding and external language-model rescoring are **not** active in production (greedy CTC decoding is used).
- Word re-fusion (`ENABLE_WORD_REFUSION`) is disabled by default (`False`) in production.

---

## 8. Intended Users

- Students, educators, and academic reviewers evaluating handwritten Tamil digitization deliverables.
- Researchers and developers working on Indic script OCR, Tamil Unicode normalization, and lightweight CPU / Android ARM64 inference pipelines.
- General users needing quick digitization of clear handwritten Tamil notes into editable Unicode text or formatted documents.

---

## 9. Technology Stack

| Layer | Technologies Verified in `requirements*.txt` & Source |
|---|---|
| **Backend Web Framework** | Python 3.10+ (Android verified on Python 3.14.10), Flask (`>=3.0.0`), Gunicorn (`>=21.2.0`), Werkzeug |
| **Deep Learning & CTC** | PyTorch (`torch>=2.0.0`, CPU execution with `torch.set_num_threads(1)`), `requirements-training.txt` (`torchvision`, `sympy`, `scikit-learn`, `h5py`) optional for training |
| **Image & Array Processing** | NumPy (`>=1.22.0`), Pillow (`>=9.0.0`), SciPy (`>=1.9.0`, `scipy.ndimage.label`) |
| **Document Export & Fonts** | `python-docx` (`>=1.0.0`), Matplotlib (`>=3.6.0`, `Agg`/`PdfPages`), `fonttools` (`>=4.38.0`), bundled `NotoSansTamil-Regular.ttf` |
| **Frontend** | Semantic HTML5 templates (`Jinja2`), Vanilla JavaScript (`app/static/js/app.js`), custom CSS (`app/static/css/style.css`) |
| **Deployment & VCS** | Render (`render.yaml`, `Procfile`, `gunicorn.conf.py`), Android local (`android_server.sh`), Git & Git LFS (`*.pt`) |

---

## 10. Active M1 Model & Project Status

- **Authoritative Active Model:** `TamilCRNN M1` (`src/models/crnn.py`)
- **Active Default Checkpoint:** `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`17,425,083 bytes`, SHA-256: `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`); base M1 preserved at `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`).
- **CTC Vocabulary:** `reports/tamil_ctc_char_vocab.json` & `checkpoints/crnn/tamil_ctc_char_vocab.json` (`73` classes, blank index `0`).
- **Active Training Dataset (External, Gitignored):** `datasets/raw/tamil_word_dataset.zip` (excluded from GitHub clones and not required for runtime OCR inference).
- **Cleanup Status:** All legacy `uTHCDNet` code/checkpoints and historical `isolated_files/` artifacts have been removed from the repository tree, leaving a clean M1-only distribution.
