# Technical Architecture — Tamil Handwritten Character Recognition and Unicode Conversion System

## 1. Architectural Style

The system is implemented as a **stateless, three-layer local client-server web application** written in Python and Vanilla JavaScript (`HTML5/CSS3/ES6`). All image decoding, page segmentation, PyTorch CPU inference, Unicode normalization, and document export generation occur **in memory** (`io.BytesIO`) on the local host without any SQL/NoSQL database, user authentication layer, persistent file storage, or external cloud OCR service.

![System Architecture](../diagrams/01_system_architecture.png)

## 2. Technology Stack (Verified Against Source Code)

| Layer / Component | Technology / Implementation | Source File(s) |
|---|---|---|
| **Frontend UI** | HTML5, CSS3, Vanilla JavaScript, Jinja2 | `app/templates/index.html`, `app/static/css/style.css`, `app/static/js/app.js` |
| **Bundled Tamil Web Font** | `NotoSansTamil-Regular.ttf` | `app/static/fonts/NotoSansTamil-Regular.ttf` |
| **Web Framework** | Flask `3.1.0` (Python `3.11.7` on Windows) | `app/main.py` |
| **WSGI Server Config** | Gunicorn config (`gunicorn.conf.py`, `Procfile`, `render.yaml` for POSIX/containers; Windows local demo runs Flask Werkzeug server via `python app/main.py`) | `app/main.py`, `gunicorn.conf.py` |
| **Deep Learning Engine** | PyTorch CPU (`torch 2.14.0+cpu`, `TORCH_NUM_THREADS=1` default) | `src/models/crnn.py`, `src/ocr/full_page_ocr.py` |
| **Image & Array Processing** | Pillow `12.1.1`, NumPy `2.4.6`, SciPy `1.17.1` (`scipy.ndimage.label`) | `app/main.py`, `src/ocr/page_segmentation.py` |
| **Unicode & Punctuation** | Python `unicodedata` (`NFC`), custom Tamil orthography & punctuation rules | `src/data/vocab.py`, `src/ocr/punctuation.py`, `src/ocr/full_page_ocr.py` |
| **Document Export** | UTF-8 TXT, `python-docx 1.2.0` (`Nirmala UI`), `matplotlib 3.11.2` (`Agg`/`PdfPages`) + `fonttools 4.65.0` | `app/unicode_converter.py` |

## 3. Production Model Architecture (`TamilCRNN`, `src/models/crnn.py`)

`TamilCRNN` is a word-level Convolutional Recurrent Neural Network trained with Connectionist Temporal Classification (CTC) over a fixed `73`-class vocabulary (`<blank>` at index `0` + `72` Tamil/hyphen characters):

1. **Input Tensor:** `(B, 1, 64, W)` — Grayscale normalized word crop (`ink = 1.0`, `background = 0.0`), fixed height `H = 64`, proportional width `W` clamped to `[16, 512]` and padded to a multiple of `4`.
2. **4-Stage VGG-Style CNN Backbone (`self.cnn`):**
   - **Block 1:** `Conv2d(1 -> 64, k=3, p=1) + BatchNorm2d + ReLU + MaxPool2d(2, 2)` -> `(B, 64, 32, W/2)`
   - **Block 2:** `Conv2d(64 -> 128, k=3, p=1) + BatchNorm2d + ReLU + MaxPool2d(2, 2)` -> `(B, 128, 16, W/4)`
   - **Block 3:** `Conv2d(128 -> 256, k=3, p=1) + BatchNorm2d + ReLU + MaxPool2d((4, 1), (4, 1))` -> `(B, 256, 4, W/4)`
   - **Block 4:** `Conv2d(256 -> 512, k=3, p=1) + BatchNorm2d + ReLU + MaxPool2d((4, 1), (4, 1))` -> `(B, 512, 1, W/4)`
