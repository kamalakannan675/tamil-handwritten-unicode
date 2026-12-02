# System Architecture

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Authoritative Source Files Inspected:** `app/main.py`, `app/inference.py`, `app/unicode_converter.py`, `app/templates/index.html`, `app/static/js/app.js`, `src/ocr/page_segmentation.py`, `src/ocr/full_page_ocr.py`, `src/models/crnn.py`, `src/inference/ctc_decoder.py`, `src/data/vocab.py`, `model/model.py`, `gunicorn.conf.py`.

---

## 1. Architectural Separation: Production M1 vs. Legacy `/api/predict`

The Flask application hosts two distinct inference pipelines using separate checkpoints and architectures:

1. **Production Full-Page OCR Pipeline (TamilCRNN M1):**
   - Powers the main browser workflow (`/`) via `POST /api/ocr/preflight` and `POST /api/ocr/document`, as well as diagnostic `GET /api/ocr/test_sample`.
   - Instantiates `TamilFullPageOCR` (cached singleton `_full_page_ocr_engine` in `app/main.py`), loading `checkpoints/crnn/best_model.pt` and `reports/tamil_ctc_char_vocab.json` on CPU.
   - Performs full-page binarization, line/word segmentation, word-level CRNN + greedy CTC decoding, and Tamil Unicode assembly.
2. **Legacy Isolated-Character Pipeline (`uTHCDNet`):**
   - Retained exclusively on `POST /api/predict` via `OCRInferenceEngine` (`app/inference.py`).
   - Loads `model/checkpoints/best_model.pt` (`uTHCDNet` CNN) and `model/unicode_mapping.py` (156 static glyph classes).
   - Performs zero segmentation; accepts a single isolated glyph crop or HTML5 canvas payload.

---

## 2. End-to-End Architecture Diagram

```mermaid
flowchart TD
    User["User Browser (app/templates/index.html + app/static/js/app.js)"]
    User -->|"Upload PNG/JPG/BMP (max 10 MB)"| Preflight["POST /api/ocr/preflight"]
    User -->|"Click Recognize Text"| DocAPI["POST /api/ocr/document"]
    User -->|"Copy / Export Button"| ExportAPI["POST /api/export/txt, /docx, /pdf"]
    LegacyClient["Legacy API Client (Single Glyph)"] -->|"POST /api/predict"| PredictAPI["OCRInferenceEngine (app/inference.py)"]

    subgraph FlaskBackend["Flask + Gunicorn Single-Worker Runtime (app/main.py, workers=1, threads=2)"]
        Lock["_ocr_processing_lock + release_system_memory() (gc.collect + malloc_trim)"]
        Preflight --> Lock
        DocAPI --> Lock
        PredictAPI --> UTHCD["uTHCDNet (model/model.py)\nmodel/checkpoints/best_model.pt (156 classes)"]
        ExportAPI --> Exporter["app/unicode_converter.py\n(UTF-8 TXT, python-docx Nirmala UI, Matplotlib NotoSansTamil PDF)"]
    end

    Lock -->|"assess_image_quality()"| SegPreflight["PageSegmenter (src/ocr/page_segmentation.py)\nOtsu + Horizontal Rule Filter + Line Height Median"]
    Lock -->|"process_document()"| PageOCR["TamilFullPageOCR (src/ocr/full_page_ocr.py)"]

    subgraph M1Pipeline["Production M1 Full-Page Pipeline"]
        PageOCR --> Seg["1. PageSegmenter.process_page()\n- binarize_image (Otsu)\n- filter_horizontal_rules\n- filter_boundary_artifacts (scipy.ndimage.label)\n- segment_lines (projection + valleys)\n- compute_bounded_line_crop_y\n- segment_words_in_line (adaptive gaps)"]
        Seg --> WordPrep["2. preprocess_word_crop()\nGrayscale -> Ink-Density Percentile Stretch\nResize H=64, W in [16..512] mult of 4\nInvert & Normalize [0.0..1.0]"]
        WordPrep --> CRNN["3. TamilCRNN M1 (src/models/crnn.py)\ncheckpoints/crnn/best_model.pt\n4-Stage CNN -> Linear(512,256) -> 2L BiLSTM -> Linear(512,73)"]
        CRNN --> CTC["4. ctc_greedy_decode(blank_idx=0)\nreports/tamil_ctc_char_vocab.json"]
        CTC --> Post["5. Unicode Post-Processing\n- repair_geminate_virama\n- assemble_line_words (attach combining marks, NFC)\n- validate_tamil_unicode_sequence (advisory anomalies)"]
    end

    Post -->|"JSON: full_text, lines, words, preflight, anomalies"| User
    Preflight -.->|"JSON: quality_status, median_line_height, warning"| User
```

