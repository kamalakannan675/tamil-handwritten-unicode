# Isolated Files Archive (`isolated_files/`)

This archive holds **legacy `uTHCDNet` (154 MB CNN) files, historical R&D experiments, one-off scripts, unused assets, old reports, and intermediate AI audit artifacts** relocated out of the active M1 Full-Page Tamil OCR tree after dependency tracing.

- **Important Note:** These isolated files are preserved in Git (or local archive storage for multi-gigabyte raw datasets) for historical auditability and future reference. They are excluded from the active M1 production runtime, Flask imports, and default Android execution.
- **Active M1 Production Model (Retained in Root Tree):**
  - Checkpoint: `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`17,425,083` bytes, SHA256 `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`, base M1 `checkpoints/crnn/best_model.pt` also preserved for M1 test suites)
  - Vocabulary: `reports/tamil_ctc_char_vocab.json` (`73` classes, blank index `0`)
  - Architecture & Pipeline: `src/models/crnn.py` (`TamilCRNN`) + `src/ocr/full_page_ocr.py` (`TamilFullPageOCR`)

---

## 1. Category Summary & Relocation Ledger

### A. Legacy 154 MB Model (`isolated_files/legacy_models/`)

| Original Path | New Location | Classification | Belonged To | Why Not Required by Active M1 | Legacy API Impact |
|---|---|---|---|---|---|
| `model/checkpoints/best_model.pt` *(134 B Git LFS pointer; LFS size `161,649,013` B / ~154.16 MiB, SHA256 `9f22a8c76278dae97e2741c0267af2356d9105c03e04dad8d88189de3dd5cf4e`)* | `isolated_files/legacy_models/uthcd_cnn_checkpoints/best_model.pt` | Legacy model checkpoint | Legacy 156-class `uTHCDNet` character CNN | M1 uses `TamilCRNN` (`checkpoints/crnn/best_model_finetuned_inference_only.pt`, 73 CTC classes). Full-page OCR (`src/ocr/full_page_ocr.py`), exports, and web UI (`app/static/js/app.js`) never load `uTHCDNet`. | Legacy `POST /api/predict` cleanly validates input (`400` on invalid payload) and returns predictable `503` without loading legacy weights. |
| `model/checkpoints/training_metadata.json`, `.gitkeep` | `isolated_files/legacy_models/uthcd_cnn_checkpoints/` | Legacy checkpoint metadata | Legacy `uTHCDNet` | Training metadata for retired 156-class CNN. | None on M1 |
| `model/checkpoints/experiments/` (`baseline`, `augmented_light`, `augmented_light_full`, `augmented_strong`) | `isolated_files/legacy_models/uthcd_cnn_checkpoints/experiments/` | Archival training metadata & curves | Legacy `uTHCDNet` ablations | No `.pt` weights; only historical uTHCD CNN experiment metadata. | None on M1 |

### B. Legacy Model & Evaluation Code (`isolated_files/legacy_code/`)

| Original Path | New Location | Classification | Belonged To | Why Not Required by Active M1 |
|---|---|---|---|---|
| `model/__init__.py`, `model.py`, `dataset.py`, `augmentation.py`, `evaluate.py`, `train.py`, `preprocessing.py`, `unicode_mapping.py` | `isolated_files/legacy_code/uthcd_model/` | Legacy model & training code | Legacy `uTHCDNet` 156-class CNN | Active M1 uses `src/models/crnn.py`, `src/data/vocab.py`, `src/ocr/`, `app/unicode_converter.py`. (`app/unicode_converter.py` and `app/main.py` were decoupled so zero top-level imports remain.) |
| `app/inference.py` | `isolated_files/legacy_code/app_inference.py` | Legacy inference wrapper | Legacy `OCRInferenceEngine` for `uTHCDNet` | Only served retired `/api/predict`; M1 uses `TamilFullPageOCR` in `app/main.py`. |
| `app/preprocessing.py` | `isolated_files/legacy_code/app_preprocessing.py` | Legacy preprocessing wrapper | Legacy `uTHCDNet` | Only re-exported `model.preprocessing`; zero callers in `app/` or `src/`. |
| `scripts/run_experiments.py` | `isolated_files/legacy_code/run_experiments.py` | Legacy experiment script | Legacy `uTHCDNet` comparison CSV generator | Imported `model.unicode_mapping` and summarized `uTHCDNet` experiments only. |
| `tests/test_model.py`, `test_dataset.py`, `test_augmentation.py`, `test_preprocessing.py`, `test_unicode.py`, `test_experiments.py` | `isolated_files/legacy_code/tests/` | Legacy model unit tests | Legacy `uTHCDNet` & HDF5 dataset | Tested only legacy `uTHCDNet`, HDF5 uTHCD loaders (`h5py`), 156-class mapping, and uTHCD CNN ablations. Active M1 & Flask tests remain in `tests/`. |

### C. Historical Training & Ablation Archives (`isolated_files/old_training/`)

| Original Path | New Location | Classification | Belonged To | Why Not Required by Active M1 |
|---|---|---|---|---|
| `experiments/m1_accuracy_optimization/`, `m1_cloud_finetuning_phase2/`, `tamil_ocr_complete_optimization/` | `isolated_files/old_training/` | Historical R&D & training | Past Kaggle M1 fine-tuning & C4 ablation trials | Superseded by promoted M1 weights; zero runtime/test imports. |
| `scripts/compile_multi_split_comparison.py`, `generate_multi_split_curves.py`, `kaggle_tamil_ocr_multi_split_training.ipynb` | `isolated_files/old_training/` | Old training scripts & notebook | Legacy `uTHCDNet` 80/20–90/10 split runs | One-off legacy CNN split scripts; zero runtime/test usage. |
| `outputs/experiments/` (`80_20`, `85_15`, `90_10`) | `isolated_files/old_training/outputs_experiments/` | Old training metrics | Legacy `uTHCDNet` split runs | Only consumed by archived multi-split scripts. |

### D. Experimental Scripts (`isolated_files/experimental_scripts/`)

| Original Path | New Location | Classification | Why Not Required by Active M1 |
|---|---|---|---|
| `scripts/proof_of_concept_ctc.py`, `inspect_dataset.py`, `visualize_dataset.py`, `create_sample_predictions.py`, `verify_real_character.py`, `verify_release.py`, `verify_web_app_flow.py` | `isolated_files/experimental_scripts/` | Experimental / one-off / HDF5 scripts | Early PoCs, `h5py`-based legacy HDF5 probes, and superseded v1 checks. |

### E. Unused Assets (`isolated_files/unused_assets/`)

| Original Path | New Location | Classification | Why Not Required by Active M1 |
|---|---|---|---|
| `app/templates/result.html` | `isolated_files/unused_assets/result.html` | Unused UI template | Dead v1 character-recognition template; `app/main.py` renders only `app/templates/index.html`. |

### F. Old Reports & Intermediate Artifacts (`isolated_files/old_reports/`)

| Original Path | New Location | Classification | Why Not Required by Active M1 |
|---|---|---|---|
| `outputs/reports/` (`model_comparison.csv`, `confusion_matrix.png`, `experiments/`, `metrics.json`, etc.) | `isolated_files/old_reports/uthcd_outputs_reports/` | Legacy `uTHCDNet` metrics & plots | All metrics pertain to 28,080 uTHCD character samples (`uTHCDNet`), not M1 CRNN. |
| `outputs/predictions/` (`sample_predictions.json`, `final_sample_predictions.json`, `.gitkeep`) | `isolated_files/old_reports/predictions/` | Legacy prediction dumps | Generated for legacy `uTHCDNet` evaluation. |
| `outputs/reports/paper_extracted_text.txt`, `dataset_visualization.png`, `multi_split_comparison*`, `outputs/verification/user_note_crops/` | `isolated_files/old_reports/` | Archival reports & ad-hoc crops | Unreferenced PDF text dump, dataset plot, and manual word crops (`val_crops/` test fixtures remain in `outputs/verification/`). |
| `antigravity_files/{backups,logs,plans}`, raw prompts (`u20a_master_prompt.txt`, `final_documentation_push_prompt.md`), verification scratch scripts/JSON (`measure_preflight_latency.py`, `profile_preflight_passes.py`, `*_measurements.json`, `post_cleanup_verification_results.json`) | `isolated_files/old_reports/antigravity_intermediate/` | AI workflow logs, raw backup manifests & scratch scripts | Historical cleanup execution logs and 2.1 MB raw manifest JSON; core governance docs (`antigravity_files/*.md`, audit reports) remain in `antigravity_files/`. |

---

## 2. How to Restore Any Isolated Item via Git

Every tracked file was relocated using `git mv`, so full Git history is preserved. To inspect history or restore any item back to its original path:

```bash
# Inspect history across renames:
git log --follow -- isolated_files/legacy_models/uthcd_cnn_checkpoints/best_model.pt

# Restore a file or directory to its original path (example):
git mv isolated_files/legacy_models/uthcd_cnn_checkpoints/best_model.pt model/checkpoints/best_model.pt
```
