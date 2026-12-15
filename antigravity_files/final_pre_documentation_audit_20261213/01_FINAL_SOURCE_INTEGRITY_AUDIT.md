# 01 — Final Source Integrity & Security Audit (`Phase A`)

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Audit Date (UTC):** 2026-12-13  
**Workspace Audited:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/`  
**Original Workspace:** `/storage/emulated/0/Tamil-Handwritten-OCR/` (verified untouched)  
**External Antigravity Directory:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/antigravity_files/` (strictly outside Git)

---

## Summary Table (`Phase A1 – A5`)

| Check ID | Description | Status | Key Verified Evidence |
|---|---|---|---|
| `A1` | GitHub `main` commit parity | **PASS** | `branch = main`, `HEAD = 2723993750d9d7a298d55abf89c1c31c570b3af3`, `origin/main` (`git ls-remote`) = `2723993750d9d7a298d55abf89c1c31c570b3af3`, working tree clean (`## main...origin/main`). |
| `A2` | Source ZIP consistency | **PASS** | `/storage/emulated/0/Movies/Telegram/Tamil-Handwritten-OCR-Workspace.zip` (`247,607,121` bytes) pins `refs/heads/main = 2723993750d9d7a298d55abf89c1c31c570b3af3` with **117/117 tracked files matching SHA-256 identically** (`0` mismatches). |
| `A3` | Production model assets | **PASS** | All 4 locked assets match expected SHA-256 checksums; both `.pt` checkpoints verified as real ZIP/PyTorch binaries (`504b030400000808`), not LFS pointers. |
| `A4` | Large training dataset exclusion | **PASS** | `datasets/` (`tamil_word_dataset.zip`, ~5.1 GB) is excluded from GitHub `main` and the workspace ZIP; runtime OCR inference verified functional without it. |
| `A5` | Package security & completeness | **PASS** *(Security Warning on full-workspace ZIP)* | `0` credential files or secret patterns in tracked repo; all `22` required runtime/frontend/model files present. *Warning:* `Tamil-Handwritten-OCR-Workspace.zip` contains 8 gitignored private benchmark files under `tests/fixtures/real_world_600dpi/` and `.git/` and must remain private/local-only. |

---

## A1. GitHub `main` Commit Verification

- **Current Branch (`git branch --show-current`):** `main`
- **Local `HEAD` & `main` (`git rev-parse HEAD main`):** `2723993750d9d7a298d55abf89c1c31c570b3af3`
- **Remote `origin/main` (`git ls-remote origin refs/heads/main`):** `2723993750d9d7a298d55abf89c1c31c570b3af3`
- **Working Tree (`git status --short --branch`):** `## main...origin/main` (clean; private `tests/fixtures/real_world_600dpi/` and `isolated_files/` preserved locally and excluded by `.gitignore`).

---

## A2. Source ZIP Consistency Audit

Inspected candidate archives found on device:
1. **`/storage/emulated/0/Movies/Telegram/Tamil-Handwritten-OCR-Workspace.zip`** (`247,607,121` bytes, `Dec 13 21:35`):
   - Contains `Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/.git/refs/heads/main = 2723993750d9d7a298d55abf89c1c31c570b3af3`.
   - Byte-for-byte SHA-256 comparison across all `117` Git-tracked files: **`117/117` MATCH** (`mismatched=0`, `repo_only=0`, `zip_only=0` excluding `.git/`, caches, and gitignored `tests/fixtures/`).
2. **Older Archived Snapshots (Superseded Historical Backups, NOT Final `main`):**
   - `/storage/emulated/0/Movies/Telegram/Tamil-Handwritten-OCR.zip` (`246,618,628` bytes, `Dec 10`): `.git/refs/heads/main = 9374be2dd017949cc81d1ad260ed4fe36327c09c` (`95/117` match).
   - `/storage/emulated/0/Download/tamil-handwritten-unicode-main-new.zip` (`36,434,813` bytes, `Dec 6`): older GitHub export (`61` match, `23` mismatch).
   - `/storage/emulated/0/Download/tamil-handwritten-unicode-main.zip` (`162,739,306` bytes, `Dec 6`) & `-main-1.zip` (`266,291,703` bytes, `Nov 15`): older snapshots.

