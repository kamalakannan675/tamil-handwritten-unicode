# Phase 5 — Tamil Handwritten OCR Error Analysis and Improvement Plan

- **Generated (UTC):** 2026-12-10T18:37:25.980898+00:00
- **Release Commit:** `c7e8b139294cb34c8208c106e1cba188d8c33b40`
- **Production Checkpoint:** `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`)
- **Production Vocabulary:** `reports/tamil_ctc_char_vocab.json` (`421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7`)
- **Mode:** Strictly read-only error analysis and improvement planning (no model training, no source/checkpoint/vocab/benchmark edits).

## Executive Summary & Phase 4 Baseline

- **Normalized (`enhanced_text`)**: CER **4.79%** (`115/2399`), WER **31.05%** (`95/306`)
- **Punctuation-Insensitive (`enhanced_text`)**: CER **3.82%** (`89/2332`), WER **26.47%** (`81/306`)
- **Word / Line / Page Exact Match**: **72.55%** (`222/306`), Line exact **14/65**, Page exact **0/4**
- **Pre-Punctuation-Restoration (`full_text`)**: Norm CER **5.34%**, Norm WER **33.99%**

### Root-Cause Decomposition of All 115 Character Edits & 95 Word Errors

Line-by-line Levenshtein alignment across all 65 lines identifies **66 mismatched word/span chunks**:
- `WORD_SUBSTITUTION`: **38** | `MULTI_WORD_SPAN`: **11** | `PUNCTUATION_ONLY`: **8** | `WORD_SPLIT`: **4** | `SPLIT_PLUS_CHAR_ERR`: **2** | `MERGE_PLUS_CHAR_ERR`: **2** | `WORD_MERGE`: **1**.
- Out of **115** total normalized character edits (`48 sub, 49 del, 18 ins`), **74** edits (`43 sub, 23 del, 8 ins`) remain after stripping punctuation and intra-chunk spaces, while **41** edits stem from punctuation differences (Stage A misses/noise + Stage B vs handwritten `.....`/`..`) and word-boundary space splits/merges.
- **11 word-split events** and **5 word-merge events** disproportionately inflate WER (`31.05%`) relative to CER (`4.79%`).

---

## Task 1 — Character Confusion Analysis

### Requested Pairs

| Pair | Observed Direction & Count | Examples (Sample/Line, Min Conf) | Classification |
|---|---:|---|---|
| **அ / வ** | `அ → வ`: **10** (+ `ஆ → வ`: **1**) | `அவன்→வவன்` (S1 L3 `0.923`, S2 L3 `0.999`, S3 L3 `0.692`), `அந்த→வந்த` (S1 L7 `0.982`, S2 L5 `1.000`, S3 L5 `0.997`, S3 L7 `0.980`), `அன்றிலிருந்து→வன்றிலிருந்து` (S1 L10 `0.998`, S3 L10 `0.924`), `அடைந்தான்.→வடைந்தான்.` (S3 L8 `0.849`), `ஆர்வத்துடன்→வர்வத்துடன்` (S1 L11 `0.619`) | **Genuine CRNN error.** All 11 occur at word-initial position with `stem_x1=0` on non-quoted words (verified zero Stage A clipping). |
| **ய / ம** | `ய → ம`: **1** (+ `ழ → ம`: **1**) | `விவசாயி→விவசாமி` (S2 L1 `0.901`); `உழைத்து→உமைக்க,` (S3 L3 `0.753`) | **Genuine CRNN error** (looped base curve confusion in handwritten `யி`/`மி`). |
| **ப / ழ** | `ப → ழ`: **2** (+ `ம → ப`: **2**, `த → ழ`: **1**) | `பூசிட→ழூசிட` (S4 L4 `0.728`, S4 L17 `0.646`); `கராமத்தில்→கராபத்தில்` (S1 L5 `0.982`), `மழை→பழை...` (S3 L5 `0.485`), `கிராமத்தில்→கிராழ்தில்` (S1 L1 `0.858`) | **Genuine CRNN error** (similar looped/descended bases `பூ`/`ழூ`, `ம`/`ப`). |
| **ன / ண** | `ண → ன`: **3** (+ `ன → ள`: **1**) | `நாணும்→நானும்` (S4 L1 `0.892`, S4 L14 `0.993`), `தோணுதே→தோனுதே` (S4 L6 `0.902`); `அவன்→அவள்` (S1 L9 `0.862`) | **Genuine CRNN error** (2-loop `ன` vs 3-loop `ண` handwriting confusion). |
| **நூ / னு** | **0** occurrences | GT counts across all 4 files: `'நூ'=0`, `'நு'=0`, `'னு'=3` (S4: `மின்னுதே` x2 exact; `மினுக்கிறேனே→மினுக்குறேனே` `ி→ு`) | **Not present in baseline.** No `நூ`/`னு` tokens exist in GT to trigger this confusion. |
| **உ / வ** *(discovered)* | `உ → வ`: **5** | `உ→வ` (S1 L12 `0.963`), `"உழைப்பும்→"வ ழைப்பும்` (S1 L12 `0.828`, S2 L12 `0.734`, S3 L12 `0.777`), `உழைப்பாளி.→வ ழைப்பாளி.` (S2 L2 `0.939`) | **Combined segmentation split + CRNN error.** Initial `உ` split off as an isolated 1-glyph crop and read as `வ`. |

