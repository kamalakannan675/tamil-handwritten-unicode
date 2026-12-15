# Baseline Character-Level, Segmentation, Unicode & Punctuation Error Analysis

- **Active Production Model:** `checkpoints/crnn/best_model_finetuned_inference_only.pt` (SHA-256 `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`)
- **Benchmark Archive:** `tests/fixtures/real_world_600dpi/Full_page_sample_test_newest.zip`

## 1. Independent Baseline Recalculation (Samples 1–4)

| Sample | Original CER | Enhanced CER | Original WER | Enhanced WER | Raw NFC CER | No-Punct CER | No-Punct WER | Lines | Words |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sample 1 | 4.65% | 3.94% (22/559) | 37.14% | 34.29% (24/70) | 3.91% | 3.49% | 30.00% | 15 | 72 |
| Sample 2 | 6.08% | 5.01% (28/559) | 40.58% | 33.33% (23/69) | 5.33% | 4.40% | 31.88% | 15 | 74 |
| Sample 3 | 7.24% | 6.71% (38/566) | 42.03% | 39.13% (27/69) | 6.82% | 5.44% | 31.88% | 16 | 70 |
| Sample 4 | 3.78% | 3.78% (27/715) | 21.43% | 21.43% (21/98) | 4.57% | 2.32% | 16.33% | 19 | 97 |
| **Overall** | 5.34% | **4.79%** (115/2399) | 33.99% | **31.05%** (95/306) | 5.12% | 3.82% | 26.47% | - | - |

## 2. Quantified Error Category Breakdown (Production M1)

| Error Category | Count Across 4 Pages | Notes / Root Evidence |
|---|---:|---|
| `A_character_recognition` | 66 | Measured via word/char alignment & validator |
| `B_segmentation_missing_word` | 5 | Measured via word/char alignment & validator |
| `B_segmentation_spurious_word` | 10 | Measured via word/char alignment & validator |
| `C_unicode_double_virama` | 1 | Measured via word/char alignment & validator |
| `C_unicode_validator_flags` | 3 | Measured via word/char alignment & validator |
| `D_punctuation_quote_glyph_style` | 1 | Measured via word/char alignment & validator |
| `D_punctuation_spurious_token` | 1 | Measured via word/char alignment & validator |
| `D_punctuation_token` | 11 | Measured via word/char alignment & validator |

## 3.1 Sample 1 Alignment & Error Breakdown
- **Lines / Words:** 15 lines / 72 words
- **Unicode Validator Flags:** `0` 
- **Category Counts:** `{'A_character_recognition': 17, 'D_punctuation_token': 2, 'B_segmentation_spurious_word': 3, 'B_segmentation_missing_word': 1, 'D_punctuation_quote_glyph_style': 1}`

| Category | Subkind | Ground Truth | Enhanced OCR |
|---|---|---|---|
| `A_recognition` | `char_sub_or_edit` | `கிராமத்தில்` | `கிராழ்தில்` |
| `D_punctuation` | `punct_diff` | `உழைப்பாளி.` | `உழைப்பாளி` |
| `A_recognition` | `char_sub_or_edit` | `அவன்` | `வவன்` |
| `B_segmentation` | `spurious_token` | `` | `விதைப்` |
| `A_recognition` | `char_sub_or_edit` | `விதைப்பான்.` | `பான்.` |
| `A_recognition` | `char_sub_or_edit` | `கராமத்தில்` | `கராபத்தில்` |
| `B_segmentation` | `missing_word` | `மழை` | `` |
| `A_recognition` | `char_sub_or_edit` | `பெய்தது.` | `மழைபெய்தது.` |
| `A_recognition` | `char_sub_or_edit` | `விதைகள்` | `வித்கள்` |
| `A_recognition` | `char_sub_or_edit` | `அந்த` | `வந்த` |
| `B_segmentation` | `spurious_token` | `` | `பசுமை` |
| `A_recognition` | `char_sub_or_edit` | `பசுமையாக` | `யாக` |
| `D_punctuation` | `punct_diff` | `மாறியது,` | `மாறியது` |
| `A_recognition` | `char_sub_or_edit` | `மகிழ்ச்சி` | `மகிழ்க்சி` |
| `A_recognition` | `char_sub_or_edit` | `அவன்` | `அவள்` |
| `A_recognition` | `char_sub_or_edit` | `அன்றிலிருந்து` | `வன்றிலிருந்து` |
| `A_recognition` | `char_sub_or_edit` | `ஆர்வத்துடன்` | `வர்வத்துடன்` |
| `A_recognition` | `char_sub_or_edit` | `விவசாயம்` | `விவ்சாயம்` |
| `A_recognition` | `char_sub_or_edit` | `தொடங்கினான்.` | `தடங்கினான்.` |
| `A_recognition` | `char_sub_or_edit` | `உ` | `வ` |
| `B_segmentation` | `spurious_token` | `` | `"வ` |
| `A_recognition` | `char_sub_or_edit` | `"உழைப்பும்` | `ழைப்பும்` |
| `A_recognition` | `char_sub_or_edit` | `வெற்றி` | `வற்றி` |
| `D_punctuation` | `quote_style` | `கிடைக்கும்”` | `கிடைக்கும்"` |

