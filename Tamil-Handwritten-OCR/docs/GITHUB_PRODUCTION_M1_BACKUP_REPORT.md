# Production M1 OCR System — GitHub Backup & Verification Report

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**System Milestone:** Production M1 OCR System Preservation  
**Date of Audit & Snapshot:** 2026-11-15  
**Auditor:** ML Operations & Reproducibility Specialist  
**Target Repository:** https://github.com/kamalakannan675/tamil-handwritten-unicode.git  
**Live Production Endpoint:** https://tamil-handwritten-unicode.onrender.com  

---

## 1. Executive Summary

This report documents the successful backup, cryptographic verification, and GitHub synchronization of the authoritative **Production M1 OCR System** on the `main` branch.

All production assets—including model architecture code, frozen neural weights (`best_model.pt`), CTC vocabulary mappings, layout segmentation logic, web APIs, unit tests, and comprehensive restoration documentation—have been audited, validated, committed, pushed to GitHub, and verified via an independent fresh clone with Git LFS retrieval.

---

## 2. Remote Repository & Commit Provenance

| Parameter | Authoritative Value |
|---|---|
| **Remote Repository URL** | `https://github.com/kamalakannan675/tamil-handwritten-unicode.git` |
| **Tracked Branch** | `main` |
| **Primary Backup Commit Hash** | `75772296b727760ca469d8d5374000ec8224e4ac` |
| **Commit Message** | `backup: preserve current production M1 OCR system` |
| **Parent Commit** | `3691f059ca9b19e7cf3df9fec719c8f258ef9099` |
| **Git Working Tree Status** | Clean, synchronized with `origin/main` |

---

## 3. Production Checkpoint & Asset Cryptographic Verification

The production weights and vocabulary were verified locally and remotely following Git LFS smudge retrieval.

### A. Model Checkpoint (`checkpoints/crnn/best_model.pt`)
- **Relative Path:** `checkpoints/crnn/best_model.pt`
- **File Size:** `17,421,557 bytes` (16.61 MB)
- **SHA-256 Checksum:** `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`
- **Architecture *(Superseded Historical Description)*:** The original Nov 15 snapshot report described `TamilCRNN` as `5 Conv2D + BatchNorm + ReLU layers + 4 MaxPool layers` with `4,354,825` trainable parameters. Verified source inspection of [src/models/crnn.py](../src/models/crnn.py) confirms the actual M1 implementation uses **4 CNN stages** (`1 -> 64 -> 128 -> 256 -> 512`), `Linear(512, 256)`, 2-layer Bidirectional LSTM (`hidden_size=256`, `dropout=0.2`), and `Linear(512, 73)` with **`4,350,153` trainable parameters** (`4,352,077` total `state_dict` elements).
- **Storage Backend:** Git Large File Storage (Git LFS) tracked via `.gitattributes` (`*.pt`)
- **Integrity Status:** **100% EXACT MATCH** across local working tree and remote clone.

### B. CTC Vocabulary (`checkpoints/crnn/tamil_ctc_char_vocab.json` & `reports/tamil_ctc_char_vocab.json`)
- **Relative Paths:** `checkpoints/crnn/tamil_ctc_char_vocab.json` (checkpoint-adjacent copy) and `reports/tamil_ctc_char_vocab.json` (active runtime default loaded by `app/main.py` and `src/ocr/full_page_ocr.py`)
- **Total Classes:** 73 discrete tokens
- **CTC Blank Index:** Index `0` (`<blank>`)
- **Character Indices:** Indices `1` to `72` representing unique Tamil Unicode glyphs, vowel signs, and virama marks
- **Bidirectional Mappings:** Validated via `TamilCTCCharacterVocabulary` (`char2idx` and `idx2char`).

---

## 4. Security & Isolation Audit

Prior to committing and pushing to `main`:
1. **Secret Scanning:** Scanned all tracked files and directories using an automated entropy and regex credential detector (`scratch/scan_secrets.py`).
   - Results: **0 secrets, 0 API keys, 0 private tokens detected**.
2. **Phase09 & Research Isolation:**
   - In-progress Phase 09 experimental files were safely stashed (`WIP: Phase09 experimental changes`).
   - Experimental line-level CRNN weights (`experiments/m1_phase07_line_crnn/`) and raw datasets (`datasets/`) are explicitly excluded via `.gitignore`.
   - `.gitignore` was updated and committed to permanently protect the `main` branch from research caches, experimental test scripts, and diagnostic dumps.

---

## 5. Verification Test Results

### A. Automated Integration Test Suite (`tests/test_render_ocr_production.py`)
Executed with `pytest tests/test_render_ocr_production.py -v`:
- Total Tests: 10
- Passed: 10
- Failed: 0
- Execution Time: 117.84 seconds
- Tested Capabilities:
  - Preflight image validation and low-light / small-crop rejection
  - End-to-end full-document OCR across 8 test images
  - Document exports (TXT, DOCX, and PDF with Noto Sans Tamil font shaping)
  - Concurrency safety under multi-threaded requests

### B. Direct Python Engine Verification
Executed end-to-end sanity script testing:
1. `TamilCTCCharacterVocabulary`: Loaded 73 tokens cleanly.
2. `TamilCRNN`: Loaded `checkpoints/crnn/best_model.pt` without weight mismatch.
3. CTC Greedy Decode: Evaluated tensor shape `(32, 1, 73)` $\to$ decoded output `['த']`.
4. `TamilFullPageOCR`: Initialized full-page pipeline, processed synthetic image, detected 1 line and 2 word boundaries.
5. Flask Application Client:
   - `GET /` $\to$ HTTP 200 OK
   - `GET /health` $\to$ HTTP 200 OK (`{"status": "ok"}`)
   - `GET /api/health` $\to$ HTTP 200 OK (`{"checkpoint_exists": True, "checkpoint_size_bytes": 17421557, "ocr_engine_loaded": True, "status": "healthy"}`)

### C. Fresh Remote Clone Verification
A clean clone was executed into an isolated directory (`temp_clone_verification`):
```bash
git clone --depth 1 https://github.com/kamalakannan675/tamil-handwritten-unicode.git temp_clone_verification
```
Results:
- Git checkout: 184 files checked out (100% complete)
- Git LFS Smudge: 2/2 LFS objects downloaded (170.78 MB transferred)
- Downloaded `best_model.pt` SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`
- Checksum Match: **True (100% verified)**
- Temporary clone directory cleanly deleted after verification.

---

## 6. Documentation Deliverables

1. **[docs/PRODUCTION_M1_BACKUP.md](./PRODUCTION_M1_BACKUP.md)**:
   - Restoration manual detailing M1 architecture, tensor specifications, CTC decoding rules, full-page segmentation logic, virtual environment setup, and cloud deployment.
2. **[README.md](../README.md)**:
   - Historical note: At the Nov 15 backup commit (`7577229`), `README.md` Section 27 linked to the backup guide; `README.md` was subsequently rewritten into the unified landing page for the final documentation release.

---

## 7. Conclusion

The current **Production M1 OCR System** is fully backed up, cryptographically verified, and safely preserved on GitHub branch `main`. Future research (including Phase 09 improvements or candidate line-level CRNN fine-tuning) can now proceed with guaranteed rollback capability to this verified baseline.
