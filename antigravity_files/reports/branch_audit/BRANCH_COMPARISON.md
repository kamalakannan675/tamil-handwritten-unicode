# Branch Technical Comparison

**Audit Date:** 2026-12-05  
**Reference Baseline:** `origin/main` (`8183c6073adfe30ad14bef8d29ed330f659df8a8`)

---

## 1. Merged Feature & Experiment Branches (Already in `origin/main`)

All 5 merged branches (`feature/crnn-tamil-word-recognition`, `feature/real-world-ocr-enhancements`, `experiment/m1-accuracy-optimization`, `experiment/m1-cloud-finetuning-phase2`, `experiment/tamil-ocr-complete-optimization`) are ancestors of `origin/main` (`Ahead: 0`). Their contributions are already unified in `main`:
- **Architecture & Checkpoint:** `TamilCRNN` (`src/models/crnn.py`), 73-class CTC vocab (`reports/tamil_ctc_char_vocab.json`), base Epoch-21 M1 (`checkpoints/crnn/best_model.pt`), and promoted fine-tuned inference-only M1 (`checkpoints/crnn/best_model_finetuned_inference_only.pt`).
- **Segmentation & Preprocessing:** `PageSegmenter` (`src/ocr/page_segmentation.py`) with enhanced horizontal ruling suppression, boundary artifact filtering, bounded line padding, and C4 gated Otsu + LANCZOS / BILINEAR preprocessing (`src/ocr/full_page_ocr.py`).
- **Unicode & Diagnostics:** `repair_geminate_virama`, NFC normalization, `validate_tamil_unicode_sequence`, and uncalibrated `compute_ctc_word_confidence`.
- **Render & Exports:** `gunicorn.conf.py`, `render.yaml`, `Procfile`, and TXT/DOCX/PDF export with `NotoSansTamil-Regular.ttf` ToUnicode CMap patching.

---

## 2. Unmerged Branch 1: `origin/experiment/u14-iiit-indic-hw-uc` (`accebcc`)

- **Ancestry:** Branched from `3691f05d` (`2026-11-04`); `7` ahead, `15` behind `origin/main` (pre-dates Dec 2–4 M1 fine-tuning & C4 optimization).
- **Changed Files (22):** Adds `experiments/u16_dual_dataset/`, `src/data/dataset_hw_uc.py`, `notebooks/kaggle_u16d_dual_dataset_finetuning.ipynb`, `tests/test_dataset_hw_uc.py`, and modifies `src/inference/ctc_decoder.py` (`input_lengths` truncation), `src/ocr/full_page_ocr.py` (graceful fallback to mock mode on LFS pointer), and `src/training/train_crnn.py`.
- **Decision — EXCLUDED (Do Not Merge):**
  - Merging would conflict with and revert Dec 2–4 M1 production improvements (`C4` preprocessing, `compute_ctc_word_confidence`, `validate_tamil_unicode_sequence`, `best_model_finetuned_inference_only.pt`).
  - Explicitly prohibited by `antigravity_files/PRODUCTION_MODEL_LOCK.md` (U14/U16 are non-production experiments).
  - Note: Only minor useful pattern (`input_lengths` mask in `ctc_greedy_decode`) is unnecessary for single-sample runtime inference (`batch=1` in `recognize_word_crop_detailed`) where width is tightly matched to the word crop.

---

## 3. Unmerged Branch 2: `origin/feature/four-model-ensemble` (`2388f83`)

- **Ancestry:** Branched from `c2f062c9` (`2026-10-18`); `1` ahead, `48` behind `origin/main`.
- **Changed Files (13):** Adds `app/ensemble.py` (4-model probability fusion across four 156-class `uTHCDNet` models), `scripts/evaluate_ensemble.py`, `tests/test_ensemble.py`, `docs/ENSEMBLE_*.md`, and `outputs/experiments/ensemble/*`.
- **Decision — SUPERSEDED / EXCLUDED (Do Not Merge):**
  - Targets legacy isolated-character classification (`uTHCDNet`, ~154 MiB per checkpoint), not full-page word-level CRNN OCR.
  - Loading four 156-class checkpoints simultaneously is incompatible with Render's 512 MB RAM tier and 6 GB Android mobile memory constraints, and `Tamil_Handwritten_OCR_Project_Handover.md` notes potential data-leakage concerns in its historical 3,141-sample comparison.
