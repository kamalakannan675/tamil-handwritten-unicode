# Phase 3 — Dataset Quality Audit Report

- **Audit Date:** 2026-12-02
- **Archive Audited:** `datasets/raw/tamil_word_dataset.zip` (`5,121,780,332 bytes`, IIIT-INDIC-HW Tamil Word Dataset)
- **CTC Vocabulary Checked Against:** `reports/tamil_ctc_char_vocab.json` (`73` tokens, blank ID `0`)
- **Machine-Readable Artifact:** `experiments/m1_accuracy_optimization/metrics/dataset_audit_report.json`
- **Audit Script:** `experiments/m1_accuracy_optimization/scripts/run_dataset_audit.py`

---

## 1. Archive & Manifest Verification

Programmatic inspection of `datasets/raw/tamil_word_dataset.zip` confirmed all 7 nested archive entries (`compress_type = 8`, DEFLATE):

| Archive Entry | Compressed Bytes | Uncompressed Bytes | CRC-32 | Role |
|---|---:|---:|---|---|
| `train.txt` | `384,315` | `1,667,489` | `0xeea9f295` | `75,736` training labels |
| `train.zip` | `3,747,954,930` | `3,752,623,584` | `0x2979896d` | Training JPEG crops |
| `val.txt` | `55,862` | `222,874` | `0x52fafdab` | `11,598` validation labels |
| `val.zip` | `571,874,606` | `572,554,213` | `0xfa74c5f4` | Validation JPEG crops |
| `test.txt` | `79,417` | `331,578` | `0x17290bbc` | `16,184` test labels |
| `test.zip` | `801,363,212` | `802,329,793` | `0xe468a311` | Test JPEG crops |
| `vocab.txt` | `66,650` | `403,618` | `0x974d1aec` | `13,294` raw word lines |

- **Total Verified Labeled Word Crops:** `75,736 + 11,598 + 16,184 = 103,518`.

---

## 2. Quality, Integrity, Unicode & Overlap Findings

| Audit Check | `train` (`75,736`) | `val` (`11,598`) | `test` (`16,184`) | Notes |
|---|---:|---:|---:|---|
| Missing label rows | `0` | `0` | `0` | All manifest rows valid `<path>, <vocab_id>` |
| Invalid `vocab_id` indices | `0` | `0` | `0` | All indices in `[0, 13293]` |
| Empty labels | `0` | `0` | `0` | — |
| Missing images on extracted disk | `0` | `0` | `0` | Checked `isolated_files/datasets/extracted/{train,val}` & `scratch_m1_held_out_evaluation/test` |
| Zero-byte images | `0` | `0` | `0` | — |
| PIL image header/decode verified | `2,047` sampled | `11,598` (100%) | `16,184` (100%) | **`0` corrupted images** |
| Intra-split SHA-256 duplicates | Not hashed (75K HDD) | `1` duplicate | `0` duplicates | Exact image byte SHA-256 |
| Median image size (`W x H` px) | `1556 x 293` | `1547 x 293` | `1555 x 293` | Width `[380..4185]`, Height `[194..346]` |
| Unique NFC words per split | `11,561` | `6,051` | `8,139` | `val` OOV vs train: `532`; `test` OOV vs train: `1,198` |

### Key Anomalies & Memory Findings
1. **Non-NFC Entries in `vocab.txt`:** `41` of `13,294` raw words in `vocab.txt` are not in canonical Unicode `NFC` (`raw != unicodedata.normalize('NFC', raw)`). Normalizing to `NFC` collapses **`4` duplicate labels** (`13,294 -> 13,290` unique NFC words). Runtime encoding in `TamilCTCCharacterVocabulary.encode()` already normalizes to `NFC`, preventing label loss, though raw `vocab.txt` contains 41 decomposed strings.
2. **Zero Unsupported Characters:** `0` characters in `vocab.txt` fall outside the 73-token `reports/tamil_ctc_char_vocab.json` vocabulary.
3. **Zero Val-Test Image Leakage:** Cross-split image SHA-256 overlap between all `11,598` `val` images and all `16,184` `test` images is **`0`**.
4. **Writer Leakage Unknown:** Archive manifests do not store writer identifiers, so cross-split writer overlap cannot be ruled out from archive files alone.
5. **Critical Memory-Loading Defect in `src/data/dataset.py`:** `TamilWordDataset._get_zip_handles()` loads nested split archives using `io.BytesIO(self._main_zip.read(nested_name))`. Because `train.zip` inside `datasets/raw/tamil_word_dataset.zip` is compressed (`compress_type=8`) at `3.75 GB` uncompressed, reading `train` from `zip_path` crashes with `MemoryError` on `4 GB RAM` systems unless `extracted_dir` is supplied.

---

## 3. External Dataset Compatibility Assessment

- **uTHCD HDF5 (`isolated_files/datasets/data_uthcd/*.h5`):** `156` fixed isolated glyph classes (`64 x 64` centered character crops). **Incompatible** for direct merging with M1's 73-token word-level CTC vocabulary without synthetic multi-glyph composition and label re-mapping; retained separately for legacy `/api/predict`.
- **IIIT-Indic-HW-UC (`isolated_files/datasets/iiit_indic_hw_uc/`):** Separate experimental subset retained isolated; unverified for cross-split leakage against M1 `val`/`test` without full image hashing and writer metadata.
- **Original Dataset Integrity:** Unmodified (`5,121,780,332 bytes`).
