# Testing Methodology & Windows Verification Results

All testing for this submission was conducted strictly on **Windows 11 Pro** (`Python 3.11.7`, `torch 2.14.0+cpu`, `pytest 9.2.0`), matching the local college demonstration environment. Full raw evidence is stored in `antigravity_files/reports/WINDOWS_FINAL_TEST_REPORT.md` and `antigravity_files/test-results/`.

## 1. Testing Levels

1. **Unit & Integration Suite (`pytest`):**
   - Verified segmentation (`test_adaptive_word_segmentation.py`, `test_boundary_filtering.py`, `test_bounded_padding.py`, `test_full_page_ocr.py`, `test_preflight_image_quality.py`), CRNN & CTC decoding (`test_crnn_dataset.py`), Tamil Unicode & virama repair (`test_tamil_unicode_ocr.py`, `test_unicode_validator.py`, `test_unicode_virama_repair.py`), punctuation & refusion (`test_punctuation_and_layout.py`, `test_word_refusion.py`), Flask routes & security (`test_app.py`, `test_hardening_and_ux_fixes.py`, `test_security_and_hardening.py`, `test_mobile_android.py`), and exports (`test_export_alignment.py`, `test_export_concurrency.py`, `test_pdf_unicode_rendering.py`, `test_render_ocr_production.py`, `test_kaggle_pipeline.py`).
2. **Browser UI & End-to-End OCR Demonstration:**
   - Launched `python app/main.py` on `http://127.0.0.1:8000` and exercised invalid upload, corrupt JPEG upload, `sample_1.jpg` upload + preflight, full-page OCR, live Tamil editing (`திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.`), and sequential TXT/DOCX/PDF downloads.
3. **API Format & Error-Handling Validation:**
   - Tested `/health`, `/api/health`, `PNG`, `BMP`, missing image, `.txt` rejection, corrupt `.jpg`, empty export, and retired `/api/predict` (`400`/`503`).
4. **Windows CPU & Memory Performance Profiling:**
   - Measured cold import, checkpoint load, 3 repeated runs of `sample_1.jpg`, single runs of `sample_2.jpg`–`sample_4.jpg`, and Windows Working Set / Peak Working Set memory.

## 2. Actual Windows Results Summary (Stage 2)

- **Pytest Suite (`python -m pytest -v tests -ra --tb=short`):**
  - **Status:** `PASS` (`183` collected -> `181` passed, `2` skipped, `0` failed, `0` errors; pytest duration `141.00s`, wall time `164.136s`, exit code `0`).
  - **Skipped (2):** `test_bounded_padding.py:116` (`hand-written.png` missing) and `test_crnn_dataset.py:170` (`RUN_SLOW_ZIP_TEST=1` disabled / dataset archive absent).
- **OCR Demonstration (`sample_1.jpg`, `4960 x 7014`, 600 DPI -> `1556 x 2200`):**
  - **Status:** `PASS` — Recognized `15` lines, `71` words, `560` chars (NFC valid); after appending `திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.`, updated to `16` lines, `76` words, `598` chars.
- **Exports (Opened & Verified):**
  - **TXT (`1,608` B):** `PASS` (UTF-8 NFC, edited text preserved).
  - **DOCX (`37,493` B):** `PASS` (`18` paragraphs, edited text preserved).
  - **PDF (`64,243` B):** `PASS` (1 A4 page, edited text visually verified via `pypdfium2`; programmatic `pdfplumber` extraction exhibits visual-order pre-base `ை` ordering).
- **Performance (`TORCH_NUM_THREADS=1`, Pentium Gold G6400 @ 4.00 GHz, 3.83 GB RAM):**
  - Cold `import app.main`: `29.7052s` | Model load: `0.7196s` | Peak Working Set: `350.23 MB`.
  - `sample_1.jpg` (3 runs): min `6.1328s`, max `9.2903s`, avg `7.2072s` total request time.
  - `sample_2.jpg`, `sample_3.jpg`, `sample_4.jpg` (single runs): `6.1045s`, `6.1078s`, `7.5942s`.
- **Browser Console Verification:** `NOT TESTED` (`browser` subagent stopped with `429 RESOURCE_EXHAUSTED` before returning console logs / `BROWSER_HOST_FACTS`; server logs showed `GET /favicon.ico` returning `404`).