### Other Frequent Character Errors (Punctuation-Insensitive)
- **Substitutions (43 total):** `த→க` (4: `விதைகள்→விகைக்ள்`, `உழைத்து→உமைக்க`, `பெய்தது→பழைெய்ககு` x2), `ம→ப` (2), `ச→க` (2: `மகிழ்ச்சி→மகிழ்க்சி`, `சில→கில`), `ு→க` (2), `க→ச` (1: `கிடைக்கும்→சிடைக்கும்`), `ா→ஊ` (1: `மாறியது→ஊறியது` conf `0.286`), `ா→ள` (1: `தொடங்கினான்→தொடங்கிளன்`).
- **Deletions (23 total):** `ு` (4), `ொ` (3: `தொடங்கினான்→தடங்கினான்` x2, `கொடுத்ததை→கடுத்ததை`), `ே` (3: `மேலும்→மலும்`, `பின்னே→பின்ன`, `தந்ததில்லையே→தந்ததில்லை`), `ம` (2), `ர` (2: `ஒரு→ஒ`, `ஒரு→ஒு`), `ெ` (1: `வெற்றி→வற்றி`), `ூ` (1: `கூறுவது→கறுவது`), `ை` (1: `கிடைக்கும்→கிடக்கும்`).
- **Insertions (8 total):** `்` (5: `நன்றாக→நன்றாக்`, `விதைகள்→வித்கள்`/`விகைக்ள்`, `வீசிட→வீசிட்`, `நிழலானேன்→நிழலானேன்்`), `க` (1), `ச` (1), `ி` (1: S3 L5 GT handwritten `கராமத்தில்` predicted by M1 as `கிராமத்தில்`).

---

## Task 2 — Word Segmentation & Image Preprocessing Investigation

### Image Preparation & Word Crop Preprocessing (`app/main.py`, `src/ocr/full_page_ocr.py`)
- All 4 600 DPI JPEGs (`4960×7014`, 34.79 MP) entered `_decode_and_prepare_image_with_meta` with `jpeg_draft_divisor=2` (`2480×3507`) and `LANCZOS` downscale to `1556×2200` (`MAX_OCR_IMAGE_DIMENSION=2200`).
- Median line heights after segmentation: S1 `84.0 px`, S2 `81.0 px`, S3 `97.5 px`, S4 `79.0 px`.
- **100% (`313/313`) of segmented word crops** satisfied clean-white gating (`p75 >= 242 and p95 >= 250`) and ran through grayscale `BILINEAR` `H=64` scaling.
- Short/split crops yielded narrow tensors (`min_tensor_w = 24–32 px`, `44/313` crops `< 80 px`), giving tight CTC time resolution (`T=17` in S4 L15 `ஒரு -> ஒு`).

### Word Splits (11) vs Word Merges (5) — The `17–33 px` Threshold Collision Band

`PageSegmenter(enhanced_segmentation=True)` derives `adaptive_gap = max(7, round(eff_h * 0.25))` (and `0.30 * eff_h` when `eff_h >= 120`) from bounding-box line height `line_h`. Protruding ascenders/descenders inflate `line_h`, creating an overlap zone where **intra-word pen lifts (`17–33 px`) exceed `adaptive_gap` while real inter-word spaces (`18–25 px`) fall below it**:

