# Final Regression & Integration Test Report (`experiment/tamil-ocr-complete-optimization`)

- **Branch:** `experiment/tamil-ocr-complete-optimization`
- **Production Model Integrity Verified:** `checkpoints/crnn/best_model.pt` (`17,421,557` bytes, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, unchanged)
- **Candidate Checkpoints Verified Locally:**
  - Full Kaggle candidate: `best_model_finetuned.pt` (`52,255,836` bytes, SHA-256: `68C07DE42F665843971BBAA41C24C3DF43FFECFA709D67AC1E286C0339799851`)
  - Exported inference-only candidate: `best_model_finetuned_inference_only.pt` (`17,425,083` bytes, SHA-256: `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`)

---

## Executed Test Suites (`0` Failures Across Every Run)

| # | Exact Pytest Command | Passed | Skipped | Failed | Duration | Coverage & Exact Details |
|---:|---|---:|---:|---:|---:|---|
| `1` | `pytest experiments/tamil_ocr_complete_optimization/tests/test_complete_optimization_suite.py -v` | `11` | `0` | `0` | `188.11 s` | Segmentation ascender re-attachment, `Pop A` enhanced line counts (`3,3,5,3,4`), full Kaggle `best_model_finetuned.pt` & inference-only `best_model_finetuned_inference_only.pt` parity (`diff=0.0`, exact doc parity), Tamil Unicode invalid/legitimate/mixed validator tests, `repair_geminate_virama` + CTC blank collapse, segmentation blank/short/multi-word/default `False` & missing checkpoint fallback, HTML/JS contracts, `/health`, `/api/health`, `/api/ocr/test_sample`, `/api/predict`, `/api/ocr/document`, `/api/export/*`, `>10 MB` limit |
| `2` | `pytest tests/test_render_ocr_production.py -v` | `10` | `0` | `0` | `64.92 s` | All 8 Render E2E samples (preflight, document OCR, concurrency lock, TXT/DOCX/PDF font embedding & reference snapshot parity) |
| `3` | `$env:RUN_SLOW_ZIP_TEST='1'; pytest tests/test_crnn_dataset.py -v` | `7` | `0` | `0` | `45.27 s` | Disk-backed streaming from `datasets/raw/tamil_word_dataset.zip` (`test_real_dataset_loader`), forward/backward CRNN+CTC loss step, greedy CTC decoding, vocab integrity *(note: 6 unit tests overlap with Command 4; `test_real_dataset_loader` is unique here)* |
| `4` | `pytest experiments/m1_cloud_finetuning_phase2/tests/test_phase2_improvements.py experiments/m1_accuracy_optimization/tests/test_m1_optimization_suite.py tests/ --ignore=tests/test_render_ocr_production.py -v` | `141` | `5` | `0` | `82.20 s` | `5` Phase 2 tests, `3` Phase 1 tests, `133` core suite tests (`tests/test_app.py`, `test_augmentation.py`, `test_boundary_filtering.py`, `test_bounded_padding.py`, `test_experiments.py`, `test_export_*`, `test_full_page_ocr.py`, `test_model.py`, `test_pdf_*`, `test_preflight_*`, `test_preprocessing.py`, `test_tamil_unicode_ocr.py`, `test_unicode*`, `test_word_refusion.py`); `5` explicit skips = `test_real_dataset_loader` *(already passed in Command 3)* + `4` optional legacy uTHCD HDF5 tests in `tests/test_dataset.py` |
| — | **Combined Unique Coverage (No Double-Counting)** | **`163`** | **`4`** | **`0`** | `380.50 s` | `11 + 10 + 1 (slow ZIP loader) + 141 = 163` unique passing tests; `4` unique skips (legacy optional uTHCD HDF5 dataset checks) |
