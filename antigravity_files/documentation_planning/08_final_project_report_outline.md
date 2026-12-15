# 8. Final Project Report Outline (`antigravity_files/documentation_planning/08_final_project_report_outline.md`)

> Planning outline only — awaiting project owner authorization before updating `docs/FINAL_PROJECT_REPORT.md`.

## Planned Chapter Structure
1. **Abstract & Problem Statement**
   - Challenges in Tamil handwritten OCR (247 syllabic forms compressed to 73 NFC CTC classes, combining marks, ruling lines, high-DPI mobile memory constraints)
2. **Literature / Dataset Foundation**
   - Verified references only (uTHCD paper in `research/` and IIIT-INDIC-HW Tamil Word Dataset summary)
3. **System Architecture & Engineering Design**
   - Full-page M1 CRNN pipeline, Stage A/B punctuation, memory-aware 600 DPI decoding, Flask backend & responsive frontend
4. **Implementation Details & Code Hardening**
   - Image preflight, segmentation, CTC decoding, Unicode validation & geminate virama repair
   - DOCX XML control-char & PDF `parse_math=False` hardening, security headers, mobile UX
   - Android ARM64 optimization (`TORCH_NUM_THREADS=1`, `malloc_trim(0)`, 470 MB HWM)
   - Kaggle GPU training infrastructure & experiment governance
5. **Testing, Evaluation & Results**
   - Automated unit/integration suite, 600 DPI 4-page held-out CER/WER, Kaggle word-level evaluation, Android resource benchmarks
6. **Conclusion & Future Scope**

## Items Needing Owner Confirmation
- Confirm institutional formatting requirements (institution/author/guide names, chapter numbering, citation style, and exact submission date).
- Confirm whether Kaggle GPU experiment logs from `training/kaggle` should appear as a dedicated validation section.
