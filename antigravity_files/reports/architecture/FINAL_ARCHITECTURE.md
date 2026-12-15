# Final System Architecture

**Date:** 2026-12-05  
**Root:** `/storage/emulated/0/Tamil-Handwritten-OCR`  
**Branch:** `mobile-development`

---

## 1. High-Level Overview

The application is a Python/Flask system hosting **two distinct, isolated OCR architectures**:

1. **Production Full-Page OCR Pipeline (`TamilCRNN` M1 + `PageSegmenter`):**
   - Routes: `GET /`, `GET /health`, `GET /api/health`, `POST /api/ocr/preflight`, `POST /api/ocr/document`, `GET /api/ocr/test_sample`
   - Exports: `POST /api/export/txt`, `POST /api/export/docx`, `POST /api/export/pdf`
2. **Legacy Isolated-Character Classification Pipeline (`uTHCDNet`):**
   - Route: `POST /api/predict` (single pre-cropped character classification into 156 static classes)

---

## 2. Production Full-Page OCR Pipeline (`src/` + `app/`)

1. **Image Ingestion (`app/main.py` -> `_decode_and_prepare_image`):**
   - Validates extension (`.png`, `.jpg`, `.jpeg`, `.bmp`) and payload (`<= 10 MB`).
   - Normalizes EXIF orientation (`ImageOps.exif_transpose`), composites RGBA/LA/transparency onto white RGB, and proportionally downscales oversized mobile camera photos above `MAX_OCR_IMAGE_DIMENSION=2200` (`LANCZOS`) to bound peak RAM on 6 GB devices.
2. **Page & Word Segmentation (`src/ocr/page_segmentation.py` -> `PageSegmenter`):**
   - Otsu adaptive binarization (`otsu_threshold`).
   - Horizontal thin & thick notebook ruling suppression (`filter_horizontal_rules`, `filter_thick_horizontal_rules`).
   - Border artifact filtering (`filter_boundary_artifacts` using `scipy.ndimage.label` with pure-NumPy BFS fallback).
   - Projection-profile line segmentation (`segment_lines`), spurious rule removal, ascender sliver reattachment, bounded non-overlapping vertical cropping (`compute_bounded_line_crop_y`), and adaptive vertical projection word segmentation (`segment_words_in_line`).
3. **Word Preprocessing (`src/ocr/full_page_ocr.py` -> `preprocess_word_crop`):**
   - C4 Gated Preprocessing: clean white-paper crops (`p75 >= 242` and `p95 >= 250`) retain `BILINEAR` dataset parity; shadowed/notebook crops use percentile stretch + Otsu background whitening + `LANCZOS` resize to `H=64`, `W` in `[16, 512]` padded to a multiple of 4.
4. **CRNN + CTC Recognition (`src/models/crnn.py`, `src/inference/ctc_decoder.py`):**
   - 4-stage CNN (`1 -> 64 -> 128 -> 256 -> 512`) -> `Linear(512, 256)` -> 2-layer BiLSTM (`hidden_size=256`) -> `Linear(512, 73)` executed under `torch.inference_mode()`.
   - Greedy CTC decoding (`blank_idx=0`) + uncalibrated character confidence (`compute_ctc_word_confidence`).
5. **Tamil Unicode Reconstruction & Validation (`src/data/vocab.py`, `src/ocr/full_page_ocr.py`):**
   - `repair_geminate_virama` repairs misplaced pulli sequences.
   - `assemble_line_words` attaches orphaned leading combining marks to preceding tokens and normalizes to canonical `NFC`.
   - `validate_tamil_unicode_sequence` reports structural anomalies non-destructively.
6. **Mobile Frontend (`app/templates/index.html`, `app/static/js/app.js`, `app/static/css/style.css`):**
   - Offline local `NotoSansTamil-Regular.ttf` `@font-face` (no external Google Fonts CDN).
   - Dual upload triggers: Gallery/Files (`#file-input`) + Rear Camera (`#camera-input`, `capture="environment"`).
   - Interactive `#tamil-editor` (`lang="ta"`), clipboard copy, and TXT/DOCX/PDF export buttons.

---

## 3. Legacy Character API (`model/` + `app/inference.py`)

- `OCRInferenceEngine` loads `uTHCDNet` (`model/model.py`, 2 conv + 3 FC layers, `13,469,724` params) and `model/checkpoints/best_model.pt` (`156` classes in `model/unicode_mapping.py`).
- Completely decoupled from `TamilCRNN` M1 and `PageSegmenter`. On Android without the 154 MiB checkpoint pulled, `/api/predict` validates input (`400`) and returns `503` when weights are absent.
