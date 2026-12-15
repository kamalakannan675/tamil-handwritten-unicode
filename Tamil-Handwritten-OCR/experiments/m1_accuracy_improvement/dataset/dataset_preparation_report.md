# Dataset Preparation & Verification Report — M1 Accuracy Improvement

## 1. Local Dataset Availability Audit
- **Vocabulary:** `reports/tamil_ctc_char_vocab.json` (`73` CTC classes; SHA-256 `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7`)
- **Primary Training Archive (`datasets/raw/tamil_word_dataset.zip`):** `NOT PRESENT ON DEVICE` (103,518 word archive excluded from 6 GB RAM Android runtime workspace).
- **Local Verified Word Crops (`validation_reference_only`):** `10` labeled word images (`100` non-space characters) from `outputs/verification/val_crops`.
- **Held-Out Real-World Evaluation Set (`held_out_test`):** `4` full-page 600 DPI scans (`306` words, `2097` non-space chars). Strictly excluded from training/validation.

## 2. 73-Class Vocabulary & Punctuation Coverage Findings
- The M1 vocabulary contains index `0` (`<blank>`), hyphen `-` (`U+002D`), and `71` Tamil characters/numerals (`73` classes total).
- **Out-of-Vocabulary (OOV) symbols found in ground truth:** `", ,, ., :, ”`
- Punctuation marks `.`, `,`, `"`, `”`, `:` cannot be predicted directly by the locked 73-class CRNN linear head (`fc: 512 -> 73`); they depend on Stage-A geometric recognition (`src/ocr/punctuation.py`) and Stage-B contextual restoration.

## 3. Split Summary & Leak Prevention
| Split | Samples | Words | Non-Space Chars | Source | Allowed in Fine-Tuning? |
|---|---:|---:|---:|---|---|
| `train` | 0 | 0 | 0 | Missing (`tamil_word_dataset.zip` absent) | Yes (when supplied) |
| `validation_reference_only` | 10 | 10 | 100 | `outputs/verification/val_crops/` | Val reference only (too small for fine-tuning) |
| `held_out_test` | 4 | 306 | 2097 | `Full_page_sample_test_newest.zip` + `gt_sample_1..4.txt` | **NO (strictly held out)** |

## 4. Sufficiency Verdict & Required Additional Samples
- **Verdict:** **INSUFFICIENT LOCAL TRAINING DATA FOR SAFE FINE-TUNING.**
- Fine-tuning a ~17.4 MB `TamilCRNN` (`hidden_size=256`) requires either:
  1. Restoring `datasets/raw/tamil_word_dataset.zip` (75,736 train / 11,598 val words) for replay/regularized domain adaptation, OR
  2. Curating at least **1,500–3,000+ newly transcribed handwritten word crops** (plus **>=300 unseen-writer validation words** and **>=300 unseen-writer test words**) across multiple writers, pen thicknesses, fast/slanted writing styles, pulli-heavy words, and common confused prefixes (`அ/வ`, `ம/வ`, `எ/வ`, `உ/வ`, `கொ/சொ/தொ`, long vowel `ே`/`ோ`).
- Neither the `10` validation crops nor the `4` held-out pages may be repurposed as training data.
