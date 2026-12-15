# Windows Final Test Report — Stage 2

**Test Date (Local):** 2026-12-15  
**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Workspace:** `D:/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/`  
**Environment Scope:** Windows 11 laptop only  
**Status Labels Used:** `PASS`, `FAIL`, `BLOCKED`, `NOT TESTED`, `NOT APPLICABLE`

---

## 1. Windows Environment Details

- **Operating System:** Microsoft Windows 11 Pro (`10.0.26200`, 64-bit, `Windows-10-10.0.26200-SP0`)
- **CPU:** Intel(R) Pentium(R) Gold G6400 CPU @ 4.00 GHz (2 cores / 4 logical processors)
- **Installed Physical RAM:** `4,020,656 KB` (~3.83 GB visible physical memory; ~85 MB free physical memory observed before testing)
- **Python:** `3.11.7` (`C:\Users\VS\AppData\Local\Programs\Python\Python311\python.exe`, 64-bit AMD64)
- **Git:** `git version 2.52.0.windows.1`
- **Desktop Browsers Present:** Google Chrome, Microsoft Edge

---

## 2. Dependency Versions (Verified on Windows)

All runtime, development/testing, and training packages listed in `requirements.txt`, `requirements-dev.txt`, and `requirements-training.txt` were verified installed on Python 3.11.7 without modifying the environment:

| Package | Installed Version |
|---|---|
| `torch` | `2.14.0+cpu` |
| `torchvision` | `0.29.0+cpu` |
| `numpy` | `2.4.6` |
| `Pillow` | `12.1.1` |
| `scipy` | `1.17.1` |
| `matplotlib` | `3.11.2` |
| `fonttools` | `4.65.0` |
| `python-docx` | `1.2.0` |
| `Flask` | `3.1.0` |
| `gunicorn` | `27.0.1` *(POSIX config package; Windows local runtime uses `python app/main.py` Werkzeug server)* |
| `pytest` | `9.2.0` |
| `pypdfium2` | `5.6.0` |
| `pdfplumber` | `0.11.9` |
| `sympy` | `1.14.0` |
| `scikit-learn` | `1.9.1` |
| `h5py` | `3.16.0` |

*Note: `python-pptx` was intentionally NOT installed during Stage 2.*

---

## 3. Git Branch & Commit SHA Verification

- **Repository Location:** `D:/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/`
- **Current Branch:** `main`
- **Actual `HEAD` Commit SHA:** `2723993750d9d7a298d55abf89c1c31c570b3af3` (`Remove trailing whitespace in README.md testing section`, `2026-12-13 21:29:24 +0530`)
- **Local `refs/heads/main`:** `2723993750d9d7a298d55abf89c1c31c570b3af3`
- **Local `refs/remotes/origin/main`:** `2723993750d9d7a298d55abf89c1c31c570b3af3`
- **Clarification vs Master Prompt Section 13:** Section 13 recorded `2723993750d9d7a298d55abf89c1c3b78485532` (39 hex characters) as the final cleanup commit SHA. That string shares the first 28 characters with the actual `HEAD` (`2723993750d9d7a298d55abf89c1c31c570b3af3`) and the trailing characters of `fix/render-ocr-test-fixtures` (`d52d33a2fb063847b1f87d170fda7c3b78485532`), indicating a transcription typo in Section 13 rather than branch divergence.

---

## 4. Windows Automated Test Suite (`pytest`)

- **Status:** `PASS`
- **Exact Command:** `C:\Users\VS\AppData\Local\Programs\Python\Python311\python.exe -m pytest -v tests -ra --tb=short`
- **Working Directory:** `D:/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR`
- **Log File:** `antigravity_files/test-results/windows_pytest_full.log`

| Metric | Value |
|---|---|
| Tests collected | `183` |
| Passed | `181` |
| Failed | `0` |
| Skipped | `2` |
| Errors | `0` |
| Pytest reported duration | `141.00s` (`0:02:21`) |
| Total wall-clock process time | `164.136s` |
| Exit code | `0` |

