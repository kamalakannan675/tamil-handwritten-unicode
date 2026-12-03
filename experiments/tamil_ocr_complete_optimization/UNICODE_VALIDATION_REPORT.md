# Tamil Unicode Validation, Traceability & Confidence Report

- **Modules Verified & Upgraded:**
  - `src/data/vocab.py`: `TamilCTCCharacterVocabulary` (`73` tokens), `repair_geminate_virama`
  - `src/inference/ctc_decoder.py`: `ctc_greedy_decode`, **`compute_ctc_word_confidence`** *(new uncertainty & margin estimator)*
  - `src/ocr/full_page_ocr.py`: `validate_tamil_unicode_sequence`, `recognize_word_crop_detailed` *(raw CTC -> repaired -> NFC traceability)*, `assemble_line_words`, `is_enhanced_preprocessing_enabled` (`C4`), EXIF orientation normalization
  - `src/data/dataset.py`: `normalize_unicode: bool = True` NFC canonicalization (`13,290` unique NFC words, `0` roundtrip mismatches)

---

## 1. Non-Destructive Structural Tamil Unicode Taxonomy

`validate_tamil_unicode_sequence()` flags anomalies without deleting or mutating characters:
1. `LEADING_COMBINING_MARK`: Orphan dependent vowel sign (`ா`–`ௌ`, `ௗ`) or virama (`்`) at word start.
2. `INVALID_VOWEL_COMBINATION`: Independent vowel (`அ`–`ஔ`) followed immediately by a combining mark or virama (`அி`, `எெ`).
3. `CONSECUTIVE_VIRAMA`: Adjacent virama marks (`க்்`).
4. `MULTIPLE_VOWEL_SIGNS`: Adjacent dependent vowel signs on a consonant (`ொி`, `ாு`).

---

## 2. Valid Tamil Unicode Rate & Before/After `C4` Progress

- **Dataset Word Splits (`val` / `test`, `C4` vs. Baseline Cand D):**
  - `val_500`: `99.60%` structurally valid (`3` anomalies), `repair_diffs = 0`; Full Kaggle `val (11,598)` improved anomalies `47 -> 30`.
  - Held-out `test_500`: Valid Tamil Unicode **`99.20% -> 99.40%`** (`4 -> 3` anomalies, `repair_diffs = 1` under `C4`); Full Kaggle `test (16,184)` improved `84 -> 64`.
- **Full-Page Populations (`Pop A` / `Pop B`):**
  - Before `C4` (Fine-Tuned + Enh Seg + Cand D): Pop A = **`4`** anomalies (`அில்`, `பொிளத`, `எெல்வானை`, `எெயல்`), Pop B = **`5`** anomalies (`+ உலாு`).
  - **After `C4` (Fine-Tuned + Enh Seg + Gated Otsu-White + `LANCZOS`):** Pop A = **`1`** anomaly (`எெல்`), Pop B = **`1`** anomaly (`எெல்`), completely eliminating **`அில்`**, **`பொிளத`**, **`எெல்வானை`**, and **`உலாு`** at the image-conditioning stage without aggressive text masking or lexicons.
- **Safety Guarantees:** Valid geminates (`திருக்குறள்`, `எழுத்தெல்லாம்`, `பொருளிலார்க்கு`), conjuncts (`ஸ்ரீ`, `க்ஷ`), classical numerals (`௮ ௭`), mixed Tamil/English, punctuation, and empty inputs report `0` false anomalies. Raw CTC (`raw_ctc_text`), repaired (`repaired_text`), and canonical `NFC` (`text`) remain separately traceable per word.

---

## 3. Confidence Heuristic Calibration (`compute_ctc_word_confidence`)

- **On `val_500` (`C4`):** `448` high-confidence words achieved **`91.96%` exact word accuracy** vs. `52` `uncertain=True` words (`min_char_prob < 0.85 or mean_char_prob < 0.92`) at **`48.08%`** exact accuracy (`453/47`: `92.27%` vs `36.17%` on baseline).
- **On Held-Out `test_500` (`C4`):** `434` high-confidence words achieved **`94.47%` exact word accuracy** vs. `66` `uncertain=True` words at **`48.48%`**.
- Because rare high-confidence character substitutions still occur (e.g., `திருபுவனை` on `U17_SMP_001`), responses and UI explicitly include `confidence_disclaimer` reminding reviewers that softmax margin scores indicate relative ambiguity rather than spelling certainty.