---

## 3. Component-by-Component Breakdown

### A. Frontend (`app/templates/`, `app/static/`)
- **`app/templates/index.html` & `app/static/css/style.css`:** Single-page workspace (`max-width`, drag-and-drop card, preview panel, preflight banner, editable Tamil textarea, line/word stat counters, Copy/TXT/DOCX/PDF actions).
- **`app/static/js/app.js`:**
  - Enforces client-side extension (`image/png`, `image/jpeg`, `image/jpg`, `image/bmp`) and `10 MB` size limits before previewing the image.
  - Automatically triggers non-blocking `POST /api/ocr/preflight` upon file selection to warn on `severe_low_res`, `caution_low_res`, or `no_text_detected` without blocking OCR.
  - Submits `FormData` to `POST /api/ocr/document`, displays `total_lines`, `total_words`, and `full_text` inside `#tamil-editor` for optional manual editing, and triggers blob downloads from `/api/export/{txt,docx,pdf}`.

### B. Backend Runtime & Memory Concurrency (`app/main.py`, `gunicorn.conf.py`)
- **Local & WSGI Server Configuration (`app/main.py`, `Procfile`, `render.yaml`, `gunicorn.conf.py`):** Local runs execute `python app/main.py` defaulting to `PORT=10000` (`http://localhost:10000`, overridable via `PORT`; neither `run.py` nor `wsgi.py` exists). Production containers launch `gunicorn app.main:app --config gunicorn.conf.py` with `workers = 1`, `threads = 2`, `timeout = 120`, `keepalive = 5`, and `max_requests = 0` (preventing worker respawn downtime on single-worker instances).
- **Thread Concurrency & Memory Bounds (`app/main.py`):**
  - Bounds PyTorch CPU threads (`torch.set_num_threads(1)`, `torch.set_num_interop_threads(1)`).
  - Serializes heavy OCR & preflight array operations using `_ocr_processing_lock` (`threading.Lock()`).
  - Invokes `release_system_memory()` (`gc.collect()` plus `libc.malloc_trim(0)` on Linux) in `finally:` blocks after `/api/ocr/preflight` and `/api/ocr/document`.
  - Rejects files over `10 * 1024 * 1024` bytes (`MAX_CONTENT_LENGTH`) and restricts extensions to `{'png', 'jpg', 'jpeg', 'bmp'}`.
  - Checks that `checkpoints/crnn/best_model.pt` exists and is at least `1000` bytes (guarding against un-smudged Git LFS pointer files).

### C. Page, Line, and Word Segmentation (`src/ocr/page_segmentation.py`)
`PageSegmenter` operates exclusively with NumPy, Pillow, and SciPy (`scipy.ndimage.label` imported lazily inside `_label_components`):
1. **Binarization (`otsu_threshold`, `binarize_image`):** Converts input to grayscale and applies global Otsu thresholding (with safety clamping for skewed low-variance backgrounds) to create binary foreground (`1 = ink`, `0 = background`).
2. **Horizontal Rule Suppression (`filter_horizontal_rules`):** Suppresses wide continuous horizontal ruled-paper lines while preserving genuine text ink. `detect_interline_rule_rows` additionally records rule y-coordinates so line crops do not leak across notebook rules.
3. **Boundary Artifact Removal (`filter_boundary_artifacts`):** Labels connected components on the border and removes solid border blobs (e.g., fingers/shadows touching page edges, solid blobs with `area >= 1000`, `box_w >= 30`, `box_h >= 30`, `solidity >= min_solidity`, or smooth low-Laplacian-variance edge shadows).
4. **Line Segmentation (`segment_lines`):** Computes row-wise foreground projections, detects coarse line bands (`min_line_height = 12` default), and runs a smoothed valley-splitting refinement pass to separate touching multi-line bands where a deep valley (`< 0.65 * min(p1, p2)`) separates distinct peaks.
5. **Bounded Line Cropping (`compute_bounded_line_crop_y`):** Adds vertical padding (`round(0.18 * line_h)`, capped at half the gap to neighboring lines and clamped at detected `rule_rows`), guaranteeing zero vertical overlap with adjacent lines while retaining ascenders, *pulli* dots, and descenders.
6. **Word Segmentation (`segment_words_in_line`):** Projects columns vertically (`col_thresh = max(0.0, h * 0.03)`), groups ink columns using a dynamic inter-word space gap `max(7, round(line_h * 0.18))`, and merges sub-character fragments narrower than `max(12, round(line_h * 0.22))` into adjacent words so detached Tamil *pulli* or *kombu* marks are not separated into standalone tokens. Applies horizontal crop padding `pad_x = max(3, round(line_h * 0.10))`.
7. **Quality Assessment (`assess_image_quality`):** Estimates `line_count`, `line_heights`, and `median_line_height` without word segmentation or neural inference:
   - `good`: `median_line_height >= 30.0`
   - `caution_low_res`: `20.0 <= median_line_height < 30.0`
   - `severe_low_res`: `< 20.0`
   - `no_text_detected`: foreground `< 25` pixels or zero valid lines.

