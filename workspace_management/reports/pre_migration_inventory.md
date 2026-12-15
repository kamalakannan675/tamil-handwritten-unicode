# Pre-Migration Safety Inventory — Phase 1

- **Workspace Parent:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/`
- **Project Root:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/` (contains `.git/`)
- **Original Untouched Project:** `/storage/emulated/0/Tamil-Handwritten-OCR/` (verified intact)
- **Source Backup Archive:** `/storage/emulated/0/Movies/Telegram/Tamil-Handwritten-OCR.zip` (`246,618,628` bytes)
- **Git Branch & HEAD:** `## main...origin/main` at `9374be2dd017949cc81d1ad260ed4fe36327c09c`
- **Hash Manifest:** `workspace_management/reports/pre_migration_hashes.json` (`244` non-`.git` files recorded prior to migration)

## Top-Level Items in `Tamil-Handwritten-OCR/` Before Migration (`26` items)
- **Git Metadata & Repo Config:** `.git/`, `.gitattributes`, `.gitignore`, `LICENSE`
- **Active Application & Core Model/OCR:** `app/`, `src/`, `checkpoints/`, `android_server.sh`, `gunicorn.conf.py`, `Procfile`, `render.yaml`, `requirements.txt`, `requirements-dev.txt`, `requirements-training.txt`
- **Docs, Data Audits, Training & Tests:** `docs/`, `reports/`, `tests/`, `training/`, `notebooks/`, `outputs/`, `README.md`
- **Items Classified for Relocation Outside Project Repo:**
  - `antigravity_files/` (`40` non-pycache files) -> `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/antigravity_files/`
  - `isolated_files/` (`2` files: `ISOLATION_MANIFEST.md` and `old_exports/Tamil_OCR_Kaggle_Training_Package.zip`) -> `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/isolated_files/`
  - **Also check carefully in Phase 3/4:** `experiments/`, `research/`, `__pycache__/`, `tests/fixtures/`

## Verified Critical Pre-Migration Checksums
- `checkpoints/crnn/best_model_finetuned_inference_only.pt`: `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392` (`17,425,083` B)
- `checkpoints/crnn/best_model.pt`: `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb` (`17,421,557` B)
- `reports/tamil_ctc_char_vocab.json`: `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` (`2,427` B)
- `checkpoints/crnn/tamil_ctc_char_vocab.json`: `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` (`2,427` B)
- `tests/fixtures/real_world_600dpi/ground_truth/gt_sample_1..4.txt`: intact (`34305a4ffb...`, `43023ce54e...`, `1142893661...`, `6ccaf210ac...`)
