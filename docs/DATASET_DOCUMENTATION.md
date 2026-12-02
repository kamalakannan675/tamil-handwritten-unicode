# Dataset Documentation

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Sole Active Training Dataset:** `datasets/raw/tamil_word_dataset.zip`  
**Isolated Datasets Directory (Local Only, Excluded from Git):** `isolated_files/datasets/`  

---

## 1. Original M1 Training Dataset

Only **one** training/evaluation dataset remains in the active `datasets/` directory: the original **IIIT-INDIC-HW Tamil Word Dataset** (`datasets/raw/tamil_word_dataset.zip`), used to train and evaluate **TamilCRNN M1**.

- **Path:** `datasets/raw/tamil_word_dataset.zip`
- **File Size:** `5,121,780,332 bytes` (~4.77 GB)
- **Git Status & Availability:** Excluded from Git tracking (`datasets/` is in `.gitignore`). This archive is **not** included in a fresh GitHub clone and is **not** required to run runtime OCR inference.

### Distinct Datasets: IIIT-INDIC-HW (M1 Word-Level) vs. uTHCD (Legacy 156-Class Character-Level)
- **M1 Dataset (`IIIT-INDIC-HW Tamil Word Dataset`):** A **word-level** dataset (`103,518` word crops, `13,294` unique words, `73` CTC tokens). The full-page OCR pipeline segments document pages into lines and words first and then uses **TamilCRNN M1** to transcribe individual word crops.
- **Legacy `uTHCD` Dataset (Isolated Characters):** A separate **isolated-character** benchmark dataset (`156` fixed character classes) used historically to train the legacy `uTHCDNet` classifier (`POST /api/predict` $\to$ `model/checkpoints/best_model.pt`). Its 156-class glyph taxonomy is **not directly interchangeable** with M1's 73-token CTC character vocabulary, and its `.h5` files are isolated locally under `isolated_files/datasets/data_uthcd/`.

### Archive Structure & Verified Split Counts

Programmatic inspection of `datasets/raw/tamil_word_dataset.zip` (recorded in `reports/dataset_audit.md` and `antigravity_files/DATASET_INVENTORY.md`):

| Entry Inside Master ZIP | Uncompressed Size | CRC-32 | Count / Role |
|---|---:|---|---|
| `train.txt` | `1,667,489 B` | `0xeea9f295` | `75,736` training labels (`train/X.jpg, vocab_id`) |
| `train.zip` | `3,752,623,584 B` | `0x2979896d` | `75,736` JPEG handwritten word images |
| `val.txt` | `222,874 B` | `0x52fafdab` | `11,598` validation labels (`val/X.jpg, vocab_id`) |
| `val.zip` | `572,554,213 B` | `0xfa74c5f4` | `11,598` JPEG handwritten word images |
| `test.txt` | `331,578 B` | `0x17290bbc` | `16,184` test labels (`test/X.jpg, vocab_id`) |
| `test.zip` | `802,329,793 B` | `0xe468a311` | `16,184` JPEG handwritten word images |
| `vocab.txt` | `403,618 B` | `0x974d1aec` | `13,294` unique Tamil words |

- **Total Labeled Word Images:** `75,736 + 11,598 + 16,184 = 103,518` (`73.2%` train / `11.2%` val / `15.6%` test).
- **Out-of-Vocabulary (OOV) Words (`reports/dataset_audit.md`):** `11,565` unique words in train; `6,052` in val (`532` unseen in train); `8,140` in test (`1,198` unseen in train), motivating character-level CTC sequence modeling instead of word-level classification.

---

## 2. Provenance Linking Dataset to Production M1

1. **`src/training/train_crnn.py` Defaults:** Uses `--zip_path datasets/raw/tamil_word_dataset.zip`, `--vocab_path reports/tamil_ctc_char_vocab.json`, and `--checkpoint_dir checkpoints/crnn`.
2. **Checkpoint Metadata:** `checkpoints/crnn/best_model.pt` stores `num_classes=73`, `vocab_size=73`, `val_metrics.num_samples=11598`, and `val_cer=0.010056723448926842` (exact match to `val.txt` sample count).
3. **Sample-Level Verification:** Cross-checking `val.txt`/`test.txt` + `vocab.txt` inside `tamil_word_dataset.zip` against archived evaluation runs matches exact sample strings (`val/1.jpg` -> `vocab_id 1037` = `ஆச்சரியமாய்ச்`; `val/2.jpg` -> `4499` = `கூட்டுகிறார்`; `val/3.jpg` -> `1355` = `இஞ்சினியரிங்`; `test/1.jpg` -> `8451` = `பச்சனுக்கும்`; `test/2.jpg` -> `10329` = `மக்களொடு`; `test/3.jpg` -> `1784` = `இறந்தவர்களது`).

