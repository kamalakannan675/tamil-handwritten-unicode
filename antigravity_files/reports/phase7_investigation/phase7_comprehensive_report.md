# Phase 7 Comprehensive Investigation Report: Adaptive Word Segmentation, Word Refusion & Stage A Punctuation Interaction

- **Repository:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/`
- **Baseline Branch & Commit:** `main` at `bc9b179640aecc4dcde5ba834e565492c4e49685` (parent `c7e8b139294cb34c8208c106e1cba188d8c33b40`)
- **Mode:** Strictly read-only & controlled outside-repository experimentation (zero production edits, zero checkpoint/vocabulary changes, zero training, zero Git mutations)
- **Test Host:** Android `aarch64`, Python `3.14.10`, PyTorch `2.15.0` (CPU)
- **Production Model Assets Verified Unchanged (SHA-256):**
  - `checkpoints/crnn/best_model_finetuned_inference_only.pt`: `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`
  - `checkpoints/crnn/best_model.pt`: `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb`
  - `reports/tamil_ctc_char_vocab.json`: `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7`
  - `checkpoints/crnn/tamil_ctc_char_vocab.json`: `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7`

---

## Phase A — Architecture, Segmentation, Refusion & Safeguard Audit

### 1. Binarization & Rule/Artifact Filtering (`src/ocr/page_segmentation.py`)
- `otsu_threshold` & `binarize_image`: Converts page image to `'L'`, selects optimal Otsu threshold (`fg = 1` where intensity `<= thresh`).
- `filter_horizontal_rules` & `filter_thick_horizontal_rules`: Suppresses thin (`1–2px`, `>= 35%` width) and thicker (`<= 5px`, `>= 45%` width) notebook ruling bars when isolated vertically above/below.
- `detect_interline_rule_rows`: Records horizontal ruling rows strictly outside `line_bounds` (`row_sums >= 0.35 * w`) so real Tamil horizontal top strokes inside text lines are never stripped.
- `filter_boundary_artifacts`: Inspects only 8-connected components touching outer image borders (`x=0, y=0, w-1, h-1`), masking massive thumb/border blobs (`area >= 1000, box >= 30x30, solidity >= 0.40`) or low-contrast shadows (`lap_var < 40.0`) while preserving thin handwriting strokes.

### 2. Line Segmentation, Padding & Paragraph Assembly (`src/ocr/page_segmentation.py`)
- `segment_lines` -> `filter_spurious_line_bounds` -> `reattach_adjacent_ascender_bands(max_gap_px=2)`: Produces non-overlapping horizontal line bands (`seg_lines == gt_lines` on all 4 pages: 15, 15, 16, 19).
- `compute_bounded_line_crop_y`: Applies up to `desired_pad_y = max(2, round(0.18 * line_h))` vertically, clamped to `gap // 2` and interline ruling rows, guaranteeing zero adjacent-line crop overlap (`crop_y2[i] <= crop_y1[i+1]`).
- `_annotate_paragraph_boundaries`: Uses centroid vertical pitch, short trailing line widths, signature drops, and left-margin returns to populate `starts_paragraph` and `paragraph_idx`.

### 3. Word Segmentation & Production Application Defaults (`src/ocr/page_segmentation.py`, `app/main.py`)
- `app/main.py` initializes `TamilFullPageOCR` with `enhanced_segmentation=True`, `enhanced_preprocessing=True`, and `enable_word_refusion` defaulting to `False` (`is_word_refusion_enabled()` checks `ENABLE_WORD_REFUSION in {'true','1','yes'}`). Images are pre-processed via `_decode_and_prepare_image_with_meta` (`MAX_OCR_IMAGE_DIMENSION=2200`, resizing all 600 DPI JPGs cleanly to `(1556, 2200)`).
- `PageSegmenter.process_page`:
  - Computes `eff_h = max(line_h, min(round(med_line_h * 0.78), round(line_h * 1.35)))` (`num_lines > 1`).
  - Sets `adaptive_gap = max(7, round(eff_h * 0.25))` (and overrides to `round(eff_h * 0.30)` if `eff_h >= 120`), plus `adaptive_word_w = max(12, round(line_h * 0.22))`.
  - Runs `segment_words_in_line` (`col_thresh = max(0.0, h * 0.03)`), then filters touching-line protruding top/bottom overhang slivers (`wfg < 0.45 * mean_fg`).
  - Pads every surviving word bounding box horizontally by **`pad_x = max(3, int(round(line_h * 0.10)))`** before storing `word['bbox']`, `word['crop']`, and `word['binary_mask']`.

