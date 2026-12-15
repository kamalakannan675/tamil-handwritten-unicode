# Reliability & Regression Audit — Phase 3

- **Audit Harness:** `antigravity_files/generated_scripts/run_phase3_to_6_audits.py`
- **Measured Results:** `antigravity_files/test_results/reliability_results.json`
- **Production Model Tested:** `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`04a58203...`)

---

## Findings by Severity

### High
1. **DOCX Export Unhandled HTTP 500 on XML-Invalid Control Characters (`app/unicode_converter.py`)**
   - **Evidence:** Sending `"தமிழ்\x00கதை"` or `"தமிழ்\x07கதை"` to `POST /api/export/docx` raised unhandled `ValueError: All strings must be XML compatible: Unicode or ASCII, no NULL bytes or control characters` inside `lxml.etree._utf8` and returned HTTP `500`.
   - **Impact:** Copy-pasted strings containing invisible control bytes (`\x00-\x08`, `\x0b`, `\x0c`, `\x0e-\x1f`) crash Word export.
   - **Recommended Fix:** Strip XML-invalid ASCII control characters cleanly before paragraph splitting while leaving tabs, newlines, and all Tamil/Unicode codepoints untouched.

2. **PDF Export Math-Mode Parsing Corrupts Tamil Text Between Literal `$` Symbols (`app/unicode_converter.py`)**
   - **Evidence:** Sending `"விலை $100 மற்றும் $200 அல்லது $\\bad"` to `POST /api/export/pdf` triggered Matplotlib `Font 'rm' does not have a glyph for '\u0bae' ... substituting with a dummy symbol`, corrupting Tamil glyphs rendered between pairs of `$` because Matplotlib defaults to `parse_math=True`.
   - **Impact:** Literal `$` signs in edited notes cause Matplotlib to parse Tamil phrases as TeX math.
   - **Recommended Fix:** Pass `parse_math=False` to both `ax_temp.text(...)` (wrap measurement) and `ax.text(...)` (PDF renderer).

---

### Medium
3. **Frontend Stale Preview Shown After Invalid Replacement Upload (`app/static/js/app.js`)**
   - **Evidence:** Inspecting `handleFileSelection()` (`lines 158–171`) and `runPreflightCheck()` (`lines 221–226`): when a valid image is already loaded and the user chooses an invalid/oversized image (or preflight returns `413`/`415`), `selectedFile` is reset to `null` and `#recognize-doc-btn` is disabled, **but `#preview-container` remains visible displaying the previous image preview and `#file-meta`**.
   - **Impact:** Confuses users into thinking the previous image is still selected while submission is disabled.
   - **Recommended Fix:** Ensure invalid replacement / preflight `413`/`415` rejection clears the preview image/metadata and restores `#dropzone-prompt` consistently (while preserving the error banner).

---

### Low / Informational (Verified Passing)
4. **Upload Validation & Path Traversal (`app/main.py`):**
   - Verified HTTP `400` on empty `0 B` upload, missing filename, disallowed extension (`.txt`), SVG payload disguised as `.png`, and corrupt JPEG bytes on `/api/ocr/document`.
   - Verified HTTP `413` on oversized `12001x40` PNG image (`MAX_OCR_RAW_DIMENSION=12000`), and HTTP `200` with basename logging when filename contains `../../evil/name.png`.
   - Verified `BMP` grayscale (`L` mode) and `RGBA` alpha PNG decoding both succeed cleanly (`200`).
5. **Sequential 4-Page 600 DPI Repeatability & State Isolation:**
   - Sequentially processed `Full_page_sample_1..4.jpg` from `Full_page_sample_test_newest.zip` without restart.
   - Obtained 4 distinct request IDs (`7815fad0`, `47f7442c`, `0ba893a7`, `9b2d9ac1`), 4 distinct `image_sha256` values, and 4 distinct `enhanced_text_sha256` outputs (`distinct_4_outputs: true`).
   - Verified TXT, DOCX, and PDF exports cleanly reflect edited Tamil text (`கூடுதல் திருத்தம்` confirmed in TXT & DOCX paragraphs; valid `%PDF-` binary output produced for all 4 pages).
6. **Retired Endpoint & Diagnostic Gate:**
   - `POST /api/predict` intentionally returns HTTP `503` (`LEGACY_MODEL_REMOVED`) after input validation.
   - `GET /api/ocr/test_sample` returns HTTP `404` when `app.testing=False` and `app.debug=False`.
7. **Unicode Validation Note (`anomalies_count`):**
   - `Sample 3` reported `1` advisory Unicode sequence anomaly and `Sample 4` reported `2` (documented M1 recognition/virama diagnostics in `experiments/m1_accuracy_improvement/reports/baseline_error_analysis.md`, non-blocking).
