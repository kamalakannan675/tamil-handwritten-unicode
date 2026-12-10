# Kaggle GPU Training Guide — M1 Tamil Handwritten CRNN

> [!IMPORTANT]
> This workflow runs strictly on Kaggle GPU compute and writes experimental outputs ONLY to `/kaggle/working/m1_experiments/`.
> Production checkpoints and private benchmarks are **not** bundled in `Tamil_OCR_Kaggle_Training_Package.zip`.
> Never modify production `checkpoints/crnn/best_model_finetuned_inference_only.pt`, `checkpoints/crnn/best_model.pt`, or `reports/tamil_ctc_char_vocab.json` until a candidate passes full held-out real-world validation.

---

## Step-by-Step Kaggle Upload & Execution Procedure

1. **Upload the Training Package (`Tamil_OCR_Kaggle_Training_Package.zip`):**
   - Option A (Kaggle Dataset Input): Upload `Tamil_OCR_Kaggle_Training_Package.zip` as a private Kaggle Dataset (extracts automatically under `/kaggle/input/...`), or
   - Option B (Working Directory / Notebook Upload): Import `training/kaggle/tamil_ocr_kaggle_training.ipynb` directly in Kaggle and upload/unzip `Tamil_OCR_Kaggle_Training_Package.zip` into `/kaggle/working/Tamil_OCR_Kaggle_Training_Package/`.
2. **Add Dataset Input (`kamalakannan675/tamil-word-dataset`):**
   - Click **+ Add Input** -> attach your dataset under `/kaggle/input/`.
3. **Provide Production Vocabulary & Checkpoint Separately (Never Bundled in the ZIP):**
   - **Recommended (Internet enabled in Kaggle):** Cell 2 clones `https://github.com/kamalakannan675/tamil-handwritten-unicode.git` (`src/`, `app/`, `reports/tamil_ctc_char_vocab.json`), tries `git lfs pull` if `git-lfs` is installed, and automatically falls back to a pure-Python **GitHub Git LFS Batch API** download into `/kaggle/working/m1_baseline_cache/best_model_finetuned_inference_only.pt` (so Kaggle environments without `git-lfs` preinstalled still work cleanly), then verifies SHA-256 checksums:
     - `best_model_finetuned_inference_only.pt`: `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`
     - `tamil_ctc_char_vocab.json`: `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7`
   - **Alternative (Separate Kaggle Dataset Input):** Upload `best_model_finetuned_inference_only.pt` and `tamil_ctc_char_vocab.json` as a separate Kaggle Dataset attached under `/kaggle/input/`. Cell 2 discovers and SHA-256 verifies them automatically.
4. **Select GPU Accelerator:**
   - Open **Notebook Options -> Accelerator -> GPU T4 x2** (or **GPU P100**) and enable **Internet** if cloning the codebase from GitHub.
5. **Run Dataset Inspection (`dataset_audit.py`) First:**
   - Run Cells 1–3 to verify GPU availability, overlay `training/kaggle/`, verify production asset checksums, and execute `dataset_audit.py`.
   - Review `/kaggle/working/m1_experiments/reports/dataset_audit.md` and `dataset_audit.json`.
6. **Run Vocabulary Compatibility Gate (`vocabulary_audit.py`):**
   - Run Cell 4 and confirm **`compatible_with_m1_73class: true`** and **`oov_char_count: 0`**.
   - If any OOV characters exist, `vocabulary_audit.py` exits with code `2` and blocks training cleanly.
7. **Approve & Run Training (`train_m1_kaggle.py`):**
   - Run Cell 5 for a 1-epoch smoke check into `/kaggle/working/m1_experiments_smoke`.
   - In Cell 6, full training is gated behind `CONFIRM_FULL_TRAINING = False` so **Run All** cannot train automatically before review. Set **`CONFIRM_FULL_TRAINING = True`** only after verifying the dataset and vocabulary audit reports.
8. **Evaluate & Export (`evaluate_m1_kaggle.py`, `export_checkpoint.py`):**
   - Run Cells 7–8 to compare candidate vs. production baseline (`eval` + `test` + curves) and package `/kaggle/working/tamil_m1_experimental_export.zip`.
9. **Test Safely on Android Before Any Promotion:**
   - Keep production untouched until verified via `M1_CHECKPOINT_PATH=/path/to/m1_candidate_inference_only.pt bash android_server.sh restart`.

---

## Resuming Interrupted Kaggle Sessions & Preserving Outputs

- **Kaggle `/kaggle/working/` Storage Is Ephemeral:** Unsaved files in `/kaggle/working/` are lost if a session resets.
- **To Resume:** Save `/kaggle/working/m1_experiments/` as a Kaggle Dataset Output (`Save & Run All` or dataset version), attach it under `/kaggle/input/` in the next session, copy `m1_experiments/` back to `/kaggle/working/m1_experiments/`, and set `CONFIRM_FULL_TRAINING = True` and `RESUME_TRAINING = True` in Cell 6.

## Protection Rules
- Never overwrite `checkpoints/crnn/best_model_finetuned_inference_only.pt` or `checkpoints/crnn/best_model.pt`.
- Never use `tests/fixtures/real_world_600dpi/ground_truth/` for training, augmentation, or hyperparameter selection.
- `train_m1_kaggle.py` uses explicit `(T, B, C)` `ctc_greedy_decode_tb` during batch training/validation without altering production `src/inference/ctc_decoder.py`.