### 4. Word Recognition, Punctuation & Word Re-Fusion (`src/ocr/full_page_ocr.py`, `src/ocr/punctuation.py`)
- Stage A (`analyze_word_crop_punctuation`): Inspects binary components (`min_area=3`) per word crop; classifies standalone `-`/`"`/`'`/`.`, leading quotes, trailing colon/ellipsis (`p0` cluster-peel & vertical colon check), and trailing comma/period (`rc_x1 - prev_x2 >= min_gap = max(2, round(0.025*ref_h))`, `top_clear` in upper `45%` of crop height, `y1 >= 0.55*h` / `0.52*h`, `w>=3, h>=3, area>=6`); trims punctuation columns cleanly before M1 CRNN inference.
- `refuse_adjacent_word_segments`: Computes `gap_px = w2['bbox'][0] - (w1['bbox'][0] + w1['bbox'][2])` **on `pad_x`-padded bounding boxes** (reducing effective gap threshold `<= 8px` to `<= 8 + 2*pad_x` unpadded — only ~20–26 px — and skipping when `(gap_px <= 4 or (gap_px <= 8 and gap/line_h <= 0.15))` fails), triggers only on left token `w1` (`is_bare_consonant` or `w1['bbox'][2] < 0.45 * line_h` or `pad_gap <= 3`), runs raw `recognize_word_crop(comb_crop)` without Stage A punctuation handling, and accepts bare-consonant fusions only via `comb_pred.startswith(t1)`.
- `assemble_line_words`: Applies `repair_geminate_virama` and joins tokens separated by spaces (collapsing orphan leading `TAMIL_COMBINING_MARKS`), then `restore_tamil_punctuation` runs optional Stage B punctuation restoration (`enhanced_text`).

---

## Phase B — Baseline Performance & Real-World Page Geometry (`Full_page_sample_test_newest.zip`)

All four pages align **1-to-1 by line count** (`15, 15, 16, 19`, total `65` lines; `306` GT words, `2399` normalized GT characters). Benchmark harness parity against `PageSegmenter.process_page` was verified at `0` word-bbox differences across all 65 lines and exact baseline `4.46%` CER / `29.74%` WER (`task-2515`).

### Baseline Summary & Page Geometry
| Metric / Sample | Sample 1 (15L) | Sample 2 (15L) | Sample 3 (16L) | Sample 4 (19L) | Corpus Aggregate |
|---|---:|---:|---:|---:|---:|
| Baseline CER (`refusion=OFF`) | 3.94% (`22/559`) | 5.01% (`28/559`) | 6.54% (`37/566`) | 2.80% (`20/715`) | **4.46%** (`107/2399`) |
| Baseline WER (`refusion=OFF`) | 34.29% (`24/70`) | 33.33% (`23/69`) | 37.68% (`26/69`) | 18.37% (`18/98`) | **29.74%** (`91/306`) |
| False Splits / False Merges | 3 / 1 | 5 / 0 | 3 / 2 | 1 / 2 | **12 / 5** (`bF1=0.9652`) |
| `line_h` median (`min–max`) | 84 (`55–105`) | 81 (`37–97`) | 97.5 (`46–134`) | 79 (`60–91`) | — |
| `core_h_25` median (`min–max`) | 54 (`37–64`) | 45 (`34–58`) | 80.5 (`34–108`) | 45 (`33–60`) | — |
| `line_h / core_h_25` med (`max`) | `1.531x` | `1.732x` | `1.235x` | `1.733x` | Ratio inflation in S2/S4 |
| Intra-word split gaps (unpad px) | `[20, 26, 32]` | `[17, 20, 21, 21, 26]` | `[20, 33, 47]` | `[23]` | Overlap in S1/S3/S4 |
| True inter-word gap (`min / p05 / med`) | `29 / 39.3 / 65.0` | `34 / 40.6 / 68.5` | `37 / 42.0 / 64.0` | `23 / 33.8 / 50.0` | `23 px` min vs `47 px` max split |
| Page bimodal blank valley (`sep_ratio`) | `38 px` (`0.865`) | `34 px` (`0.911`) | `37 px` (`0.871`) | `29 px` (`0.863`) | Strong bimodality |

