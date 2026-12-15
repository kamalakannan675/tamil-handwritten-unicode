# Model Checkpoint Inventory & Dependency Audit

**Audit Date:** 2026-12-05  
**Active Root:** `/storage/emulated/0/Tamil-Handwritten-OCR`  
**Inspection Method:** Safe `torch.load(..., map_location="cpu", weights_only=True)` + `sha256sum`

---

## 1. Checkpoint Summary Table

| Checkpoint | Current Location | Status on Disk | Exact Size (Bytes) | Verified SHA-256 | Architecture & Params | `weights_only=True` Load | Active Runtime Usage |
|---|---|---|---|---|---|---|---|
| **Active Production M1 (Fine-Tuned Inference-Only)** | `checkpoints/crnn/best_model_finetuned_inference_only.pt` | **Binary Downloaded (LFS)** | `17,425,083` | `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392` | `TamilCRNN` (`4,350,153` trainable params; `73` classes; `hidden_size=256`; Epoch `6`) | **PASS** (`48` tensors) | **Primary Default** in `app/main.py` & `render.yaml` |
| **Base Production M1** | `checkpoints/crnn/best_model.pt` | **Binary Downloaded (LFS)** | `17,421,557` | `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb` | `TamilCRNN` (`4,350,153` trainable params; `73` classes; `hidden_size=256`; Epoch `21`) | **PASS** (`48` tensors) | Base M1 reference & default arg in `TamilFullPageOCR` |
| **Fine-Tuned Training Candidate** | *(Historical path: `experiments/tamil_ocr_complete_optimization/checkpoints/finetuned_candidate/best_model_finetuned.pt`)* | **Not in GitHub Clone** (gitignored `.pt`) | Historical: `52,255,836` | Historical: `68c07de4...` | `TamilCRNN` + optimizer state | N/A | Excluded from Git/runtime (training-only) |
| **Legacy 154 MiB Isolated-Character CNN** | `model/checkpoints/best_model.pt` *(also verified inside reference ZIP `tamil-handwritten-unicode-main.zip`)* | **134-byte LFS Pointer on Disk** (binary verified from ZIP) | `161,649,013` (binary) / `134` (pointer) | `9f22a8c76278dae97e2741c0267af2356d9105c03e04dad8d88189de3dd5cf4e` | `uTHCDNet` (`13,469,724` params; `156` classes; Epoch `15`) | **PASS** (`10` tensors + Adam optimizer state) | Legacy `POST /api/predict` (`app/inference.py`), `model/evaluate.py`, `scripts/create_sample_predictions.py` |

---

## 2. Detailed Audit of 154 MiB `model/checkpoints/best_model.pt`

Inspected safely inside `/storage/emulated/0/Download/tamil-handwritten-unicode-main.zip` (`tamil-handwritten-unicode-main/model/checkpoints/best_model.pt`) with `torch.load(..., map_location='cpu', weights_only=True)`:
- **Exact Size & SHA-256:** `161,649,013` bytes (`154.16 MiB`), SHA-256 `9f22a8c76278dae97e2741c0267af2356d9105c03e04dad8d88189de3dd5cf4e` (matches the 134-byte LFS pointer OID `100%`).
- **Checkpoint Keys:** `['epoch', 'model_state_dict', 'optimizer_state_dict', 'val_acc', 'val_loss', 'num_classes', 'arch']`.
- **Architecture & Parameters:** `arch='uTHCDNet'`, `num_classes=156`, `epoch=15`, `val_acc=96.3659%`, `val_loss=0.133227`.
  - `state_dict` (`10` tensors, **`13,469,724`** total elements):
    - `conv1.weight (32, 1, 3, 3)`, `conv1.bias (32,)`
    - `conv2.weight (64, 32, 3, 3)`, `conv2.bias (64,)`
    - `fc1.weight (1024, 12544)`, `fc1.bias (1024,)` *(12.85M params = ~49 MiB FP32)*
    - `fc2.weight (512, 1024)`, `fc2.bias (512,)`
    - `fc3.weight (156, 512)`, `fc3.bias (156,)`
- **Why It Is 154 MiB:** `optimizer_state_dict` stores Adam momentum buffers (`exp_avg`, `exp_avg_sq`) for all `13.47M` parameters (~108 MiB of the 154 MiB file).
- **Code & Route References:**
  - `app/inference.py` (`OCRInferenceEngine`) -> `POST /api/predict` in `app/main.py`
  - `model/evaluate.py`, `scripts/create_sample_predictions.py`, `scripts/verify_release.py`
  - `tests/test_app.py` (6 `/api/predict` tests; 3 validation tests pass with `400`, 3 inference tests return `503` when pointer is un-pulled).
- **Production Requirement & Disposition:**
  - **NOT required** by the Web UI (`/`), `/health`, `/api/health`, `/api/ocr/preflight`, `/api/ocr/document`, `/api/ocr/test_sample`, or `/api/export/{txt,docx,pdf}`.
  - **DO NOT DELETE** (protected by `PRODUCTION_PROTECTION_RULES.md` and `POST /api/predict` contract). On Android mobile, keeping the 134-byte LFS pointer avoids consuming 154 MiB of storage and RAM while `/api/predict` cleanly returns `503 Model unavailable`.

---

## 3. Vocabulary Verification

- **`reports/tamil_ctc_char_vocab.json`** & **`checkpoints/crnn/tamil_ctc_char_vocab.json`**: Both verified present (`2,427` bytes each), `73` tokens (`blank_id=0`, token `"<blank>"`, `71` Tamil Unicode characters/marks + `"-"`).
