# Final Cleanup Status Report

**Audit Date:** 2026-12-06  
**Active Root:** `/storage/emulated/0/Tamil-Handwritten-OCR`

---

## Complete Removal of Legacy Artifacts & Final M1-Only Cleanup

1. **Removed `isolated_files/` Directory:**
   - Verified zero active imports, runtime paths, or M1 pipeline dependencies on `isolated_files/`.
   - Removed the entire `isolated_files/` tree via `git rm -rf isolated_files`, removing the legacy 154 MB (`161,649,013` bytes, SHA256 `9f22a8c76278dae97e2741c0267af2356d9105c03e04dad8d88189de3dd5cf4e`) `uTHCDNet` pointer, legacy `model/` code, legacy experiment outputs, one-off scripts, unused templates, and old intermediate backup manifests from the active `main` tree without rewriting Git history.
2. **Retired Legacy Endpoint Tests Updated (`tests/test_app.py`):**
   - `test_predict_multipart_valid_image`, `test_predict_base64_canvas`, and `test_predict_jpeg_and_bmp` updated to assert intentional HTTP `503` (`error_code: "LEGACY_MODEL_REMOVED"`) with zero leaked filesystem paths or tracebacks.
3. **Separated Dependency Files:**
   - `requirements.txt` — minimal M1 runtime/export dependencies (`torch`, `numpy`, `Pillow`, `scipy`, `matplotlib`, `fonttools`, `python-docx`, `Flask`, `gunicorn`)
   - `requirements-training.txt` — training/evaluation dependencies (`sympy`, `torchvision`, `scikit-learn`, `h5py`)
   - `requirements-dev.txt` — test & PDF verification dependencies (`pytest`, `pypdfium2`, `pdfplumber`)
4. **Preserved Active M1 Assets:**
   - `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`17,425,083` B, SHA256 `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`)
   - `checkpoints/crnn/best_model.pt` (`17,421,557` B, SHA256 `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb`)
   - `reports/tamil_ctc_char_vocab.json` & `checkpoints/crnn/tamil_ctc_char_vocab.json` (`73` classes)
