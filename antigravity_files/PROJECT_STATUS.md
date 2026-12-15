# Authoritative Live Project Status

**Repository:** `https://github.com/kamalakannan675/tamil-handwritten-unicode.git`  
**Local Project Path:** `/storage/emulated/0/Tamil-Handwritten-OCR`  
**Active Branch:** `main`  
**Active Production Model:** `TamilCRNN M1` (`src/models/crnn.py`, `73` CTC tokens)  
**Active Runtime Checkpoint:** `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`17,425,083` bytes, SHA-256 `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`)  
**Base Reference Checkpoint:** `checkpoints/crnn/best_model.pt` (`17,421,557` bytes, SHA-256 `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`)  

---

## Current Repository State

1. **M1-Only Cleanup Completed:**
   - Legacy `uTHCDNet` (`model/`, `app/inference.py`, `154 MB` LFS checkpoint) and temporary `isolated_files/` archive have been permanently removed from `main`.
   - `POST /api/predict` is retired (`400`/`413`/`415` on invalid input, HTTP `503 LEGACY_MODEL_REMOVED` otherwise).
2. **Runtime & Security Hardening Applied:**
   - `app/main.py`, `app/templates/index.html`, `app/static/js/app.js`: Single `Upload Image` -> `Replace Image` picker, memory-aware JPEG `Image.draft()` DCT downsampling for 600 DPI scans, unified final enhanced `Recognized Text` editor (keeping `original_text` in API responses), pre-decompression security bounds (`413`/`415`), strict base64 validation, thread-safe lazy M1 initialization, `/api/health` readiness `503`, diagnostic gating, export validation, and resilient env parsing.
   - `src/ocr/page_segmentation.py` & `src/ocr/punctuation.py` & `src/ocr/full_page_ocr.py`: Bounded line-projection smoothing (`3..9 px`), adjacent-line stroke overhang filtering, short-line spacing guard, isolated stray edge smudge filtering, paragraph boundary detection (`starts_paragraph` / `paragraph_idx`), Stage-A geometric handwritten punctuation (`.`, `,`, `:`, `-`, `...`, `"`), Stage-B contextual Tamil punctuation restoration, and `weights_only=True`.
   - `app/unicode_converter.py`: `_prepare_export_paragraphs` normalization, A4 (`210 × 297 mm`) DOCX and PDF layout with left alignment, heading emphasis, `widow_control` / anti-orphan heading pagination, and continuation-page top spacing cleanup.
   - `tests/evaluate_real_world_ocr.py`: Reproducible Levenshtein CER/WER evaluation against real-world 600 DPI ground-truth transcriptions (`gt_sample_1..4.txt`).
   - `android_server.sh` & `gunicorn.conf.py`: Verified PID process identity (`app/main.py`) before stop/status checks and validated `PORT` bounds.
   - `requirements-dev.txt`: Separated training/desktop test dependencies (`pdfplumber`, `sympy`, `pytest`, etc.) from core runtime `requirements.txt`.
3. **Storage & Git LFS:**
   - Only the two active M1 `.pt` checkpoints are tracked in Git LFS.
   - Fresh clones pull directly from GitHub `main` and hydrate active M1 checkpoints cleanly.
