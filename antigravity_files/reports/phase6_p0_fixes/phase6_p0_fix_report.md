# Phase 6 — Controlled P0 Correctness Fixes Report

- **Generated (UTC):** 2026-12-10T18:55:33.930850+00:00
- **Candidate Branch:** `candidate/phase6-p0-fixes` (`HEAD=c7e8b139294cb34c8208c106e1cba188d8c33b40`)
- **Published `main`:** `c7e8b139294cb34c8208c106e1cba188d8c33b40` (untouched: `True`, no commits/pushes)
- **Production Checkpoint SHA-256:** `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392` (unchanged)
- **Production Vocabulary SHA-256:** `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` (unchanged)

## 1. Root-Cause Confirmation

- **P0-1 Ellipsis overlap (S4 L5 / L13 / L18):** Confirmed in Sample 4 L5 ('நிழலானேன்.....' -> 'நிழலானேன்்.'), S4 L18 ('நிழலானேன்...'), and S4 L13 ('ஒப்படைக்கிறேன்...'): Dot 1 overlapped or sat 1px from 'ன்', causing no_tall_above or min_gap check to fail on the full cluster and fall through to 3d (trimming only the final dot); furthermore, 3b required len(right_small)>=2 across a 0.35*ref_h tail window narrower than a 3-dot ellipsis.
- **P0-1 Colon `ref_h` / component count (S4 L1 `ஆண்:`):** Confirmed in Sample 4 L1 ('ஆண்:'): padded crop height h=98 > line_h=72 widened right_small to x>=136, pulling detached ண் vertical stem sliver (137,141) into right_small (len==3 != 2).
- **P0-1 Image noise speck (S3 L2 `அவனிடம்.`):** Confirmed in Sample 3 L2 ('அவனிடம்.'): a 3x2 pixel (area=5) corner speck at (248,251,67,69) passed 3d because FULL_STOP enforced only maximum bounds (w<=16, h<=16) with no minimum width/height/area guard.
- **P0-2 Consecutive virama (`ன்்`):** Confirmed double virama ('ன்்') in Sample 4 L5 resulted from untrimmed ellipsis dots reaching CRNN and triggering a low-confidence trailing pulli at t=58 (p=0.4001, margin=0.0725). Fixed cleanly at source by P0-1 and guarded post-CTC by evidence-gated guard_consecutive_virama_with_logits (only when duplicate pulli has peak_p < 0.85 or margin < 0.50).
- **P0-2 Multiple vowel signs (`ைெ`) & invalid combination (`ஒு`):** Confirmed insufficient unambiguous CTC evidence to safely rewrite 'பழைெய்ககு' ('ைெ', caused by S3 L5 word merge + dropped 'ப' p=0.147) or 'ஒு' ('ஒரு' S4 L15 narrow T=17 crop where blank=0.731 beat 'ர'=0.265). Intentionally kept unresolved and non-destructively flagged.

## 2. Changes Implemented (Candidate Branch Only)

