# 02 — Local Flask Application Execution Report (`Phase B`)

**Audit Date (UTC):** 2026-12-13  
**Tested Commit:** `2723993750d9d7a298d55abf89c1c31c570b3af3` (`main`)  
**Startup Command Audited:** `python app/main.py` (`HOST=127.0.0.1`, `PORT=8000`, `TORCH_NUM_THREADS=1`, `M1_CHECKPOINT_PATH=checkpoints/crnn/best_model_finetuned_inference_only.pt`, `ENABLE_ENHANCED_SEGMENTATION=true`, `ENABLE_ENHANCED_PREPROCESSING=true`)  
**Server Log:** `final_pre_documentation_audit_20261213/flask_server.log`

---

## Summary Table (`Phase B1 – B5`)

| Check ID | Description | Status | Summary Evidence |
|---|---|---|---|
| `B1` | Local startup procedure | **PASS** | Started cleanly on `http://127.0.0.1:8000`; `/health` ready in `10.123s`, `/api/health` loaded M1 weights (`73` classes) in `0.48s`. |
| `B2` | Browser access | **BLOCKED** | HTTP routes `/`, `/static/js/app.js`, `/static/css/style.css`, `/static/fonts/NotoSansTamil-Regular.ttf` all returned `200`, but headless browser rendering/console execution is unavailable (Playwright/Selenium/Chromium/Shizuku absent on Termux). |
| `B3` | Tamil handwritten image upload | **PASS** | Uploaded authorized multi-line JPEG `authorized_val_crops_sample_page.jpg` (`4694x724`); preflight `200` (`1.712s`, `good`, `2` lines) & OCR `200` (`1.782s`, `2` lines, `5` words). |
| `B4` | Unicode display | **PASS** | Canonical NFC output (`is_nfc=true`, `has_replacement_char=false`, `anomalies=[]`), valid Tamil syllables (`இஞ்சினியரிங் காய்ந்த துழைகிறார்கள்\nஅறிந்ததுமில்லை குண்டை`), `<textarea lang="ta">` and `NotoSansTamil-Regular.ttf` (`340,668` bytes) served `200`. |
| `B5` | Interactive browser text editing | **BLOCKED** | JS editor bindings (`tamilEditor.value`, `input` listener, `triggerExport`) verified in `app/static/js/app.js`; HTTP edited-text export verified in `C1–C3`, but interactive DOM typing in a live browser could not execute headlessly. |

---

## B1. Startup & Runtime Environment Evidence

- **Python Runtime:** Python `3.14.10` (`Android-12-aarch64-64bit-ELF`, 6 GB RAM Redmi Note 10 Lite, `10 GB` free storage).
- **Dependencies Checked Before Launch:** `flask`, `torch`, `numpy`, `Pillow`, `scipy`, `matplotlib`, `python-docx`, `pypdfium2`, `pytest` (`OK`); `pdfplumber` and `sympy` intentionally absent on Termux.
- **`GET /health`:** HTTP `200` (`{"status": "ok"}`), ready `10.123s` after process spawn.
- **`GET /api/health` (`0.48s`):** HTTP `200`
  - `model_architecture`: `"TamilCRNN"`
  - `checkpoint_name`: `"best_model_finetuned_inference_only.pt"` (`17,425,083` bytes)
  - `vocab_classes`: `73`, `vocab_exists`: `true`
  - `enhanced_segmentation`: `true`, `enhanced_preprocessing`: `true`
  - `load_error`: `null`

---

## B2. HTTP Frontend Delivery & Headers (vs Headless Browser Block)

- `GET /`: HTTP `200`, `7,069` bytes (`text/html; charset=utf-8`)
- `GET /static/js/app.js`: HTTP `200`, `19,873` bytes
- `GET /static/css/style.css`: HTTP `200`, `9,062` bytes
- `GET /static/fonts/NotoSansTamil-Regular.ttf`: HTTP `200`, `340,668` bytes
- **Verified Response Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: same-origin`, `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`.
- **Blocker:** Cannot open Chrome/Chromium programmatically or capture live DOM console logs from Termux without a GUI automation driver or running `rish_shizuku.dex`. Manual phone browser visit to `http://127.0.0.1:8000` is required to capture UI layout & console confirmation.

---

## B3 & B4. Authorized Handwritten Sample Upload, Segmentation & Recognition

- **Authorized Sample Image Used (No Private Ground Truth):** `artifacts/authorized_val_crops_sample_page.jpg` (`503,299` bytes, `4694×724` JPEG) composited solely from 5 tracked validation crops in `outputs/verification/val_crops/`:
  1. `val_correct_2_val_3.jpg` (`இஞ்சினியரிங்`)
  2. `val_correct_6_val_7.jpg` (`காய்ந்த`)
  3. `val_correct_7_val_8.jpg` (`நுழைகிறார்கள்`)
  4. `val_correct_9_val_10.jpg` (`அறிந்ததுமில்லை`)
  5. `val_correct_10_val_11.jpg` (`குண்டை`)
- **Pre-Flight (`POST /api/ocr/preflight`):** HTTP `200` (`1.712s`), libjpeg draft divisor `1/2` (`4694x724 -> 2347x362`), LANCZOS prepared size `2200x339`, `line_count=2`, `median_line_height=68.5`, `quality_status="good"`.
- **Full-Page OCR (`POST /api/ocr/document`):** HTTP `200` (`1.782s`), `request_id=3524c273`, `total_lines=2`, `total_words=5`, `mean_word_confidence=0.975`, `anomalies=[]`:
  - Line 1: `இஞ்சினியரிங் காய்ந்த துழைகிறார்கள்` *(4 words recognized exact vs crop labels, `நுழைகிறார்கள்` -> `துழைகிறார்கள்` 1-character ந/த confusion — honest OCR output preserved)*
  - Line 2: `அறிந்ததுமில்லை குண்டை`
  - `is_nfc`: `True`, `has_replacement_char`: `False`.

---

## B5. Text Editing Inspection

- Inspected `app/templates/index.html:107` (`<textarea id="tamil-editor" lang="ta">`) and `app/static/js/app.js:387-403, 455-476`: typing updates stats live and `triggerExport()` submits `tamilEditor.value` (preserving user edits rather than reverting to `original_text`).
- Backend edited-text export persistence verified over HTTP in Report `03` (`திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.`). Live browser typing could not execute headlessly (**BLOCKED**).
