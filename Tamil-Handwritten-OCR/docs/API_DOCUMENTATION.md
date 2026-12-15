# API Documentation

**Flask Application Entrypoint:** `app/main.py`  
**Maximum Upload Size (`MAX_CONTENT_LENGTH`):** `10 MB` (`10 * 1024 * 1024` bytes)  
**Allowed Image Extensions:** `.png`, `.jpg`, `.jpeg`, `.bmp`  

All routes documented below were inspected directly in `app/main.py`.

---

## Endpoint Summary Table

| Route | Method | Engine / Model Used | Purpose |
|---|---|---|---|
| `/` | `GET` | `app/templates/index.html` | Serves the single-page web UI |
| `/health` | `GET` | None | Lightweight container liveness check (`{"status": "ok"}`) |
| `/api/health` | `GET` | `TamilFullPageOCR` (M1) | Initializes/reports M1 engine load status, `TamilCRNN`, `vocab_classes: 73`, & checkpoint metadata |
| `/api/ocr/preflight` | `POST` | `PageSegmenter` (M1 layout) | Advisory image resolution & line-height check |
| `/api/ocr/document` | `POST` | `TamilFullPageOCR` (M1) | Full-page handwritten Tamil OCR |
| `/api/ocr/test_sample` | `GET` | `TamilFullPageOCR` (M1) | Diagnostic synthetic `200x64` blank page OCR check |
| `/api/export/txt` | `POST` | `export_to_txt` | Download text as UTF-8 `.txt` |
| `/api/export/docx` | `POST` | `export_to_docx` | Download formatted `.docx` (`Nirmala UI`) |
| `/api/export/pdf` | `POST` | `export_to_pdf` | Download vector `.pdf` (`NotoSansTamil-Regular.ttf`) |
| `/api/predict` | `POST` | *Retired Legacy `uTHCDNet`* | Validates invalid payloads (`400`); intentionally returns HTTP `503` (`LEGACY_MODEL_REMOVED`) |

---

## 1. Web UI & Health Endpoints

### `GET /`
- **Purpose:** Renders `app/templates/index.html` for full-page Tamil OCR upload, camera capture, preview, editing, and document export.
- **Response:** `200 OK` HTML page.

### `GET /health`
- **Purpose:** Fast health probe configured for Render (`render.yaml`). Does not load PyTorch weights.
- **Response (`200 OK`):**
  ```json
  { "status": "ok" }
  ```

### `GET /api/health`
- **Purpose:** Triggers lazy initialization of `get_full_page_ocr_engine()` (`TamilCRNN M1` on CPU) and reports artifact readiness.
- **Response (`200 OK`):**
  ```json
  {
    "status": "healthy",
    "ocr_engine_loaded": true,
    "model_architecture": "TamilCRNN",
    "vocab_classes": 73,
    "checkpoint_name": "best_model_finetuned_inference_only.pt",
    "checkpoint_exists": true,
    "checkpoint_size_bytes": 17425083,
    "vocab_exists": true,
    "enhanced_segmentation": true,
    "enhanced_preprocessing": true,
    "load_error": null,
    "timestamp": "2026-12-06T04:49:45.733950"
  }
  ```
  - `status` is `"healthy"` if `ocr_engine_loaded` is `true`, otherwise `"unhealthy"`.
- **Error Response (`500`):** `{"status": "error", "error": "...", "timestamp": "..."}`.

---

## 2. Production Full-Page OCR Endpoints (`TamilCRNN M1`)

### `POST /api/ocr/preflight`
- **Engine:** Uses `engine.segmenter` (`PageSegmenter`) if `TamilFullPageOCR` is loaded, or a standalone `PageSegmenter()` otherwise. **Does not run CRNN inference.**
- **Purpose:** Estimates detected text lines and median line height to warn the user before OCR if handwriting is too low-resolution or faint.
- **Request Format (one of):**
  - `multipart/form-data`: file field `image` (`.png`, `.jpg`, `.jpeg`, `.bmp`).
  - `application/json`: `{"image": "data:image/png;base64,..."}` (or raw base64 string).
- **Success Response (`200 OK`):**
  ```json
  {
    "success": true,
    "line_count": 5,
    "line_heights": [48, 52, 50, 49, 51],
    "median_line_height": 50.0,
    "quality_status": "good",
    "warning": null,
    "can_proceed": true
  }
  ```
  - `quality_status` values: `"good"` (`>= 30 px`), `"caution_low_res"` (`20..29 px`), `"severe_low_res"` (`< 20 px`), or `"no_text_detected"`.
  - `can_proceed` is `true` for normal advisory results.
