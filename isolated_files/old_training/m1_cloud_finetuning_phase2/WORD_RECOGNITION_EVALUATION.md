# Word-Level Recognition Evaluation (Phase 2)

- **Checkpoint Evaluated:** `checkpoints/crnn/best_model.pt` (SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, unmodified)
- **Status:** Cloud/CUDA GPU fine-tuning blocked (`torch 2.14.0+cpu`, zero CUDA/cloud credentials); word-level metrics reflect locked M1 baseline alongside verified Phase 2 NFC normalization audit.

---

## 1. Word-Level Metrics (Baseline M1 Reference & Deterministic Slices)

| Split / Evaluation Mode | Samples | Avg CTC Loss | CER | WER | Exact Word Match | Unicode Anomalies |
|---|---:|---:|---:|---:|---:|---:|
| **Local `val` Slice (Greedy + Virama/NFC)** | `500` | `0.086740` | `1.5745%` | `12.0000%` | `88.0000%` | `2` |
| **Local `test` Slice (Greedy + Virama/NFC)** | `500` | `0.095527` | `1.8214%` | `13.0000%` | `87.0000%` | `5` |
| **Archived Kaggle `val` (Full)** | `11,598` | `0.063329` | `1.0057%` | `7.3461%` | `92.6539%` | N/A |
| **Archived Kaggle `test` (Full)** | `16,184` | `0.063609` | `1.1254%` | `8.0264%` | `91.9736%` | N/A |

---

## 2. Phase 2 Word-Level Label Hygiene (`unicode_label_audit.json`)

- Audited all `13,294` raw `vocab.txt` lines from `datasets/raw/tamil_word_dataset.zip`:
  - **`41`** non-NFC strings detected (`13,290` unique NFC words; `4` collision groups due to decomposed Tamil two-part vowel signs such as `கோடை` `U+0BC7 U+0BBE` vs `கோடை` `U+0BCB`).
  - Confirmed `all_encode_identically_after_nfc: true` (`0` silent token drops across `TamilCTCCharacterVocabulary`).
  - Added `normalize_unicode: bool = True` in `src/data/dataset.py` so every sample batch emits NFC-canonical Tamil targets.
- Fine-tuned candidate word comparison (`M1` vs `M1v2`) awaits cloud GPU execution (`TRAINING_PLAN.md`).
