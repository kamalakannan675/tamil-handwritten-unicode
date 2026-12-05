# Commit and Change History

**Audit Date:** 2026-12-05  
**Active Branch:** `mobile-development` (from `main` at `8183c6073adfe30ad14bef8d29ed330f659df8a8`)

---

## 1. Recent Commit Lineage on `origin/main`

1. `8183c60` (`2026-12-04`) — `Release: Promote fine-tuned M1 with enhanced segmentation and C4 preprocessing` *(Current `main` HEAD; updates `app/main.py` default checkpoint to `best_model_finetuned_inference_only.pt`, sets `render.yaml` flags, records release)*
2. `a47a156` (`2026-12-04`) — `Merge experiment/tamil-ocr-complete-optimization for production promotion`
3. `876b575` (`2026-12-03`) — `feat: improve Tamil full-page OCR accuracy and Unicode reliability` *(tip of `experiment/tamil-ocr-complete-optimization`)*
4. `71c2eed` (`2026-12-03`) — `fix: validate Tamil Unicode and complete M1 promotion review`
5. `3a170db` (`2026-12-03`) — `feat: add Kaggle GPU fine-tuning results, local verification, and reports`
6. `a07d5c3` (`2026-12-02`) — `feat: add cloud fine-tuning and full-page OCR optimization phase` *(tip of `experiment/m1-cloud-finetuning-phase2`)*
7. `abc4bcd` (`2026-12-02`) — `feat: optimize M1 Tamil handwritten OCR accuracy` *(tip of `experiment/m1-accuracy-optimization`)*
8. `cfc04cb` (`2026-12-02`) — `docs: reconcile M1 documentation and complete consistency audit`
9. `54e9cf7` (`2026-12-02`) — `docs: finalize M1 production documentation and project cleanup`
10. `3160358` / `7577229` (`2026-11-15`) — Production M1 backup snapshot & verification report
11. `3691f05` (`2026-11-03`) — Phase U13 Render production OCR verification report & tests *(branch point for unmerged `experiment/u14-iiit-indic-hw-uc`)*

---

## 2. Unmerged Branch Commits (Preserved on Remote)

### `origin/experiment/u14-iiit-indic-hw-uc` (`accebcc`, 7 commits ahead of `3691f05`)
- `accebcc` — `U16-D: finalize dual-dataset CRNN training pipeline`
- `8935b36` — `feat(training): enable Dual-GPU T4x2 DataParallel and in-memory RAM caching`
- `f437cca` — `perf(training): accelerate validation with AMP and add live progress logging`
- `35ea1dc` — `fix(notebook): add namespace autodetection for dataset_type and data_dir`
- `ba2272c` — `fix(ocr): add graceful fallback to mock mode if checkpoint is LFS pointer or unparseable`
- `f3c0303` — `fix(kaggle): resolve PyTorch 2.11 weights_only compatibility, track CTC vocab, and automate 85/15 split`
- `e466f92` — `feat(ml): integrate IIIT-Indic-HW-UC loader and update Kaggle notebook`

### `origin/feature/four-model-ensemble` (`2388f83`, 1 commit ahead of `c2f062c9`)
- `2388f83` — `feat: Implement 4-model probability fusion ensemble, evaluation suite, and docs`

---

## 3. Local Changes on `mobile-development` (Uncommitted for Review)

- Migrated complete repository to `/storage/emulated/0/Tamil-Handwritten-OCR/` preserving full `.git/` history.
- Optimized `src/ocr/full_page_ocr.py`, `app/inference.py`, and `app/main.py` for 6 GB ARM64 Android (`torch.inference_mode()`, crop memory release, `2200 px` max image downscale, path-safe error sanitization, `127.0.0.1:8000` default).
- Enhanced `app/templates/index.html`, `app/static/css/style.css`, and `app/static/js/app.js` (removed Google Fonts CDN links for offline `NotoSansTamil-Regular.ttf`, added rear camera + gallery selectors, mobile touch sizing).
- Fixed `scripts/run_experiments.py` CSV line terminator (`\n`) so `pytest tests/test_experiments.py` does not dirty `outputs/reports/model_comparison.csv`.
- Added `android_server.sh`, `docs/ANDROID_MOBILE_SETUP.md`, `tests/test_mobile_android.py`, `isolated_files/README.md`, and audit reports under `antigravity_files/`.
