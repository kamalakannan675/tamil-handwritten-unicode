# OCR Workflow — End-to-End Image to Unicode & Export Pipeline

This document describes the exact execution flow implemented across `app/static/js/app.js`, `app/main.py`, `src/ocr/page_segmentation.py`, `src/ocr/punctuation.py`, `src/ocr/full_page_ocr.py`, `src/inference/ctc_decoder.py`, and `app/unicode_converter.py`.

![Application Workflow](../diagrams/02_application_workflow.png)

## 1. Image Upload & Pre-Flight Quality Check

1. **Client Selection (`app/static/js/app.js`):**
   - The user drops an image or clicks **Upload Image** (`#upload-btn`), opening `#file-input` (`accept="image/*,.png,.jpg,.jpeg,.bmp"`).
   - Client-side validation checks extension/MIME type (`PNG`, `JPG`, `JPEG`, `BMP`) and `10 MB` size limit. Invalid extensions immediately trigger `#error-alert` (`"Unsupported image format. Please select a PNG, JPG, JPEG, or BMP file."`).
   - Valid files show an inline preview (`#image-preview`) and file size (`#file-meta`), and enable **Recognize Text** (`#recognize-doc-btn`).
2. **Pre-Flight Advisory (`POST /api/ocr/preflight`):**
   - Fired automatically via `fetch` upon valid file selection.
   - Server decodes the image via `_decode_and_prepare_image_with_meta()` and calls `PageSegmenter.assess_image_quality(pil_img)`.
   - Reports line count, median line height, `quality_status` (`good`, `caution_low_res` for `20–29 px`, `severe_low_res` for `< 20 px`, or `no_text_detected`), and JPEG optimization summary (e.g., `4960×7014 → 1556×2200`). Warnings are non-blocking (`can_proceed: true`).

## 2. Full-Page OCR Pipeline (`POST /api/ocr/document`)

![OCR Processing Pipeline](../diagrams/03_ocr_processing_pipeline.png)

### Step A — Memory-Safe Decoding & Normalization (`app/main.py`)
1. `_extract_image_bytes()` accepts `multipart/form-data` (`image` field) or JSON strict-base64 payloads (`data:image/...;base64,...` or raw base64).
2. `_decode_and_prepare_image_with_meta()` inspects image headers before full pixel allocation:
   - Rejects non-`PNG`/`JPEG`/`BMP` content formats (`415`) and oversized headers (`413`).
   - For high-resolution JPEGs (such as `4960 x 7014` 600 DPI scans), `_compute_jpeg_draft_divisor()` chooses a libjpeg DCT divisor (`1`, `2`, `4`, or `8` — `1/2` for `4960 x 7014` -> `2480 x 3507`).
   - Applies `ImageOps.exif_transpose()`, composites transparent images onto a white RGB background, and resizes with `Image.Resampling.LANCZOS` so `max(width, height) <= 2200` (`1556 x 2200` for A4 600 DPI).

### Step B — Page, Line, and Word Segmentation (`src/ocr/page_segmentation.py`)
1. **Otsu Adaptive Binarization:** `binarize_image()` converts the page to grayscale and computes Otsu's threshold (`otsu_threshold()`), producing a binary mask (`ink = 1`, `background = 0`).
2. **Ruled-Line & Artifact Filtering:** `filter_horizontal_rules()` and `filter_thick_horizontal_rules()` suppress thin horizontal notebook rules; border shadow/finger artifacts are filtered without dropping real edge handwriting; `filter_spurious_line_bounds()` removes residual hairline strips.
3. **Line Segmentation:** Smoothed horizontal projection (`3..9 px` bounded smoothing) with valley splitting, ascender band reattachment (`reattach_adjacent_ascender_bands`), adjacent-line overhang filtering, and non-overlapping vertical crop bounds (`compute_bounded_line_crop_y`).
4. **Word Segmentation & Paragraph Detection:** Vertical projection with adaptive gap thresholding (plus short-line `eff_h` clamping and stray-speck rejection) groups connected ink into ordered word crops (`[x, y, w, h]`) and detects inter-line paragraph breaks (`starts_paragraph`, `paragraph_idx`).

### Step C — Word Crop Preprocessing, Punctuation & Neural Inference
1. **Stage A Visual Punctuation (`src/ocr/punctuation.py`):** `analyze_word_crop_punctuation()` inspects the word binary mask for isolated standalone hyphens or leading/trailing `.`, `,`, `:`, `-`, `...`, `"` while protecting Tamil *pulli* (`்`) and vowel *kombu* marks, and trims punctuation edges (`stem_x1..stem_x2`) before CRNN input.
2. **Word Normalization (`TamilFullPageOCR.preprocess_word_crop`):** Converts crop to grayscale, scales height to `64 px` while preserving aspect ratio (clamped width `16..512`, padded to multiple of `4`), normalizes background illumination (`ink = 1.0`, `background = 0.0`), and prepares tensor `(1, 1, 64, W)`.
3. **CRNN + CTC Decoding:** `TamilCRNN` outputs `(T, 1, 73)` logits; `ctc_greedy_decode()` collapses repeated indices, removes `<blank>` (`0`), decodes via `TamilCTCCharacterVocabulary`, and computes uncalibrated softmax confidence (`compute_ctc_word_confidence()`).

### Step D — Tamil Unicode Reconstruction & Punctuation Restoration
1. **Evidence-Gated Virama Guard & Geminate Repair:** `guard_consecutive_virama_with_logits()` and `repair_geminate_virama()` fix misplaced CTC virama artifacts (e.g., `திரு்குறள்` -> `திருக்குறள்`).
2. **D4c Word Re-Fusion (`refuse_adjacent_word_segments`):** Enabled by default in `app/main.py`; selectively merges over-segmented adjacent word fragments when combined CRNN confidence and orthography pass safety checks (protecting `INDEPENDENT_SHORT_WORDS`).
3. **Line & Paragraph Assembly:** `assemble_line_words()` attaches orphaned leading combining marks (`TAMIL_COMBINING_MARKS`), normalizes to `NFC`, joins paragraphs with `\n\n`, and runs `validate_tamil_unicode_sequence()` (non-destructive anomaly reporting).
4. **Stage B Contextual Punctuation (`restore_tamil_punctuation`):** Restores high-confidence missing terminal periods/question marks/clauses into `enhanced_text` while keeping `original_text` untouched in the JSON payload.

## 3. Interactive Editing & Multi-Format Export

1. The UI populates `#tamil-editor` with `enhanced_text` (or `full_text`), renders `NotoSansTamil-Regular.ttf`, and updates `#stat-lines`, `#stat-words`, and `#stat-chars` dynamically on every keystroke (`input` event).
2. Clicking **Copy Text** copies the edited text to the system clipboard; clicking **Download TXT**, **Export DOCX**, or **Export PDF** sends the current `#tamil-editor` text to `/api/export/txt`, `/api/export/docx`, or `/api/export/pdf` with `isExporting` double-click locking.
