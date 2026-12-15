# Production M1 OCR System — Snapshot & Restoration Guide

- **Project:** Tamil Handwritten Character Recognition and Unicode Conversion System
- **System Version:** Production M1 (Word-Level `TamilCRNN` + Full-Page OCR Pipeline)
- **Target Repository:** https://github.com/kamalakannan675/tamil-handwritten-unicode.git
- **Live Production URL:** https://tamil-handwritten-unicode.onrender.com

> [!NOTE]
> **Historical Snapshot Reconciliation:** This restoration manual was originally created alongside the November 15 production backup (`7577229`) and later updated to align technical specifications (`src/models/crnn.py`), vocabulary schema, local/WSGI entry points (`app.main:app`, `PORT=10000`), and repository-relative links with the verified codebase.

---

## 1. Executive Summary

This document describes the authoritative production configuration of the **TamilCRNN M1** OCR system preserved on the `main` branch. This snapshot ensures complete reproducibility and rapid restoration on any local or cloud environment (e.g., RunPod, Kaggle, Colab, or Render).

The production full-page pipeline operates in multiple stages (**M1** recognizes segmented word crops rather than unsegmented full pages directly):
1. **Document Ingestion & Line Segmentation:** Full document images undergo adaptive Otsu thresholding and horizontal projection profiling with valley refinement to isolate text lines.
2. **Word Segmentation:** Segmented line strips are partitioned into individual word crops via adaptive vertical projection profiling.
3. **Word-Crop Preprocessing:** Each word crop is normalized via ink-density-gated percentile contrast stretching and bilinear height scaling to $H = 64$ while preserving proportional width ($W \in [16, 512]$, aligned to a multiple of 4).
4. **Deep Sequence Recognition (`TamilCRNN M1`):** A 4-stage CNN (`1 -> 64 -> 128 -> 256 -> 512`), `Linear(512, 256)` projection, and 2-layer bidirectional LSTM (`4,350,153` trainable parameters) extract feature sequences and project to 73 CTC output classes.
5. **CTC Greedy Decoding & Unicode Normalization:** CTC greedy collapse strips blank tokens (index `0`) and repeated labels, followed by geminate virama repair, combining-mark safety checks, and Unicode NFC normalization.

*(Historical note: Earlier snapshots included a legacy isolated-character route on `POST /api/predict` powered by `uTHCDNet` across 156 fixed classes; that legacy model has since been removed from the M1-only repository and `/api/predict` returns HTTP `503 LEGACY_MODEL_REMOVED`. Active runtime inference defaults to `checkpoints/crnn/best_model_finetuned_inference_only.pt`, while the base Epoch-21 M1 checkpoint remains at `checkpoints/crnn/best_model.pt`.)*

---

## 2. Checkpoint Provenance & Cryptographic Verification

The production M1 model weights are strictly frozen and tracked via **Git Large File Storage (Git LFS)**.

| Parameter | Specification |
|---|---|
| **Checkpoint Path** | `checkpoints/crnn/best_model.pt` |
| **Model Architecture** | `TamilCRNN` (`src/models/crnn.py`) |
| **Exact File Size** | `17,421,557 bytes` (~16.61 MiB) |
| **SHA-256 Checksum** | `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB` |
| **Git LFS Tracked** | Yes (`.gitattributes`: `*.pt filter=lfs diff=lfs merge=lfs -text`) |
| **Training Dataset** | IIIT-INDIC-HW Tamil Word Dataset (`73` CTC tokens; excluded from GitHub clones and not required for runtime inference) |
| **Historical Backup Verification** | `pytest tests/test_render_ocr_production.py` (`10 passed` in the Nov 15 snapshot run) |

### Integrity Verification Command
To verify that your downloaded checkpoint matches the authoritative production weights:

```bash
# Linux / macOS:
sha256sum checkpoints/crnn/best_model.pt

# Windows (PowerShell):
(Get-FileHash -Algorithm SHA256 checkpoints/crnn/best_model.pt).Hash
```
Expected output:
```text
CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB
```

---

## 3. Vocabulary & CTC Configuration

The model outputs probability distributions across **73 discrete token classes**:
- **Index 0:** `<blank>` (CTC blank symbol, used to separate repeating glyphs).
- **Indices 1 – 72:** ASCII hyphen `-` and 71 Tamil Unicode characters, combining vowel signs, *pulli* (*virama*), digits, and auxiliary symbols.