**Runtime Inference Note:** Production web requests (`app/main.py` $\to$ `TamilFullPageOCR`) read only `checkpoints/crnn/best_model.pt` and `reports/tamil_ctc_char_vocab.json` and do **not** open `datasets/raw/tamil_word_dataset.zip` at runtime.

---

## 3. Vocabulary & Encoding

- Built and managed by `TamilCTCCharacterVocabulary` (`src/data/vocab.py`), persisted in `reports/tamil_ctc_char_vocab.json` and `checkpoints/crnn/tamil_ctc_char_vocab.json`.
- **Total Tokens:** `73` (`<blank>` at index `0`, hyphen `-` at index `1`, plus `71` Tamil Unicode codepoints across `0x0B80..0x0BFF`).
- All manifest files (`vocab.txt`, `train.txt`, `val.txt`, `test.txt`) use BOM-free UTF-8.

---

## 4. Dataset Loading Process & Split Strategy (`src/data/dataset.py`)

`TamilWordCRNNDataset` supports streaming directly from nested split archives inside `datasets/raw/tamil_word_dataset.zip` (or from an extracted folder) without pre-extracting gigabytes onto constrained disks:
1. Opens `split.txt` and `vocab.txt`, resolving each `(img_rel_path, vocab_id)` pair to a Unicode string (`unicodedata.normalize` handled cleanly during vocab construction).
2. Opens each word image lazily via `zipfile.ZipFile` as `'L'` grayscale.
3. Scales proportionally to `target_height = 64` with width clamped to `[16, max_width=512]`.
4. Inverts and normalizes intensity to `[0.0, 1.0]` via `(255.0 - np.array(resized, dtype=np.float32)) / 255.0`.
5. `pad_collate_fn` dynamically right-pads each batch to `max_w` rounded up to a multiple of `4` and computes exact `input_lengths = max_w // 4` for `CTCLoss`.
6. **Split Strategy:** Follows the fixed upstream `train` / `val` / `test` split manifests; validation and test evaluation (`src/inference/evaluate_crnn.py`) are always unaugmented.

---

## 5. Dataset Integrity Checks

- `tests/test_crnn_dataset.py` validates:
  - `TamilCTCCharacterVocabulary` token counts (`73`), blank ID `0`, round-trip encoding/decoding, and JSON persistence.
  - `pad_collate_fn` padding to multiples of `4` and exact `input_lengths = max_w // 4`.
  - Real `datasets/raw/tamil_word_dataset.zip` streaming (`test_real_dataset_loader`, explicitly gated behind `RUN_SLOW_ZIP_TEST=1` in fast test runs to avoid heavy ZIP I/O on HDD).
- `tests/test_augmentation.py` checks uTHCD HDF5 unaugmented val/test contract by falling back to `isolated_files/datasets/data_uthcd/hdf5_uTHCD_compressed.h5` (or skipping cleanly if unavailable locally).

---

## 6. Isolated Research Datasets (`isolated_files/datasets/`)

During the M1 production-lock cleanup, all non-production, experimental, and duplicate datasets were moved locally into `isolated_files/datasets/` (gitignored, preserved locally for offline reference, excluded from GitHub):

| Dataset | Original Path | Local Isolated Path | Reason Excluded from Production M1 |
|---|---|---|---|
| **uTHCD HDF5 & Alternative Splits** (`compressed`, `80_20`, `85_15`, `90_10`) | `data/*.h5` | `isolated_files/datasets/data_uthcd/` | Legacy 156-class isolated-character baseline dataset; runtime legacy `/api/predict` loads `model/checkpoints/best_model.pt` directly without HDF5 files. |
| **Duplicate Extracted M1 Copy** | `datasets/extracted/` | `isolated_files/datasets/extracted/` | Redundant 8.28 GB local extraction of `tamil_word_dataset.zip`. |
| **IIIT-Indic-HW-UC Raw & Extracted** | `datasets/raw/tamil_hw_uc.zip`, `datasets/iiit_indic_hw_uc/` | `isolated_files/datasets/raw/`, `isolated_files/datasets/iiit_indic_hw_uc/` | Used only for abandoned U14/U16 experimental checkpoints. |
| **Synthetic Tamil Lines** | `datasets/synthetic_tamil_lines/` | `isolated_files/datasets/synthetic_tamil_lines/` | Generated only for non-production Phase06/Phase07 line-CRNN experiments. |
| **U20C Numeral Benchmark** | `datasets/u20c_numeral_benchmark/` | `isolated_files/datasets/u20c_numeral_benchmark/` | Inactive U20C numeral experiment. |
| **Scratch Eval & Val Extracts** | `scratch/m1_held_out_evaluation/`, `scratch/val.zip`, etc. | `isolated_files/datasets/scratch_m1_held_out_evaluation/`, `isolated_files/datasets/scratch_val_extracts/` | Duplicate temporary extractions removed from `scratch/`. |
