# System Architecture

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Authoritative Source Files Inspected:** `app/main.py`, `app/unicode_converter.py`, `app/templates/index.html`, `app/static/js/app.js`, `src/ocr/page_segmentation.py`, `src/ocr/full_page_ocr.py`, `src/models/crnn.py`, `src/inference/ctc_decoder.py`, `src/data/vocab.py`, `gunicorn.conf.py`, `android_server.sh`.

---

## 1. Active Architecture: M1 Full-Page Pipeline & Retired Legacy Route

The Flask application serves **TamilCRNN M1** (`73`-class CTC recognizer) as the sole OCR engine:

1. **Active Full-Page OCR Pipeline (`TamilCRNN M1`):**
   - Powers the main browser workflow (`/`) via `POST /api/ocr/preflight` and `POST /api/ocr/document`, plus restricted diagnostic `GET /api/ocr/test_sample` (enabled only in debug/testing or `ENABLE_DIAGNOSTIC_ROUTES=1`).
   - Instantiates `TamilFullPageOCR` lazily behind double-checked `_ocr_init_lock`, loading `checkpoints/crnn/best_model_finetuned_inference_only.pt` and `reports/tamil_ctc_char_vocab.json` on CPU (with base M1 weights preserved at `checkpoints/crnn/best_model.pt` for M1 tests).
   - Performs full-page binarization, line/word segmentation, word-level CRNN + greedy CTC decoding, and Tamil Unicode assembly.
2. **Retired Legacy Route (`POST /api/predict`):**
   - The legacy 156-class `uTHCDNet` CNN (`model/checkpoints/best_model.pt`, `app/inference.py`) has been removed from the M1-only repository. `POST /api/predict` validates input images cleanly (`400`/`413`/`415`) and returns HTTP `503` (`LEGACY_MODEL_REMOVED`).

---

## 2. End-to-End Architecture Diagram

```mermaid
flowchart TD
    User["User Browser / Mobile (app/templates/index.html + app/static/js/app.js)"]
    User -->|"Upload PNG/JPG/BMP (max 10 MB)"| Preflight["POST /api/ocr/preflight"]
    User -->|"Click Recognize Text"| DocAPI["POST /api/ocr/document"]
    User -->|"Copy / Export Button"| ExportAPI["POST /api/export/txt, /docx, /pdf"]
    LegacyClient["Legacy Caller"] -->|"POST /api/predict"| RetiredAPI["Validate Input -> 503 LEGACY_MODEL_REMOVED"]

    subgraph FlaskBackend["Flask / Gunicorn Single-Worker Runtime (app/main.py, workers=1, threads=2)"]
        Lock["_ocr_init_lock + _ocr_processing_lock + release_system_memory()"]
        Preflight --> Lock
        DocAPI --> Lock
        ExportAPI --> Exporter["app/unicode_converter.py\n(UTF-8 TXT, python-docx Nirmala UI, Matplotlib NotoSansTamil PDF)"]
    end

    Lock -->|"assess_image_quality()"| SegPreflight["PageSegmenter (src/ocr/page_segmentation.py)\nOtsu + Horizontal Rule Filter + Line Height Median"]
    Lock -->|"process_document()"| PageOCR["TamilFullPageOCR (src/ocr/full_page_ocr.py)"]

    subgraph M1Pipeline["Active M1 Full-Page Pipeline"]
        PageOCR --> Seg["1. PageSegmenter.process_page()\n- binarize_image (Otsu)\n- filter_horizontal_rules\n- filter_boundary_artifacts (scipy.ndimage.label)\n- segment_lines (projection + valleys)\n- compute_bounded_line_crop_y\n- segment_words_in_line (adaptive gaps)"]
        Seg --> WordPrep["2. preprocess_word_crop()\nGrayscale -> Ink-Density Percentile Stretch\nResize H=64, W in [16..512] mult of 4\nInvert & Normalize [0.0..1.0]"]
        WordPrep --> CRNN["3. TamilCRNN M1 (src/models/crnn.py)\ncheckpoints/crnn/best_model_finetuned_inference_only.pt\n4-Stage CNN -> Linear(512,256) -> 2L BiLSTM -> Linear(512,73)"]
        CRNN --> CTC["4. ctc_greedy_decode(blank_idx=0)\nreports/tamil_ctc_char_vocab.json"]
        CTC --> Post["5. Unicode Post-Processing\n- repair_geminate_virama\n- assemble_line_words (attach combining marks, NFC)\n- validate_tamil_unicode_sequence (advisory anomalies)"]
    end

    Post -->|"JSON: full_text, lines, words, preflight, anomalies"| User
    Preflight -.->|"JSON: quality_status, median_line_height, warning"| User
```