- **Splits (`11` events):**
  - S1 L4 `விதைப் | பான்.` (`gap=26 > 18`, real space `99`)
  - S1 L7 `பசுமை | யாக` (`gap=20 > 19`, real spaces `46–85`)
  - S1 L12 `"வ | ழைப்பும்` (`gap=32 > 19`)
  - S2 L2 `வ | ழைப்பாளி.` (`gap=21 > 17`, real spaces `72–91`)
  - S2 L7 `முளைத் | தன` (`gap=20 == 20`) & `பகமை | யாக` (`gap=21 > 20`, real spaces `46–82`)
  - S2 L12 `வ | ழைப்பும்` (`gap=26 > 24`, real spaces `34–85`)
  - S2 L14 `என் | பதாகும்.` (`gap=17 > 16`)
  - S3 L8 `மகிழ்ச் | சி` (`gap=33 > 29`, real spaces `63–93`)
  - S3 L12 `வ | ழைப்பம்` (`gap=47 > 40`, where tall-line `0.30` boost still stayed below `47`)
  - S3 L15 `- | கமலகண்ணன்` (`gap=20 > 16`)
- **Merges (`5` events):**
  - S1 L5 `மழைபெய்தது.` (`internal_gap=20 < adapt_gap 24`)
  - S3 L5 `ஒருநாள்` (`internal_gap=23 < adapt_gap 28`) & `பழைெய்ககு` (`internal_gap=25 < adapt_gap 28`)
  - S4 L4 `நீபிம்பம்` (`internal_gap=18 < adapt_gap 21`)
  - S4 L14 `ஏங்கிவீசிட்` (`internal_gap=20 < adapt_gap 22`)
- **Secondary blockers:** `segment_words_in_line` only merges fragments narrower than `0.22 * line_h` (`~18–21 px`), leaving wider syllable halves (`24–76 px`) unmerged; meanwhile `ENABLE_WORD_REFUSION` is `False` by default, inspects padded boxes (`max_gap_px=8`), and rejects fusions when `comb_pred` corrects initial `வ` back to `உ` (`comb_pred.startswith(t1)` fails).

---

## Task 3 — Unicode Anomalies Trace (Image Crop → Logits → Normalization)

| Anomaly | Sample / Line | CTC Trace & Logit Probabilities | Exact Root Cause |
|---|---|---|---|
| `ைெ` (`MULTIPLE_VOWEL_SIGNS`, `U+0BC8+U+0BC6`) | S3 L5 W4 (`பழைெய்ககு` vs GT `மழை பெய்தது.`) | `T=39` (`W=156`): `ழ(0.756)` → `ை(0.999,1.000)` → `<B>`×7 → `ெ(0.669,0.942; alt='ப' 0.147)` → `ய(0.773,0.652; alt='ப' 0.266)` → `் க க ு` | Segmentation merge (`25px < 28px`) followed by CRNN dropping consonant `ப` in `பெய்தது`. `repair_geminate_virama` (`repair_applied=False`) does not fix consecutive dependent vowel signs. |
| `ன்்` (`CONSECUTIVE_VIRAMA`, `U+0BCD+U+0BCD`) | S4 L5 W1 (`நிழலானேன்்.` vs GT `நிழலானேன்.....`) | `T=61` (`W=244`): `ன(1.000)` → `்(0.987)` → `<B>`×5 → `்(0.4001; alt='<B>' 0.328, min_margin=0.0725)` | Stage A `3b` ellipsis detector failed because Dot 1 (`263..268`) overlapped `ன்` (`218..268`), making `no_tall_above=False`. Fallback `3d` trimmed only Dot 5 (`stem_x2=296`), feeding 4 untrimmed baseline dots to CRNN, which hallucinated a second pulli `்`. |
| `ஒு` (`INVALID_VOWEL_COMBINATION`, `U+0B92+U+0BC1`) | S4 L15 W0 (`ஒு` vs GT `ஒரு`) | `T=17` (`W=68`): `ஒ(0.973)` → `<B>`×8 → `<B>(0.731, alt='ர' 0.265)` → `ு(0.999,0.888)` | Narrow crop (`T=17`, `4 px/step`); narrow medial `ர` under-activated behind blank frame (`0.265` vs `0.731`), leaving orphaned `ு` attached to `ஒ`. `repair_geminate_virama` does not inspect independent-vowel + vowel-sign pairs. |

