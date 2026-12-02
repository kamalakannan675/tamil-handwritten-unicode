# Phase 2 Cloud-GPU Fine-Tuning Plan (`TamilCRNN` M1 -> M1v2 Candidate)

- **Base Model:** `checkpoints/crnn/best_model.pt` (`TamilCRNN`, `4,350,153` trainable params, hidden size `256`)
- **Vocabulary:** `reports/tamil_ctc_char_vocab.json` (`73` classes, `<blank>` = `0`)
- **Primary Training Data:** `datasets/raw/tamil_word_dataset.zip` (`75,736` train, `11,598` val, `16,184` test)
- **Prerequisite Fix Verified:** `src/data/dataset.py` disk-backed nested ZIP streaming + NFC normalization (prevents 3.75 GB RAM buffer crash on workers).

---

## 1. Objective & Anti-Forgetting Strategy

Improve handwritten full-page and word-crop robustness against lighting gradients, slight baseline skew, thin/noisy strokes, and segmented word crops **without degrading clean IIIT-INDIC-HW validation/test accuracy** or modifying the locked `73`-character CTC vocabulary.

- **Clean Replay Mix:** Retain 100% of the `75,736` IIIT-INDIC-HW training word samples each epoch with NFC-normalized Unicode targets (`normalize_unicode=True`).
- **Conservative Fine-Tuning Schedule (`TRAINING_CONFIGURATION.json`):**
  - Optimizer: `AdamW(lr=2e-5, weight_decay=1e-4)`
  - Gradient clipping: `max_norm = 5.0`
  - Mixed precision (`AMP`): enabled when CUDA GPU is available (`torch.cuda.is_available()`)
  - Scheduler: `ReduceLROnPlateau(mode='min', factor=0.5, patience=2)` on `val` CER
  - Early stopping: `patience = 5` epochs, max `20` epochs
  - Strict split isolation: train ONLY on `train` split, select checkpoints ONLY on `val`, evaluate ONCE at end on `test` (`16,184`) and Population A/B full-page benchmarks.

## 2. Mild Domain-Matching Augmentations

Applied strictly during `train` (disabled on `val`/`test`):
- Rotation: `±3.0°`
- Translation: `±2%`
- Scale jitter: `[0.96, 1.04]`
- Brightness/contrast jitter: `±10%`
- Gaussian pixel noise: `std = 0.015`
- Horizontal / vertical flips: **strictly disabled** (preserves Tamil script chirality).

## 3. Promotion Gate Before Any Production Replacement

A fine-tuned candidate may only be promoted if ALL of the following pass cleanly on fresh evaluation:
1. Held-out full `test` (`16,184` samples) CER `<= 1.1254%` (M1 archived baseline) with zero regression on Exact Match (`>= 91.97%`).
2. Full-page Population A CER improves cleanly with `0` missed lines and `<= 1` Unicode anomalies.
3. Peak RSS remains `<= 512 MB` (Render target) and single-page CPU inference latency stays within acceptable bounds.
