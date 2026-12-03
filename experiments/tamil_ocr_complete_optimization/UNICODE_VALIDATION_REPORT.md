# Tamil Unicode Validation & Normalization Report (Phase 1 & Phase 7)

- **Modules Verified:**
  - `src/data/vocab.py`: `TamilCTCCharacterVocabulary` (`73` classes, `<blank>` at index `0`), `repair_geminate_virama`, `TAMIL_COMBINING_MARKS`, `TAMIL_CONSONANTS`, `TAMIL_VOWEL_SIGNS`
  - `src/ocr/full_page_ocr.py`: `validate_tamil_unicode_sequence` (non-destructive advisory validator), `assemble_line_words`
  - `src/data/dataset.py`: `normalize_unicode: bool = True` NFC label canonicalization

---

## 1. Taxonomy Enforced by `validate_tamil_unicode_sequence()`

The validator inspects NFC-normalized text without mutating or deleting any character:
1. `LEADING_COMBINING_MARK`: Word/token starts with a dependent vowel sign (`ா`..`ௌ`, `ௗ`) or virama (`்`) without a base consonant.
2. `INVALID_VOWEL_COMBINATION`: Independent vowel (`அ`–`ஔ`) followed immediately by a dependent vowel sign or virama (e.g., `அி`, `எெ`).
3. `CONSECUTIVE_VIRAMA`: Adjacent virama marks (`க்்`).
4. `MULTIPLE_VOWEL_SIGNS`: Adjacent dependent vowel signs on a consonant (e.g., `ொி`, `ாு`).

## 2. Safeguards Verified Against Valid & Mixed Inputs

- **Valid Geminates & Pulli Sequences Preserved:** `திருக்குறள்`, `எழுத்தெல்லாம்`, `அவ்வுலகம்`, `பொருளிலார்க்கு` (`0` anomalies; `repair_geminate_virama` repairs invalid `[VOWEL_SIGN]+[VIRAMA]+[CONSONANT]+[VOWEL_SIGN]` such as `திரு்குறள் -> திருக்குறள்` without mutating valid geminates).
- **Legitimate Compound / Rare Tamil Sequences Preserved:** Multi-syllable Grantha/conjuncts (`ஸ்ரீ`, `க்ஷ`, `இரவிக்னேஷ்வரன்`), classical Tamil numerals (`௮`, `௭`), mixed Tamil + English tokens, punctuation (`.`, `-`, `,`), and empty strings pass with `0` false anomalies.
- **No Unjustified Post-Correction:** Lexicon-free orthographic CTC transition masking was rejected after empirical testing showed `+0.58 pp` full-page CER degradation on Population B (`10.19% -> 10.77%`). Valid Unicode anomalies remain flagged transparently via `anomalies` in JSON API responses and evaluation reports.
