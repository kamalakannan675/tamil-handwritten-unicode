# API Documentation

**Flask Application Entrypoint:** `app/main.py`  
**Maximum Upload Size (`MAX_CONTENT_LENGTH`):** `10 MB` (`10 * 1024 * 1024` bytes)  
**Allowed Image Extensions:** `.png`, `.jpg`, `.jpeg`, `.bmp`  

All routes documented below were inspected directly in `app/main.py`.

---

## Endpoint Summary Table

| Route | Method | Engine / Model Used | Purpose |
|---|---|---|---|
| `/` | `GET` | `app/templates/index.html` (`NUM_CLASSES=156` injected) | Serves the single-page web UI |
| `/health` | `GET` | None | Lightweight container liveness check (`{"status": "ok"}`) |
| `/api/health` | `GET` | `TamilFullPageOCR` (M1) + `NUM_CLASSES` | Initializes/reports M1 engine load status & checkpoint metadata |
| `/api/ocr/preflight` | `POST` | `PageSegmenter` (M1 layout) | Advisory image resolution & line-height check |
| `/api/ocr/document` | `POST` | `TamilFullPageOCR` (M1) | Full-page handwritten Tamil OCR |
| `/api/ocr/test_sample` | `GET` | `TamilFullPageOCR` (M1) | Diagnostic synthetic `200x64` blank page OCR check |
| `/api/export/txt` | `POST` | `export_to_txt` | Download text as UTF-8 `.txt` |
| `/api/export/docx` | `POST` | `export_to_docx` | Download formatted `.docx` (`Nirmala UI`) |
| `/api/export/pdf` | `POST` | `export_to_pdf` | Download vector `.pdf` (`NotoSansTamil-Regular.ttf`) |
| `/api/predict` | `POST` | `OCRInferenceEngine` (**Legacy `uTHCDNet`**) | Isolated single-character glyph classification (`156` classes) |

---

## 1. Web UI & Health Endpoints

