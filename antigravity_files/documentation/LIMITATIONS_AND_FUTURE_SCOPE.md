# Limitations and Future Scope

## 1. Current Technical & Operational Limitations (Observed)

1. **Greedy CTC Decoding Without Language Model / Beam Search:**
   `ctc_greedy_decode()` decodes frame-wise argmax probabilities over a fixed `73`-token character vocabulary without a Tamil dictionary or neural language model rescorer. Visually ambiguous handwritten strokes (e.g., `ம`/`ழ`, `ர`/`வ`, `தொ`/`த`) can produce spelling substitutions (for example, `கிராழ்தில்` instead of `கிராமத்தில்`, `தடங்கினான்` instead of `தொடங்கினான்` in `sample_1.jpg`), requiring human review in the editor prior to export.
2. **Sensitivity to Skew, Low Resolution & Layout Complexity:**
   Projection-based line/word segmentation assumes roughly horizontal, single-column handwritten lines. Severe camera tilt, multi-column tables, shadows, or text lines below `20 px` median height degrade segmentation accuracy.
3. **Word Width Cap (`512 px`) & Uncalibrated Confidence:**
   Word crops scaled to `H = 64` are clamped to `W <= 512 px`, and `compute_ctc_word_confidence()` reports raw softmax probability margins rather than calibrated word accuracy probabilities.
4. **Cold Import Latency & Tight Memory on 4 GB Windows Laptops:**
   On the verified Windows 11 Pro machine (`3.83 GB` RAM, Pentium Gold G6400), cold `import app.main` took `29.71s`, and CPU inference is serialized via `_ocr_processing_lock` (~`6.1–7.6s` per 600 DPI page).
5. **PDF Text Extraction Ordering (`pdfplumber`):**
   While exported PDFs render Tamil glyphs accurately with bundled `NotoSansTamil-Regular.ttf`, coordinate-based PDF extractors (`pdfplumber`) can extract pre-base Tamil vowel signs (`ை`, `ெ`, `ே`) in visual order before the base consonant (e.g., `உைர` instead of `உரை`).
6. **Minor Observed UI/API Details:**
   - Corrupt JPEG uploads return HTTP `400` with Pillow's internal `<_io.BytesIO object at ...>` representation inside the error string.
   - Requests for `/favicon.ico` return HTTP `404` as no favicon asset is configured.
   - Browser JavaScript console verification was not completed in Stage 2 (`NOT TESTED` due to subagent `429 RESOURCE_EXHAUSTED`).

## 2. Future Scope

1. **Beam Search & Tamil Lexicon / Language-Model Rescoring:** Integrate CTC prefix beam search with a Tamil morphological/dictionary rescorer to reduce character substitution errors.
2. **Skew Detection & Geometric Deskewing:** Add lightweight projection/Hough angle estimation to deskew tilted smartphone photographs prior to line segmentation.
3. **Multi-Page PDF & Batch Upload Support:** Allow multi-page document ingestion with background progress tracking while keeping memory bounded.
4. **Custom PDF Logical Text Layer / Reordering:** Improve PDF export text-layer mapping so copy-paste and programmatic extractors preserve logical Unicode order for pre-base vowel signs.
5. **Packaging & UI Polish:** Add a dedicated `favicon.ico`, sanitize `BytesIO` repr strings in corrupt-image error messages, and bundle a Windows desktop launcher script.
