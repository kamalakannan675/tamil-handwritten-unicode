# PRODUCTION MODEL LOCK — TamilCRNN M1

**Status:** **LOCKED — FINAL AND ONLY PRODUCTION FULL-PAGE OCR MODEL**  
**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Repository:** `https://github.com/kamalakannan675/tamil-handwritten-unicode.git`  

---

## 1. Authoritative Production Checkpoints

| Property | Active Runtime Checkpoint | Base Epoch-21 Checkpoint |
|---|---|---|
| **Model Architecture** | **TamilCRNN M1** (`src/models/crnn.py`) | **TamilCRNN M1** (`src/models/crnn.py`) |
| **Checkpoint Path** | `checkpoints/crnn/best_model_finetuned_inference_only.pt` | `checkpoints/crnn/best_model.pt` |
| **Checkpoint File Size** | `17,425,083 bytes` (~16.62 MB) | `17,421,557 bytes` (~16.61 MB) |
| **Verified SHA-256** | `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392` | `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB` |
| **Git LFS Tracked** | Yes (`.gitattributes`: `*.pt filter=lfs diff=lfs merge=lfs -text`) | Yes |

*(Base Epoch-21 `best_model.pt` validation metrics: `val_loss=0.063329`, `val_cer=0.010057`, `val_wer=0.073461`, `val_acc=0.926539` across `11,598` words; active runtime inference uses `best_model_finetuned_inference_only.pt` loaded with `weights_only=True`.)*

---

## 2. Verified Model Architecture (`src/models/crnn.py`)

- **Input Tensor:** `(B, 1, 64, W)` — Grayscale normalized word crop (`ink=1.0, background=0.0`), $H=64$, $W \in [16, 512]$ padded to multiple of 4.
- **CNN Feature Extractor:** 4 blocks `Conv2d + BatchNorm2d + ReLU + MaxPool2d` (`1 -> 64 -> 128 -> 256 -> 512`).
- **Projection & Sequence Modeling:** `Linear(512, 256)` + 2-layer Bidirectional LSTM (`hidden_size=256`, `dropout=0.2`).
- **Linear Classifier:** `Linear(512, 73)` (`4,350,153` trainable parameters).

---

## 3. Verified Vocabulary & CTC Decoding Configuration

- **Authoritative Runtime Vocabulary Path:** `reports/tamil_ctc_char_vocab.json`
- **Checkpoint-Adjacent Copy:** `checkpoints/crnn/tamil_ctc_char_vocab.json`
- **Class Count:** `73` (`num_tokens: 73`, blank index `0` = `"<blank>"`, 72 Tamil/hyphen tokens).
- **CTC Decoder:** `ctc_greedy_decode(logits, vocab, blank_idx=0)` followed by `unicodedata.normalize('NFC', ...)`.

---

## 4. Production API Endpoints Using M1

| Route | Method | Implementation | Role |
|---|---|---|---|
| `/` | `GET` | `app/main.py` (`index()`) | Web UI (`app/templates/index.html`, `/static/js/app.js`) |
| `/health` | `GET` | `app/main.py` (`health_check()`) | Lightweight liveness probe (`200`) |
| `/api/health` | `GET` | `app/main.py` (`health()`) | M1 readiness probe (`200` when ready, `503` otherwise) |
| `/api/ocr/preflight` | `POST` | `app/main.py` (`ocr_preflight()`) | Preflight quality check via `PageSegmenter.assess_image_quality` |
| `/api/ocr/document` | `POST` | `app/main.py` (`ocr_document()`) | Primary Production Full-Page OCR via M1 `TamilFullPageOCR` |
| `/api/ocr/test_sample` | `GET` | `app/main.py` (`test_sample()`) | Diagnostic route (`404 DIAGNOSTIC_DISABLED` unless debug/testing/enabled) |
| `/api/export/txt`, `/docx`, `/pdf` | `POST` | `app/main.py` + `app/unicode_converter.py` | Export UTF-8 TXT, DOCX, PDF (bundled `NotoSansTamil-Regular.ttf`) |
| `/api/predict` | `POST` | `app/main.py` (`predict()`) | Retired legacy stub (`400`/`413`/`415` validation, `503 LEGACY_MODEL_REMOVED`) |

---

## 5. Protected Files (Must NOT Be Altered or Restored Legacy Files Reintroduced)

- `checkpoints/crnn/best_model_finetuned_inference_only.pt` and `checkpoints/crnn/best_model.pt`
- `reports/tamil_ctc_char_vocab.json` and `checkpoints/crnn/tamil_ctc_char_vocab.json`
- `app/`, `src/`, `Procfile`, `render.yaml`, `gunicorn.conf.py`, `requirements.txt`, `requirements-dev.txt`, `android_server.sh`, `tests/`
- Do **NOT** restore removed legacy `model/`, `app/inference.py`, `uTHCDNet`, or `isolated_files/`.
