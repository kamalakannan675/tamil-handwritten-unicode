# PRODUCTION MODEL LOCK — TamilCRNN M1

**Status:** **LOCKED — FINAL AND ONLY PRODUCTION FULL-PAGE OCR MODEL**  
**Lock Date:** 2026-12-02  
**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Repository:** `https://github.com/kamalakannan675/tamil-handwritten-unicode.git`  
**Production URL:** `https://tamil-handwritten-unicode.onrender.com`

---

## 1. Authoritative Production Checkpoint

| Property | Verified Value |
|---|---|
| **Final Production Model** | **TamilCRNN M1** (`src/models/crnn.py`) |
| **Checkpoint Path** | `checkpoints/crnn/best_model.pt` |
| **Checkpoint File Size** | `17,421,557 bytes` (~16.61 MB) |
| **Expected SHA-256** | `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB` |
| **Actual Verified SHA-256** | `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB` |
| **Hash Verification** | **100% EXACT MATCH** |
| **Saved Training Epoch** | Epoch 21 (`hidden_size=256`, `num_classes=73`, `vocab_size=73`) |
| **Checkpoint Validation Metrics** | `val_loss=0.063329`, `val_cer=0.010057`, `val_wer=0.073461`, `val_acc=0.926539` (`num_samples=11598`) |
| **Git LFS Tracked** | Yes (`.gitattributes`: `*.pt filter=lfs diff=lfs merge=lfs -text`) |

*(Note: Historical test evaluation JSON archived at `isolated_files/old_reports/checkpoints_crnn/evaluation_crnn_test.json` recorded 16,184 test samples: `cer=0.011254`, `wer=0.080264`, `exact_match_accuracy=0.919736`.)*

---

## 2. Verified Model Architecture (`src/models/crnn.py`)

Verified directly from `TamilCRNN` source code in `src/models/crnn.py`:

- **Input Tensor:** `(B, 1, 64, W)` — Grayscale normalized word crop (`ink=1.0, background=0.0`), $H=64$, $W \in [16, 512]$ padded to multiple of 4.
- **CNN Feature Extractor (`self.cnn`):**
  1. Block 1: `Conv2d(1, 64, 3, stride=1, padding=1)` $\to$ `BatchNorm2d(64)` $\to$ `ReLU` $\to$ `MaxPool2d(2, 2)` $\to (B, 64, 32, W/2)$
  2. Block 2: `Conv2d(64, 128, 3, stride=1, padding=1)` $\to$ `BatchNorm2d(128)` $\to$ `ReLU` $\to$ `MaxPool2d(2, 2)` $\to (B, 128, 16, W/4)$
  3. Block 3: `Conv2d(128, 256, 3, stride=1, padding=1)` $\to$ `BatchNorm2d(256)` $\to$ `ReLU` $\to$ `MaxPool2d((4, 1), (4, 1))` $\to (B, 256, 4, W/4)$
  4. Block 4: `Conv2d(256, 512, 3, stride=1, padding=1)` $\to$ `BatchNorm2d(512)` $\to$ `ReLU` $\to$ `MaxPool2d((4, 1), (4, 1))` $\to (B, 512, 1, W/4)$
- **Projection & Sequence Modeling:**
  - `self.proj = Linear(512, 256)` $\to (B, W/4, 256)$
  - `self.rnn = LSTM(input_size=256, hidden_size=256, num_layers=2, bidirectional=True, batch_first=True, dropout=0.2)` $\to (B, W/4, 512)$
- **Linear Classifier:**
  - `self.fc = Linear(512, 73)` $\to$ permuted to `(T, B, 73)` where `T = W // 4`.
- **Verified Parameter Counts (inspected with PyTorch on `best_model.pt`):**
  - Trainable parameters: **4,350,153**
  - Total tensor elements in `state_dict` (including BatchNorm buffers): **4,352,077**

*(Clarification vs historical note: `docs/PRODUCTION_M1_BACKUP.md` informally sketched a 5-conv diagram starting at 32 channels; the authoritative `src/models/crnn.py` implementation uses the 4-block 64→128→256→512 VGG-style CNN documented above.)*

---

## 3. Verified Vocabulary & CTC Decoding Configuration

- **Authoritative Runtime Vocabulary Path:** `reports/tamil_ctc_char_vocab.json` (used by `app/main.py` lines 80 & 191, and `src/ocr/full_page_ocr.py` line 130).
- **Backup/Checkpoint-Adjacent Copy:** `checkpoints/crnn/tamil_ctc_char_vocab.json` (used by test scripts and deployment checks).
- **Class Count:** **73** (`num_tokens: 73`).
- **CTC Blank Token:** Index `0` (`"<blank>"`).
- **Character Classes (Indices 1–72):** 71 Tamil Unicode glyphs/combining marks + 1 hyphen (`"-"`).
- **CTC Decoder (`src/inference/ctc_decoder.py`):** `ctc_greedy_decode(logits, vocab, blank_idx=0)` followed by `unicodedata.normalize('NFC', ...)`.

---