### `GET /`
- **Purpose:** Renders `app/templates/index.html` (`num_classes=156`) for full-page Tamil OCR upload, preview, editing, and document export.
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
    "checkpoint_exists": true,
    "checkpoint_size_bytes": 17421557,
    "vocab_exists": true,
    "load_error": null,
    "num_classes": 156,
    "timestamp": "2026-12-02T12:00:00.000000"
  }
  ```
  - Note: `status` is `"healthy"` if `ocr_engine_loaded` is `true`, otherwise `"unhealthy"`.
  - **Important `num_classes` Distinction:** `num_classes: 156` in `/api/health` is imported globally from the **legacy isolated-character mapping** (`model.unicode_mapping.NUM_CLASSES`), **not** from TamilCRNN M1. **TamilCRNN M1** uses **73** CTC tokens (`reports/tamil_ctc_char_vocab.json`), which is not emitted separately in `/api/health` JSON.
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
  - `can_proceed` is always `true` (advisory only).
- **Error Responses:**
  - `400 Bad Request`: Empty filename, unsupported extension, missing `image` JSON key, invalid content type, or empty payload (`{"success": false, "error": "..."}`).
  - `413 Payload Too Large`: Upload exceeds `10 MB`.
  - Unhandled decoding/runtime exceptions inside preflight return `200 OK` with `{"success": false, "error": "Preflight analysis error: ...", "can_proceed": true}` so advisory UI failures never block OCR.

### `POST /api/ocr/document`
- **Engine:** Production `TamilFullPageOCR` (`checkpoints/crnn/best_model.pt` + `reports/tamil_ctc_char_vocab.json`), serialized under `_ocr_processing_lock`.
- **Purpose:** Runs end-to-end page segmentation, word crop preprocessing, M1 CRNN + greedy CTC decoding, line reconstruction, and Unicode `NFC` normalization.
- **Request Format (one of):**
  - `multipart/form-data`: file field `image` (`.png`, `.jpg`, `.jpeg`, `.bmp`).
  - `application/json`: `{"image": "data:image/png;base64,..."}` (or raw base64 string).
- **Success Response (`200 OK`):**
  ```json
  {
    "success": true,
    "full_text": "தமிழ் ...",
    "total_lines": 3,
    "total_words": 11,
    "image_size": [1170, 2532],
    "lines": [
      {
        "line_idx": 0,
        "bbox": [120, 340, 810, 62],
        "line_text": "தமிழ் ...",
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
    "anomalies": []
  }
  ```
- **Error & Response Behavior Breakdown:**
  - **Successful OCR (`200 OK`):** JSON payload above with `"success": true`.
  - **HTTP Client / Input Validation Errors (`400` / `413`):**
    - `400 Bad Request`: Missing `image` file/field, empty filename, unsupported extension (`.png`, `.jpg`, `.jpeg`, `.bmp` only), invalid content type, or empty payload (`{"success": false, "error": "..."}`).
    - `413 Payload Too Large`: Request body exceeds `10 MB` (`MAX_CONTENT_LENGTH`).
  - **Application-Level OCR Errors (`200 OK`):**
    - If `get_full_page_ocr_engine()` returns `None` (`_full_page_ocr_engine` unavailable), returns `200 OK` with `{"success": false, "error": "Full-Page OCR engine could not be initialized: ..."}`.
    - If image decoding (`Image.open`) or `engine.process_document()` raises an unexpected exception (`except BaseException as e`), returns `200 OK` with `{"success": false, "error": "Document OCR processing error: ...", "traceback": "..."}`.
  - *(Security Note: Returning internal `traceback` strings in production HTTP `200` error payloads on `/api/ocr/document` and `/api/ocr/test_sample` can disclose internal file paths and implementation details; this behavior should be reviewed in a separate security task and has **not** been modified in this documentation task.)*

### `GET /api/ocr/test_sample`
- **Engine:** Production `TamilFullPageOCR` (M1).
- **Purpose:** Diagnostic sanity endpoint that feeds a blank white `200x64` RGB PIL image through `engine.process_document()` and reports `elapsed_sec` alongside the document JSON fields (`200 OK`). Unhandled exceptions likewise return `200 OK` with `{"success": false, "error": "...", "traceback": "..."}`.

---

## 3. Document Export Endpoints

All three export endpoints read `text` from JSON (`{"text": "..."}`) or form data (`text=...`). If `text` is missing or empty, they return `400 Bad Request` (`{"error": "No text provided for export"}`).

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

## 4. Legacy Isolated-Character Endpoint (`uTHCDNet`)

### `POST /api/predict`
- **Engine:** Legacy `OCRInferenceEngine` (`app/inference.py`), loading `model/checkpoints/best_model.pt` (`uTHCDNet` CNN, `156` classes). **Does not use `TamilCRNN M1` or `PageSegmenter`.**
- **Purpose:** Classifies a single handwritten glyph image (or base64 canvas drawing) into top-1 and top-3 Tamil Unicode characters.
- **Request Format (one of):**
  - `multipart/form-data`: file field `image` (`.png`, `.jpg`, `.jpeg`, `.bmp`).
  - `application/json`: `{"image": "data:image/png;base64,..."}`.
- **Success Response (`200 OK`):**
  ```json
  {
    "success": true,
    "prediction": {
      "class_id": 15,
      "unicode": "க",
      "codepoints": "U+0B95",
      "confidence": 0.965,
      "confidence_percent": 96.5
    },
    "top3": [
      {
        "class_id": 15,
        "unicode": "க",
        "codepoints": "U+0B95",
        "confidence": 0.965,
        "confidence_percent": 96.5,
        "rank": 1
      }
    ]
  }
  ```
- **Error Responses:**
  - `400 Bad Request`: Empty/unsupported/corrupted image, invalid base64, or unsupported content type (`{"success": false, "error": "..."}`).
  - `413 Payload Too Large`: Upload exceeds `10 MB`.
  - `500 Internal Server Error`: Legacy model unavailable or unexpected inference failure (`{"success": false, "error": "..."}`).
