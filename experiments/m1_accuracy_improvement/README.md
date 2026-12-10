# M1 Tamil Handwritten OCR — Accuracy Improvement Workspace

This isolated experiment directory tracks baseline error categorization, confusion analysis, verified dataset auditing, reproducible fine-tuning configuration, Android runtime benchmarking, and production checkpoint governance without modifying production artifacts in `checkpoints/crnn/` or `reports/tamil_ctc_char_vocab.json`.

## Directory Layout
- `configs/`: `dataset_config.json`, `finetune_conservative.json`
- `scripts/`:
  - `prepare_dataset.py`: Audits locally verified word crops, 73-class vocab/OOV coverage, and held-out leakage rules.
  - `analyze_errors.py`: Runs Production M1 (`Epoch 6`) vs. Base M1 (`Epoch 21`), aligns GT vs. OCR/enhanced text, classifies errors (A: Recognition, B: Segmentation, C: Unicode, D: Punctuation), and computes character confusions.
  - `run_finetune.py`: Conservative fine-tuning runner with strict leakage guards, dataset minimums, and PyTorch optimizer preflight checks.
- `dataset/`: `dataset_manifest.json`, `dataset_preparation_report.md`
- `logs/`: `finetune_feasibility_probe.log`, `android_perf_metrics.json`
- `reports/`:
  - `baseline_error_analysis.md`
  - `character_confusion_report.md`
  - `experiment_comparison.json` / `experiment_comparison.md`
  - `real_world_regression.json` / `real_world_regression.md`
  - `android_performance.md`
  - `final_production_decision.md`
- `checkpoints/`: Reserved exclusively for future isolated experimental checkpoints (empty on Android due to missing training dataset and `sympy`).

## Current Decision
Retain `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`4.79%` 4-page CER vs. `5.79%` Base Epoch 21; `31.05%` WER vs. `36.27%`). See `reports/final_production_decision.md`.