*Related Stage A geometry findings:* S4 L1 `ஆண்:` missed `:` because `ref_h=max(line_h,h)=98` reached back to `x=136`, pulling `ண்`'s vertical stem sliver `(137,141)` into `right_small` (`len==3 != 2`). S3 L2 `அவனிடம்` gained false `.` from a `3×2` corner speck `(248,251)` because `3d` lacks a minimum pixel area/size check.

---

## Task 4 — PDF Export Mismatch Investigation (`Sample 3: 69/70`, `Sample 4: 95/96`)

Direct inspection of `export_to_pdf()` output (Matplotlib `3.11.2`, `NotoSansTamil-Regular.ttf`, `pypdfium2 5.15.2`) and binary PDF `/ToUnicode` CMap streams proves **the PDF exporter itself is not defective**:
- All lines rendered without intra-word line wrapping (`1` page per sample; Sample 1 `72/72`, Sample 2 `74/74` matched 100%).
- All Type0 `/ToUnicode` glyphs are intact (`113` CIDs in Sample 3, `142` CIDs in Sample 4).
- **Sample 4 unmatched token (`நிழலானேன்்.`):** HarfBuzz OpenType shaping encountered invalid `ன்்` (`U+0BCD+U+0BCD`) and inserted Unicode dotted circle **`U+25CC` (`◌`)** before the second virama (verified directly in Stream 12 CMap: `CID 73='0ba90bcd'`, `CID 74='25cc'`, `CID 75='0bcd'`), yielding extracted text `'நிழலானேன்◌்.'`.
- **Sample 3 unmatched token (`பழைெய்ககு`):** HarfBuzz visual shaping ordered left-side matras `ெ` and `ை` before `ழ` (Stream 12 CIDs `64='0baa'(ப)`, `65='0bc6'(ெ)`, `66='0bc8'(ை)`, `67='0bb4'(ழ)`, `68='0baf0bcd'(ய்)`, `69='0b950bc1'(கு)` -> raw `'பெைழய்ககு'`). Test-side `reorder_tamil_visual_to_logical()` swapped `(ை)(ழ)` -> `(ழ)(ை)` and left `ெ` attached to `ப` (`'பெழைய்ககு'`), which cannot match malformed `'பழைெய்ககு'`. Note that even `ஒு` (`CID 139='0b92'`, `140='0bc1'`) extracted cleanly without `U+25CC`.

---

## Task 5 — Prioritized Improvement Roadmap

### P0 — Correctness Defects

#### P0-1: Fix Stage A punctuation dot-cluster overlap, colon ref_h window, and 3x2 noise speck acceptance in src/ocr/punctuation.py
- **Root-Cause Confidence:** HIGH (100% reproduced from connected-component coordinates and threshold traces)
- **Evidence:**
  - Sample 4 L5 ('நிழலானேன்.....' -> 'நிழலானேன்்.'): Dot 1 at x=(263,268) overlapped 'ன்' (218,268), causing 3b no_tall_above=False; fell through to 3d which trimmed only Dot 5, feeding 4 dots into CRNN and generating spurious t=58 virama (p=0.4001) + CONSECUTIVE_VIRAMA 'ன்்' + Sample 4 PDF U+25CC.
  - Sample 4 L18 ('நிழலானேன்...' -> 'நிழலானேன்.') and S4 L13 ('ஒப்படைக்கிறேன்...' -> 'ஒப்படைக்கிறேன்.'): same ellipsis 3b overlap / narrow right_win missed ellipses.
  - Sample 4 L1 ('ஆண்:' -> 'ஆண்'): ref_h=max(line_h,h)=98 widened colon search window to x>=136, capturing tail sliver (137,141) of ண் so len(right_small)==3 != 2.
  - Sample 3 L2 ('அவனிடம்' -> 'அவனிடம்.'): 3x2 pixel noise speck at x=(248,251), y=(67,69) accepted as trailing '.' due to lack of minimum area/dimension guard in 3d.
