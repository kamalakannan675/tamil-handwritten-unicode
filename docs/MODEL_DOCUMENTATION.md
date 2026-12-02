# Model Documentation — TamilCRNN M1

**Production Model Name:** TamilCRNN M1  
**Model Definition:** `TamilCRNN` in `src/models/crnn.py`  
**Authoritative Checkpoint:** `checkpoints/crnn/best_model.pt`  
**Checkpoint Size:** `17,421,557 bytes` (16.61 MiB)  
**Checkpoint SHA-256:** `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`  
**Tracking:** Git LFS (`*.pt` in `.gitattributes`)  

---

## 1. Architecture Overview (`TamilCRNN` in `src/models/crnn.py`)

`TamilCRNN` is a sequence-to-sequence Convolutional Recurrent Neural Network designed for variable-width handwritten Tamil word images normalized to height `H = 64` and width `W` (multiple of `4`):

1. **Four-Stage CNN Feature Extractor (`self.cnn`):**
   - **Stage 1:** `Conv2d(1, 64, kernel_size=3, stride=1, padding=1)` $\to$ `BatchNorm2d(64)` $\to$ `ReLU` $\to$ `MaxPool2d(kernel_size=2, stride=2)`  
     *(Output shape: `B x 64 x 32 x W/2`)*
   - **Stage 2:** `Conv2d(64, 128, kernel_size=3, stride=1, padding=1)` $\to$ `BatchNorm2d(128)` $\to$ `ReLU` $\to$ `MaxPool2d(kernel_size=2, stride=2)`  
     *(Output shape: `B x 128 x 16 x W/4`)*
   - **Stage 3:** `Conv2d(128, 256, kernel_size=3, stride=1, padding=1)` $\to$ `BatchNorm2d(256)` $\to$ `ReLU` $\to$ `MaxPool2d(kernel_size=(4, 1), stride=(4, 1))`  
     *(Output shape: `B x 256 x 4 x W/4`)*
   - **Stage 4:** `Conv2d(256, 512, kernel_size=3, stride=1, padding=1)` $\to$ `BatchNorm2d(512)` $\to$ `ReLU` $\to$ `MaxPool2d(kernel_size=(4, 1), stride=(4, 1))`  
     *(Output shape: `B x 512 x 1 x W/4`)*
2. **Temporal Squeeze & Linear Projection (`self.proj`):**
   - Collapses the height dimension (`H = 1`) and permutes to `(B, T, 512)` where `T = W // 4`.
   - Applies `Linear(512, 256)`.
3. **Recurrent Sequence Modeling (`self.rnn`):**
   - 2-layer Bidirectional LSTM: `nn.LSTM(input_size=256, hidden_size=256, num_layers=2, bidirectional=True, batch_first=True, dropout=0.2)`.
   - Output feature dimension per time step: `2 * 256 = 512`.
4. **CTC Classification Head (`self.fc`):**
   - `Linear(512, 73)` applied per time step.
   - Permuted to `(T, B, 73)` for `torch.nn.CTCLoss` and greedy decoding.

> [!NOTE]
> **Documentation Reconciliation:** Earlier backup notes (`docs/PRODUCTION_M1_BACKUP.md` original Nov 15 draft and `docs/GITHUB_PRODUCTION_M1_BACKUP_REPORT.md`) described the CNN backbone as 5 layers starting at 32 channels with `4,354,825` parameters. Inspection of `src/models/crnn.py` and `checkpoints/crnn/best_model.pt` confirms that the superseded 5-layer figure does not reflect the implemented M1 model, which uses **4 convolutional stages (`1 -> 64 -> 128 -> 256 -> 512`)**, `Linear(512, 256)`, 2-layer BiLSTM (`hidden_size=256`, `dropout=0.2`), and `Linear(512, 73)` with **`4,350,153` trainable parameters** and **`4,352,077` total state-dictionary tensor elements**.

---

## 2. Parameter & Checkpoint Metadata Summary

Verified directly against `src/models/crnn.py` and `checkpoints/crnn/best_model.pt`:

| Property | Verified Value |
|---|---|
| **Architecture Class** | `TamilCRNN(num_classes=73, in_channels=1, hidden_size=256)` |
| **Trainable Parameters** | `4,350,153` |
| **State Dictionary Elements** | `4,352,077` (includes BatchNorm buffers) |
| **Checkpoint Keys** | `epoch`, `model_state_dict`, `val_metrics`, `num_classes`, `hidden_size`, `vocab_size` |
| **Saved `epoch`** | `21` |
| **Saved `num_classes` / `vocab_size`** | `73` / `73` |
| **Saved `hidden_size`** | `256` |
| **File Size** | `17,421,557` bytes |
| **SHA-256** | `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB` |

---

## 3. CTC Vocabulary & Blank Token

- **Active Production Path:** `reports/tamil_ctc_char_vocab.json` (loaded by `app/main.py` $\to$ `TamilFullPageOCR`).
- **Backup / Deployment Copy:** `checkpoints/crnn/tamil_ctc_char_vocab.json` (2,581 bytes).
- **Token Count:** `73` (`num_tokens: 73`).
- **Blank Token:** Index `0` = `"<blank>"`.
- **Character Tokens (Indices `1..72`):**
  - Index `1`: ASCII hyphen `-`
  - Indices `2..72` (`71` Tamil Unicode codepoints): Ayudha Ezhuthu (`ஃ`), 12 independent vowels (`அ`–`ஔ`), 23 consonants (`க`–`ஹ`, including Grantha `ஜ`, `ஶ`, `ஷ`, `ஸ`, `ஹ`), 11 dependent vowel signs (`ா`–`ௌ`), virama/pulli (`்`), `ௐ`, length mark `ௗ`, Tamil digits (`௦`–`௯`), and traditional Tamil symbols/numbers (`௰`–`௺`).