### Test Modules Executed (20 Modules)
`test_adaptive_word_segmentation.py` (8), `test_app.py` (12), `test_boundary_filtering.py` (8), `test_bounded_padding.py` (10), `test_crnn_dataset.py` (7), `test_export_alignment.py` (10), `test_export_concurrency.py` (4), `test_full_page_ocr.py` (4), `test_hardening_and_ux_fixes.py` (9), `test_kaggle_pipeline.py` (4), `test_mobile_android.py` (10), `test_pdf_unicode_rendering.py` (10), `test_preflight_image_quality.py` (10), `test_punctuation_and_layout.py` (16), `test_render_ocr_production.py` (10), `test_security_and_hardening.py` (17), `test_tamil_unicode_ocr.py` (7), `test_unicode_validator.py` (9), `test_unicode_virama_repair.py` (6), `test_word_refusion.py` (12).

### Skipped Tests & Reasons
1. `tests/test_bounded_padding.py:116` (`test_06_real_notebook_regression_crop_boundaries`): `hand-written.png regression image not found.`
2. `tests/test_crnn_dataset.py:170` (`test_real_dataset_loader`): `Skipping slow 5.1GB zip test (set RUN_SLOW_ZIP_TEST=1 to execute).` *(Dataset ZIP is also not present on disk.)*

---

## 5. Flask Application & Browser Verification

- **Flask Server Startup (`python app/main.py`):** `PASS`
  - Bound to `http://127.0.0.1:8000` (Werkzeug/3.1.9 Python/3.11.7).
  - Server log: `antigravity_files/test-results/windows_flask_server.log`.
- **Browser UI Execution & Host-Verification Status:** `BLOCKED` *(Partial execution completed; final browser summary blocked by subagent quota)*
  - **What is directly verified from server logs, downloaded files, and inspected PNGs:**
    - Browser loaded `GET /` (`200`), `GET /static/js/app.js` (`200`), `GET /static/css/style.css` (`200`), `GET /static/fonts/NotoSansTamil-Regular.ttf` (`200`). (`GET /favicon.ico` returned `404`.)
    - Browser executed `POST /api/ocr/preflight` on `corrupt_image.jpg` (`200`), `POST /api/ocr/document` on `corrupt_image.jpg` (`400`), `POST /api/ocr/preflight` on `sample_1.jpg` (`200`, `duration=5.26s`, `assess=3.23s`, `lines=17`, `status=good`), `POST /api/ocr/document` on `sample_1.jpg` (`200`, `duration=10.50s`, `inference=10.21s`, `lines=15`, `words=71`), and sequential exports `POST /api/export/txt` (`200`, `1,608` B), `POST /api/export/docx` (`200`, `37,493` B), `POST /api/export/pdf` (`200`, `64,243` B).
    - Downloaded files were saved to `antigravity_files/test-results/exports/` and screenshots to `antigravity_files/screenshots/` (`01`–`07`), visually inspected with `read_file`.
  - **What remains `BLOCKED`:**
    - The `browser` subagent encountered `RESOURCE_EXHAUSTED (code 429)` on its final turn before returning its reply, so no `BROWSER_HOST_FACTS` host-verification message arrived and browser JavaScript console error capture (`console.error` / `pageerror`) did not complete.

---

## 6. Real OCR Demonstration, Unicode Verification & Text Editing

- **Authorized Image Used:** `Tamil-Handwritten-OCR/samples/600dpi_full_page_samples/sample_1.jpg` (`4960 x 7014`, JPEG, `600 x 600 DPI`, `3,042,807` bytes; SHA-256 `b6dc4c761c79cb4d7094809f1e8cde7ea90bf77b23d5d51a41adbb810ab694d1`)
- **Image Optimization Applied:** Libjpeg DCT `1/2` draft decode (`2480 x 3507`) -> `LANCZOS` resize (`1556 x 2200`).
- **OCR Output Stats:** `15` lines, `71` words, `560` characters (server OCR duration: `10.50s`, inference: `10.21s`).
- **Actual Recognized Tamil Unicode Output (Verified in Exported `tamil_handwritten_ocr.txt` & Server Hashes):**

