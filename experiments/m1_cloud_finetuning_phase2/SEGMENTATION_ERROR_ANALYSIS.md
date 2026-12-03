# Full-Page Segmentation Error Analysis & Ablation Study (Phase 2)

- **Scripts:** `scripts/analyze_gap_and_line_geometry.py`, `scripts/run_segmentation_ablations.py`, `scripts/check_gap_variants.py`
- **Data Artifacts:** `metrics/segmentation_geometry_analysis.json`, `metrics/segmentation_ablation_results.json`, `metrics/segmentation_gap_sweep.json`

---

## 1. Root-Cause Line & Gap Geometry Findings

Measured vertical band heights, active foreground spans, max row ink density, and inter-component horizontal blank runs across all `6` complete-reference samples:

1. **False Ruling & Border Hairlines (`Issue A`, `FalseL = 3 -> 1`):**
   - `U17_SMP_002 L0` (`y=[332..356]`, `h=24 = 0.131 * medH`): Spans `100%` of width (`2643 px`), `max_row_ink_ratio = 0.592`. Missed by original 1px `filter_horizontal_rules()` because a multi-row crease/ruling line is 2–4px thick.
   - `U17_SMP_006 L4` (`y=[1365..1377]`, `img_h=1393`, `h=12 = 0.072 * medH`): Sparse wide hairline (`span=2789 = 67.0%` of width, `fg_density = 0.0186`) within `16 px` of bottom image edge.
   - **Critical Counter-Constraint (`U17_SMP_001 L2`):** `y=[753..765]`, `h=12` (`fg=410`, compact `span=607 = 18.9%` width, `fg_density = 0.0563`, far from page border) maps to GT line `௮ ௭`. Naive height-only pruning (`h < 20`) would cause false line misses.
   - **Remaining Edge Case (`U17_SMP_005 L2`):** `y=[894..908]` (`h=14`, `span=230`) is a detached ascender mark `1 px` above `வாழ்க்கை`. Preserved cleanly without risking loss of compact interior lines like `U17_SMP_001 L2`.
2. **Word Over-Segmentation & `gap_ratio` Boundary (`Issue B`, `FalseW = 22 -> 7`):**
   - Baseline `0.18 * line_h` (`44 px` on `243 px` text in `SMP_001`, `11 px` on `62 px` text in `SMP_003`) splits single words at intra-word pen lifts (`15 px` in `SMP_003 L0` `நீ ரடை`; `60–113 px` in `SMP_001 L0` `இர விக் னே ஷ் வர ன்`).
   - Gap measurements pinned the **exact decision boundary on `SMP_003 L3` (`நீ தான்`, `h=63`, gap=`17 px` -> `0.270 * line_h`)**:
     - At `gap_ratio = 0.28`: `"நீ"` and `"தான்"` merged into `"ந்தான்"`, raising `SMP_003` WER (`52.38% -> 57.14%`) and CER (`11.87% -> 12.50%`).
     - At `gap_ratio = 0.25` (+ tall-line boost `>= 0.30 * line_h` when `line_h >= 120`): `"நீ தான்"` stays cleanly separate while `"பயணம்"`, `"நீரேடை"`, `"விக்னேஷ்வரன்"`, and `"திருபுவனை"` merge cleanly!

---

## 2. Controlled Single-Factor Ablation Table

| Ablation Variant | Pop A CER | Pop A WER | Pop A Word F1 | False Lines | Missed Lines | Pred / GT Words | Anomalies | Pop B CER | Pop B WER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `baseline_current` | `16.85%` | `78.95%` | `79.39%` | `3` | `0` | `74 / 57` | `1` | `16.15%` | `73.85%` |
| `abl_1_line_filter_only` | `14.47%` | `70.18%` | `81.25%` | `1` | `0` | `71 / 57` | `1` | `14.04%` | `66.15%` |
| `abl_2a_col_thresh_capped2` | `16.63%` | `78.95%` | `78.79%` | `3` | `0` | `75 / 57` | `2` | `15.96%` | `73.85%` |
| `abl_2b_gap_0.22` | `16.63%` | `75.44%` | `80.00%` | `3` | `0` | `73 / 57` | `1` | `15.96%` | `70.77%` |
| `abl_2c_gap_0.25` | `15.77%` | `68.42%` | `84.13%` | `3` | `0` | `69 / 57` | `1` | `15.19%` | `64.62%` |
| `abl_2d_gap_0.28` *(merges நீ+தான்)* | `15.12%` | `63.16%` | `89.26%` | `3` | `0` | `64 / 57` | `1` | `14.62%` | `60.00%` |
| `abl_2e_tall_boost_0.22` | `14.69%` | `61.40%` | `89.43%` | `3` | `0` | `66 / 57` | `2` | `14.23%` | `58.46%` |
| `rule_cap2_g0.26_tall` *(+1 anom)* | `12.31%` | `52.63%` | `92.44%` | `1` | `0` | `62 / 57` | `2` | `12.12%` | `50.77%` |
| `rule_base_g0.28_tall` *(merges நீ+தான்)* | `12.74%` | `54.39%` | `91.53%` | `1` | `0` | `61 / 57` | `1` | `12.50%` | `52.31%` |
| **`rule_base_g0.25_tall` (Selected Phase 2)** | **`12.53%`** | **`52.63%`** | **`92.44%`** | **`1`** | **`0`** | **`62 / 57`** | **`1`** | **`12.31%`** | **`50.77%`** |
