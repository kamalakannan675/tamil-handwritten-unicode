# `Tamil_Handwritten_OCR_M1_Fine_Tuning.ipynb` — Notebook Overview

- **Notebook Path:** `experiments/tamil_ocr_complete_optimization/notebooks/Tamil_Handwritten_OCR_M1_Fine_Tuning.ipynb`
- **Execution Mode:** Sequential top-to-bottom on Kaggle CUDA GPU (`GPU T4 x2` / `P100`), Internet optional (self-contained via `m1-ocr-checkpoint-bundle.zip`; falls back to cloning `experiment/tamil-ocr-complete-optimization` if bundle source is absent).
- **Resumability:** Saves `last_checkpoint.pt` (`model_state_dict`, `optimizer_state_dict`, `scheduler_state_dict`, `scaler_state_dict`, `history`, `best_val_cer`, `patience_left`) after every epoch and auto-passes `--resume` if re-run after session timeout.
- **Generated Deliverables in `/kaggle/working/m1_finetuning_outputs/` & `m1_finetuning_results_package.zip`:**
  - `best_model_finetuned.pt`
  - `last_checkpoint.pt`
  - `final_checkpoint.pt`
  - `training_log.csv`
  - `training_configuration.json`
  - `environment_metadata.json`
  - `checkpoint_hashes.json`
  - `validation_metrics.json`
  - `README.md`
