# Dataset Directory (`datasets/`)

## Required Dataset Archive

- **Exact Filename:** `tamil_word_dataset.zip`
- **Expected Full Path (Windows):** `D:/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/datasets/tamil_word_dataset.zip`
- **Relative Path inside Application Folder:** `datasets/tamil_word_dataset.zip`

## Purpose

`tamil_word_dataset.zip` is the **IIIT-INDIC-HW Tamil Word Dataset** (~4.77 GB / `5,121,780,332` bytes) used historically to train and validate the `TamilCRNN M1` word-level model (`103,518` labeled word images across `train`, `val`, and `test` splits, `13,294` unique Tamil words, `72` unique characters + CTC `<blank>` = `73` classes).

- **Runtime OCR Inference Note:** The Flask web application (`app/main.py`) and pre-trained `TamilCRNN M1` checkpoints (`checkpoints/crnn/best_model_finetuned_inference_only.pt` and `checkpoints/crnn/best_model.pt`) perform live full-page Tamil OCR **without** requiring `tamil_word_dataset.zip` at runtime.
- **When Needed:** Required only for offline model training/dataset evaluation scripts (`src/training/train_crnn.py`, `src/inference/evaluate_crnn.py`) or enabling the optional `RUN_SLOW_ZIP_TEST=1` test in `tests/test_crnn_dataset.py`.

## GitHub Exclusion & Manual Copy Instructions

- `tamil_word_dataset.zip` is **intentionally excluded from GitHub** via `.gitignore` due to its ~5.12 GB archive size and is **not** part of the GitHub repository upload.
- For final local college submission, **manually copy** `tamil_word_dataset.zip` into:
  `Tamil-Handwritten-OCR/datasets/tamil_word_dataset.zip`
- Do not rename, extract, or commit `tamil_word_dataset.zip` to Git.