---

## 3. Component-by-Component Breakdown

### A. Frontend (`app/templates/`, `app/static/`)
- **`app/templates/index.html` & `app/static/css/style.css`:** Single-page mobile-friendly workspace with one unified **Upload Image** control (`<input type="file" accept="image/*,.png,.jpg,.jpeg,.bmp">`, switching to **Replace Image** after selection), preview/replace/remove controls, `#preflight-alert` banner, single editable `#tamil-editor` under **Recognized Text**, line/word/character stat counters, Copy/TXT/DOCX/PDF actions, and offline bundled `NotoSansTamil-Regular.ttf`.
- **`app/static/js/app.js`:**
  - Enforces client-side extension/MIME (`PNG`, `JPG`, `JPEG`, `BMP`) and `10 MB` size limits before previewing and safely replacing selected images (retaining the active image if replacement selection is cancelled).
  - Automatically triggers non-blocking `POST /api/ocr/preflight` upon file selection to display verified scan optimization stats, surface `413`/`415` rejections cleanly, or warn on low-resolution/empty captures.
  - Submits `FormData` to `POST /api/ocr/document`, renders `data.enhanced_text` directly inside `#tamil-editor`, updates counters dynamically on edits, and exports `#tamil-editor.value` consistently via `/api/export/{txt,docx,pdf}`.

### B. Backend Runtime, Security & Concurrency (`app/main.py`, `gunicorn.conf.py`, `android_server.sh`)
- **Local, Android & WSGI Server Configuration:** Local Flask runs (`python app/main.py` and `bash android_server.sh start`) default to `127.0.0.1:8000` (overridable via `HOST` / `PORT`). Production containers launch `gunicorn app.main:app --config gunicorn.conf.py` (`0.0.0.0:$PORT`, `PORT` defaults to `10000`, `workers = 1`, `threads = 2`, `timeout = 120`, `keepalive = 5`, `max_requests = 0`).
- **Thread Concurrency & Memory Bounds (`app/main.py`):**
  - Bounds PyTorch CPU threads (`torch.set_num_threads(1)`, `torch.set_num_interop_threads(1)`).
  - Serializes lazy M1 initialization with `_ocr_init_lock` (and failure cooldown on `/api/health`) and serializes heavy OCR & preflight array operations using `_ocr_processing_lock`.
  - Invokes `release_system_memory()` (`gc.collect()` plus `libc.malloc_trim(0)` on Linux/Android) in `finally:` blocks after image/OCR routes.
  - Validates upload size (`MAX_CONTENT_LENGTH`, default `10 MB`), strict base64 payloads (`validate=True`), decoded raster format (`PNG`/`JPEG`/`BMP`), and raw image dimensions **before** full pixel decompression (`raw_img.load()`):
    - **600 DPI / High-Res JPEGs:** JPEGs up to `MAX_OCR_JPEG_RAW_PIXELS` (`100,000,000` raw pixels, edge `<= 12,000 px`) use libjpeg decoder-level `Image.draft()` DCT downsampling (`1/2`, `1/4`, or `1/8`, e.g., `4960x7014` `34.79 MP` -> `2480x3507` `8.70 MP`) so the decoded raster fits safely inside `MAX_OCR_IMAGE_PIXELS` (`25,000,000` pixels) before `raw_img.load()`.
    - **PNG & BMP:** Do not support DCT decoder downsampling and remain strictly capped at `MAX_OCR_IMAGE_PIXELS` (`25,000,000` pixels) and `MAX_OCR_RAW_DIMENSION` (`12,000 px`) prior to decompression.
    - **Baseline OCR Edge (`2,200 px`):** After EXIF transposition and alpha compositing, images larger than `MAX_OCR_IMAGE_DIMENSION` (`2200 px`, configurable via env) are resized with `LANCZOS`. Comparative Android tests on 600 DPI Tamil scans confirmed `draft(1/2) -> 2200 px` cuts decode time and Python peak memory while avoiding over-segmentation noise seen at `12 MP`–`20 MP`.
  - Liveness probe `/health` returns `200 {"status": "ok"}` without initializing PyTorch; readiness probe `/api/health` returns `200` when ready or `503` when unavailable; diagnostic `/api/ocr/test_sample` is gated to debug/testing/`ENABLE_DIAGNOSTIC_ROUTES=1`.