### D. Word Preprocessing, M1 Inference & CTC Decoding (`src/ocr/full_page_ocr.py`, `src/models/crnn.py`, `src/inference/ctc_decoder.py`)
1. **Word Crop Preprocessing (`preprocess_word_crop`):**
   - Converts crop to `'L'` grayscale.
   - Applies ink-density-gated adaptive percentile contrast stretching: `(2, 98)` percentile stretch if `mean(arr < 128) < 0.05`, otherwise `(5, 95)` percentile stretch whenever `(p_high - p_low) > 15`.
   - Resizes proportionally to fixed height `64 px` using `Image.Resampling.BILINEAR`, clamping width to `[16, 512]` and rounding up to a multiple of `4`.
   - Inverts and normalizes intensities to `[0.0, 1.0]` via `(255.0 - arr) / 255.0` where ink approaches `1.0` and paper background approaches `0.0`.
2. **CRNN Forward Pass (`TamilCRNN`):** Maps `(1, 1, 64, W)` to logits of shape `(T, 1, 73)` where `T = W // 4`.
3. **Greedy CTC Decoding (`ctc_greedy_decode`):** Takes `argmax(dim=2)`, collapses consecutive duplicate token IDs, removes blank ID `0`, and maps remaining IDs via `TamilCTCCharacterVocabulary.decode()`.

### E. Tamil Unicode Normalization, Line Assembly & Export (`src/ocr/full_page_ocr.py`, `app/unicode_converter.py`)
1. **Word Repair & Line Assembly:** Each word runs through `repair_geminate_virama()` (`src/data/vocab.py`) and `unicodedata.normalize('NFC', ...)`. `assemble_line_words()` attaches any leading `TAMIL_COMBINING_MARKS` token directly onto the preceding token without inserting a space, joins remaining words with `' '`, and normalizes the line to `NFC`. Word re-fusion (`refuse_adjacent_word_segments`) exists as an explicit opt-in pass gated by `ENABLE_WORD_REFUSION` and is **disabled (`False`) by default** in production.
2. **Advisory Sequence Validation:** `validate_tamil_unicode_sequence()` flags `LEADING_COMBINING_MARK`, `INVALID_VOWEL_COMBINATION`, `CONSECUTIVE_VIRAMA`, and `MULTIPLE_VOWEL_SIGNS` in the JSON `anomalies` array without altering recognized text.
3. **Output Assembly:** Joins non-empty lines with `"\n"` in top-to-bottom, left-to-right reading order and embeds bounding boxes and inline `preflight` quality metadata.
4. **Document Export (`app/unicode_converter.py`):**
   - **`export_to_txt`:** Normalizes CRLF/CR to LF and encodes as UTF-8.
   - **`export_to_docx`:** Creates `python-docx` paragraphs per logical line with `1.0 in` margins, `Nirmala UI` (`13 pt`, `1.3` line spacing), and explicit Word OpenXML `w:rFonts` (`w:cs`, `w:ascii`, `w:hAnsi`) and `w:szCs="26"` complex-script attributes.
   - **`export_to_pdf`:** Synchronized via `_pdf_export_lock`, uses object-oriented Matplotlib `Figure` + `FigureCanvasAgg` (for margin-aware word wrapping) + `FigureCanvasPdf`/`PdfPages` (no `pyplot` global state), loads bundled `app/static/fonts/NotoSansTamil-Regular.ttf` (with OS font fallbacks), embeds TrueType outlines (`pdf.fonttype = 42`), and patches `CharacterTracker.subset_to_unicode` via `fontTools` (`_ensure_tamil_unicode_patch`) so copied/extracted Tamil ligatures keep valid `ToUnicode` mappings.
