# Final Production Model Selection & Decision

## 1. Executive Decision
- **Selected Production Model:** **RETAIN** `checkpoints/crnn/best_model_finetuned_inference_only.pt` (Epoch 6 M1, SHA-256 `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`) and `reports/tamil_ctc_char_vocab.json` (`421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7`).
- **New Checkpoint Status:** No fine-tuned replacement candidate was promoted or trained during this cycle.

## 2. Quantitative Basis for Decision
1. **Production M1 (`Epoch 6`) vs. Base M1 (`Epoch 21`, `best_model.pt`):**
   - Production M1 outperforms Base M1 across all 4 held-out 600 DPI real-world pages:
     - **Overall CER:** `4.79%` (Prod) vs `5.79%` (Base) — `-1.00%` absolute improvement.
     - **Overall WER:** `31.05%` (Prod) vs `36.27%` (Base) — `-5.22%` absolute improvement.
     - **Punctuation-Insensitive CER:** `3.82%` (Prod) vs `4.85%` (Base).
   - On the 10 locally available IIIT-INDIC-HW validation word crops, both match `8/10` exact words (`3.00%` CER).
2. **Error Categorization Summary Across 4 Held-Out Pages (Production M1):**
   - **A. Character recognition (`66` word errors):** Dominated by handwriting stroke similarities (`அ -> வ`: `10`, `த -> க`: `4`, `ண -> ன`: `3`, vowel/pulli drops `ு`: `12`, `்`: `8`, `ை`: `6`, spurious `்`: `5`).
   - **B. Segmentation (`5` missing, `10` spurious splits):** Intra-word pen-lift splits (`விதைப் பான்`, `பசுமை யாக`, `மகிழ்ச் சி`, `வ ழைப்பம்`) and tight-word merges (`மழைபெய்தது`, `நீபிம்பம்`, `பழைெய்ககு`, `ஏங்கிவீசிட்`).
   - **C. Unicode conversion (`1` double virama `ன்்` in Sample 4, `3` validator flags total):** Flagged non-destructively by `validate_tamil_unicode_sequence()`.
   - **D. Punctuation (`13` token/quote discrepancies):** Includes OOV marks (`.`, `,`, `:`, `”`) handled via Stage-A/B outside the 73-class model.
3. **Genuine Fine-Tuning Blockers Identified on Device:**
   - **Data Availability Blocker:** `datasets/raw/tamil_word_dataset.zip` (75,736 train / 11,598 val words) is not present on Android; only `10` validation word crops exist outside the 4 held-out pages, which is insufficient to train without overfitting or leaking held-out test pages.
   - **Termux Training Dependency Blocker:** `torch.optim.Adam` / `AdamW` / `SGD` raise `ModuleNotFoundError: No module named 'sympy'` inside Termux PyTorch `2.15.0`.
4. **Android Runtime & Export Readiness:**
   - Verified `VmHWM = 426.73 MB` peak RSS, `8.75–10.75 s` per full 600 DPI page OCR, `0.01–3.28 s` TXT/DOCX/PDF export, A4 page layout, and reflected edits across all exports.

## 3. Rollback & Promotion Safeguards
- Production checkpoints and vocabulary hashes remain byte-for-byte identical:
  - `checkpoints/crnn/best_model_finetuned_inference_only.pt`: `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`
  - `checkpoints/crnn/best_model.pt`: `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb`
  - `reports/tamil_ctc_char_vocab.json`: `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7`
- **When Ready for Next Fine-Tuning Cycle (on workstation/GPU with `tamil_word_dataset.zip` + `sympy`):**
  1. Curate `>=1,500–3,000` verified multi-writer domain word crops mixed with IIIT-INDIC-HW replay samples plus an isolated `>=300`-word unseen-writer validation set.
  2. Run `experiments/m1_accuracy_improvement/scripts/run_finetune.py` outputting strictly to `experiments/m1_accuracy_improvement/checkpoints/`.
  3. Promote only if a candidate beats `4.79%` CER / `31.05%` WER **and** improves unseen-writer validation CER without Unicode, segmentation, export, or Android RSS regressions.
