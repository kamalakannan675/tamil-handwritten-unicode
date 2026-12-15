# 6. Testing and Evaluation Report Outline (`antigravity_files/documentation_planning/06_testing_evaluation_outline.md`)

> Planning outline only — awaiting project owner authorization.

## Planned Sections
1. **Automated Unit & Integration Test Suite**
   - Preprocessing & segmentation tests (`test_adaptive_word_segmentation.py`, `test_boundary_filtering.py`, `test_bounded_padding.py`, `test_word_refusion.py`)
   - Unicode, CRNN, and punctuation tests (`test_tamil_unicode_ocr.py`, `test_unicode_validator.py`, `test_unicode_virama_repair.py`, `test_punctuation_and_layout.py`, `test_crnn_dataset.py`, `test_full_page_ocr.py`)
   - Web API, security, Android optimization, and export tests (`test_app.py`, `test_security_and_hardening.py`, `test_mobile_android.py`, `test_preflight_image_quality.py`, `test_hardening_and_ux_fixes.py`, `test_kaggle_pipeline.py`)
   - Desktop PDF inspection tests (`test_export_alignment.py`, `test_export_concurrency.py`, `test_pdf_unicode_rendering.py`, `test_render_ocr_production.py` requiring `pdfplumber`)
2. **Dataset-Level Word Crop Benchmarks (Kaggle & Local IIIT-INDIC-HW)**
   - Production M1 vs. Base Epoch-21 M1 metrics on `val` (`11,598`) and `test` (`16,184`), clearly distinguished from full-page metrics
   - Summary of verified Kaggle GPU experiment (showing why un-augmented re-training regressed slightly and production M1 was retained)
3. **Real-World Held-Out 600 DPI 4-Page Evaluation (`tests/evaluate_real_world_ocr.py`)**
   - Exact Levenshtein CER & WER (Raw NFC, Normalized punctuation-sensitive, Punctuation-insensitive)
   - Sequential upload identity / SHA-256 verification across all 4 pages
4. **Android Runtime & Memory Verification (`Redmi Note 10 Lite`)**
   - Model init latency, per-page preflight/OCR/export times, `VmRSS` / `VmHWM` ceiling
5. **Known Skips / Environment Constraints**
   - `pdfplumber` native dependency excluded on Android; `sympy` excluded from runtime Android environment (`torch.optim` test).

## Items Needing Owner Confirmation
- Confirm whether Kaggle GPU experiment tables (`evaluation_report.json`) should be included alongside the 4-page held-out evaluation.
- Confirm desktop/Render test execution logs if you want desktop `pdfplumber` results appended.
