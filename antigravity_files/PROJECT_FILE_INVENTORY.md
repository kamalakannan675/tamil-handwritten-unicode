# Project File Inventory (M1-Only Repository)

**Repository:** `https://github.com/kamalakannan675/tamil-handwritten-unicode.git`  
**Authoritative Root:** `/storage/emulated/0/Tamil-Handwritten-OCR`  
**Branch:** `main`  

---

## 1. Directory Summary

| Directory | Contents & Role | Status |
|---|---|---|
| `(root)` | `.gitattributes`, `.gitignore`, `LICENSE`, `Procfile`, `README.md`, `gunicorn.conf.py`, `render.yaml`, `requirements.txt`, `requirements-dev.txt`, `android_server.sh` | Active |
| `app/` | Flask app (`main.py`, `unicode_converter.py`), Jinja2 templates (`index.html`), CSS/JS (`static/`), bundled `NotoSansTamil-Regular.ttf` (`assets/fonts/`) | Active (M1-only runtime, security-hardened) |
| `src/` | `models/crnn.py`, `ocr/{full_page_ocr.py,page_segmentation.py}`, `data/{vocab.py,dataset.py}`, `inference/{ctc_decoder.py,evaluate_crnn.py}`, `training/train_crnn.py` | Active (`weights_only=True` + M1 pipeline) |
| `checkpoints/crnn/` | `best_model.pt` (`17,421,557 B`), `best_model_finetuned_inference_only.pt` (`17,425,083 B`), `tamil_ctc_char_vocab.json` (`2,427 B`) | Active LFS binary weights verified |
| `reports/` | `tamil_ctc_char_vocab.json` (runtime vocab), `dataset_audit.{json,md}`, `phase_u13_render_ocr_production_verification_report.md` | Active runtime vocab + reports |
| `tests/` | Active M1 test suite (`test_app.py`, `test_mobile_android.py`, `test_security_and_hardening.py`, OCR/segmentation/export/training tests) | Active test suite (`17` files incl. `__init__.py`) |
| `docs/` | User-facing & architecture documentation (`API_DOCUMENTATION.md`, `ANDROID_MOBILE_SETUP.md`, `FINAL_PROJECT_REPORT.md`, etc.) | Synchronized M1-only docs |
| `outputs/verification/` | `hand-written.png` (active test sample fixture) | Active test asset |
| `antigravity_files/` | Governance docs, prompts, plans, and historical audit/cleanup logs | Internal Antigravity governance & records |

*Removed legacy artifacts (not present in active repository): `model/` (`uTHCDNet`), `app/inference.py`, `isolated_files/`, legacy `154 MB` LFS checkpoint.*