### Root-Cause Profiles of Merged Blobs (Baseline `False Merges = 5`)
All 5 baseline false merges contain **clean zero-ink valleys (`min_mid_vproj = 0`)** that fell just below their line's `adaptive_gap`:
1. `S1 L5` `மழைபெய்தது` (GT `மழை பெய்தது.`): internal zero-run `19 px` / blank `20 px` vs `adaptive_gap = 24 px`.
2. `S3 L5` `ஒருநாள்` (GT `ஒரு நாள்`): zero-run `21 px` / blank `23 px` vs `adaptive_gap = 28 px`.
3. `S3 L5` `பழைெய்ககு` (GT `மழை பெய்தது.`): zero-run `24 px` / blank `25 px` vs `adaptive_gap = 28 px`.
4. `S4 L4` `நீபிம்பம்` (GT `நீ பிம்பம்`): zero-run `18 px` vs `adaptive_gap = 21 px`.
5. `S4 L14` `ஏங்கிவீசிட்` (GT `ஏங்கி வீசிட`): zero-run `20 px` vs `adaptive_gap = 22 px`.

---

## Phase C — P7-01: Adaptive Word Segmentation Calibration

Single-factor sweep on the exact baseline pipeline (`refusion=OFF`):

| Variant | Norm CER | Norm WER | Splits | Merges | Boundary F1 | Word Exact | `PgS` / `PgM` |
|---|---:|---:|---:|---:|---:|---:|---|
| `C0_eff_h*0.25+boost` (Baseline) | 4.46% | 29.74% | 12 | 5 | 0.9652 | 235 | `[3,5,3,1]` / `[1,0,2,2]` |
| `C1a_eff_h*0.20_noboost` | 4.88% | 34.97% | 25 | **0** | 0.9507 | 234 | `[7,8,6,4]` / `[0,0,0,0]` |
| `C1b_eff_h*0.22_noboost` | 4.46% | 30.39% | 16 | 2 | 0.9637 | 237 | `[4,7,3,2]` / `[1,0,1,0]` |
| **`C1c_eff_h*0.28_noboost`** | **4.25%** | **27.45%** | **7** | **5** | **0.9752** | **239** | `[2,1,3,1]` / `[1,0,2,2]` |
| `C1d_eff_h*0.30_noboost` | 4.25% | 27.45% | 6 | 6 | 0.9751 | 238 | `[2,1,2,1]` / `[1,0,2,3]` |
| `C2a_core25*0.35` | 4.67% | 32.35% | 17 | 4 | 0.9576 | 232 | `[3,9,3,2]` / `[1,0,2,1]` |
| `C2b_core25*0.40` | 4.38% | 28.10% | 9 | 6 | 0.9691 | 236 | `[2,4,2,1]` / `[1,0,3,2]` |
| `C3c_med_core25*0.40` | 4.38% | 28.43% | 12 | 3 | 0.9695 | **240** | `[2,6,2,2]` / `[1,0,2,0]` |
| `C4c_min(eff0.28,core25*0.50)` | 4.34% | 28.10% | 9 | 5 | 0.9712 | 238 | `[2,3,3,1]` / `[1,0,2,2]` |
| `C5_page_bimodal_fallback` | **4.13%** | **26.80%** | **1** | **9** | **0.9789** | 237 | `[0,0,1,0]` / `[3,0,2,4]` |

**Key P7-01 Finding:** Raising the line-wide blank-gap threshold aggressively (`C5_page_bimodal_fallback`: `38/34/37/29 px`) eliminates `11/12` splits (`CER 4.46% -> 4.13%`), **but nearly doubles false merges (`5 -> 9`)** on pages where narrow valid spaces (`29 px` in S1, `23 px` in S4) fall below the valley. Conversely, **`C1c_eff_h*0.28_noboost`** improves splits (`12 -> 7`), CER (`4.46% -> 4.25%`), WER (`29.74% -> 27.45%`), and Boundary F1 (`0.9652 -> 0.9752`) **without adding a single false merge (`Merges = 5`)**, while `C1a_eff_h*0.20` eliminates all merges (`0`) at the cost of extra splits (`25`) that require P7-02 refusion to clean up.