```text
சிறிய கதை

ஒரு கிராழ்தில் ஒரு விவசாயி வாழ்ந்தான். அவன்
மிகவும் உழைப்பாளி அவனிடம் ஒரு சிறிய நிலம்
இருந்தது. அந்த நிலத்தில் வவன் தினமும் உழைத்து
விதைகள் விதைப் பான்.

ஒரு நாள் அந்த கராபத்தில் கடும் மழைபெய்தது.
மழையால் நிலத்தில் விதைத்த வித்கள் நன்றாக
முளைத்தன. சில நாட்களில் வந்த நிலம் பசுமையாக
மாறியது விவசாயி மிகவும் மகிழ்க்சி அடைந்தான்.

அவள் உழைப்பும் பொறுமையும் நல்ல பலனை
கொடுத்ததை உணர்ந்தான். வன்றிலிருந்து மேலும்
வர்வத்துடன் விவ்சாயம் செய்ய தடங்கினான்.

இந்தக் கதை நமக்கு வ கூறுவது, "வ ழைப்பும்
பொறுமையும் இருந்தால் நிச்சயமாக வற்றி கிடைக்கும்"
என்பதாகும்.
```

- **Tamil Unicode Verification:** `PASS` — Output is valid UTF-8, `unicodedata.is_normalized('NFC', text) == True`, and visually renders cleanly with `NotoSansTamil-Regular.ttf` in the editor screenshot (`05_windows_sample1_ocr_output.png`).
- **Text Editing Verification:** `PASS` — Appended exact required line `திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.` in the UI editor (`16` lines, `76` words, `598` chars shown in `06_windows_edited_tamil_output.png`) and verified retention across all three exported files.

---

## 7. TXT, DOCX, and PDF Export Results

All three files downloaded from the live Flask UI were copied to `antigravity_files/test-results/exports/` and opened/inspected on Windows:

| Format | Endpoint & Status | File Path | Size (Bytes) | Edited Text Preserved | Tamil Rendering / Inspection Result | Verdict |
|---|---|---|---:|---|---|---|
| **TXT** | `POST /api/export/txt` (`200`) | `antigravity_files/test-results/exports/tamil_handwritten_ocr.txt` | `1,608` | **Yes** (`திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.`) | Valid UTF-8, NFC normalized (`True`), all 16 lines intact | **PASS** |
| **DOCX** | `POST /api/export/docx` (`200`) | `antigravity_files/test-results/exports/tamil_handwritten_ocr.docx` | `37,493` | **Yes** (Paragraph 18: `'திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.'`) | Opened with `python-docx`; 18 paragraphs intact | **PASS** |
| **PDF** | `POST /api/export/pdf` (`200`) | `antigravity_files/test-results/exports/tamil_handwritten_ocr.pdf` | `64,243` | **Yes visually** (`08_windows_exported_pdf_page_1.png`) | Rendered page 1 via `pypdfium2` (`1191 x 1684`) shows crisp `NotoSansTamil-Regular.ttf` Tamil glyphs (`திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.`). *(Note: `pdfplumber` text extraction yields visual glyph order `உைர` for pre-base vowel `ை` due to Type-42 glyph positioning.)* | **PASS** |

---

## 8. Supported Format & Error-Handling Results

Verified via browser UI (`02_windows_invalid_file_error.png`, `03_windows_corrupt_image_error.png`) and direct localhost HTTP checks (`antigravity_files/test-results/windows_api_error_checks.json`):

