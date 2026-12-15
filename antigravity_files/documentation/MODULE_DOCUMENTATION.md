# Module Documentation — Tamil Handwritten OCR Codebase

This module reference reflects the verified active codebase inside `D:/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/`.

## 1. Web Application & Export Package (`app/`)

| Module | Lines | Primary Responsibilities |
|---|---:|---|
| `app/__init__.py` | 1 | Package marker for `app`. |
| `app/main.py` | 934 | Flask application setup, environment variable parsers (`_parse_int_env`, `_parse_float_env`, `_resolve_bool_env`), security/no-store headers (`_apply_no_store_cache_headers`), memory-aware JPEG DCT decoder (`_decode_and_prepare_image_with_meta`), thread-safe lazy `TamilFullPageOCR` singleton (`get_full_page_ocr_engine`), REST endpoints (`/`, `/health`, `/api/health`, `/api/ocr/preflight`, `/api/ocr/document`, `/api/ocr/test_sample`, `/api/export/*`, retired `/api/predict`), and HTTP error handlers (`400`, `404`, `405`, `413`, `415`, `500`). |
| `app/unicode_converter.py` | 556 | XML control-character sanitizer (`sanitize_export_text`), paragraph preparation (`_prepare_export_paragraphs`), UTF-8 NFC text exporter (`export_to_txt`), A4 `python-docx` exporter with `Nirmala UI` and `w:cs` complex-script XML attributes (`export_to_docx`), A4 vector PDF exporter using Matplotlib + `NotoSansTamil-Regular.ttf` (`export_to_pdf`), `StyleFlags` high-bit compatibility guard (`_pdf_style_flags_compat`), OpenType `ToUnicode` CMap repair (`_ensure_tamil_unicode_patch`), and visual-to-logical helper (`reorder_tamil_visual_to_logical`). |
| `app/templates/index.html` | 124 | Responsive two-panel HTML5/Jinja2 UI (`Upload Section` with dropzone/preview/preflight/error alerts, and `Recognition Results` with stats pills, `#tamil-editor` `lang="ta"`, and Copy/TXT/DOCX/PDF buttons). |
| `app/static/js/app.js` | 518 | Frontend controller: drag-and-drop & file picker handling, client extension/size guards (`10 MB`), AbortController cancellation for preflight/OCR requests, live editor line/word/char counter updates, clipboard copy, and `isExporting` guarded blob downloads. |
| `app/static/css/style.css` | — | Light-mode responsive CSS layout, `@font-face` registration for bundled `NotoSansTamil-Regular.ttf`, alert/spinner/button styling, and `.panel { min-width: 0; }` overflow fix. |

## 2. Core OCR, Model & Data Package (`src/`)

| Module | Lines | Primary Responsibilities |
|---|---:|---|
| `src/models/crnn.py` | 83 | `TamilCRNN` PyTorch `nn.Module`: 4-stage CNN (`1->64->128->256->512`), `Linear(512, 256)` projection, 2-layer BiLSTM (`hidden_size=256`, `dropout=0.2`), and `Linear(512, 73)` CTC classifier outputting `(T, B, 73)`. |
| `src/data/vocab.py` | 187 | `TamilCTCCharacterVocabulary` (`<blank>` at ID `0` + 72 characters), `TAMIL_COMBINING_MARKS`, `TAMIL_CONSONANTS`, `TAMIL_VOWEL_SIGNS`, `repair_geminate_virama()`, NFC encode/decode helpers. |
| `src/data/dataset.py` | — | Dataset loader and `pad_collate_fn` supporting `tamil_word_dataset.zip` (`train.zip`/`val.zip`/`test.zip`) and synthetic/offline training splits. |
| `src/inference/ctc_decoder.py` | 210 | `ctc_greedy_decode()` (argmax, repeat collapse, blank removal, NFC normalization), `compute_ctc_word_confidence()` (uncalibrated softmax probability & top-1/top-2 margin metrics), and Levenshtein `compute_cer`, `compute_wer`, `compute_exact_accuracy`. |
| `src/inference/evaluate_crnn.py` | — | Standalone batch evaluation script for `TamilCRNN` checkpoints against dataset splits. |
| `src/ocr/page_segmentation.py` | 896 | `otsu_threshold`, `binarize_image`, `filter_horizontal_rules`, `filter_thick_horizontal_rules`, `filter_spurious_line_bounds`, `reattach_adjacent_ascender_bands`, `compute_bounded_line_crop_y`, `_label_components` (`scipy.ndimage.label` wrapper), and `PageSegmenter` (`assess_image_quality`, line/word segmentation, paragraph boundary detection). |
| `src/ocr/punctuation.py` | 508 | Stage A visual punctuation analyzer (`analyze_word_crop_punctuation` for `.`, `,`, `:`, `-`, `...`, `"`) and Stage B contextual Tamil punctuation restoration (`restore_tamil_punctuation`). |
| `src/ocr/full_page_ocr.py` | 903 | `TamilFullPageOCR` orchestrator: safe `weights_only=True` checkpoint loading, `preprocess_word_crop`, `recognize_word_crop_detailed`, `guard_consecutive_virama_with_logits`, `refuse_adjacent_word_segments` (D4c), `assemble_line_words`, `validate_tamil_unicode_sequence`, and `process_document()`. |
| `src/training/train_crnn.py` | — | Offline training script for `TamilCRNN` (unused during Windows runtime demonstration). |

## 3. Data Flow & Use Case Summary

![Data Flow Diagram](../diagrams/05_data_flow_diagram.png)

![UML Use Case Diagram](../diagrams/06_use_case_diagram.png)
