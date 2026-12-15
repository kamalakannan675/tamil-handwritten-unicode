# 1. Project README Outline (`antigravity_files/documentation_planning/01_project_readme_outline.md`)

> Planning outline only — awaiting project owner authorization before updating `README.md`.

## Planned Sections
1. **Title & Project Identity**
   - Project name: Tamil Handwritten Character Recognition and Unicode Conversion System
   - Verified production M1 model: `TamilCRNN` (`checkpoints/crnn/best_model_finetuned_inference_only.pt`, `17,425,083` bytes; base `best_model.pt` preserved)
   - Active 73-class CTC vocabulary (`reports/tamil_ctc_char_vocab.json`)
2. **Active vs. Retired Components**
   - Active routes (`/`, `/health`, `/api/health`, `/api/ocr/preflight`, `/api/ocr/document`, `/api/export/{txt,docx,pdf}`, gated `/api/ocr/test_sample`)
   - Retired legacy `uTHCDNet` (`/api/predict` HTTP `503` `LEGACY_MODEL_REMOVED`)
3. **Key Capabilities (Verified)**
   - Single Upload / Replace Image / Remove UX + 10 MB upload cap (`.png`, `.jpg`, `.jpeg`, `.bmp`)
   - Memory-aware JPEG `Image.draft()` downsampling (600 DPI support) + `LANCZOS` scaling to `2200 px`
   - Pre-flight quality check, Otsu/ruling-line page/line/word segmentation, Stage A + Stage B punctuation, NFC Unicode validation
   - Editable Unicode text area + TXT / A4 DOCX / A4 PDF export
4. **Quick Start & Environments**
   - Desktop/Render (`requirements.txt`, `gunicorn.conf.py`, `render.yaml`)
   - Android/Termux ARM64 (`android_server.sh`, `TORCH_NUM_THREADS=1`, split requirements)
   - Offline Kaggle GPU training infrastructure (`training/kaggle/`)
5. **Documentation Map & License**

## Items Needing Owner Confirmation Before Final Writing
- Confirm whether Live Render URL (`https://tamil-handwritten-unicode.onrender.com`) should still be highlighted as active or updated after Phase 7 changes.
- Confirm whether GitHub `main` will include `training/kaggle/` before linking it in `README.md`.
