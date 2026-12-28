# Technical Workflow Audit — Tamil Handwritten OCR Pipeline

**Source Verified Against:** `kamalakannan675/tamil-handwritten-unicode` (`main` @ `8f979a5`)  
**Windows Release:** `v1.0.0-windows`

---

## End-to-End Execution Path (Verified from Source)

| Stage | Status | Source File / Route | Verified Implementation Details |
|---|---|---|---|
| **1. User Input** | Implemented | `app/templates/index.html`, `app/static/js/app.js` | Single drag-and-drop / `Upload Image` picker (`.png`, `.jpg`, `.jpeg`, `.bmp`, max `10 MB`). Immediately triggers non-blocking `POST /api/ocr/preflight`; clicking **Recognize Text** triggers `POST /api/ocr/document`. |
| **2. Backend Request & Decoding** | Implemented | `app/main.py` | Flask backend validates extension, header format, dimensions (`<= 12000 px`), and pixel budgets. High-res JPEGs use libjpeg `Image.draft()` DCT downsampling (`1/2`, `1/4`, `1/8`). Applies `ImageOps.exif_transpose()`, alpha-to-white compositing, and `LANCZOS` resize to max edge `2200 px`. |
| **3. Pre-Flight Quality Check** | Implemented (advisory) | `POST /api/ocr/preflight` -> `PageSegmenter.assess_image_quality()` | Estimates median line height without running CRNN inference. Returns `good`, `caution_low_res`, `severe_low_res`, or `no_text_detected` (`can_proceed: True`). |
| **4. Page Segmentation** | Implemented | `src/ocr/page_segmentation.py` | Otsu adaptive binarization (`binarize_image`), thin & thick horizontal notebook ruling-line removal, border shadow/artifact filtering (`filter_boundary_artifacts`), horizontal projection profile line splitting (`segment_lines`) with bounded non-overlapping vertical crops, adaptive vertical projection word segmentation (`gap_ratio = 0.28` enhanced mode), and paragraph boundary annotation. |
| **5. Word Preprocessing & Stage A Punctuation** | Implemented | `src/ocr/full_page_ocr.py`, `src/ocr/punctuation.py` | Stage A (`analyze_word_crop_punctuation`) detects isolated handwritten punctuation marks while keeping Tamil *pulli* and vowel marks protected. C4 gated Otsu-white + `LANCZOS` normalizes shadowed crops (clean white crops keep `BILINEAR`), resizes to `H = 64`, width padded to multiple of `4` (max `512`), inverted to `(1, 1, 64, W)` float tensor. |
| **6. TamilCRNN Model** | Implemented | `src/models/crnn.py` (`best_model_finetuned_inference_only.pt`) | `4,350,153` trainable params, CPU inference. 4-stage VGG-style CNN (`1->64->128->256->512`, `Conv2d+BN+ReLU+MaxPool2d`, downsamples height `64->1` and width `W->W/4`), `Linear(512, 256)` projection, 2-layer BiLSTM (`hidden_size=256`, `bidirectional=True`, `dropout=0.2` -> `512`), and CTC head `Linear(512, 73)` producing logits `(T, B, 73)`. |
| **7. CTC Decoding** | Implemented | `src/inference/ctc_decoder.py` | Argmax greedy decoding (`ctc_greedy_decode`): collapses consecutive duplicate indices and removes `<blank>` (index `0`). Computes uncalibrated softmax confidence/margin diagnostics (`compute_ctc_word_confidence`). Applies evidence-gated consecutive virama suppression (`guard_consecutive_virama_with_logits`). |
| **8. Tamil Unicode Conversion & Reconstruction** | Implemented | `src/data/vocab.py`, `src/ocr/full_page_ocr.py`, `src/ocr/punctuation.py` | Maps token IDs `1..72` directly to Tamil Unicode characters via `reports/tamil_ctc_char_vocab.json` (`73` tokens total). Repairs geminate virama edge cases (`repair_geminate_virama`), attaches orphaned combining marks (`assemble_line_words`), enforces canonical Unicode **NFC** normalization, runs non-destructive anomaly validation, and runs Stage B optional contextual punctuation restoration (`enhanced_text` kept separate from `original_text`). |
| **9. Optional Word Re-Fusion** | Optional / Env-Gated | `refuse_adjacent_word_segments()` | Evidence-gated D4c adjacent word refusion pass (note: in `app/main.py`, `is_word_refusion_enabled` is used only when `ENABLE_WORD_REFUSION` is explicitly set; default path passes `True`). |
| **10. Frontend Result Display** | Implemented | `app/templates/index.html`, `app/static/js/app.js` | Renders editable Tamil Unicode text in `<textarea lang="ta">` using bundled `NotoSansTamil-Regular.ttf`, updates live line/word/char counts, and enables Copy Text. |
| **11. Document Export** | Implemented | `app/unicode_converter.py` | `POST /api/export/txt` (UTF-8 NFC plain text), `POST /api/export/docx` (A4 Word with `Nirmala UI` + OpenXML `w:cs`), `POST /api/export/pdf` (A4 vector PDF via Matplotlib + `NotoSansTamil-Regular.ttf` + `ToUnicode` CMap repair). |

## Explicitly NOT Implemented / Retired

- **Legacy 156-class `uTHCDNet`:** Retired and removed (`POST /api/predict` returns HTTP `503 LEGACY_MODEL_REMOVED`).
- **Bamini / legacy non-Unicode font conversion:** Not used; the M1 CRNN vocabulary maps directly to Tamil Unicode codepoints (`UTF-8`, NFC).
- **Character-by-character image segmentation:** Not required because CTC aligns variable-width word sequences automatically.
