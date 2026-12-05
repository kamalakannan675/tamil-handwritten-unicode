# Kaggle Training Guide (`Tamil_Handwritten_OCR_M1_Fine_Tuning`)

- **Executable Notebook:** `experiments/tamil_ocr_complete_optimization/notebooks/Tamil_Handwritten_OCR_M1_Fine_Tuning.ipynb`
- **Minimal Checkpoint Upload Package:** `experiments/tamil_ocr_complete_optimization/kaggle_bundle/m1-ocr-checkpoint-bundle.zip` (`~22.8 MB`, verified manifest in `bundle_manifest.json`)
- **Recommended Private Kaggle Dataset Name:** `m1-tamil-ocr-checkpoint-bundle`

---

## Minimal Required Actions on Kaggle UI

1. **Upload the minimal checkpoint bundle once:**
   - Open https://www.kaggle.com/datasets -> **New Dataset** -> set **Visibility = Private** -> set title **`m1-tamil-ocr-checkpoint-bundle`**.
   - Drag/upload **`D:\Projects\Tamil_Handwritten_Unicode_Project\experiments\tamil_ocr_complete_optimization\kaggle_bundle\m1-ocr-checkpoint-bundle.zip`** (do NOT upload the full repository or the 5.12 GB word dataset — it only contains the 17.4 MB `best_model.pt`, `vocab`, config, `src/` modules, `finetune_m1.py`, and 6 benchmark verification pages).
2. **Create & Configure the Notebook:**
   - Open https://www.kaggle.com/code -> **New Notebook** -> **File -> Import Notebook** -> select **`D:\Projects\Tamil_Handwritten_Unicode_Project\experiments\tamil_ocr_complete_optimization\notebooks\Tamil_Handwritten_OCR_M1_Fine_Tuning.ipynb`**.
   - In the right sidebar under **Session options -> Accelerator**, choose **`GPU T4 x2`** or **`GPU P100`**.
3. **Attach the Two Inputs (`+ Add Input` in the right sidebar):**
   - Attach your existing **`tamil_word_dataset.zip`** Kaggle dataset (`5,121,780,332` bytes).
   - Attach your newly uploaded private dataset **`m1-tamil-ocr-checkpoint-bundle`**.
4. **Run All Cells (`Run All` / `Save & Run All (Commit)`):**
   - The notebook automatically discovers both `/kaggle/input/...` mounts, verifies SHA-256 hashes of `best_model.pt` (`CB714704...`) and `tamil_word_dataset.zip` (`F40CD528...`), unpacks to `/kaggle/working/extracted_m1/` when disk permits (or falls back to disk-backed streaming), validates `75,736 / 11,598 / 16,184` split sizes & NFC vocabulary roundtrip, runs a CUDA forward/backward smoke test, executes resumable fine-tuning (`finetune_m1.py`), compares Baseline M1 vs Fine-Tuned M1 on full `val` (`11,598`), full `test` (`16,184`), and Population A & B full pages, and exports **`/kaggle/working/m1_finetuning_results_package.zip`**.
5. **Download & Resume Locally:**
   - Download **`m1_finetuning_results_package.zip`** from the Kaggle Output tab into `D:\Projects\Tamil_Handwritten_Unicode_Project\experiments\tamil_ocr_complete_optimization\kaggle_outputs\` and let me run local regression tests, full-page verification, and GitHub commit!