---

## 4. Training & Validation Configuration

Verified from `src/training/train_crnn.py`, `notebooks/kaggle_tamil_crnn_training.ipynb`, and archived M1 training artifacts in `isolated_files/old_reports/checkpoints_crnn/training_log.json`:

| Parameter | Verified Setting |
|---|---|
| **Training Dataset** | `datasets/raw/tamil_word_dataset.zip` (75,736 train / 11,598 val / 16,184 test word crops) |
| **Loss Function** | `nn.CTCLoss(blank=0, zero_infinity=True)` |
| **Optimizer** | `Adam` with initial learning rate `0.0005` (`training_log.json` epoch 1), `ReduceLROnPlateau` scheduler |
| **Gradient Clipping** | `clip_grad_norm_(model.parameters(), 5.0)` in `train_crnn.py` |
| **Completed Epochs** | `25` epochs (best checkpoint saved at **Epoch 21**; total recorded training time `6,734.23 s`) |
| **Default Batch Size / Input Height** | `32` / `H = 64 px`, `max_width = 512 px` (`train_crnn.py` / `TamilWordCRNNDataset`) |

---

## 5. Word-Level Benchmark Metrics (Not Full-Page Accuracy)

All metrics stored in `checkpoints/crnn/best_model.pt` (`val_metrics`) and the **local-only** archived evaluation logs under `isolated_files/old_reports/checkpoints_crnn/` (`evaluation_crnn_val.json`, `evaluation_crnn_test.json`, `training_log.json` — excluded from GitHub via `.gitignore` and not present in a fresh clone) measure **isolated word-crop recognition performance** on the **IIIT-INDIC-HW Tamil Word Dataset** (`tamil_word_dataset.zip`) splits. **These are word-level dataset metrics and must NOT be interpreted as full-page OCR accuracy**:
- **Word recognition performance (reported below):** Measured on pre-cropped dataset words.
- **Line segmentation, word segmentation, Unicode reconstruction, and end-to-end full-page OCR performance:** Depend additionally on `PageSegmenter`, photo quality, layout geometry, and orthographic post-processing; no full-page benchmark accuracy score is claimed in the checkpoint metadata.

| Split | Source Record | Samples | Avg CTC Loss | Word-Level CER | Word-Level WER | Exact Word Match Accuracy |
|---|---|---:|---:|---:|---:|---:|
| **Validation (`val`, Epoch 21)** | `best_model.pt` (`val_metrics`) & local `evaluation_crnn_val.json` | `11,598` | `0.063329` | `0.010057` (`1.0057%`) | `0.073461` (`7.3461%`) | `0.926539` (`92.6539%`) |
| **Test (`test`, Epoch 21)** | Local archived `evaluation_crnn_test.json` (Kaggle run) | `16,184` | `0.063609` | `0.011254` (`1.1254%`) | `0.080264` (`8.0264%`) | `0.919736` (`91.9736%`) |

---

## 6. Inference & Greedy CTC Decoding

1. **Preprocessing (`TamilFullPageOCR.preprocess_word_crop`):**
   - Converts segmented word crop to grayscale `'L'`.
   - Applies ink-density-gated percentile contrast stretching (`(2, 98)` if `mean(arr < 128) < 0.05` else `(5, 95)` when `p_high - p_low > 15`).
   - Scales proportionally to height `64 px`, clamping width to `[16, 512]` and rounding up to a multiple of `4`.
   - Converts to inverted `[0.0, 1.0]` float32 tensor `(1, 1, 64, W)`.
2. **Inference:** Runs `model(tensor)` inside `torch.no_grad()` on CPU (`torch.set_num_threads(1)` under Flask).
3. **Greedy Decoding (`ctc_greedy_decode` in `src/inference/ctc_decoder.py`):**
   - Computes `argmax` per frame across `T = W // 4` frames.
   - Collapses adjacent identical token IDs (`if token != prev_token`) and drops `blank_idx = 0`.
   - Decodes indices to UTF-8 text using `vocab.decode()`.
4. **Unicode Normalization:** Runs `repair_geminate_virama()` and `unicodedata.normalize('NFC', ...)`.

---

## 7. Known Model Limitations & Legacy Model Distinction

- **Domain Gap:** Trained on clean cropped IIIT-INDIC-HW Tamil words rather than arbitrarily skewed, shadowed, or multi-column handwritten notebook photos.
- **Decoding Strategy:** Uses greedy CTC decoding without dictionary/language-model rescoring or beam search in production; visually close pairs (e.g., *pulli* dots, `ா`/`ர` tails, or subtle short/long loops) have no contextual spell-correction.
- **Word Width Cap:** Crops wider than `512 px` at `H = 64` are compressed horizontally to `512 px`, reducing horizontal resolution per glyph (`T = 128` time steps).
- **Word-Level Role vs. End-to-End Full Page:** `TamilCRNN M1` is a word-crop sequence recognizer executed after `PageSegmenter` extracts word boxes; it is not a standalone end-to-end page-level model.
- **Separate Legacy Model (`uTHCDNet`):** `POST /api/predict` loads `model/checkpoints/best_model.pt` (`uTHCDNet`, 156 fixed isolated-character classes from the separate uTHCD dataset), which is completely separate from and not interchangeable with `TamilCRNN M1`'s 73-token CTC vocabulary (`checkpoints/crnn/best_model.pt`).