## 3.2 Sample 2 Alignment & Error Breakdown
- **Lines / Words:** 15 lines / 74 words
- **Unicode Validator Flags:** `0` 
- **Category Counts:** `{'A_character_recognition': 17, 'B_segmentation_spurious_word': 5, 'D_punctuation_token': 1}`

| Category | Subkind | Ground Truth | Enhanced OCR |
|---|---|---|---|
| `A_recognition` | `char_sub_or_edit` | `விவசாயி` | `விவசாமி` |
| `B_segmentation` | `spurious_token` | `` | `மகிழவும்` |
| `A_recognition` | `char_sub_or_edit` | `மிகவும்` | `வ` |
| `A_recognition` | `char_sub_or_edit` | `உழைப்பாளி.` | `ழைப்பாளி.` |
| `A_recognition` | `char_sub_or_edit` | `ஒரு` | `ஒ` |
| `A_recognition` | `char_sub_or_edit` | `அவன்` | `வவன்` |
| `A_recognition` | `char_sub_or_edit` | `விதைகள்` | `விகைக்ள்` |
| `A_recognition` | `char_sub_or_edit` | `அந்த` | `வந்த` |
| `B_segmentation` | `spurious_token` | `` | `முளைத்` |
| `A_recognition` | `char_sub_or_edit` | `முளைத்தன.` | `தன` |
| `A_recognition` | `char_sub_or_edit` | `சில` | `கில` |
| `B_segmentation` | `spurious_token` | `` | `பகமை` |
| `A_recognition` | `char_sub_or_edit` | `பசுமையாக` | `யாக` |
| `D_punctuation` | `punct_diff` | `மாறியது,` | `மாறியது` |
| `A_recognition` | `char_sub_or_edit` | `மேலும்` | `மலும்` |
| `A_recognition` | `char_sub_or_edit` | `செய்ய` | `செசய்ய` |
| `A_recognition` | `char_sub_or_edit` | `தொடங்கினான்.` | `தடங்கினான்.` |
| `B_segmentation` | `spurious_token` | `` | `கறுவது` |
| `A_recognition` | `char_sub_or_edit` | `கூறுவது,` | `வ` |
| `A_recognition` | `char_sub_or_edit` | `"உழைப்பும்` | `ழைப்பும்` |
| `B_segmentation` | `spurious_token` | `` | `சிடைக்கும்` |
| `A_recognition` | `char_sub_or_edit` | `கிடைக்கும்”` | `என்` |
| `A_recognition` | `char_sub_or_edit` | `என்பதாகும்.` | `பதாகும்.` |

## 3.3 Sample 3 Alignment & Error Breakdown
- **Lines / Words:** 16 lines / 70 words
- **Unicode Validator Flags:** `1` [{'type': 'MULTIPLE_VOWEL_SIGNS', 'pos': 197, 'sequence': 'ைெ', 'codepoints': 'U+0BC8 + U+0BC6', 'description': "Consecutive dependent vowel signs 'ைெ' detected"}]
- **Category Counts:** `{'D_punctuation_token': 3, 'A_character_recognition': 19, 'B_segmentation_missing_word': 2, 'B_segmentation_spurious_word': 2, 'D_punctuation_spurious_token': 1, 'C_unicode_validator_flags': 1}`

