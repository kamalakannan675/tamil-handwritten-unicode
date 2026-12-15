# Production Protection Rules (M1-Only Repository)

**Mandatory Rules for Protecting the Active M1 Tamil Handwritten OCR Production System**

---

## 1. Protected Model Artifacts (DO NOT MODIFY OR DELETE)

1. **`checkpoints/crnn/best_model_finetuned_inference_only.pt`**
   - Active production full-page inference checkpoint (`17,425,083` bytes, Git LFS tracked).
   - Required SHA-256: `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`
2. **`checkpoints/crnn/best_model.pt`**
   - Base Epoch-21 M1 checkpoint (`17,421,557` bytes, Git LFS tracked).
   - Required SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`
3. **Authoritative Vocabulary:**
   - `reports/tamil_ctc_char_vocab.json` (`73` tokens)
   - `checkpoints/crnn/tamil_ctc_char_vocab.json` (`73` tokens)

## 2. Retired Legacy Components (DO NOT RESTORE)

- **Do NOT restore `model/`, `app/inference.py`, `uTHCDNet`, or the legacy `154 MB` isolated-character checkpoint.**
- **Do NOT recreate `isolated_files/`** in the active repository.
- **`POST /api/predict`** must remain intentionally retired: validate inputs cleanly (`400`/`413`/`415`) and return HTTP `503` (`LEGACY_MODEL_REMOVED`).

## 3. Protected Source Code, Tests & Runtime Assets

- `src/models/crnn.py`, `src/ocr/full_page_ocr.py`, `src/ocr/page_segmentation.py`
- `src/data/vocab.py`, `src/data/dataset.py`, `src/inference/ctc_decoder.py`, `src/inference/evaluate_crnn.py`, `src/training/train_crnn.py`
- `app/main.py`, `app/unicode_converter.py`, `app/static/`, `app/templates/`, `app/assets/`
- Deployment & Android scripts: `Procfile`, `render.yaml`, `gunicorn.conf.py`, `requirements.txt`, `requirements-dev.txt`, `android_server.sh`, `.gitattributes`, `.gitignore`
- `tests/` active M1 verification suite (`test_*.py`)

## 4. Operational Protection Rules

- Do not alter M1 weights, vocabulary class order, CTC decoding, or line/word segmentation thresholds unless explicitly requested.
- Never load PyTorch checkpoints without `weights_only=True`.
- Never execute diagnostic `/api/ocr/test_sample` in production unless `ENABLE_DIAGNOSTIC_ROUTES=1` or debug/testing mode is enabled.
- Never rewrite pushed Git history (`git push --force`, `git rebase` on `main`).