Vocabulary files in the repository:
- `reports/tamil_ctc_char_vocab.json` *(active runtime default loaded by `app/main.py` and `src/ocr/full_page_ocr.py`)*
- `checkpoints/crnn/tamil_ctc_char_vocab.json` *(identical 73-token checkpoint-adjacent copy)*

Verified JSON vocabulary structure:
```json
{
  "blank_token": "<blank>",
  "blank_id": 0,
  "num_tokens": 73,
  "char2idx": {
    "<blank>": 0,
    "-": 1,
    "ஃ": 2,
    "...": 72
  },
  "idx2char": {
    "0": "<blank>",
    "1": "-",
    "2": "ஃ",
    "...": "72"
  }
}
```

---

## 4. Model Architecture (`TamilCRNN`)

Defined in [src/models/crnn.py](../src/models/crnn.py):

```text
INPUT: (B, 1, 64, W)  [Grayscale normalized word tensor, W clamped to 16..512, multiple of 4]
  │
  ├─ Block 1: Conv2d(1 -> 64, 3x3, pad=1) + BatchNorm2d(64) + ReLU + MaxPool2d(2, 2)       -> (B, 64, 32, W/2)
  ├─ Block 2: Conv2d(64 -> 128, 3x3, pad=1) + BatchNorm2d(128) + ReLU + MaxPool2d(2, 2)    -> (B, 128, 16, W/4)
  ├─ Block 3: Conv2d(128 -> 256, 3x3, pad=1) + BatchNorm2d(256) + ReLU + MaxPool2d((4,1))  -> (B, 256, 4, W/4)
  ├─ Block 4: Conv2d(256 -> 512, 3x3, pad=1) + BatchNorm2d(512) + ReLU + MaxPool2d((4,1))  -> (B, 512, 1, W/4)
  │
  ├─ Squeeze height (H=1) & Permute                                                         -> (B, W/4, 512)
  ├─ Linear Projection: Linear(512 -> 256)                                                  -> (B, W/4, 256)
  ├─ Bidirectional LSTM (2 layers, hidden_size=256, dropout=0.2, batch_first=True)          -> (B, W/4, 512)
  └─ CTC Head: Linear(512 -> 73) & Permute                                                  -> (W/4, B, 73)
```

- **Trainable Parameters:** `4,350,153`
- **State-Dictionary Tensor Elements:** `4,352,077` *(includes BatchNorm buffers)*

> [!NOTE]
> **Superseded Historical Architecture Description:** The original November 15 draft of this document inaccurately illustrated a 5-layer CNN starting at 32 channels (`1->32->64->128->128->256` + `AdaptiveAvgPool2d`) with `4,354,825` parameters. That description is superseded by the verified `src/models/crnn.py` architecture and `checkpoints/crnn/best_model.pt` weights above.

---

## 5. Full-Page OCR Pipeline Flow

The end-to-end full-page engine is implemented in [src/ocr/full_page_ocr.py](../src/ocr/full_page_ocr.py):

```text
                   Input Document Image
                            │
                            ▼
              ┌───────────────────────────┐
              │ PageSegmenter             │
              │ - Otsu Binarization       │
              │ - Horizontal Projection   │
              │ - Line Strip Extraction   │
              └─────────────┬─────────────┘
                            │ (Lines)
                            ▼
              ┌───────────────────────────┐
              │ Word Segmenter            │
              │ - Vertical Projection     │
              │ - Word Crop Bounding Boxes│
              └─────────────┬─────────────┘
                            │ (Word Crops)
                            ▼
              ┌───────────────────────────┐
              │ Preprocessing             │
              │ - Ink-density percentile  │
              │ - Resize H=64, W in 16..512│
              │ - Batch Tensor (1,1,64,W) │
              └─────────────┬─────────────┘
                            │
                            ▼
              ┌───────────────────────────┐
              │ TamilCRNN Forward Pass    │
              │ - Logits: (T, 1, 73)      │
              │ - Argmax                  │
              └─────────────┬─────────────┘
                            │
                            ▼
              ┌───────────────────────────┐
              │ CTC Post-Processing       │
              │ - ctc_greedy_decode       │
              │ - repair_geminate_virama  │
              │ - assemble_line_words     │
              │ - unicodedata.normalize   │
              └─────────────┬─────────────┘
                            │
                            ▼
             Clean Unicode Tamil Text Output
```

---

