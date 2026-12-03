# Kaggle GPU Fine-Tuning Results (`TamilCRNN` M1 -> Candidate)

- **Notebook Executed:** `experiments/tamil_ocr_complete_optimization/notebooks/Tamil_Handwritten_OCR_M1_Fine_Tuning.ipynb`
- **Base Checkpoint (Immutable):** `checkpoints/crnn/best_model.pt` (`17,421,557` bytes, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`)
- **Dataset Verified:** `75,736` train / `11,598` val / `16,184` test = `103,518` images (`0` NFC vocab roundtrip mismatches across `13,290` unique NFC words)
- **Effective Configuration (`kaggle_outputs/training_configuration.json`):** `AdamW`, `lr = 4e-5`, `weight_decay = 1e-4`, `batch_size = 256` across `2x Tesla T4` GPUs (`nn.DataParallel`), AMP mixed precision (`True`), gradient clip `5.0`, `ReduceLROnPlateau(factor=0.5, patience=2)`, `max_epochs = 15`, `early_stopping_patience = 4`.

---

## Epoch-by-Epoch Observed Training Log (`kaggle_outputs/training_log.csv`)

| Epoch | Train Loss | Val Loss | Val CER | Val WER | Val Exact Match | Learning Rate | Duration (`s`) | Selection Status |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `1` | `0.015843` | `0.057961` | `0.9626%` | `7.1995%` | `92.8005%` | `4.00e-05` | `483.55` | Best (`Epoch 1`) |
| `2` | `0.013098` | `0.057258` | `0.9150%` | **`6.8460%`** | **`93.1540%`** | `4.00e-05` | `468.26` | Best (`Epoch 2`) |
| `3` | `0.012495` | `0.057362` | `0.9300%` | `7.0357%` | `92.9643%` | `4.00e-05` | `467.97` | — |
| `4` | `0.012325` | `0.056579` | `0.9274%` | `6.9840%` | `93.0160%` | `4.00e-05` | `468.28` | — |
| `5` | `0.011010` | `0.056443` | `0.9212%` | `6.9495%` | `93.0505%` | `2.00e-05` | `467.33` | LR halved |
| **`6`** | `0.010329` | `0.056382` | **`0.9141%`** | `6.9236%` | `93.0764%` | `2.00e-05` | `468.59` | **Selected (`best_model_finetuned.pt`)** |
| `7` | `0.009935` | `0.055877` | `0.9256%` | `7.0098%` | `92.9902%` | `2.00e-05` | `468.52` | — |
| `8` | `0.009968` | `0.056287` | `0.9203%` | `6.9926%` | `93.0074%` | `2.00e-05` | `469.13` | — |
| `9` | `0.009534` | `0.055856` | `0.9300%` | `7.0616%` | `92.9384%` | `1.00e-05` | `467.29` | LR halved |
| `10` | `0.009267` | `0.056180` | `0.9247%` | `7.0616%` | `92.9384%` | `1.00e-05` | `469.63` | Early stop (`patience=4`) |

- **Total Fine-Tuning Time:** `4,698.55 s` (`~78.3 minutes` across `10` epochs).
- **Verified Saved Checkpoints (`kaggle_outputs/checkpoint_hashes.json` & local verification):**
  - `best_model_finetuned.pt` (`52,255,836` bytes, SHA-256: `68C07DE42F665843971BBAA41C24C3DF43FFECFA709D67AC1E286C0339799851`)
  - `last_checkpoint.pt` (`52,256,125` bytes, SHA-256: `358A81DB8A96190444BB98FF5458413DB35EDDF4EDB3E8B5A352A165D54441A9`)
  - `final_checkpoint.pt` (`52,256,272` bytes, SHA-256: `EF4A1E8D0F02D358988E2081A416D72088286E6638209309B3FE0F32BB1FB29A`)