| Check | HTTP Status | Observed Response / Behavior | Verdict |
|---|---|---|---|
| `GET /health` | `200` | `{"status": "ok"}` | **PASS** |
| `GET /api/health` | `200` | `healthy`, `TamilCRNN`, `73` classes, `best_model_finetuned_inference_only.pt` (`17,425,083` B) | **PASS** |
| `POST /api/ocr/document` (PNG) | `200` | `{"success": true}` on synthetic PNG upload | **PASS** |
| `POST /api/ocr/document` (BMP) | `200` | `{"success": true}` on synthetic BMP upload | **PASS** |
| Invalid `.txt` upload in UI | Client guard | UI error alert: `"Unsupported image format. Please select a PNG, JPG, JPEG, or BMP file."`; button stays disabled | **PASS** |
| Invalid `.txt` upload to API | `400` | `{"success": false, "error": "Unsupported file format"}` | **PASS** |
| Corrupted `.jpg` upload in UI & API | `400` | UI alert & JSON: `"Corrupted or unreadable image file: cannot identify image file <_io.BytesIO object at ...>"` *(Note: internal `BytesIO` repr is shown, no file path leaked)* | **PASS** |
| Missing image (`POST /api/ocr/document`) | `400` | `{"success": false, "error": "Missing image in request"}` | **PASS** |
| Missing image (`POST /api/ocr/preflight`) | `400` | `{"success": false, "error": "Missing image in request"}` | **PASS** |
| Empty export (`POST /api/export/txt`) | `400` | `{"success": false, "error": "No text provided for export"}` | **PASS** |
| Retired `/api/predict` (invalid base64) | `400` | `{"success": false, "error": "Invalid base64 padding"}` | **PASS** |
| Retired `/api/predict` (valid PNG) | `503` | `{"success": false, "error_code": "LEGACY_MODEL_REMOVED", ...}` | **PASS** |

---

## 9. Windows Performance Measurements

Measured sequentially in a dedicated Python 3.11.7 process (`TORCH_NUM_THREADS=1`, after stopping the Flask daemon) on Windows 11 Pro (Intel Pentium Gold G6400 @ 4.00 GHz, 3.83 GB RAM). Logs: `antigravity_files/test-results/windows_performance_results.json` & `windows_memory_profile.json`.

### 9.1 Startup & Model Loading
- **Cold `import app.main` (PyTorch/SciPy/Matplotlib/PIL):** `29.7052s`
- **`TamilFullPageOCR` Model Loading (`best_model_finetuned_inference_only.pt`):** `0.7196s` (`0.0781s` CPU time)

### 9.2 Memory Profile (Windows Working Set / Commit)
| Stage | Working Set (RSS) MB | Peak Working Set MB | Private Commit MB |
|---|---:|---:|---:|
| Process start | `13.57` | `13.57` | `7.65` |
| After `import app.main` | `211.05` | `211.05` | `291.82` |
| After `TamilFullPageOCR` load | `246.20` | `246.20` | `355.96` |
| After `sample_1.jpg` full-page OCR | `291.49` | `350.23` | `590.86` *(peak `623.67`)* |

### 9.3 Repeated-Run Full-Page Timings (`sample_1.jpg`, 3 Runs, `4960 x 7014` @ 600 DPI -> `1556 x 2200`)
*(Run 1 includes lazy `scipy.ndimage` / segmentation initialization inside `segmentation_sec`.)*

| Metric (`sample_1.jpg`, 3 runs) | Minimum | Maximum | Average |
|---|---:|---:|---:|
| Image decode & preprocess (`_decode_and_prepare_image_with_meta`) | `0.2151s` | `0.2496s` | `0.2269s` |
| Page/line/word segmentation (`segmenter.process_page`) | `0.1105s` | `2.9191s` | `1.0474s` |
| CRNN inference + Unicode/punctuation post-processing | `5.8063s` | `6.1207s` | `5.9320s` |
| Full `process_document` OCR pipeline | `5.9168s` | `9.0398s` | `6.9794s` |
| Total request time (decode + OCR) | `6.1328s` | `9.2903s` | `7.2072s` |
| Process CPU time | `6.1094s` | `6.5000s` | `6.2656s` |