## 6. Local Setup and Reproduction

### Prerequisites
- Python 3.10 or 3.11
- Git with **Git LFS** installed (`git lfs install`)
- Standard Python wheel dependencies from `requirements.txt` (`NumPy`, `Pillow`, `SciPy`; no OpenCV required)

### 1. Clone Repository & Pull LFS Objects
```bash
git clone https://github.com/kamalakannan675/tamil-handwritten-unicode.git
cd tamil-handwritten-unicode

# Ensure LFS weights are fully pulled
git lfs install
git lfs pull
```

### 2. Set Up Virtual Environment & Dependencies
```bash
python -m venv venv

# On Linux / macOS:
source venv/bin/activate

# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# Install requirements:
pip install --upgrade pip
pip install -r requirements.txt
pip install pytest
```

### 3. Verify Checkpoint & Model Loading
Run this rapid Python verification test (works directly from a fresh GitHub clone without any training dataset):

```python
import torch
from src.data.vocab import TamilCTCCharacterVocabulary
from src.models.crnn import TamilCRNN
from src.inference.ctc_decoder import ctc_greedy_decode

# 1. Load Vocab
vocab = TamilCTCCharacterVocabulary("reports/tamil_ctc_char_vocab.json")
print(f"[OK] Vocabulary loaded: {len(vocab)} classes (blank_id: {vocab.blank_id})")

# 2. Instantiate Architecture
model = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=256)

# 3. Load Checkpoint
ckpt = torch.load("checkpoints/crnn/best_model.pt", map_location="cpu", weights_only=False)
state_dict = ckpt["model_state_dict"] if "model_state_dict" in ckpt else ckpt
model.load_state_dict(state_dict)
model.eval()
print("[OK] Checkpoint loaded successfully into TamilCRNN!")

# 4. Dummy Inference
dummy_x = torch.zeros(1, 1, 64, 128)
with torch.no_grad():
    logits = model(dummy_x) # (W/4, B, num_classes)
pred_text = ctc_greedy_decode(logits, vocab)
print(f"[OK] Dummy inference passed: shape={logits.shape}, decoded text={pred_text}")
```

### 4. Run Automated Integration Test Suite
```bash
pytest tests/test_render_ocr_production.py -v
```

---

## 7. Web Application Deployment & Execution

### Local Development Server
```bash
python app/main.py
```
- **Default Local URL:** `http://localhost:10000` (`app/main.py` defaults to `PORT=10000` on `0.0.0.0` with `debug=False`; neither `run.py` nor `wsgi.py` exists in the repository).
- **Port Override:** Set the `PORT` environment variable before launch (for example, `PORT=5000` on Linux/macOS or `$env:PORT=5000` in Windows PowerShell) to run on a different port.

### Production WSGI Server (Gunicorn — `Procfile` & `render.yaml`)
```bash
gunicorn app.main:app --config gunicorn.conf.py
```
- `gunicorn.conf.py` binds `0.0.0.0:$PORT` (default `10000`) with `workers = 1`, `threads = 2`, `timeout = 120`, `keepalive = 5`, and `max_requests = 0`.
- Or with explicit custom flags:
```bash
gunicorn app.main:app --bind 0.0.0.0:8000 --workers 1 --threads 2 --timeout 120
```

*Note on Threading:* Full-page OCR execution in `app/main.py` is serialized via a standard non-reentrant threading mutex (`_ocr_processing_lock = threading.Lock()`) alongside bounded PyTorch CPU threads (`torch.set_num_threads(1)`), preventing memory oversubscription on low-RAM containers.

---

## 8. Restoration on Cloud GPU (Kaggle / RunPod / Colab)

When restoring the repository on an external environment:

```bash
# 1. Clone repository
git clone https://github.com/kamalakannan675/tamil-handwritten-unicode.git
cd tamil-handwritten-unicode

# 2. Pull model binary
git lfs pull

# 3. Verify SHA-256
sha256sum checkpoints/crnn/best_model.pt
# Expected: CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB

# 4. Install requirements
pip install -r requirements.txt pytest

# 5. Run production OCR sanity check (does not require training dataset)
pytest tests/test_render_ocr_production.py -v
```
*(Note: The `5.12 GB` `datasets/raw/tamil_word_dataset.zip` training archive is excluded from GitHub clones and must be supplied separately only if retraining or running `RUN_SLOW_ZIP_TEST=1` dataset loader tests.)*
