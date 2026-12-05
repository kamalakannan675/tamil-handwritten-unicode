# Project Status — Tamil Handwritten Character Recognition and Unicode Conversion System

**Last Updated:** 2026-12-05  
**Authoritative Root:** `/storage/emulated/0/Tamil-Handwritten-OCR`  
**Active Branch:** `mobile-development` (from `main` at `8183c6073adfe30ad14bef8d29ed330f659df8a8`)  
**Repository:** `https://github.com/kamalakannan675/tamil-handwritten-unicode.git`  
**Production URL:** `https://tamil-handwritten-unicode.onrender.com`

---

## 1. Current Project & Migration Status (VERIFIED)

- **Migration Status:** Complete repository migrated from Antigravity private storage (`/data/user/0/com.agy/files/.gemini/antigravity-app/scratch/tamil-handwritten-unicode`) to shared storage (`/storage/emulated/0/Tamil-Handwritten-OCR`). `357` non-git files verified by SHA-256 and `38` `.git/` files verified by size (`0` mismatches). Old private workspace preserved intact pending user deletion approval.
- **Active Production Full-Page Model:** **TamilCRNN M1** (`src/models/crnn.py`) + `PageSegmenter` (`src/ocr/page_segmentation.py`).
  - **Active Default Checkpoint (`app/main.py` & `render.yaml`):** `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`17,425,083 bytes`, SHA-256 `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`, Epoch `6`, `weights_only=True` verified).
  - **Preserved Base M1 Checkpoint:** `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256 `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb`, Epoch `21`, `weights_only=True` verified).
  - **Active Vocabulary:** `reports/tamil_ctc_char_vocab.json` & `checkpoints/crnn/tamil_ctc_char_vocab.json` (`73` tokens, `<blank>=0`).
- **Legacy Isolated-Character Path (`POST /api/predict`):** `uTHCDNet` (`model/model.py`, `156` classes, `13,469,724` params) with `model/checkpoints/best_model.pt` (`134-byte` LFS pointer on mobile disk; `161,649,013-byte` binary audited safely in reference ZIP, includes Adam optimizer state).

---

## 2. Android Runtime & Server Status

- **Target Device:** Redmi Note 10 Lite, 6 GB RAM, Android 12, ARM64 (`aarch64`).
- **Verified Stack:** Python `3.14.10`, PyTorch `2.15.0` (`TORCH_NUM_THREADS=1`), NumPy `2.5.5`, Pillow `13.0.0`, SciPy `1.18.1`, Matplotlib `3.11.2`, `lxml 6.2.1`, Flask `3.1.3`, `fonttools 4.69.1`, `python-docx 1.2.0`, `pypdfium2 5.15.2`, `pytest 9.2.0`, `git-lfs 3.8.1`.
- **Lifecycle Control:** `bash android_server.sh {start|stop|restart|status|logs}` serving `http://127.0.0.1:8000`.
- **Verification Summary:** `102 passed, 4 skipped, 5 failed` across 16 runnable test files (`10/10 passed` in `tests/test_mobile_android.py`); live `/health`, `/api/health`, `/api/ocr/preflight`, `/api/ocr/document`, and TXT/DOCX/PDF export verified. See `antigravity_files/reports/verification/FINAL_TEST_REPORT.md`.

---

## 3. Git & Review Status

- `main` (`8183c60`) is untouched. All local improvements remain uncommitted on `mobile-development` for user review; nothing has been pushed, merged into `main`, or deployed.
- **Termux Verification Note:** Shared-storage permissions and `noexec` FUSE behavior were verified from Antigravity; direct execution inside the separate `com.termux` app sandbox could not be invoked from Antigravity's UID (`rish_shizuku.dex` absent) and requires running the documented Termux check commands directly in Termux.