## 4. Production Inference Entry Points & Full-Page OCR Pipeline

1. **Full-Page OCR Engine (`src/ocr/full_page_ocr.py` -> `TamilFullPageOCR`):**
   - Loads `checkpoints/crnn/best_model.pt` and `reports/tamil_ctc_char_vocab.json` on CPU (`device='cpu'` in `app/main.py`).
   - Segmentation (`src/ocr/page_segmentation.py` -> `PageSegmenter`): Otsu adaptive binarization, perimeter-based boundary artifact filtering, inter-line ruling detection, horizontal projection line segmentation with shoulder/valley detection and bounded line cropping, and adaptive vertical projection word segmentation.
   - Word crop preprocessing (`preprocess_word_crop`): grayscale, ink-density-gated adaptive percentile illumination stretch, aspect-ratio-preserving bilinear resize to `H=64` with width clamped to `[16, 512]` and padded to multiple of 4, inverted to `[0.0, 1.0]` (`ink=1.0`).
   - Word inference (`recognize_word_crop`): `TamilCRNN` forward pass $\to$ `ctc_greedy_decode(..., blank_idx=0)` $\to$ `repair_geminate_virama` $\to$ `unicodedata.normalize('NFC', ...)`.
   - Line reconstruction (`assemble_line_words`): attaches orphaned leading combining marks to preceding tokens $\to$ NFC normalization $\to$ `validate_tamil_unicode_sequence` advisory anomaly reporting. Word re-fusion remains **disabled by default** (`is_word_refusion_enabled()` checks `ENABLE_WORD_REFUSION`).
2. **WSGI / Web Server Entry Points:**
   - `Procfile` / `render.yaml`: `gunicorn app.main:app --config gunicorn.conf.py`
   - `app/main.py`: Single-worker CPU inference protected by `_ocr_processing_lock` + `release_system_memory()`.

---

## 5. Production API Endpoints Using M1 (and Auxiliary Endpoints)

| Route | Method | Implementation | Role |
|---|---|---|---|
| `/` | `GET` | `app/main.py` (`index()`) | Web UI (`app/templates/index.html`, `/static/js/app.js`) |
| `/health` | `GET` | `app/main.py` (`health_check()`) | Lightweight Render health probe |
| `/api/health` | `GET` | `app/main.py` (`health()`) | Loads M1 `TamilFullPageOCR`, verifies `best_model.pt` & `reports/tamil_ctc_char_vocab.json` |
| `/api/ocr/preflight` | `POST` | `app/main.py` (`ocr_preflight()`) | Uses M1 engine's `PageSegmenter.assess_image_quality` |
| `/api/ocr/document` | `POST` | `app/main.py` (`ocr_document()`) | **Primary Production Full-Page OCR** via M1 `TamilFullPageOCR.process_document()` |
| `/api/ocr/test_sample` | `GET` | `app/main.py` (`test_sample()`) | Diagnostic route exercising M1 `TamilFullPageOCR.process_document()` |
| `/api/export/txt`, `/docx`, `/pdf` | `POST` | `app/main.py` + `app/unicode_converter.py` | Export UTF-8 TXT, DOCX, PDF (with bundled `NotoSansTamil-Regular.ttf`) |
| `/api/predict` | `POST` | `app/main.py` + `app/inference.py` | Legacy 156-class isolated-character endpoint (`uTHCDNet` + `model/checkpoints/best_model.pt`) |

---

## 6. Explicit Non-Production Declaration & Protected Files

**EXPLICIT STATEMENT:**  
Experimental models — including `experiments/m1_phase07_line_crnn` (74-class Line CRNN), `best_model_u14_indic_hw_uc.pt`, `u16_dual_dataset` (`best_model_u16d.pt`), `u20_numeral_restoration`, `poc_crnn_overfit.pt`, and candidate-exposure/language-rescoring prototypes — are **NOT** production models, have **NOT** been authorized to replace M1, and have been isolated under `isolated_files/`.

### Files That Must NEVER Be Moved or Deleted
- `checkpoints/crnn/best_model.pt`
- `checkpoints/crnn/tamil_ctc_char_vocab.json`
- `reports/tamil_ctc_char_vocab.json`
- `datasets/raw/tamil_word_dataset.zip`
- `app/` (`main.py`, `inference.py`, `preprocessing.py`, `unicode_converter.py`, `templates/`, `static/`)
- `src/` (`models/crnn.py`, `ocr/full_page_ocr.py`, `ocr/page_segmentation.py`, `data/vocab.py`, `data/dataset.py`, `inference/ctc_decoder.py`, `inference/evaluate_crnn.py`, `training/train_crnn.py`)
- `model/` active runtime modules (`__init__.py`, `model.py`, `preprocessing.py`, `unicode_mapping.py`, `checkpoints/best_model.pt`)
- `Procfile`, `render.yaml`, `gunicorn.conf.py`, `requirements.txt`
- `tests/` production regression suite and `outputs/verification/sample_testing_after_pdf_change/`, `outputs/verification/hand-written.png`.