### C. Page, Line, and Word Segmentation (`src/ocr/page_segmentation.py`)
`PageSegmenter` operates exclusively with NumPy, Pillow, and SciPy (`scipy.ndimage.label` imported lazily inside `_label_components`):
1. **Binarization (`otsu_threshold`, `binarize_image`):** Converts input to grayscale and applies global Otsu thresholding to create binary foreground (`1 = ink`, `0 = background`).
2. **Horizontal Rule Suppression (`filter_horizontal_rules`, `filter_thick_horizontal_rules`):** Suppresses horizontal notebook ruled lines while preserving text ink. `detect_interline_rule_rows` additionally records rule y-coordinates in inter-line gaps.
3. **Boundary Artifact Removal (`filter_boundary_artifacts`):** Labels connected components on the border and removes solid border blobs or smooth edge shadows while preserving thin Tamil strokes.
4. **Line Segmentation (`segment_lines`):** Computes row-wise foreground projections (`blank_thresh = max(1.0, max_val * 0.015)`) and refines touching-line bands using a bounded `3..9 px` smoothing window (`min(9, ...)` so `2200 px` pages never wash out `20-35 px` valleys).
5. **Bounded Line Cropping (`compute_bounded_line_crop_y`):** Adds vertical padding (`round(0.18 * line_h)`, capped at half the gap to neighboring lines and clamped at detected `rule_rows`), guaranteeing zero vertical overlap across adjacent line crops.
6. **Word Segmentation (`segment_words_in_line`):** Projects columns vertically, groups ink columns using adaptive height-scaled inter-word gap thresholds, merges nearby detached Tamil marks without stretching isolated stray edge smudges across wide blank paper, and annotates `starts_paragraph` / `paragraph_idx` via `_annotate_paragraph_boundaries()`.
7. **Quality Assessment (`assess_image_quality`):** Estimates `line_count`, `line_heights`, and `median_line_height` without word segmentation or neural inference (`good`, `caution_low_res`, `severe_low_res`, `no_text_detected`).

### D. Word Preprocessing, M1 Inference, Punctuation & CTC Decoding (`src/ocr/full_page_ocr.py`, `src/ocr/punctuation.py`, `src/models/crnn.py`, `src/inference/ctc_decoder.py`)
1. **Stage-A Visual Handwritten Punctuation (`analyze_word_crop_punctuation`):** Because M1's locked 73-class CTC vocabulary covers `-` and Tamil letters/numerals without `.`, `,`, `:`, `?`, `!`, or `"`, geometric CC inspection detects unambiguous standalone hyphens (`-`) and isolated edge punctuation (`:`, `...`, `.`, `,`, paired `"`) while protecting Tamil *pulli* dots and *kombu* marks, trimming clean stems prior to CRNN inference.
2. **Word Crop Preprocessing (`preprocess_word_crop`):** Grayscale -> ink-density-gated adaptive percentile contrast stretch -> aspect-preserving resize to `H=64`, `W in [16, 512]` (multiple of `4`) -> invert/normalize `[0.0, 1.0]`.
3. **CRNN Forward Pass & Greedy CTC Decoding (`TamilCRNN`, `ctc_greedy_decode`):** Maps `(1, 1, 64, W)` to `(T, 1, 73)`, decodes with `blank_idx=0`, repairs geminate viramas, attaches Stage-A marks, and normalizes to `NFC`.
4. **Stage-B Optional Contextual Restoration (`restore_tamil_punctuation`):** Applies Tamil finite-predicate, question-suffix, and quote-introducer rules to build `enhanced_text` cleanly separate from `original_text`.

### E. Paragraph Assembly & Document Export (`src/ocr/full_page_ocr.py`, `app/unicode_converter.py`)
1. **Paragraph & Line Assembly:** Preserves logical line breaks (`\n`) inside paragraphs and joins paragraph boundaries (`starts_paragraph=True`) with `\n\n` across `original_text` and `enhanced_text`, while running non-destructive `validate_tamil_unicode_sequence()`.
2. **Document Export (`app/unicode_converter.py`):**
   - **Shared Normalization (`_prepare_export_paragraphs`):** Normalizes `NFC` and line endings, collapses repeated internal spaces safely without splitting Tamil graphemes or punctuation, and groups lines into logical paragraphs.
   - **`export_to_txt`:** UTF-8 NFC plain text.
   - **`export_to_docx`:** Paragraph-aware Word layout (`Nirmala UI` + OpenXML `w:cs`/`w:eastAsia`/`w:szCs`), `1.0 in` margins, `Pt(2)` intra-paragraph spacing, `Pt(10)` paragraph-end spacing.
   - **`export_to_pdf`:** Thread-safe (`_pdf_export_lock`) object-oriented Matplotlib vector rendering (`NotoSansTamil-Regular.ttf`, `pdf.fonttype = 42`, `ToUnicode` CMap repair), height-accurate multi-page pagination skipping leading blank spacers at page tops.