- **Error Responses:**
  - `400 Bad Request`: Empty filename, unsupported extension, missing `image` JSON key, invalid content type, invalid strict base64, or empty payload (`{"success": false, "error": "..."}`).
  - `413 Payload Too Large`: Upload exceeds `10 MB`, edge exceeds `MAX_OCR_RAW_DIMENSION` (`12,000 px`), PNG/BMP exceeds `MAX_OCR_IMAGE_PIXELS` (`25,000,000`), or raw JPEG exceeds `MAX_OCR_JPEG_RAW_PIXELS` (`100,000,000`) / fails post-draft pixel bounds (`"can_proceed": false`).
  - `415 Unsupported Media Type`: Disallowed media MIME or image content bytes (`PNG`/`JPEG`/`BMP` required; `"can_proceed": false`).
  - `200 OK` (Non-Blocking Advisory Fallback): Unreadable/corrupted image bytes inside a valid image upload return `{"success": false, "error": "Preflight analysis error: ...", "can_proceed": true}` so advisory UI failures never block OCR.

### `POST /api/ocr/document`
- **Engine:** Active `TamilFullPageOCR` (`checkpoints/crnn/best_model_finetuned_inference_only.pt` + `reports/tamil_ctc_char_vocab.json`), serialized under `_ocr_processing_lock` with thread-safe singleton initialization (`_ocr_init_lock`).
- **Purpose:** Runs memory-aware image preparation (libjpeg `Image.draft()` DCT downsampling for large 600 DPI JPEGs up to `100 MP` down into the `25 MP` decoded budget, EXIF transposition, and `LANCZOS` resize to `MAX_OCR_IMAGE_DIMENSION = 2200`), followed by page segmentation, word crop preprocessing, M1 CRNN + greedy CTC decoding, line reconstruction, and Unicode `NFC` normalization.
- **Request Format (one of):**
  - `multipart/form-data`: file field `image` (`.png`, `.jpg`, `.jpeg`, `.bmp`).
  - `application/json`: `{"image": "data:image/png;base64,..."}` (or strict raw base64 string).
- **Success Response (`200 OK`):**
  ```json
  {
    "success": true,
    "full_text": "தமிழ் ...",
    "original_text": "தமிழ் ...",
    "enhanced_text": "தமிழ் ...",
    "total_lines": 3,
    "total_words": 11,
    "image_size": [1556, 2200],
    "image_optimization": {
      "format": "JPEG",
      "original_size": [4960, 7014],
      "decoded_size": [2480, 3507],
      "prepared_size": [1556, 2200],
      "original_pixels": 34789440,
      "decoded_pixels": 8697360,
      "prepared_pixels": 3423200,
      "jpeg_draft_divisor": 2,
      "resized_for_ocr": true,
      "optimized": true
    },
    "lines": [
      {
        "line_idx": 0,
        "bbox": [120, 340, 810, 62],
        "line_text": "தமிழ் ...",
        "starts_paragraph": true,
        "paragraph_idx": 0,
        "words": [
          {
            "word_idx": 0,
            "bbox": [120, 332, 185, 78],
            "text": "தமிழ்"
          }
        ],
        "anomalies": []
      }
    ],
    "preflight": {
      "line_count": 3,
      "line_heights": [62, 58, 60],
      "median_line_height": 60.0,
      "quality_status": "good",
      "warning": null,
      "can_proceed": true
    },
    "recognized_punctuation": [],
    "punctuation_restoration": {
      "handwritten_count": 0,
      "handwritten_marks": [],
      "restored_count": 0,
      "restored_marks": []
    },
    "anomalies": []
  }
  ```