---

## A3. Production Model Assets Verification

| Asset Path | Exists | Size (Bytes) | Format Header | Expected SHA-256 | Actual SHA-256 | Match |
|---|---|---:|---|---|---|---|
| `checkpoints/crnn/best_model_finetuned_inference_only.pt` | Yes | `17,425,083` | Real binary (`504b0304...`, `is_lfs_ptr=False`) | `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392` | `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392` | **MATCH** |
| `checkpoints/crnn/best_model.pt` | Yes | `17,421,557` | Real binary (`504b0304...`, `is_lfs_ptr=False`) | `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb` | `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb` | **MATCH** |
| `reports/tamil_ctc_char_vocab.json` | Yes | `2,427` | JSON (`73` classes, blank `0`) | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` | **MATCH** |
| `checkpoints/crnn/tamil_ctc_char_vocab.json` | Yes | `2,427` | JSON (`73` classes, blank `0`) | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` | **MATCH** |

---

## A4. Dataset Exclusion & Runtime Independence

- `datasets/` (`tamil_word_dataset.zip`, `5,121,780,332` bytes) is excluded by `.gitignore` and verified absent (`has_datasets: 0`) from both GitHub `main` and `Tamil-Handwritten-OCR-Workspace.zip`.
- Normal inference loads only `checkpoints/crnn/best_model_finetuned_inference_only.pt` and `reports/tamil_ctc_char_vocab.json` (confirmed by live `/api/health` and `/api/ocr/document` tests without any dataset directory).

---

## A5. Package Security, Completeness & Repository Inventory

- **Tracked Credential / Secret Scan:** `SUSPECT_CRED_FILENAMES: []`, `SECRET_PATTERN_HITS: []` across all tracked non-binary files (`0` `.env`, `.pem`, `.key`, API keys, or tokens).
- **Completeness (`MISSING_REQUIRED_RUNTIME: []`):** All `22` required Flask, frontend, font (`NotoSansTamil-Regular.ttf`), model, OCR, and config files verified present.
- **Security Advisory on `Tamil-Handwritten-OCR-Workspace.zip` (`247.6 MB`):** Because it archives the full workspace tree rather than `git archive`, it contains `tests/fixtures/real_world_600dpi/` (`8` private benchmark files: 4 ZIPs + `gt_sample_1..4.txt`), `.git/`, `antigravity_files/` (`70` files), `isolated_files/` (`76` files), and `114` cache entries. Keep this archive strictly private; use `git archive --format=zip HEAD` if exporting a clean shareable ZIP for college submission.
- **Tracked Asset Classification (`117` files):**
  - *Application runtime (`8`):* `app/__init__.py`, `app/main.py`, `app/unicode_converter.py`, `app/templates/index.html`, `app/static/css/style.css`, `app/static/js/app.js`, `app/static/fonts/NotoSansTamil-Regular.ttf`, `app/static/uploads/.gitkeep`
  - *Model & OCR/data modules (`18`):* `checkpoints/crnn/*` (3), `reports/tamil_ctc_char_vocab.json` (1), `src/**` (14)
  - *Config (`11`):* `.gitattributes`, `.gitignore`, `LICENSE`, `Procfile`, `README.md`, `android_server.sh`, `gunicorn.conf.py`, `render.yaml`, `requirements.txt`, `requirements-dev.txt`, `requirements-training.txt`
  - *Tests & tracked verification fixtures (`34`):* `tests/*.py` (22), `outputs/verification/ocr_verification_report.json` (1), `outputs/verification/val_crops/*.jpg` (10), `outputs/exports/.gitkeep` (1)
  - *Docs, training, research & provenance (`46`):* `docs/*` (12), `training/kaggle/*` (8), `notebooks/kaggle_tamil_crnn_training.ipynb` (1), `reports/` non-vocab docs (3), `research/*` (1), `experiments/m1_accuracy_improvement/*` (18) — *(total: 8+18+11+34+46 = 117 tracked files)*.