---

## Phase D — P7-02: Word Re-Fusion Ablation (`refuse_adjacent_word_segments`)

### Baseline Refusion Audit (`D0_baseline_refusion`)
Enabling production refusion as-is reduces CER slightly (`4.46% -> 4.38%`) by fixing ONLY 2 pairs (`S2 L2`: `வ + ழைப்பாளி. -> உழைப்பாளி`, `S2 L12`: `வ + ழைப்பும் -> உழைப்பும்`). However, it exhibits three clear defects:
1. **Punctuation loss (`punct_lost = 1`):** `'வ' + 'ழைப்பாளி.'` dropped the trailing `.`, lowering Punct F1 (`0.686 -> 0.673`).
2. **`pad_x` gap distortion & narrow left-only window:** `pad_gap <= 8px` capped unpadded gap at `<= 22–26 px` (`'வ' + 'ழைப்பும்'` in `S1 L12` at `32 px` unpadded, `'மகிழ்ச்' + 'சி'` in `S3 L8` at `33 px` unpadded were skipped), and left-only trigger skipped `'பசுமை' + 'யாக'` (`c2 = 0.448`) and `'தந்ததில்லை' + ''` (actually split suffix `'யே'` with `conf = 0.0`, union crop recognizes **`'தந்ததில்லையே'`** at **`conf = 0.996`**!).
3. **False triggers when overly broad (`D3`/`D4b` ablation):** Adding an unconstrained virama/short-token (`len <= 2` or trailing `்`) trigger fused `'சொல்லத்' + 'தோனுதே'` (`29 px`, `False Merge`) and `'நீ' + 'பிம்பம்'` (`24 px`, `False Merge`), pushing `Merges` from `5 -> 7`!

### P7-02 Ablation Progression (Baseline Segmentation `C0`)
| Ablation | CER | WER | Splits / Merges | Boundary F1 | Ref `TP / FP / FN` | Ref F1 | `punct_lost` | Notes |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `D0_baseline_refusion` | 4.38% | 29.09% | 10 / 5 | 0.9692 | 2 / 0 / 10 | 0.2857 | **1** | Loses `.` on `உழைப்பாளி.` |
| `D1c_unpadded_33px` | 4.38% | 29.09% | 9 / 5 | 0.9712 | — | — | >0 | Left-only misses `பசுமை+யாக` |
| `D2_unpad26_sym_conf0.70` | 4.25% | 27.78% | 7 / 5 | 0.9752 | — | — | >0 | Catches `பசுமை+யாக`, drops `.` |
| `D3_unpad33_sym_conf_v2score` | 4.34% | 28.10% | 5 / 7 | 0.9750 | — | — | >0 | `2` FPs (`சொல்லத்+தோனுதே`, `நீ+பிம்பம்`) |
| `D4a_full_preserve_outer` | 4.21% | 27.12% | 5 / 7 | 0.9750 | — | — | 0 | Restores `"` & `.` cleanly |
| **`D4c_refusion` (Config 2)** | **4.08%** | **26.47%** | **5 / 5** | **0.9793** | **7 / 0 / 5** | **0.7368** | **0** | **100% precision (7 TP / 0 FP)** |

**Why `D4c` works:** Uses unpadded gap (`gap_px <= min(34, max(24, round(0.30 * line_h)))` and `gap_ratio <= 0.43`), skips `standalone_punct` tokens, allows recovery of empty non-punctuation suffix blobs (`s == '' and not standalone_punct`), checks symmetric bare/narrow (`< 0.45*line_h` and not in `INDEPENDENT_SHORT_WORDS`) or `low_conf < 0.65` at tight gaps (`<= 24 px`), scores combined crops against punctuation-stripped stems without blocking `வ->உ` expansions, and preserves outer `leading_punct` / `trailing_punct` via Stage A validation (`punct_lost = 0`).

---

## Phase E — P7-03: Segmentation × Stage A Punctuation Interaction

