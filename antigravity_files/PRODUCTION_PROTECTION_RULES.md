# Production Protection Rules

**Effective Date:** 2026-12-02  
**Authority:** Master Production M1 Lock Policy

---

## 1. Protected Model & Data Assets

The following assets are **strictly immutable** during routine maintenance, web UI updates, or cleanup tasks:

1. **Production Model Weights:** `checkpoints/crnn/best_model.pt`
   - Required SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`
   - Size: `17,421,557 bytes`
2. **Production CTC Vocabularies:**
   - `reports/tamil_ctc_char_vocab.json` *(directly referenced by `app/main.py` and `src/ocr/full_page_ocr.py`)*
   - `checkpoints/crnn/tamil_ctc_char_vocab.json` *(referenced by M1 deployment checks & tests)*
3. **Original M1 Training Dataset:**
   - `datasets/raw/tamil_word_dataset.zip` *(only authorized active training dataset)*
4. **Legacy Isolated-Character Runtime Assets (referenced by `app/main.py` & `app/inference.py`):**
   - `model/__init__.py`, `model/model.py`, `model/preprocessing.py`, `model/unicode_mapping.py`, `model/checkpoints/best_model.pt`

---

## 2. Protected Production Source, Config & Test Assets

Never move, rename, or delete without explicit architectural authorization:
- `app/` (entire directory: Flask routes, unicode converter, templates, static JS/CSS/fonts)
- `src/models/crnn.py`, `src/ocr/full_page_ocr.py`, `src/ocr/page_segmentation.py`
- `src/data/vocab.py`, `src/data/dataset.py`, `src/inference/ctc_decoder.py`, `src/inference/evaluate_crnn.py`, `src/training/train_crnn.py`
- `gunicorn.conf.py`, `Procfile`, `render.yaml`, `requirements.txt`, `LICENSE`, `.gitattributes`, `.gitignore`, `README.md`
- `tests/` (all 22 active production & unit test files)
- `outputs/verification/sample_testing_after_pdf_change/` (40-file test fixture used by `tests/test_render_ocr_production.py`)
- `outputs/verification/hand-written.png` (test fixture used by `tests/test_bounded_padding.py`)
- `outputs/reports/model_comparison.csv` & `outputs/reports/experiments/baseline/metrics.json` (used by `tests/test_experiments.py`)

---

## 3. Architectural Prohibitions

- **DO NOT** swap `checkpoints/crnn/best_model.pt` with any Phase07/U14/U16/U20 checkpoint.
- **DO NOT** enable experimental modules (`candidate_exposure.py`, `language_rescoring/`) in production routes without explicit authorization.
- **DO NOT** create runtime imports from `isolated_files/` or `antigravity_files/` inside `app/` or `src/`.
- **DO NOT** commit or expose secrets (`.env`, API keys, tokens, passwords).