- **Error Status Codes:**
  - `400 Bad Request`: Missing `image` file/field, empty filename, unsupported extension (`.png`, `.jpg`, `.jpeg`, `.bmp` only), invalid content type, invalid strict base64 encoding/padding, corrupt/unreadable image bytes, or empty payload (`{"success": false, "error": "..."}`).
  - `413 Payload Too Large`: Request body exceeds `10 MB` (`MAX_CONTENT_LENGTH`), raw edge exceeds `MAX_OCR_RAW_DIMENSION` (`12,000 px`), PNG/BMP exceeds `MAX_OCR_IMAGE_PIXELS` (`25,000,000`), or raw JPEG exceeds `MAX_OCR_JPEG_RAW_PIXELS` (`100,000,000`).
  - `415 Unsupported Media Type`: Unsupported decoded raster format or disallowed base64 `data:` MIME type (`{"success": false, "error": "..."}`).
  - `503 Service Unavailable`: M1 OCR engine could not be initialized (`{"success": false, "error": "...", "error_code": "OCR_ENGINE_UNAVAILABLE"}`).
  - `500 Internal Server Error`: Unexpected internal OCR error with sanitized public message (no tracebacks or internal filesystem paths exposed).

### `GET /api/ocr/test_sample`
- **Access Control:** Enabled **only** when `app.debug`, `app.testing`, or `ENABLE_DIAGNOSTIC_ROUTES=1` is set; returns **`404 Not Found`** (`{"success": false, "error_code": "DIAGNOSTIC_DISABLED"}`) in production.
- **Engine:** Active `TamilFullPageOCR` (M1).
- **Purpose:** Diagnostic sanity endpoint that feeds a blank white `200x64` RGB PIL image through `engine.process_document()` and reports `elapsed_sec` alongside the document JSON fields (`200 OK`; `503` if engine unavailable; `500` on unexpected error).

---

## 3. Document Export Endpoints

All three export endpoints read `text` from a JSON object (`{"text": "..."}`) or form data (`text=...`). Non-object JSON payloads, non-string `text`, or empty/whitespace-only `text` return `400 Bad Request`; text exceeding `MAX_EXPORT_TEXT_CHARS` (`500,000` characters by default) returns `413 Payload Too Large`.

> [!NOTE]
> **Download Filename Distinction (Backend vs. Browser UI):** Direct HTTP callers receive `Content-Disposition` filenames returned by `app/main.py` (`tamil_recognized_text.txt`, `tamil_recognized_text.docx`, `tamil_recognized_text.pdf`). When triggered from the web UI (`app/static/js/app.js` `triggerExport()`), the frontend creates an `<a download=...>` element that overrides the saved browser filename to `tamil_handwritten_ocr.txt`, `tamil_handwritten_ocr.docx`, or `tamil_handwritten_ocr.pdf`.

### `POST /api/export/txt`
- **Purpose:** Exports text with `\r\n`/`\r` normalized to `\n` as UTF-8 plain text.
- **Response (`200 OK`):** Backend attachment `tamil_recognized_text.txt` (`text/plain; charset=utf-8`); browser UI saves as `tamil_handwritten_ocr.txt`.

### `POST /api/export/docx`
- **Purpose:** Exports line-by-line Tamil paragraphs styled with `Nirmala UI` (`13 pt`, `1.3` line spacing) and explicit Word OpenXML complex-script attributes (`w:cs`, `w:szCs="26"`).
- **Response (`200 OK`):** Backend attachment `tamil_recognized_text.docx` (`application/vnd.openxmlformats-officedocument.wordprocessingml.document`); browser UI saves as `tamil_handwritten_ocr.docx`.

### `POST /api/export/pdf`
- **Purpose:** Thread-safe PDF generation (`_pdf_export_lock`) using Matplotlib `FigureCanvasPdf` (`pdf.fonttype = 42`), `NotoSansTamil-Regular.ttf`, automatic pagination, and `fontTools` `ToUnicode` CMap mapping.
- **Response (`200 OK`):** Backend attachment `tamil_recognized_text.pdf` (`application/pdf`); browser UI saves as `tamil_handwritten_ocr.pdf`.

---

## 4. Retired Legacy Endpoint (`POST /api/predict`)

### `POST /api/predict`
- **Status:** **RETIRED.** The legacy 156-class `uTHCDNet` model and `model/` package were removed from this M1-only repository.
- **Behavior:** Validates malformed inputs first (`400 Bad Request` for missing/corrupt/bad-extension/bad-base64 inputs, `413` for oversized/pixel-bomb uploads, `415` for unsupported media bytes), and for valid images returns **HTTP `503 Service Unavailable`**:
  ```json
  {
    "success": false,
    "error": "Legacy uTHCDNet 156-class character classification is unavailable because the legacy model has been removed from this M1-only distribution. Use POST /api/ocr/document for active M1 full-page OCR.",
    "error_code": "LEGACY_MODEL_REMOVED"
  }
  ```