- **Expected Benefit:** Eliminates Sample 4 'ன்்' Unicode anomaly and PDF U+25CC mismatch, recovers ':' in dialog speakers and '...' ellipses cleanly, and stops false-positive trailing '.' on tiny specks.
- **Regression Risk:** LOW (isolated geometric heuristics in Stage A; reversible and testable on all unit + real-world samples).
- **Required Tests:** Unit tests covering touching ellipsis clusters, tall-box colon detection with padded height, and 3x2 corner noise rejection., Regression verification on tests/test_punctuation_and_layout.py and real-world Sample 1–4 punctuation metrics.
- **Acceptance Criteria:** S4 L5 recognized as 'நிழலானேன்...' with 0 CONSECUTIVE_VIRAMA anomalies and 96/96 (100%) Sample 4 PDF word fidelity; S4 L1 outputs 'ஆண்:'; S3 L2 avoids false '.'; zero regressions on existing punctuation tests.

#### P0-2: Add evidence-gated post-CTC orthographic anomaly repair/guard for invalid Tamil sequences (duplicate pulli, orphaned post-vowel pulli/matra)
- **Root-Cause Confidence:** HIGH (timestep probabilities directly observed via CRNN logits)
- **Evidence:**
  - Sample 4 L5: trailing duplicate pulli emitted at p=0.4001 (margin=0.0725) directly after 'ன்' (p=0.9999/0.9874).
  - Sample 3 L5: 'பழைெய்ககு' has consecutive dependent vowels 'ைெ' (U+0BC8+U+0BC6) because 'ப' was dropped after blank space (alt='ப' p=0.1468).
  - Sample 4 L15: 'ஒு' (U+0B92+U+0BC1) emitted because 'ர' at t=9 lost narrowly to '<B>' (0.7311 vs 0.2647) before 'ு' (p=0.9994).
- **Expected Benefit:** Eliminates illegal Unicode sequences (`ன்்`, `ஒு`, `ைெ`) prior to export, preventing OpenType U+25CC injection and visual reordering failures.
- **Regression Risk:** MEDIUM (over-aggressive Unicode rewriting could corrupt valid rare clusters or mask genuine errors; must strictly require confidence/CTC corroboration or limit to strictly illegal Unicode bigrams like double virama U+0BCD+U+0BCD).
- **Required Tests:** Regression suite on all 73 vocab tokens and valid geminate clusters (repair_geminate_virama + validate_tamil_unicode_sequence)., Targeted CTC logit tests confirming legitimate double-consonant words remain intact while U+0BCD+U+0BCD never escapes.
- **Acceptance Criteria:** 0 Unicode anomalies across all 4 real-world samples without decreasing overall word exact-match accuracy or corrupting valid IIIT-INDIC-HW test set words.

### P1 — High-Impact OCR & Segmentation Improvements

#### P1-1: Replace rigid line-height ratio word gap threshold with bimodal/valley-calibrated inter-word spacing + core-height normalization in src/ocr/page_segmentation.py
- **Root-Cause Confidence:** HIGH (gap distributions measured across every split/merged line)
- **Evidence:**
  - 11 word splits occurred at internal gaps of 17–33 px (barely above adaptive_gap 16–29 px), while true spaces on those lines were 46–93 px.
  - 5 word merges occurred at true spaces of 18–25 px (barely below adaptive_gap 21–28 px) because tall ascenders inflated line_h (84–134 px) and pushed adaptive_gap to 21–40 px.
- **Expected Benefit:** Eliminating even half of the 16 split/merge events cuts WER from 31.05% toward ~22–25% without touching model weights, and prevents the S3 L5 merge that caused 'பழைெய்ககு' ('ைெ').
- **Regression Risk:** MEDIUM (changing gap thresholds affects all lines; wide pen-lifts on noisy handwriting vs compact handwritten spaces require careful bimodal validation).
- **Required Tests:** Existing segmentation tests + page-level WER/CER verification on Samples 1–4 and synthetic sparse/dense line fixtures.
- **Acceptance Criteria:** Net reduction in combined word splits + merges across Samples 1–4 (>= 40% reduction) with zero degradation in normalized CER.