| Category | Subkind | Ground Truth | Enhanced OCR |
|---|---|---|---|
| `D_punctuation` | `punct_diff` | `உழைப்பாளி.` | `உழைப்பாளி` |
| `D_punctuation` | `punct_diff` | `அவனிடம்` | `அவனிடம்.` |
| `A_recognition` | `char_sub_or_edit` | `அவன்` | `வவன்` |
| `A_recognition` | `char_sub_or_edit` | `உழைத்து` | `உமைக்க,` |
| `B_segmentation` | `missing_word` | `ஒரு` | `` |
| `A_recognition` | `char_sub_or_edit` | `நாள்` | `ஒருநாள்` |
| `A_recognition` | `char_sub_or_edit` | `அந்த` | `வந்த` |
| `A_recognition` | `char_sub_or_edit` | `கராமத்தில்` | `கிராமத்தில்` |
| `B_segmentation` | `missing_word` | `மழை` | `` |
| `A_recognition` | `char_sub_or_edit` | `பெய்தது.` | `பழைெய்ககு` |
| `A_recognition` | `char_sub_or_edit` | `நன்றாக` | `நன்றாக்` |
| `A_recognition` | `char_sub_or_edit` | `அந்த` | `வந்த` |
| `A_recognition` | `char_sub_or_edit` | `பசுமையாக` | `பசமையாக` |
| `A_recognition` | `char_sub_or_edit` | `மாறியது,` | `ஊறியது` |
| `B_segmentation` | `spurious_token` | `` | `மகிழ்ச்` |
| `A_recognition` | `char_sub_or_edit` | `மகிழ்ச்சி` | `சி` |
| `A_recognition` | `char_sub_or_edit` | `அடைந்தான்.` | `வடைந்தான்.` |
| `A_recognition` | `char_sub_or_edit` | `கொடுத்ததை` | `கடுத்ததை` |
| `A_recognition` | `char_sub_or_edit` | `அன்றிலிருந்து` | `வன்றிலிருந்து` |
| `A_recognition` | `char_sub_or_edit` | `ஆர்வத்துடன்` | `இரவத்துடன்` |
| `A_recognition` | `char_sub_or_edit` | `தொடங்கினான்.` | `தொடங்கிளன்` |
| `B_segmentation` | `spurious_token` | `` | `கூறுவது` |
| `A_recognition` | `char_sub_or_edit` | `கூறுவது,` | `வ` |
| `A_recognition` | `char_sub_or_edit` | `"உழைப்பும்` | `ழைப்பம்` |
| `A_recognition` | `char_sub_or_edit` | `கிடைக்கும்”` | `கிடக்கும்` |
| `B_segmentation` | `spurious_token` | `` | `-` |
| `D_punctuation` | `punct_diff` | `-கமலகண்ணன்` | `கமலகண்ணன்` |

## 3.4 Sample 4 Alignment & Error Breakdown
- **Lines / Words:** 19 lines / 97 words
- **Unicode Validator Flags:** `2` [{'type': 'INVALID_VOWEL_COMBINATION', 'pos': 578, 'sequence': 'ஒு', 'codepoints': 'U+0B92 + U+0BC1', 'description': "Independent vowel 'ஒ' is illegally followed by combining mark 'ு'"}, {'type': 'CONSECUTIVE_VIRAMA', 'pos': 194, 'sequence': '்்', 'codepoints': 'U+0BCD + U+0BCD', 'description': 'Consecutive virama (pulli) marks detected'}]
- **Category Counts:** `{'D_punctuation_token': 5, 'A_character_recognition': 13, 'B_segmentation_missing_word': 2, 'C_unicode_double_virama': 1, 'C_unicode_validator_flags': 2}`

| Category | Subkind | Ground Truth | Enhanced OCR |
|---|---|---|---|
| `D_punctuation` | `punct_diff` | `நிழலானேன்..` | `நிழலானேன்...` |
| `D_punctuation` | `punct_diff` | `ஆண்:` | `ஆண்` |
| `A_recognition` | `char_sub_or_edit` | `நாணும்` | `நானும்` |
| `B_segmentation` | `missing_word` | `நீ` | `` |
| `A_recognition` | `char_sub_or_edit` | `பிம்பம்` | `நீபிம்பம்` |
| `A_recognition` | `char_sub_or_edit` | `பூசிட` | `ழூசிட` |
| `C_unicode` | `double_virama` | `நிழலானேன்.....` | `நிழலானேன்்.` |
| `A_recognition` | `char_sub_or_edit` | `தோணுதே` | `தோனுதே` |
| `A_recognition` | `char_sub_or_edit` | `பின்னே` | `பின்ன` |
| `A_recognition` | `char_sub_or_edit` | `மினுக்கிறேனே` | `மினுக்குறேனே` |
| `D_punctuation` | `punct_diff` | `மிதக்குறேனே.....` | `மிதக்குறேனே...` |
| `A_recognition` | `char_sub_or_edit` | `உள்ள` | `உளீள` |
| `A_recognition` | `char_sub_or_edit` | `தந்ததில்லையே` | `தந்ததில்லை` |
| `D_punctuation` | `punct_diff` | `ஒப்படைக்கிறேன்...` | `ஒப்படைக்கிறேன்.` |
| `A_recognition` | `char_sub_or_edit` | `நாணும்` | `நானும்` |
| `B_segmentation` | `missing_word` | `ஏங்கி` | `` |
| `A_recognition` | `char_sub_or_edit` | `வீசிட` | `ஏங்கிவீசிட்` |
| `A_recognition` | `char_sub_or_edit` | `ஒரு` | `ஒு` |
| `A_recognition` | `char_sub_or_edit` | `சுழன்றே` | `சழன்றே` |
| `A_recognition` | `char_sub_or_edit` | `பூசிட` | `ழூசிட` |
| `D_punctuation` | `punct_diff` | `நிழலானேன்...` | `நிழலானேன்.` |