- **P0-1a — `src/ocr/punctuation.py` (analyze_word_crop_punctuation (3a Colon)):** Filter right_small to edge dots within total_x2 - max(10, round(0.16*ref_h)) (`colon_edge_dots`) before checking len == 2, isolating stacked colons from detached interior vertical character slivers while checking `other_in_cols` against all remaining_comps.
- **P0-1b — `src/ocr/punctuation.py` (analyze_word_crop_punctuation (3b Ellipsis)):** Relax entry gate to len(right_small) >= 1 (since horizontal ellipses span wider than 0.35*ref_h) and iteratively peel overlapping/touching leftmost dot(s) via while len(cluster) >= 2 until no_tall_above and min_gap are satisfied, preserving all preceding Tamil strokes.
- **P0-1c — `src/ocr/punctuation.py` (analyze_word_crop_punctuation (3d Full Stop)):** Require minimum dot dimensions rc['w'] >= 3, rc['h'] >= 3, rc['area'] >= 6 for FULL_STOP to reject 3x2 noise specks while keeping valid compact 3x3 (area=6) handwritten periods.
- **P0-2a — `src/ocr/full_page_ocr.py` (guard_consecutive_virama_with_logits + TamilFullPageOCR.recognize_word_crop_detailed):** Add evidence-gated post-CTC guard suppressing illegal duplicate '\u0bcd' immediately after '\u0bcd' ONLY when the duplicate virama frame peak softmax < 0.85 or margin < 0.50; preserve all valid Tamil text, high-confidence emissions, and unresolved 'ைெ'/'ஒு' sequences.
- **TESTS — `tests/test_punctuation_and_layout.py, tests/test_unicode_validator.py` (TestStageAHandwrittenPunctuation, TestTamilUnicodeValidator):** Added 3 Stage A P0-1 regression tests (overlapping ellipsis cluster, tall-crop colon with interior sliver, 3x2 noise vs 3x3 dot) and 1 P0-2 suite covering weak duplicate pulli suppression, strong-logit negative control, and preservation of valid Tamil words + 'ைெ'/'ஒு'.

```text
src/ocr/full_page_ocr.py             | 92 +++++++++++++++++++++++++++++++++++-
 src/ocr/punctuation.py               | 28 ++++++++---
 tests/test_punctuation_and_layout.py | 50 ++++++++++++++++++++
 tests/test_unicode_validator.py      | 47 +++++++++++++++++-
 4 files changed, 207 insertions(+), 10 deletions(-)
```

## 3. Changes Rejected or Deferred

- **Global ref_h shrinking from max(line_h, h, 16) to line_h / fg_h [REJECTED & REVERTED]:** Reduced stem_x2 right-margin (0.04*ref_h) by 1px on Sample 4 L0 ('நிழலானேன்..' 269->268 px), causing a CRNN regression ('நிழலாேன்...' with new 'ாே' anomaly). Restoring original ref_h while using colon_edge_dots resolved S4 L1 with zero S4 L0 regression.
- **Post-CTC heuristic rewriting of 'ைெ' ('பழைெய்ககு') and 'ஒு' [DEFERRED / INTENTIONALLY UNRESOLVED AT P0]:** CTC logits do not provide unambiguous character/boundary evidence (S3 L5 involves segmentation merge + 4 char confusions; S4 L15 has blank=0.7311 vs 'ர'=0.2647). Requires P1 segmentation/model/beam improvements.
- **P1/P2/P3 improvements (bimodal segmentation, word refusion, Kaggle M1 retraining, '. '/',' tolerance) [DEFERRED TO PHASE 7+]:** Out of scope for strict P0 Phase 6 mandate.

## 4. Test Results

- **Android-compatible regression suites (14 files, incl. new P0-1 & P0-2 tests, DOCX/PDF export & thread-isolation concurrency):** **125 passed, 0 failed, 3 skipped** (missing optional local notebook image fixtures).
- **CRNN & Kaggle pipeline suites (`test_crnn_dataset.py`, `test_kaggle_pipeline.py`):** **9 passed, 0 failed, 1 skipped** (`test_real_dataset_loader`), **1 deselected** (`test_ctc_loss_backward_step`: requires `sympy` on desktop/CI).
- **Desktop-only `pdfplumber` suites (`test_export_concurrency.py`, `test_export_alignment.py`, `test_pdf_unicode_rendering.py`):** Collection error on Android (`No module named 'pdfplumber'`); PDF Unicode & thread-isolation verified via `pypdfium2` in `test_hardening_and_ux_fixes.py` and `test_punctuation_and_layout.py` (CI desktop re-run recommended before final release).

## 5. Four-Page Private Real-World Benchmark Comparison (Before vs After P0)