#### P1-2: Calibrate and enable post-OCR word re-fusion (refuse_adjacent_word_segments) for unpadded gap ranges and misrecognized initial fragments
- **Root-Cause Confidence:** HIGH (verified in src/ocr/full_page_ocr.py lines 308–405)
- **Evidence:**
  - ENABLE_WORD_REFUSION is False by default.
  - Current logic compares padded bboxes (pad_x=max(3, 0.10*line_h)) with max_gap_px=8 and requires comb_pred.startswith(t1), which rejects 'வ' + 'ழைப்பும்' -> 'உழைப்பும்' even though 4 of 5 'உ->வ' errors originate from split 'உழைப்ப...' words.
- **Expected Benefit:** Directly recovers both word splits and split-induced 'உ->வ' errors ('"வ ழைப்பும்', 'வ ழைப்பாளி.', 'விதைப் பான்.', 'பசுமை யாக', 'என் பதாகும்.').
- **Regression Risk:** MEDIUM (false merges could recreate two-word merges if independent short words are not guarded and confidence gain isn't verified).
- **Required Tests:** tests/test_word_refusion.py plus real-world full-page WER check comparing ON vs OFF across Samples 1–4.
- **Acceptance Criteria:** Net WER improvement on Samples 1–4 with zero false fusions on valid adjacent two-word pairs.

#### P1-3: Targeted Kaggle GPU M1 fine-tuning / stroke augmentation addressing top CRNN confusions (அ/ஆ->வ, உ->வ, த->க, ண->ன, ப->ழ, short-vowel deletions)
- **Root-Cause Confidence:** HIGH (confirmed all non-split occurrences pass clean unclipped stem crops onto BILINEAR H=64 pipeline)
- **Evidence:**
  - 43 non-punctuation character substitutions and 23 deletions account for 66/74 content char errors.
  - Top genuine model errors: அ->வ (10x, conf up to 0.9995), உ->வ (5x), த->க (4x), ண->ன (3x), ப->ழ (2x), ம->ப (2x), ச->க (2x), plus short-vowel deletions (ு x4, ொ x3, ே x3) and 'ஒரு->ஒ/ஒு'.
- **Expected Benefit:** Largest potential CER drop (from 4.79% toward ~2.0–3.0%) and reduction of high-confidence substitutions.
- **Regression Risk:** HIGH (overfitting on synthetic or mismatched-domain datasets could regress general Tamil handwriting accuracy; Kaggle benchmark must be paired with real-world 4-page gate).
- **Required Tests:** Kaggle validation + held-out test CER/WER, confusion-matrix regression on targeted pairs, AND mandatory real-world 4-page 600 DPI benchmark check before promotion.
- **Acceptance Criteria:** Candidate checkpoint beats frozen M1 baseline (4.79% norm CER, 31.05% norm WER) on real-world 4 pages AND shows no regression on Kaggle val/test splits.

### P2 — Usability, Stage A/B Punctuation & Export Improvements

#### P2-1: Separate OpenType shaping artifacts from PDF exporter failures in automated export audits & handle anomalous sequences safely
- **Root-Cause Confidence:** HIGH (100% verified in PDF ToUnicode CMap streams)
- **Evidence:**
  - PDF exporter achieved 72/72 (S1), 74/74 (S2), 69/70 (S3), and 95/96 (S4) matched words; all 113 and 142 ToUnicode CMap glyphs were valid.
  - Both unmatched words ('பழைெய்ககு', 'நிழலானேன்்.') were valid HarfBuzz shaping behaviors on invalid Unicode (visual matra placement & U+25CC dotted circle injection).
- **Expected Benefit:** Accurate QA diagnostics and clean PDF visual output without false exporter defect alarms or dotted-circle glyphs once P0-1/P0-2 resolve upstream anomalies.
- **Regression Risk:** LOW
- **Required Tests:** tests/test_pdf_unicode_rendering.py, tests/test_export_alignment.py, tests/test_export_concurrency.py
- **Acceptance Criteria:** 100% word extraction fidelity across Samples 1–4 without U+25CC dotted circles when valid/sanitized Tamil Unicode is exported.

#### P2-2: Surface line-level Unicode anomalies and low-confidence words (<0.75 min_char_prob) in the web editor UX
- **Root-Cause Confidence:** HIGH
- **Evidence:**
  - Pipeline already computes per-word `uncertain` (<0.85) and `anomalies` (`validate_tamil_unicode_sequence`), catching key failures like 'பழைெய்ககு' (conf=0.4854, margin=0.0033), 'நிழலானேன்்.' (conf=0.4001), 'ஊறியது' (0.2856), 'இரவத்துடன்' (0.3881), 'பகமை' (0.3993).
  - UI editor currently receives enhanced_text as plain text without inline visual highlights.
- **Expected Benefit:** Lets users spot and fix remaining uncertain words in seconds before exporting TXT/DOCX/PDF.
- **Regression Risk:** LOW (UI-only enhancement preserving plain-text export payload).
- **Required Tests:** Frontend/API contract tests ensuring `/api/ocr/document` payload compatibility and clean export text.
- **Acceptance Criteria:** Uncertain/anomalous tokens visibly flagged for review while exported TXT/DOCX/PDF text stays identical to user-edited plain text.

#### P2-3: Improve Stage A trailing '.'/', ' tolerance near stem contours (S1 L2 / S3 L2 'உழைப்பாளி.', S1 L8 'மாறியது,') and clarify Stage B toggle
- **Root-Cause Confidence:** HIGH
- **Evidence:**
  - S1 L2 and S3 L2 missed trailing '.' because dot-to-ளி gap was 0–1 px (< min_gap=2 px).
  - S1 L8 missed ',' because a line-above ascender overlapped column x=201..231 (top_clear check failed on full crop height).
  - Stage B reduced overall norm CER from 5.34% -> 4.79% and WER 33.99% -> 31.05%, but introduced/altered punctuation on S1 L12/S3 L2 when handwritten marks existed.
- **Expected Benefit:** Better punctuation recall (~41 char diffs currently involve punctuation/spaces) without degrading word stems.
- **Regression Risk:** LOW–MEDIUM (must avoid trimming valid pulli or bottom stroke hooks of 'ள'/'ழ').
- **Required Tests:** tests/test_punctuation_and_layout.py, real-world Sample 1–4 punctuation audit.
- **Acceptance Criteria:** Improves Stage A precision/recall on Samples 1–4 while maintaining 0 false trims of final base letters.

### P3 — Optional Optimizations

#### P3-1: Investigate horizontal context padding / minimum time-resolution scaling for narrow 1–2 glyph crops (W < 64 px)
- **Root-Cause Confidence:** MEDIUM
- **Evidence:**
  - 44 of 313 word crops had preprocessed tensor width < 80 px (minimum 24 px = 6 timesteps); S4 L15 'ஒரு -> ஒு' had T=17 (W=68) where medial 'ர' spanned ~1 timestep and lost to <B> (0.7311 vs 0.2647).
- **Expected Benefit:** May improve CRNN resolution on short function words ('ஒரு', 'சில', 'உ') if matched with training scale.
- **Regression Risk:** MEDIUM (M1 was trained with direct aspect-ratio H=64 resizing; artificial horizontal stretching can shift stroke statistics unless fine-tuned).
- **Required Tests:** Ablation benchmark on validation set + Samples 1–4 before keeping.
- **Acceptance Criteria:** Demonstrable CER gain on narrow words without distorting normal-width words.

#### P3-2: Evaluate CTC prefix beam search + Tamil orthographic transition constraints (soft penalty against illegal consecutive combining marks)
- **Root-Cause Confidence:** MEDIUM
- **Evidence:**
  - In S3 L5 and S4 L15, the missing consonant ('ப' 0.1468, 'ர' 0.2647) appeared in CTC top-2 alternatives while greedy decoding produced illegal 'ைெ' / 'ஒு'.
- **Expected Benefit:** Soft orthographic FSM constraints in a tiny beam decoder (beam_width=5–8) can recover valid consonants cleanly instead of post-hoc rules.
- **Regression Risk:** MEDIUM (CPU inference overhead on Android and risk of over-correcting valid unusual spellings like 'கராமத்தில்' if paired with a closed dictionary).
- **Required Tests:** CPU latency benchmark on Android/ARM64 + CER/WER comparison with strict preservation of unusual words.
- **Acceptance Criteria:** Eliminates illegal Tamil bigrams while keeping Android page latency regression <= 15% and preserving unusual handwritten vocabulary.

