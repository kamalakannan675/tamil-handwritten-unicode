# Dataset Inventory & Provenance Report

**Audit Date:** 2026-12-02  
**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Active Production Model:** TamilCRNN M1 (`checkpoints/crnn/best_model.pt`)

---

## 1. Original M1 Training Dataset Verification (RETAINED ACTIVE)

**Path:** `datasets/raw/tamil_word_dataset.zip`  
**File Size:** `5,121,780,332 bytes` (~4.77 GB)

### Verified Archive & Split Integrity
Inspected programmatically directly inside `datasets/raw/tamil_word_dataset.zip`:
- **`vocab.txt`** (`403,618 bytes`, CRC `0x974d1aec`): **13,294** unique Tamil words yielding **72** unique characters (`71` Tamil Unicode + `1` hyphen `-`), plus CTC blank index `0` = **73 classes**.
- **`train.txt`** (`1,667,489 bytes`, CRC `0xeea9f295`) + **`train.zip`** (`3,752,623,584 bytes` uncompressed, CRC `0x2979896d`): **75,736** labeled training word images.
- **`val.txt`** (`222,874 bytes`, CRC `0x52fafdab`) + **`val.zip`** (`572,554,213 bytes` uncompressed, CRC `0xfa74c5f4`): **11,598** labeled validation word images.
- **`test.txt`** (`331,578 bytes`, CRC `0x17290bbc`) + **`test.zip`** (`802,329,793 bytes` uncompressed, CRC `0xe468a311`): **16,184** labeled test word images.
- **Total Verified Samples:** `75,736 + 11,598 + 16,184 = 103,518` word images.

### Direct Provenance Linking Dataset to M1 Checkpoint
1. `src/training/train_crnn.py` defaults `--zip_path` to `datasets/raw/tamil_word_dataset.zip`, `--vocab_path` to `reports/tamil_ctc_char_vocab.json`, and `--checkpoint_dir` to `checkpoints/crnn`.
2. `checkpoints/crnn/best_model.pt` records `num_classes=73`, `vocab_size=73`, `val_metrics.num_samples=11598`, and `val_cer=0.010056723448926842` (Epoch 21).
3. Archived M1 evaluation JSONs (`isolated_files/old_reports/checkpoints_crnn/evaluation_crnn_val.json` with `cer=0.010056723448926842`, `num_samples=11598`) list ground truth for `val/1.jpg`, `val/2.jpg`, `val/3.jpg` as `ஆச்சரியமாய்ச்`, `கூட்டுகிறார்`, `இஞ்சினியரிங்`; programmatic inspection of `val.txt` + `vocab.txt` inside `datasets/raw/tamil_word_dataset.zip` confirmed exact matches (`vocab_id` `1037`, `4499`, `1355`).
4. `isolated_files/old_reports/checkpoints_crnn/evaluation_crnn_test.json` (`num_samples=16184`) lists `test/1.jpg`, `test/2.jpg`, `test/3.jpg` as `பச்சனுக்கும்`, `மக்களொடு`, `இறந்தவர்களது`; `test.txt` + `vocab.txt` inside `datasets/raw/tamil_word_dataset.zip` confirmed exact matches (`vocab_id` `8451`, `10329`, `1784`).

**Production Runtime Note:** Deployed production OCR inference (`app/main.py` -> `TamilFullPageOCR`) uses the frozen weights (`checkpoints/crnn/best_model.pt`) and vocabulary (`reports/tamil_ctc_char_vocab.json`) without reading `datasets/raw/tamil_word_dataset.zip` during HTTP requests; however, `datasets/raw/tamil_word_dataset.zip` is retained as the sole active training/evaluation dataset and is used by `tests/test_crnn_dataset.py` and `src/training/train_crnn.py`.

---

## 2. Complete Dataset Inventory & Disposition

| Dataset Name | Original Location | Dataset Type | Used for M1 Training? | Needed by Production Inference? | Final Location | Reason for Keeping or Isolating |
|---|---|---|---|---|---|---|
| **IIIT-INDIC-HW Tamil Word Dataset (Master ZIP)** | `datasets/raw/tamil_word_dataset.zip` | Nested ZIP archive (103,518 images, 4.77 GB) | **Yes (Verified Authoritative Source)** | No (inference uses `.pt` + `.json`), Yes for M1 tests (`test_crnn_dataset.py`) & training | **`datasets/raw/tamil_word_dataset.zip`** (KEPT) | Verified original M1 training dataset; required sole active dataset per policy. |
| **Duplicate Extracted M1 Dataset** | `datasets/extracted/` | Extracted `train/`, `val/`, `train.zip`, `val.zip` (87,339 files, 8.28 GB) | Duplicate local extraction of above | No | `isolated_files/datasets/extracted/` | Eliminates duplicate extracted copy while keeping recoverable archive offline. |
| **IIIT-Indic-HW-UC Raw ZIP** | `datasets/raw/tamil_hw_uc.zip` | ZIP archive (6.44 GB) | No (experimental U14/U16) | No | `isolated_files/datasets/raw/tamil_hw_uc.zip` | Experimental dataset not used by Production M1. |
| **IIIT-Indic-HW-UC Extracted** | `datasets/iiit_indic_hw_uc/` | Word/char image & text tree (212,103 files, 6.18 GB) | No (experimental U14/U16) | No | `isolated_files/datasets/iiit_indic_hw_uc/` | Experimental dataset for abandoned U14/U16 experiments. |
| **Synthetic Tamil Lines** | `datasets/synthetic_tamil_lines/` | Synthetic PNG lines + JSONL manifests (55,051 files, 4.33 GB) | No (Phase06/Phase07 candidate) | No | `isolated_files/datasets/synthetic_tamil_lines/` | Generated only for non-production line-CRNN candidate. |
| **U20C Numeral Benchmark** | `datasets/u20c_numeral_benchmark/` | Images + manifests (38 files, 1.20 MB) | No (experimental U20C) | No | `isolated_files/datasets/u20c_numeral_benchmark/` | Experimental numeral benchmark, inactive. |
| **uTHCD Compressed & Alternative Splits** | `data/` (`hdf5_uTHCD_compressed.h5`, `80_20`, `85_15`, `90_10`) | 4 HDF5 files (115.47 MB total) | No (legacy 156-class CNN baseline, not CRNN M1) | No (`app/inference.py` loads `model/checkpoints/best_model.pt` only) | `isolated_files/datasets/data_uthcd/` | Per Section 3 policy, uTHCD HDF5 datasets & alternative splits are isolated outside active data dirs (`test_dataset.py` skips cleanly when HDF5 absent). |
| **Scratch Held-Out M1 Eval Extract** | `scratch/m1_held_out_evaluation/` | 16,195 extracted test files (770.61 MB) | Subset extraction of M1 test split | No | `isolated_files/datasets/scratch_m1_held_out_evaluation/` | Redundant temporary extraction in `scratch/`. |
| **Scratch Val Zip & Text Extracts** | `scratch/val.zip`, `val.txt`, `vocab.txt`, `test_single_dir/` | 546.24 MB temp copies | Duplicate extract of M1 val split | No | `isolated_files/datasets/scratch_val_extracts/` | Redundant scratch files moved out of active workspace. |