Detailed component inspection across all named edge cases established:
1. **`S1 L8` trailing period missed by padded crop height:** Last component on `அடைந்தான்.` (`x1=327, y1=53, w=4, h=3, area=11`, gap `8 px` from `x2=319`, `upper_cols = 0`) failed Stage A `y1 >= 0.52 * h_crop` because `h_crop = 110` included `~30 px` of lower crop padding (`0.52 * 110 = 57.2`), whereas active ink rows spanned `act_y = [3, 80]` (`0.52 * 80 = 41.6 <= 53`). Measuring `split_y` and vertical baseline relative to active ink vertical span (`act_top..act_bot`) in `E2_active_upper_band` recovered punctuation cleanly (`Punct F1: 0.686 -> 0.734`) with **`pulli` negative control = `''` and `3x2` noise negative control = `''`**.
2. **`S3 L15` `-கமலகண்ணன்` split:** Stage A correctly detected standalone `-` (`23x62`, active bar `11x4`) at `20 px` unpadded (`10 px` padded) before `கமலகண்ணன்` (`eff_h = 62`, `gap_ratio = 0.32`). Post-Stage-A line-initial standalone-hyphen attachment (`i == 0`, `standalone_punct == '-'`, `gap_px <= max(20, round(0.45 * line_h))`) converts `"- கமலகண்ணன்"` into `"-கமலகண்ணன்"` cleanly (`Config 3`: `WER 29.74% -> 29.09%`, `Splits 12 -> 11`).
3. **`S1 L2` / `S3 L2` missing periods & `S3 L3` false comma:** In `S1 L2` and `S3 L2`, inspection confirmed the ground-truth final tokens actually have **no period** (`நிலம்`), and in `S3 L3` the elongated final stroke (`w=6, h=19, area=67`, touching bottom `y2=109`) on `உழைத்து` caused a legitimate geometric false-positive `,` in Stage A (lowering `min_gap` to `1` helped marginal tight dots slightly in `E1`, `CER 4.46% -> 4.42%`, `pF1 0.709`, but `E2` active-band calibration yielded stronger `pF1 = 0.734` without risking `min_gap=1` artifacts).

---

## Phase F — P7-04: Tall-Line `0.30` Boost Ablation

- Across all 65 lines in the 4-page corpus, **only 1 line (`S3 L12`: `line_h=134, core_h_25=108`) has `eff_h >= 120`**.
- Ablations `F0` (current `>=120` 0.30 boost, `gap=40`), `F1` (no boost `0.25`, `gap=34`), `F2` (`core_h_25 >= 100` & `eff_h/core_h_25 <= 1.35`), `F3` (median-body boost), and `F4` (bimodal conditional boost) ALL yield **identical benchmark metrics** (`CER 4.46%`, `WER 29.74%`, `Splits=12`, `Merges=5`) because `S3 L12`'s intra-word split (`வ + ழைப்பம்`) sits at **`47 px`** while its closest inter-word gap (`கதை + நமக்கு`) sits at **`41 px`**.
- **Risk assessment:** Unconditionally applying `0.30` boost on `eff_h >= 120` without checking `core_h` leaves false risk whenever an isolated ascender/touching loop stretches `line_h >= 120` on normal-sized handwriting (`core_h ~50–65`). **P7-04 should be replaced/gated** using core height (`core_h_25 >= 100 and eff_h / core_h_25 <= 1.35`) or retired in favor of uniform `0.28` + P7-02 refusion.

---

## Phase G & H — Combined Interaction Matrix (Configs 0–7)

Identical M1 checkpoint, vocabulary, `_decode_and_prepare_image_with_meta` preprocessing, and normalization across all 10 evaluated runs:

| Config | Description | Micro CER | Micro WER | Macro CER / WER | Word Exact | Line Exact | Splits / Merges | Bound F1 | Punct F1 | Ref `TP/FP/FN` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Config 0** | Baseline (`bc9b179`, `refusion=OFF`) | 4.46% | 29.74% | 4.57% / 30.92% | 235/306 | 16/65 | 12 / 5 | 0.9652 | 0.686 | — |
| **Config 1** | P7-01 (`eff_h*0.28`, no boost) | 4.25% | 27.45% | 4.35% / 28.39% | 239/306 | 17/65 | 7 / 5 | 0.9752 | 0.686 | — |
| **Config 2** | P7-02 (`D4c` unpadded/conf/punct refusion) | 4.08% | 26.47% | 4.19% / 27.41% | 241/306 | 17/65 | 5 / 5 | 0.9793 | 0.686 | `7 / 0 / 5` |
| **Config 3** | P7-03 (`active_upper` + leading `-` attach) | 4.42% | 29.09% | 4.53% / 30.19% | 236/306 | 17/65 | 11 / 5 | 0.9672 | 0.734 | `1 / 0 / 11` |
| **Config 4** | P7-04 (remove unguarded `0.30` boost -> `0.25`) | 4.46% | 29.74% | 4.57% / 30.92% | 235/306 | 16/65 | 12 / 5 | 0.9652 | 0.686 | — |
| **Config 5** | P7-01 (`0.28`) + P7-02 (`D4c`) | 4.04% | 25.82% | 4.14% / 26.69% | 242/306 | 18/65 | 4 / 5 | 0.9813 | 0.686 | `3 / 0 / 4` |
| `Config 5b` | Tight `0.22` + P7-02 (`D4c`) | 4.04% | 26.80% | 4.15% / 27.88% | 243/306 | 17/65 | 8 / 3 | 0.9774 | 0.686 | `8 / 1 / 8` |
| **Config 6** | **P7-01 (`0.28`) + P7-02 + P7-03** | **3.96%** | **24.84%** | **4.05% / 25.60%** | **243/306** | **19/65** | **3 / 5** | **0.9833** | **0.746** | **`4 / 0 / 3`** |
| **Config 7** | **All 4 (`0.28` + `D4c` + `P7-03` + core-gated boost)** | **3.96%** | **24.84%** | **4.05% / 25.60%** | **243/306** | **19/65** | **3 / 5** | **0.9833** | **0.746** | **`4 / 0 / 3`** |
| `Config 7b` | Tight `0.22` + `D4c` + `P7-03` | 4.00% | 25.82% | 4.10% / 26.79% | 244/306 | 18/65 | 7 / 3 | 0.9794 | 0.739 | `9 / 1 / 7` |

### Per-Page Comparison (`Config 0` -> `Config 6 / 7`)
- **Sample 1:** CER `3.94% -> 3.76%`, WER `34.29% -> 31.43%`, Splits `3 -> 2`, Merges `1 -> 1`, Word Exact `52 -> 53`.
- **Sample 2:** CER `5.01% -> 3.76%`, WER `33.33% -> 21.74%` (**-11.59 pp!**), Splits `5 -> 0` (**100% eliminated!**), Merges `0 -> 0`, Word Exact `52 -> 56`.
- **Sample 3:** CER `6.54% -> 6.18%`, WER `37.68% -> 31.88%` (**-5.80 pp!**), Splits `3 -> 1`, Merges `2 -> 2`, Word Exact `48 -> 50`, Line Exact `5 -> 6`.
- **Sample 4:** CER `2.80% -> 2.52%`, WER `18.37% -> 17.35%`, Splits `1 -> 0` (**100% eliminated!**), Merges `2 -> 2`, Word Exact `83 -> 84`, Line Exact `6 -> 7`.
- **Unicode anomalies:** `2` across all pages (`Config 0 == Config 6/7`, zero new anomalies introduced; `0` punctuation loss/duplication in Config 6/7).

**Why Config 6/7 beats Config 5b/7b:** Lowering segmentation to `0.22` reduces baseline merges (`5 -> 3`), but P7-02 re-merged `('ஏங்கி', 'வீசிட்')` (`20 px`, `1 FP`) and union-crop Stage A introduced 1 false trailing dot on `'முளைத்தன.'`, so `Config 6/7` (`0.28 + D4c + P7-03 + core-gated P7-04`) is strictly cleaner, higher precision (`1.000` refusion precision), and lower overall CER/WER (`3.96% / 24.84%`).

---

## Phase I — Verification, Regression Suites & Environment Checks

1. **Existing Relevant Regression Suites (`PYTHONDONTWRITEBYTECODE=1 pytest -p no:cacheprovider -v`, 11 suites):**
   `87 passed, 3 skipped, 0 failed` (`37.76s`).
   The 3 skips are exclusively absent optional local image paths (`hand-written.png` in `test_bounded_padding.py`, Windows `media_1792341662721_48bf2e00.png` in `test_preflight_image_quality.py`, and Windows user path in `test_word_refusion.py`).
