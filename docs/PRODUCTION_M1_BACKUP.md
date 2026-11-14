# Production M1 OCR System — Snapshot & Restoration Guide

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**System Version:** Production M1 (Word-Level TamilCRNN + Full-Page OCR Pipeline)  
**Target Repository:** https://github.com/kamalakannan675/tamil-handwritten-unicode.git  
**Live Production URL:** https://tamil-handwritten-unicode.onrender.com  

---

## 1. Executive Summary

This document describes the authoritative production configuration of the **TamilCRNN M1** OCR system preserved on the `main` branch. This snapshot ensures complete reproducibility and rapid restoration on any local or cloud environment (e.g., RunPod, Kaggle, Colab, or Render).

The production system operates a multi-stage pipeline:
1. **Document Ingestion & Line Segmentation:** Full document images undergo adaptive Otsu thresholding and horizontal projection profiling with shoulder/valley detection to isolate text lines.
2. **Word Segmentation:** Segmented line strips are partitioned into individual word crops via adaptive vertical projection profiling.
3. **Word-Crop Preprocessing:** Each word crop is normalized via percentile-based illumination leveling and bilinear height scaling to $H = 64$ while preserving proportional width.
4. **Deep Sequence Recognition:** A 4.35M-parameter CNN-BiLSTM network (`TamilCRNN`) extracts convolutional feature sequences, models bidirectional temporal dependencies, and projects to 73 CTC output classes.
5. **CTC Greedy Decoding & Unicode Normalization:** CTC greedy collapse strips blank tokens (index 0) and repeated labels, followed by geminate virama repair, combining-mark safety checks, and Unicode NFC normalization.

---

## 2. Checkpoint Provenance & Cryptographic Verification

The production M1 model weights are strictly frozen and tracked via **Git Large File Storage (Git LFS)**.

| Parameter | Specification |
|---|---|
| **Checkpoint Path** | `checkpoints/crnn/best_model.pt` |
| **Model Architecture** | `TamilCRNN` (`src/models/crnn.py`) |
| **Exact File Size** | `17,421,557 bytes` (~16.61 MB) |
| **SHA-256 Checksum** | `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB` |
| **Git LFS Tracked** | Yes (`.gitattributes`: `checkpoints/crnn/*.pt filter=lfs diff=lfs merge=lfs -text`) |
| **Training Dataset** | Word-level Tamil handwritten dataset (~73 classes) |
| **Evaluation Metrics** | Validated via `pytest tests/test_render_ocr_production.py` (100% pass) |

### Integrity Verification Command
To verify that your downloaded checkpoint matches the authoritative production weights:

```bash
# Linux / macOS:
sha256sum checkpoints/crnn/best_model.pt

# Windows (PowerShell):
(Get-FileHash -Algorithm SHA256 checkpoints/crnn/best_model.pt).Hash
```
Expected output:
```
CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB
```

---

## 3. Vocabulary & CTC Configuration

The model outputs probability distributions across **73 discrete token classes**:
- **Index 0:** `<blank>` (CTC blank symbol, used to separate repeating glyphs).
- **Indices 1 – 72:** Distinct Tamil Unicode characters, combining vowel signs, pulli (virama), and auxiliary symbols.

Authoritative vocabulary files:
- `checkpoints/crnn/tamil_ctc_char_vocab.json`
- `reports/tamil_ctc_char_vocab.json`

Vocabulary structure:
```json
{
  "blank_id": 0,
  "classes": [
    "<blank>",
    "\u0b85",
    "\u0b86",
    ...
  ],
  "char_to_id": { ... },
  "id_to_char": { ... },
  "num_classes": 73
}
```

---

## 4. Model Architecture (`TamilCRNN`)

Defined in [src/models/crnn.py](file:///d:/Projects/Tamil_Handwritten_Unicode_Project/src/models/crnn.py):

```
INPUT: (B, 1, 64, W)  [Grayscale normalized tensor, W clamped to 16..512, multiple of 4]
  │
  ├─ Conv2D(1 -> 32, 3x3, pad=1) + BatchNorm2d + ReLU
  ├─ MaxPool2d(2, 2)                                 -> (B, 32, 32, W/2)
  │
  ├─ Conv2D(32 -> 64, 3x3, pad=1) + BatchNorm2d + ReLU
  ├─ MaxPool2d(2, 2)                                 -> (B, 64, 16, W/4)
  │
  ├─ Conv2D(64 -> 128, 3x3, pad=1) + BatchNorm2d + ReLU
  ├─ Conv2D(128 -> 128, 3x3, pad=1) + BatchNorm2d + ReLU
  ├─ MaxPool2d((2, 1), (2, 1))                       -> (B, 128, 8, W/4)
  │
  ├─ Conv2D(128 -> 256, 3x3, pad=1) + BatchNorm2d + ReLU
  ├─ MaxPool2d((2, 1), (2, 1))                       -> (B, 256, 4, W/4)
  │
  ├─ AdaptiveAvgPool2d((1, None))                    -> (B, 256, 1, W/4)
  ├─ Squeeze height & Permute                        -> (W/4, B, 256)
  │
  ├─ Bidirectional LSTM (2 layers, hidden=256)       -> (W/4, B, 512)
  │
  └─ Linear(512 -> 73)                               -> (W/4, B, 73)
```

**Total Trainable Parameters:** 4,354,825.

---

## 5. Full-Page OCR Pipeline Flow

The end-to-end full page engine is implemented in [src/ocr/full_page_ocr.py](file:///d:/Projects/Tamil_Handwritten_Unicode_Project/src/ocr/full_page_ocr.py):

```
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
              │ - Illumination percentile │
              │ - Resize to H=64          │
              │ - Batch Tensor (1,1,64,W) │
              └─────────────┬─────────────┘
                            │
                            ▼
              ┌───────────────────────────┐
              │ TamilCRNN Forward Pass    │
              │ - Logits: (T, 1, 73)      │
              │ - Argmax / Softmax        │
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
- Python 3.10, 3.11, or 3.12
- Git with **Git LFS** installed (`git lfs install`)
- C++ build tools / OpenCV dependencies (standard OS packages)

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
Run this rapid Python verification test:

```python
import torch
from src.data.vocab import TamilCTCCharacterVocabulary
from src.models.crnn import TamilCRNN
from src.inference.ctc_decoder import ctc_greedy_decode

# 1. Load Vocab
vocab = TamilCTCCharacterVocabulary("checkpoints/crnn/tamil_ctc_char_vocab.json")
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

### 4. Run Automated Test Suite
```bash
pytest tests/test_render_ocr_production.py -v
```
All 10 tests should pass cleanly.

---

## 7. Web Application Deployment & Execution

### Local Development Server
```bash
python app/main.py
```
Default URL: `http://localhost:5000`

### Production WSGI Server (Gunicorn)
```bash
gunicorn -c gunicorn.conf.py wsgi:app
```
Or with custom binding:
```bash
gunicorn app.main:app --bind 0.0.0.0:8000 --workers 1 --threads 4 --timeout 120
```

*Note on Threading:* Model inference in production is synchronized with a reentrant lock (`_ocr_processing_lock`) in `app/main.py` to prevent memory oversubscription on low-RAM containers.

---

## 8. Restoration on Cloud GPU (Kaggle / RunPod / Colab)

When transferring to an external GPU cluster for research or further development:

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

# 5. Run sanity check
pytest tests/test_render_ocr_production.py -v
```
This restores the exact baseline state guaranteed by this backup.
