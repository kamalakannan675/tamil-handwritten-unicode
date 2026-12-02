# Phase 2 Dataset Integrity, Memory Fix & Unicode Label Audit Report

- **Date:** 2026-12-02
- **Archive Audited:** `datasets/raw/tamil_word_dataset.zip`
- **Size:** `5,121,780,332` bytes
- **SHA-256:** `F40CD5286F65A0DC5E8726D9EA06D9F27C577A3C71F21FBCDA2CE277EF2AA269` (unmodified)
- **Audit Artifact:** `experiments/m1_cloud_finetuning_phase2/metrics/unicode_label_audit.json`

---

## 1. Critical DataLoader Memory Fix Verified (`src/data/dataset.py`)

### Root Cause Resolved
Previously, `TamilWordDataset._get_zip_handles()` buffered nested split archives (`train.zip` = `~3.75 GB`, `val.zip` = `~572 MB`) via `io.BytesIO(self._main_zip.read(nested_name))`, causing immediate RAM exhaustion on `3.83 GB` systems and skipping slow ZIP streaming tests (`tests/test_crnn_dataset.py`).

### Fix Implemented & Measured
- Implemented `_ensure_disk_cached_nested_zip()` with `4 MB` buffered chunk streaming into a temporary disk cache, PID-isolated ZIP handle tracking (`_handle_pid`), explicit `close()`, context manager `__enter__`/`__exit__`, and deterministic `with Image.open(...)` handle disposal.
- **Measured Streaming RAM Benchmark (`val.zip` + `train` batch DataLoader):**
  - Initial RSS: `191.58 MB`
  - After streaming `572 MB` `val.zip` + random index lookups `[0, 500, 11597]`: `27.38 s`, `rss=202.82 MB`, **`peak=212.86 MB`**
  - After loading `train` DataLoader (`batch_size=8`): **`rss=222.68 MB`**, **`peak=223.83 MB`**
- **Test Verification (`RUN_SLOW_ZIP_TEST=1 pytest tests/test_crnn_dataset.py -v`):** **`7 passed in 94.04 s`** (`0` skipped, `0` failed).

---

## 2. 41 Non-NFC Vocabulary Entries & Tokenization Consistency Audit

- **Raw `vocab.txt` Entries:** `13,294`
- **Unique Strings After Unicode NFC Normalization:** `13,290`
- **Non-NFC Strings Identified:** `41` (decomposed Tamil two-part vowel sequences such as `U+0BC7 U+0BBE` vs `U+0BCB`)
- **Colliding NFC Word Groups (`4` Total):**
  1. `கோடை` (`U+0B95 U+0BCB U+0B9F U+0BC8`): IDs `4641` (`கோடை`: train `8`, val `1`, test `0`) & `4859` (`கோடை`: train `6`, val `1`, test `3`)
  2. `தொடர்ந்து`: IDs `7290` (`தொடர்ந்து`: train `6`) & normalized duplicate
  3. `பொருள்கள்`: decomposed `ெ + ா` vs `ொ`
  4. `பொழுதும்`: decomposed `ெ + ா` vs `ொ`
- **Vocabulary Encoding Impact:**
  - Verified **`all_encode_identically_after_nfc: true`** across all `41` non-NFC entries — both decomposed (`U+0BC7 U+0BBE`) and composed (`U+0BCB`) sequences decompose/encode safely under `TamilCTCCharacterVocabulary` (`0` silent character drops).
  - Enabled `normalize_unicode: bool = True` in `TamilWordDataset` so every yielded sample label is normalized deterministically to Unicode NFC.
