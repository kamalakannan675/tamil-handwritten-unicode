# Isolated Files Report

**Audit Date:** 2026-12-06  
**Active Root:** `/storage/emulated/0/Tamil-Handwritten-OCR`

---

## 1. Status of `isolated_files/`

- **Historical Windows PC Isolation (2026-12-02):** `isolated_files/` originally stored `~25+ GB` of non-production datasets (`data/`, `datasets/extracted/`, `datasets/iiit_indic_hw_uc/`, `datasets/synthetic_tamil_lines/`), obsolete checkpoints, and scratch artifacts excluded from Git clones.
- **2026-12-06 Repository Cleanup:** After full dependency verification across `app/`, `src/`, `model/`, `tests/`, `scripts/`, and `docs/`, obsolete historical experiments, unused one-off scripts, unused v1 templates, and unreferenced v1 reports/predictions were relocated cleanly via `git mv` into `isolated_files/`. See [`isolated_files/README.md`](../../isolated_files/README.md) for the complete item-by-item relocation ledger.

---

## 2. Dependency Classification Summary

| Category / Directory | Action Taken | Rationale |
|---|---|---|
| `experiments/` (`m1_accuracy_optimization`, `m1_cloud_finetuning_phase2`, `tamil_ocr_complete_optimization`) | Moved to `isolated_files/old_training/` | Zero imports in `app/`, `src/`, `model/`, or `tests/`; historical R&D artifacts superseded by promoted M1 weights |
| `scripts/` (10 one-off/HDF5/PoC/multi-split scripts) | Moved to `isolated_files/experimental_scripts/` & `isolated_files/old_training/` | Zero active runtime/test dependencies (`scripts/run_experiments.py` retained for `tests/test_experiments.py`) |
| `app/templates/result.html` | Moved to `isolated_files/unused_assets/result.html` | Unreferenced v1 template (`app/main.py` renders `index.html` only) |
| `outputs/experiments/`, `outputs/predictions/*.json`, `outputs/verification/user_note_crops/`, `outputs/reports/paper_extracted_text.txt`, `outputs/reports/dataset_visualization.png`, `outputs/reports/multi_split_comparison*` | Moved to `isolated_files/old_training/` & `isolated_files/old_reports/` | Unreferenced legacy v1 artifacts |
| `outputs/reports/model_comparison.csv`, `outputs/reports/experiments/` | Retained in place | Required by `tests/test_experiments.py` and `scripts/run_experiments.py` |
| `outputs/verification/val_crops/`, `outputs/verification/ocr_verification_report.json` | Retained in place | Required by `tests/test_mobile_android.py` |
| `model/` & `model/checkpoints/best_model.pt` | Retained in place (`134 B` LFS pointer on mobile) | Imported by `app/main.py`, `app/inference.py`, `app/preprocessing.py`, and `tests/test_app.py` |
| `reports/tamil_ctc_char_vocab.json`, `checkpoints/crnn/*` | Retained in place | Critical active M1 runtime vocabulary and checkpoints |
