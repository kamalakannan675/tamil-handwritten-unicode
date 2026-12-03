# Phase 2 Final Experiment & Readiness Report

- **Date:** 2026-12-02
- **Experiment Branch:** `experiment/m1-cloud-finetuning-phase2`
- **Production Branch (`main`):** `cfc04cb5ab5213e2a966a6a9b6f1672133c95288` (untouched)
- **Production Checkpoint:** `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, verified unchanged)
- **Final Phase 2 Verdict:** **`EXPERIMENT BLOCKED` (Cloud/CUDA GPU Unavailable for Weight Fine-Tuning; Independent Code, DataLoader, Unicode & Opt-In Segmentation Improvements Verified)**

---

## 1. Completed Engineering Work vs. Blocked Scope

### Completed & Verified on This Branch
1. **DataLoader 3.75 GB RAM Fix & Handle Hygiene (`src/data/dataset.py`):**
   - Replaced `io.BytesIO(self._main_zip.read(...))` with disk-backed 4 MB chunk streaming (`_ensure_disk_cached_nested_zip`), PID-isolated worker ZIP handles, explicit `close()`/`__enter__`/`__exit__`, and `with Image.open(...)`.
   - Streaming `val.zip` (`572 MB`) + `train` batch (`8`) ran at **`223.83 MB` Peak RSS**; `RUN_SLOW_ZIP_TEST=1 pytest tests/test_crnn_dataset.py -v` passed **`7 / 7`**.
2. **Unicode Non-NFC Label Audit & Canonicalization (`metrics/unicode_label_audit.json`, `src/data/dataset.py`):**
   - Audited all `13,294` raw `vocab.txt` words -> `41` non-NFC entries (`4` collision groups, `13,290` unique NFC words), confirmed **`all_encode_identically_after_nfc: true`**, and added `normalize_unicode: bool = True` NFC normalization in `TamilWordDataset`.
3. **Full-Page Segmentation Error Resolution (Opt-In `enhanced_segmentation=True` in `src/ocr/page_segmentation.py` & `src/ocr/full_page_ocr.py`):**
   - Added `filter_thick_horizontal_rules`, `filter_spurious_line_bounds`, and calibrated gap threshold (`0.25 * line_h`, boosted to `0.30 * line_h` for tall headline text `line_h >= 120`).
   - **Measured Improvement (using unchanged locked M1 weights):**
     - **Population A (`5` docs):** Full-Page CER **`16.85%` -> `12.53%`** (`-4.32 pp`), Full-Page WER **`78.95%` -> `52.63%`** (`-26.32 pp`), Word F1 **`79.39%` -> `92.44%`** (`+13.05 pp`), False Lines **`3` -> `1`**, Exact Docs **`0/5` -> `1/5`** (`U17_SMP_002`: `0.00%` CER / `0.00%` WER).
     - **Population B (`6` docs):** Full-Page CER **`16.15%` -> `12.31%`**, Full-Page WER **`73.85%` -> `50.77%`**.
   - Kept `enhanced_segmentation=False` as default so existing frozen production assertions in `tests/test_render_ocr_production.py` remain 100% green (`10 / 10`).
4. **CPU Thread Scaling & Complete Regression Suite:**
   - Verified optimal `torch.set_num_threads(2)` latency on 2-core hardware (`64.43 ms/word`, `392.95 MB` Peak RSS <= `512 MB` budget).
   - Combined active + experiment pytest suites: **`151 passed, 5 skipped, 0 failed`**.

### Blocked Scope (Honest Environment Constraint)
- **Neural Fine-Tuning (`M1` -> `M1v2`) Blocked:** Local host runs `torch 2.14.0+cpu` (`CUDA: False`, `3.83 GB` RAM) with zero cloud GPU CLI tools or credentials (`kaggle`, `gcloud`, `aws`, `az`, `modal`, `runpodctl`, plugins). No training epochs were executed and no synthetic fine-tuned checkpoint was created.

---

## 2. Recommended Next Action on GPU Hardware
1. Run `experiments/m1_accuracy_optimization/scripts/finetune_m1.py` on a CUDA GPU instance (T4/L4/A10G) using `TRAINING_CONFIGURATION.json` (`src/data/dataset.py` now streams safely under low RAM and emits NFC targets).
2. Re-evaluate the GPU fine-tuned checkpoint alongside `enhanced_segmentation=True` on Population A/B and held-out `test` (`16,184` samples) before promoting any weight or default-config change to `main`.
