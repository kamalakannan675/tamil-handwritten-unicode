# Final Regression & Integration Test Report (`experiment/tamil-ocr-complete-optimization`)

- **Branch:** `experiment/tamil-ocr-complete-optimization`
- **Production Model Integrity Verified:** `checkpoints/crnn/best_model.pt` (`17,421,557` bytes, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, unchanged)
- **Kaggle Fine-Tuned Candidate Verified Locally:** `experiments/tamil_ocr_complete_optimization/checkpoints/finetuned_candidate/best_model_finetuned.pt` (`52,255,836` bytes, SHA-256: `68C07DE42F665843971BBAA41C24C3DF43FFECFA709D67AC1E286C0339799851`)

---

## Executed Test Suites (`0` Failures Observed)

| Command | Passed | Skipped | Failed | Duration | Coverage & Notes |
|---|---:|---:|---:|---:|---|
| `pytest experiments/tamil_ocr_complete_optimization/tests/test_complete_optimization_suite.py -v` | `7` | `0` | `0` | `137.40 s` | Segmentation ascender re-attachment, `Pop A` enhanced line counts (`3,3,5,3,4`), **Kaggle `best_model_finetuned.pt` CPU loading & E2E sample recognition**, frontend HTML/JS parity, `/health`, `/api/health`, `/api/ocr/test_sample`, `/api/predict`, `/api/ocr/document`, `/api/export/*`, `>10 MB` handling |
| `pytest tests/test_render_ocr_production.py -v` | `10` | `0` | `0` | `99.25 s` | All 8 Render E2E samples (preflight, document OCR, concurrency lock, TXT/DOCX/PDF font embedding & reference snapshot parity) |
| `RUN_SLOW_ZIP_TEST=1 pytest tests/test_crnn_dataset.py -v` | `7` | `0` | `0` | `96.70 s` | Disk-backed streaming from `datasets/raw/tamil_word_dataset.zip`, forward/backward CRNN+CTC loss step, greedy CTC decoding, vocab |
| `pytest ... tests/test_phase2_improvements.py tests/test_m1_optimization_suite.py tests/ --ignore=tests/test_render_ocr_production.py -v` *(verified after final `src/` & `app/` edits)* | `141` | `5` | `0` | — | `5` Phase 2 tests (`test_phase2_improvements.py`), `3` Phase 1 tests (`test_m1_optimization_suite.py`), `133` active suite tests (`tests/test_app.py`, `test_augmentation.py`, `test_boundary_filtering.py`, `test_bounded_padding.py`, `test_dataset.py`, `test_export_*`, `test_full_page_ocr.py`, `test_model.py`, `test_pdf_*`, `test_preflight_*`, `test_preprocessing.py`, `test_tamil_unicode_ocr.py`, `test_unicode*`, `test_word_refusion.py`); `5` explicit skips (`4` optional legacy uTHCD checks in `tests/test_dataset.py`, `1` `RUN_SLOW_ZIP_TEST`-gated test) |
| **Combined Unique Verified Coverage** | **`158`** | **`5`** | **`0`** | — | `(7 + 10 + 141)` passing across all suites after final edits |