| Metric | Phase 4 Baseline | Phase 6 Candidate | Delta |
|---|---:|---:|---:|
| **Normalized CER (`enhanced_text`)** | 4.79% (115/2399) | **4.46%** (107/2399) | **-0.33 pp** (-8 edits) |
| **Normalized WER (`enhanced_text`)** | 31.05% (95/306) | **29.74%** (91/306) | **-1.31 pp** (-4 errors) |
| **Punctuation-Insensitive CER** | 3.82% (89/2332) | **3.77%** (88/2332) | **-0.04 pp** (-1 edit) |
| **Punctuation-Insensitive WER** | 26.47% (81/306) | **26.14%** (80/306) | **-0.33 pp** (-1 error) |
| **Word Exact-Match Accuracy** | 72.55% (222/306) | **73.86%** (226/306) | **+1.31 pp** (+4 words) |
| **Line Exact Match** | 14/65 | **16/65** | **+2 lines** |
| **Pre-Punctuation `full_text` Norm CER / WER** | 5.34% / 33.99% | **5.00% / 32.68%** | **-0.34 pp / -1.31 pp** |

### Per-Sample Breakdown

| Sample | Before Norm CER / WER | After Norm CER / WER | Word Exact (Before → After) | Line Exact | PDF Words | Anomalies |
|---|---:|---:|---:|---:|---:|---:|
| Sample 1 | 3.94% / 34.29% | **3.94% / 34.29%** | 49/70 → **49/70** | 2/15 → **2/15** | 72/72 → **72/72** | 0 → **0** |
| Sample 2 | 5.01% / 33.33% | **5.01% / 33.33%** | 51/69 → **51/69** | 3/15 → **3/15** | 74/74 → **74/74** | 0 → **0** |
| Sample 3 | 6.71% / 39.13% | **6.54% / 37.68%** | 45/69 → **46/69** | 5/16 → **5/16** | 69/70 → **69/70** | 1 → **1** |
| Sample 4 | 3.78% / 21.43% | **2.80% / 18.37%** | 77/98 → **80/98** | 4/19 → **6/19** | 95/96 → **96/96** | 2 → **1** |

## 6. Unicode Correctness & Export Fidelity Results

- **NFC Canonical Normalization:** `True` across all 4 samples.
- **`CONSECUTIVE_VIRAMA` (`ன்்`):** **Eliminated (`0` occurrences).** Sample 4 L5 now recognizes `'நிழலானேன்...'` cleanly with `anomalies=[]`.
- **Sample 4 Exports:** TXT/DOCX exact match `True`; PDF word fidelity rose from **`95/96` → `96/96` (100%)**, confirming `U+25CC` dotted-circle injection is gone.
- **Sample 3 Exports:** TXT/DOCX exact match `True`; PDF remains **`69/70`** strictly because unresolved `பழைெய்ககு` (`ைெ`) remains malformed.

## 7. Remaining Defects

- Sample 3 Line 5 MULTIPLE_VOWEL_SIGNS ('ைெ' in 'பழைெய்ககு' vs GT 'மழை பெய்தது.') caused by P1 segmentation merge + CRNN omissions.
- Sample 4 Line 15 INVALID_VOWEL_COMBINATION ('ஒு' vs GT 'ஒரு') caused by narrow T=17 crop where blank beat 'ர' (0.731 vs 0.265).
- Sample 3 PDF unmatched word count (69/70) caused solely by unresolved malformed 'பழைெய்ககு' visual matra shaping.
- P1 word splits (11) / merges (5), genuine CRNN character confusions (அ->வ 10x, உ->வ 5x, த->க 4x, ண->ன 3x, ப->ழ 2x), and Stage A '. '/',' misses on 'உழைப்பாளி.'/'மாறியது,'.

## 8. Recommendation for Phase 7

Proceed with Phase 7 (P1 improvements): (1) bimodal/valley-calibrated inter-word spacing in page_segmentation.py + unpadded refuse_adjacent_word_segments calibration, (2) targeted Kaggle GPU M1 fine-tuning focusing on அ/ஆ->வ, உ->வ, த->க, ண->ன, ப->ழ and short-vowel deletions gated strictly against the 4-page 600 DPI benchmark, and (3) P2 Stage A '.'/',' stem proximity handling + desktop CI pdfplumber verification.