3. **Sequence Projection (`self.proj`):** Squeezes height `1`, permutes to `(B, W/4, 512)`, applies `Linear(512, 256)`.
4. **Recurrent Sequence Encoder (`self.rnn`):** 2-layer Bidirectional LSTM (`input_size=256`, `hidden_size=256`, `bidirectional=True`, `batch_first=True`, `dropout=0.2`) -> `(B, W/4, 512)`.
5. **CTC Linear Head (`self.fc`):** `Linear(512, 73)` permuted to `(T = W/4, B, 73)`.
6. **Parameter Count:** `4,350,153` trainable parameters.

![TamilCRNN M1 Architecture](../diagrams/04_tamil_crnn_architecture.png)

## 4. Flask API Routes (`app/main.py`)

| Route | Method | Role |
|---|---|---|
| `/` | `GET` | Serves Jinja2 Web UI (`app/templates/index.html`). |
| `/health` | `GET` | Lightweight liveness probe (`200 {"status": "ok"}`) without loading PyTorch weights. |
| `/api/health` | `GET` | M1 readiness probe (`200` when engine loaded with `73` classes; `503` if unavailable). |
| `/api/ocr/preflight` | `POST` | Non-blocking line-height & quality advisory using `PageSegmenter.assess_image_quality()`. |
| `/api/ocr/document` | `POST` | Primary full-page Tamil OCR endpoint using `TamilFullPageOCR` (`_ocr_processing_lock`). |
| `/api/ocr/test_sample` | `GET` | Diagnostic synthetic page check (returns `404 DIAGNOSTIC_DISABLED` unless debug/test/enabled). |
| `/api/export/txt` | `POST` | Streams UTF-8 NFC plain text attachment (`tamil_recognized_text.txt`). |
| `/api/export/docx` | `POST` | Streams A4 Word document (`tamil_recognized_text.docx`) with `Nirmala UI` + OpenXML `w:cs`. |
| `/api/export/pdf` | `POST` | Streams A4 vector PDF (`tamil_recognized_text.pdf`) embedding `NotoSansTamil-Regular.ttf`. |
| `/api/predict` | `POST` | Retired legacy `uTHCDNet` stub; validates malformed inputs (`400`/`413`/`415`) and returns `503 LEGACY_MODEL_REMOVED`. |

## 5. Threading, Memory Bounds & Security Controls

- **Concurrency Locks:**
  - `_ocr_init_lock` in `app/main.py` ensures thread-safe lazy singleton loading of `TamilFullPageOCR` with `OCR_INIT_RETRY_COOLDOWN_SEC` (`5.0s` default).
  - `_ocr_processing_lock` serializes CPU OCR execution to avoid RAM spikes on multi-request bursts.
  - `_pdf_export_lock` and `_font_lock` in `app/unicode_converter.py` synchronize Matplotlib figure rendering and `ToUnicode` CMap font patching.
- **Input & Decompression-Bomb Protection:**
  - `MAX_CONTENT_LENGTH` defaults to `10 MB` (`MAX_CONTENT_LENGTH_MB=10`).
  - `ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp'}` and `ALLOWED_IMAGE_FORMATS = {'PNG', 'JPEG', 'BMP'}`.
  - Pre-decompression pixel caps: `MAX_OCR_RAW_DIMENSION = 12000`, `MAX_OCR_JPEG_RAW_PIXELS = 100,000,000`, `MAX_OCR_IMAGE_PIXELS = 25,000,000`, `MAX_OCR_IMAGE_DIMENSION = 2200`.
  - Strict export bounds: `MAX_EXPORT_TEXT_CHARS = 500,000` and C0 XML control-character stripping via `sanitize_export_text()`.
- **HTTP Response Headers:** `_apply_no_store_cache_headers` sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: same-origin`, and `Cache-Control: no-store, no-cache, must-revalidate, max-age=0` on `/`, `/api/*`, and `/static/js/*`.

## 6. Frozen Production Assets

| Asset | Size (Bytes) | Verified SHA-256 |
|---|---:|---|
| `checkpoints/crnn/best_model_finetuned_inference_only.pt` | `17,425,083` | `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392` |
| `checkpoints/crnn/best_model.pt` | `17,421,557` | `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb` |
| `reports/tamil_ctc_char_vocab.json` | `2,427` | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` |
| `checkpoints/crnn/tamil_ctc_char_vocab.json` | `2,427` | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` |