2. **Experimental Negative Controls (`task-2555`):**
   - Synthetic tight pairs `நீ + தான்`, `வா + கை`, `கை + போ` (`10 px` unpadded gap): ALL remained un-fused (`accepted=[]`).
   - Note on `INDEPENDENT_SHORT_WORDS`: `சிறு`, `மிகு`, `நான்`, `இது` are NOT currently in `INDEPENDENT_SHORT_WORDS` (should be reviewed in Phase 8 P1 before lowering `max_gap` floors).
   - Synthetic pulli dot over Tamil character (`65 px` line): `trailing_punct == ''`.
   - Synthetic `3x2` noise speck (`area=6, h=2`): `trailing_punct == ''`.
3. **Repository & Integrity Checks (`task-2555`, `task-2561`):**
   - `git rev-parse HEAD` = `bc9b179640aecc4dcde5ba834e565492c4e49685` (`main...origin/main`).
   - Only pre-existing Android FUSE checkpoint stat noise and untracked `tests/fixtures/` in `git status`; ZERO source/test changes.
   - `__pycache__` count inside repo = `NONE`.

---

## Phase J — Prioritized Engineering Recommendations for Phase 8

| Priority | Item | Evidence & Measured Impact | Safety / Implementation Notes |
|---|---|---|---|
| **P1-A** | **Retire/Fix `pad_x` Offset & Enable Evidence-Gated P7-02 Word Refusion** (`D4c`) | Eliminates 7/12 splits standalone (`CER 4.46%->4.08%`, `WER 29.74%->26.47%`) with `1.000` precision (`7/7`), zero punctuation loss, recovers `தந்ததில்லையே` (`0.996` conf). | Compute geometric `gap_px` on **unpadded** spans; trigger symmetrically on bare/narrow/`empty non-punct`/`low_conf < 0.65`; preserve outer punctuation cleanly; add `சிறு/நான்/இது` audit to `INDEPENDENT_SHORT_WORDS`. |
| **P1-B** | **Calibrate `eff_h` Multiplier (`0.25 -> 0.28`) + Core-Gated P7-04** | Eliminates 5/12 splits standalone (`CER 4.46%->4.25%`, `WER 29.74%->27.45%`) with **zero new false merges**; combined with P7-02 + P7-03 reaches **`3.96% CER / 24.84% WER`** (`-16.5%` relative WER). | Keep uniform `0.28` across lines and gate `0.30` boost strictly on `core_h_25 >= 100 and eff_h/core_h_25 <= 1.35` (prevents tall ascender loops from over-merging normal text). |
| **P1-C** | **P7-03 Stage A Active-Ink Vertical Calibration & Line-Initial `-` Attachment** | Raises `Punct F1` from `0.686 -> 0.746`, fixes `S1 L8` missing period (`y1=53`) and `S3 L15` `-கமலகண்ணன்` split while preserving pulli and `3x2` negative controls. | Compute Stage A `split_y` / vertical bottom thresholds inside active-ink bounds `[act_top:act_bot]` instead of `crop.height`; attach `i == 0` standalone `-` only when `gap_px <= min(24, round(0.45 * line_h))`. |
| **P2** | **Two-Pass Merge Breaking (`C1a/0.20` + Tight Refusion Guard)** | Fixing residual `S1 L5`, `S3 L5`, `S4 L4/L14` merges (`Config 5b`: `Merges 5->3`) pushes exact words to `243–244`, but risks re-merging tight `20px` word pairs (`ஏங்கி + வீசிட்`) without stronger bigram/space priors. | Defer to optional P2 experiment once expanded `INDEPENDENT_SHORT_WORDS` & acoustic margin gating are validated. |
| **P3** | **Page-Level Bimodal Valley Estimator** | Achieves `4.13%` CER standalone (`Splits=1`), but cannot separate true `23–29 px` inter-word gaps from `32–47 px` intra-word splits without causing `4` new false merges. | Useful as an auxiliary confidence feature for P7-02 refusion rather than a hard global threshold. |

---

## Final Readiness Decision

- **Classification:** **READY FOR CONTROLLED PHASE 8 IMPLEMENTATION (Config 6 / Config 7 design)**
- Production source code, tests, checkpoints, vocabulary, and Git state remain completely unmodified (`bc9b179640aecc4dcde5ba834e565492c4e49685`). Full reproducible experimental scripts and JSON outputs are saved outside the repository under `antigravity_files/reports/phase7_investigation/`.
