# Project Limitations

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Production Model:** TamilCRNN M1 (`checkpoints/crnn/best_model.pt`)

This document describes verified technical and operational limitations observed in the current production system without speculation or unverified performance claims.

---

## 1. Handwriting Variation & Style Sensitivity

- **Unconstrained Natural Styles:** TamilCRNN M1 was trained on the **IIIT-INDIC-HW Tamil Word Dataset** (`datasets/raw/tamil_word_dataset.zip`). Real-world handwritten notes vary widely in pen thickness, cursive ligature slant, spacing, faded ink, and background paper texture or ruling patterns outside the training distribution.
- **Fine Diacritic Ambiguity:** Tamil pairs distinguished primarily by small *pulli* dots, subtle loops, or stroke tails can still confuse the classifier at `H = 64 px` normalized resolution, especially on low-resolution camera captures.

---

## 2. Page, Line & Word Segmentation Limitations (`PageSegmenter`)

Because M1 recognizes cropped word boxes produced sequentially by `src/ocr/page_segmentation.py`, document-level quality depends heavily on segmentation:
- **Skew, Perspective & Uneven Shadows:** `PageSegmenter` uses global Otsu thresholding (`otsu_threshold`) and horizontal/vertical pixel projections (`segment_lines`, `segment_words_in_line`). Tilted lines, curved notebook pages, multi-column layouts, or heavy uneven shadow gradients across the page can merge adjacent lines or split strokes.
- **Line & Word Space Ambiguity:** `segment_words_in_line` uses a height-proportional gap threshold (`max(7, round(line_h * 0.18))`) and minimum width merge rule (`max(12, round(line_h * 0.22))`). Unusually large intra-word pen lifts or tightly written inter-word spaces can occasionally over-split or merge words.
- **Word Re-Fusion Disabled by Default:** `refuse_adjacent_word_segments` in `src/ocr/full_page_ocr.py` is gated off by default (`ENABLE_WORD_REFUSION` must be explicitly enabled).

---

## 3. Word Recognition & Decoding Limitations

- **Greedy CTC Decoding Only:** `TamilFullPageOCR.recognize_word_crop()` uses greedy best-path decoding (`ctc_greedy_decode`) with no beam search and no Tamil dictionary or language-model rescoring enabled in production.
- **Width Clamping (`max_width = 512 px`):** Very long compound Tamil words scaled proportionally to `H = 64` beyond `512 px` are horizontally compressed to `512 px`, limiting CTC time resolution to `T = 128` frames.
- **Fixed 73-Token Vocabulary:** M1 predicts strictly from the 73 tokens in `reports/tamil_ctc_char_vocab.json` (`<blank>`, `-`, and 71 Tamil codepoints). English words, Arabic numerals (`0–9`), punctuation beyond `-`, and symbols outside this character set cannot be emitted by M1.

---

## 4. Tamil Unicode Reconstruction Limitations

- **`validate_tamil_unicode_sequence` Is Advisory Only:** Orthographic anomalies (`LEADING_COMBINING_MARK`, `INVALID_VOWEL_COMBINATION`, `CONSECUTIVE_VIRAMA`, `MULTIPLE_VOWEL_SIGNS`) are detected and returned in the JSON `anomalies` field without auto-rewriting text (aside from `repair_geminate_virama`, combining-mark leading-token attachment during line assembly, and Unicode `NFC` normalization).
- **Manual Review Expected:** For noisy photos, users are expected to inspect and edit the recognized Unicode output in the web textarea before exporting.

---

## 5. Dataset Coverage & Metric Scope

- **Word-Crop Training Only & GitHub Exclusion:** `datasets/raw/tamil_word_dataset.zip` contains isolated handwritten word images (`103,518` total), not full-page multi-line annotated manuscripts. Neither `datasets/raw/tamil_word_dataset.zip` nor the separate isolated datasets under `isolated_files/datasets/` (such as uTHCD `.h5` files) are included in a fresh GitHub clone.
- **Metric Scope Distinction:** Benchmark validation/test CER (`1.0057%` / `1.1254%`) and exact word accuracy (`92.6539%` / `91.9736%`) reflect isolated word-crop recognition only—**not** full-page OCR accuracy, line/word segmentation accuracy, or Unicode reconstruction accuracy.
- **Non-Interchangeable Taxonomies:** M1's 73-token CTC character vocabulary (`IIIT-INDIC-HW`) is distinct from and not directly interchangeable with the legacy 156-class isolated-character uTHCD taxonomy used on `/api/predict`.
- **Writer Generalization:** No separate cross-institution writer-ID stratification audit is published in the M1 checkpoint metadata beyond the official IIIT-INDIC-HW `train` / `val` / `test` split evaluation.

---

## 6. CPU Inference Latency & Cold-Start Overhead

- **Cold Startup Overhead:** On low-resource CPU hardware (e.g., local Intel Pentium 4 GB RAM or Render Free Tier containers), cold application startup is slow: observed profiling showed ~`47.940 s` for `app.main` import, ~`5.580 s` for `/api/health` M1 weight initialization, and ~`18.205 s` for the very first `/api/ocr/preflight` call (due to lazy `scipy.ndimage.label` import), compared to `0.064 s – 0.764 s` on subsequent warm preflight calls.
- **Sequential Single-Worker Processing:** Production runs with `workers = 1`, `torch.set_num_threads(1)`, and a global `_ocr_processing_lock` (`app/main.py`, `gunicorn.conf.py`), meaning concurrent full-page OCR requests execute serially to prevent out-of-memory crashes on small containers.

---

## 7. Legacy Isolated-Character Endpoint Separation

- **`/api/predict` Uses a Separate Legacy Model:** `POST /api/predict` runs the older 156-class `uTHCDNet` CNN (`model/checkpoints/best_model.pt`, `161,649,013 bytes`), **not** `TamilCRNN M1` (`checkpoints/crnn/best_model.pt`). Improvements, vocabulary, or full-page segmentation in M1 do not apply to `/api/predict`, and retaining both increases total Git LFS repository storage requirements.
