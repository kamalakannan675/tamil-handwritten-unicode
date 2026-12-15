# 3. Module Descriptions Outline (`antigravity_files/documentation_planning/03_module_descriptions_outline.md`)

> Planning outline only — awaiting project owner authorization.

## Planned Module Coverage (Verified Active Modules)
1. **Web Application Layer (`app/`):**
   - `app/main.py`: Flask app config, security headers, `_decode_and_prepare_image_with_meta`, route handlers, engine singleton lifecycle, sanitized error handlers.
   - `app/unicode_converter.py`: `sanitize_export_text`, `_ensure_tamil_unicode_patch`, `_get_tamil_font_properties`, `_prepare_export_paragraphs`, `export_to_txt`, `export_to_docx`, `reorder_tamil_visual_to_logical`, `export_to_pdf`.
   - `app/templates/index.html`, `app/static/js/app.js`, `app/static/css/style.css`, `app/static/fonts/NotoSansTamil-Regular.ttf`.
2. **Core Model & Data Layer (`src/models/`, `src/data/`):**
   - `src/models/crnn.py`: `TamilCRNN` architecture.
   - `src/data/vocab.py`: `TamilCTCCharacterVocabulary` (73 classes, blank `0`), `repair_geminate_virama`.
   - `src/data/dataset.py`: `TamilWordDataset`, `pad_collate_fn` (offline/desktop dataset loader).
3. **OCR & Post-Processing Layer (`src/ocr/`, `src/inference/`):**
   - `src/ocr/page_segmentation.py`: `otsu_threshold`, `binarize_image`, `filter_horizontal_rules`, `PageSegmenter`.
   - `src/ocr/punctuation.py`: `analyze_word_crop_punctuation`, `restore_tamil_punctuation`.
   - `src/ocr/full_page_ocr.py`: `TamilFullPageOCR`, `validate_tamil_unicode_sequence`, `assemble_line_words`, optional `refuse_adjacent_word_segments`.
   - `src/inference/ctc_decoder.py`: `ctc_greedy_decode`, `compute_ctc_word_confidence`, CER/WER helpers.
4. **Offline Kaggle Training & Evaluation Scripts (`training/kaggle/`, `tests/evaluate_real_world_ocr.py`)**
5. **Runtime & Deployment (`android_server.sh`, `gunicorn.conf.py`, `render.yaml`, `Procfile`)**

## Items Needing Owner Confirmation
- Confirm whether internal helper modules (`src/training/train_crnn.py`, `src/inference/evaluate_crnn.py`, `experiments/`) should receive full API tables or brief appendix summaries.
