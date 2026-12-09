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
   - `app/main.py` & `app/static/js/app.js`: Pre-decompression pixel/dimension/format checks (`413`/`415`), memory-aware JPEG `Image.draft()` DCT downsampling for 600 DPI scans up to `100 MP` raw pixels within `25 MP` decoded budget (PNG/BMP strictly capped at `25 MP`), verified `image_optimization` UI feedback, strict base64 validation, thread-safe lazy M1 initialization with cooldown, `/api/health` readiness `503`, diagnostic gating on `/api/ocr/test_sample`, export JSON/text bounds (`400`/`413`), and resilient environment parsing.
   - `src/ocr/full_page_ocr.py`: Enforced `torch.load(..., weights_only=True)`.
   - `app/unicode_converter.py`: Retired `format_prediction_result()` without legacy `model.*` imports; wrapped PDF matplotlib figures in `try/finally` cleanup.
   - `android_server.sh` & `gunicorn.conf.py`: Verified PID process identity (`app/main.py`) before stop/status checks and validated `PORT` bounds.
   - `requirements-dev.txt`: Separated training/desktop test dependencies (`pdfplumber`, `sympy`, `pytest`, etc.) from core runtime `requirements.txt`.
3. **Storage & Git LFS:**
   - Only the two active M1 `.pt` checkpoints are tracked in Git LFS.
   - Fresh clones pull directly from GitHub `main` and hydrate active M1 checkpoints cleanly.