### 9.4 Single-Run Timings Across All 4 Authorized 600 DPI Samples
| Sample | Orig Size / DPI | Prepared Size | Decode/Prep | Segmentation | Inference/Post | Total Request | CPU Time / Util | Output |
|---|---|---|---:|---:|---:|---:|---|---|
| `sample_1.jpg` (Run 1–3 avg) | `4960x7014` / `600` | `1556x2200` | `0.2269s` | `1.0474s` | `5.9320s` | `7.2072s` | `6.2656s` (`70.0–99.8%`) | `15` lines, `71` words, `560` chars |
| `sample_2.jpg` | `4960x7014` / `600` | `1556x2200` | `0.2108s` | `0.1106s` | `5.7821s` | `6.1045s` | `6.0781s` (`99.6%`) | `15` lines, `69` words, `554` chars |
| `sample_3.jpg` | `4960x7014` / `600` | `1556x2200` | `0.2116s` | `0.1556s` | `5.7396s` | `6.1078s` | `5.9844s` (`98.0%`) | `16` lines, `68` words, `558` chars |
| `sample_4.jpg` | `4960x7014` / `600` | `1556x2200` | `0.2132s` | `0.1379s` | `7.2422s` | `7.5942s` | `7.5781s` (`99.8%`) | `19` lines, `96` words, `712` chars |

---

## 10. Evidence Files & Screenshots

- **Logs & JSON Evidence (`antigravity_files/test-results/`):**
  - `windows_pytest_full.log`
  - `windows_flask_server.log`
  - `windows_api_error_checks.json`
  - `windows_performance_results.json`
  - `windows_memory_profile.json`
  - `exports/tamil_handwritten_ocr.txt`, `exports/tamil_handwritten_ocr.docx`, `exports/tamil_handwritten_ocr.pdf`
- **Screenshots (`antigravity_files/screenshots/`):**
  - `01_windows_home_initial.png` — Initial page layout
  - `02_windows_invalid_file_error.png` — Invalid `.txt` upload error banner
  - `03_windows_corrupt_image_error.png` — Corrupted `.jpg` backend HTTP 400 error banner
  - `04_windows_sample1_uploaded_preflight.png` — `sample_1.jpg` uploaded + preflight optimization note
  - `05_windows_sample1_ocr_output.png` — Recognized Tamil Unicode output (`15` lines, `71` words, `560` chars)
  - `06_windows_edited_tamil_output.png` — Appended `திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.` (`16` lines, `76` words, `598` chars)
  - `07_windows_pdf_exported.png` — UI after PDF export (`Exported tamil_handwritten_ocr.pdf.`)
  - `08_windows_exported_pdf_page_1.png` — Rendered Page 1 of downloaded PDF via `pypdfium2`

---

## 11. Limitations & Observations

1. **Browser Subagent Quota Interruption (`BLOCKED` Host-Facts / Console Log):** While the Flask server logs, downloaded exports, and screenshots confirm the browser session executed Steps 1–7c against `http://127.0.0.1:8000`, the `browser` subagent stopped with `429 RESOURCE_EXHAUSTED` before delivering `BROWSER_HOST_FACTS` and JavaScript console logs.
2. **Tight RAM (3.83 GB) & Cold Import Latency:** Importing `torch` + `scipy` + `matplotlib` takes ~29.7s cold; running heavy apps concurrently causes paging.
3. **System Proxy Interference for CLI HTTP Clients:** Windows environment proxy settings cause `urllib` to route `127.0.0.1` through a proxy unless bypassed; browsers (`Edge`/`Chrome`/webview) handled `127.0.0.1:8000` normally.
4. **PDF Text-Extraction Ordering:** Visual PDF rendering is exact, though `pdfplumber` extracts pre-base Tamil vowel sign `ை` before its consonant (`உைர`) due to visual glyph placement.
5. **Minor Corrupt-Image Error String Detail:** Corrupt image rejection exposes `<_io.BytesIO object at ...>` in the user-facing error text.
6. **Dataset Archive Absent:** `datasets/tamil_word_dataset.zip` is not yet copied locally (`test_real_dataset_loader` skipped).

---

## 12. Final Windows Verification Verdict

- **Automated Test Suite (`pytest`):** `PASS` (`181 passed, 2 skipped, 0 failed`)
- **OCR Pipeline, Tamil Unicode, Editing & TXT/DOCX/PDF Exports:** `PASS`
- **API Error Handling & Format Support:** `PASS`
- **Windows Performance Measurement:** `PASS`
- **Browser Subagent Host-Verified Console Check:** `BLOCKED` (`429 RESOURCE_EXHAUSTED` on final summary turn; awaiting user decision on whether to rerun a quick browser console check or accept the captured server/download/screenshot evidence).
