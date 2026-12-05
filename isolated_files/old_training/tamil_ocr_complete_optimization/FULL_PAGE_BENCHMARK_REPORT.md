# Full-Page 6-Configuration Benchmark Report (Populations A & B)

- **Source Artifact:** `experiments/tamil_ocr_complete_optimization/metrics/ultimate_complete_benchmarks.json`
- **Cross-Checked Against:** `metrics/ablation_combo_and_seg.json`, `metrics/test_deskew_exif_and_conf_c4.json` *(stdout log)*, `metrics/four_config_and_isolated_rss.json`
- **Evaluation Disclosure (Part 7):** Populations A (`5` docs) & B (`6` docs) are the project's **development/diagnostic full-page evaluation benchmarks** used to compare segmentation and `C4` preprocessing configurations. A larger writer-disjoint held-out full-page corpus is recommended before unconditional release (`HANDWRITING_ERROR_ANALYSIS.md`).

---

## 1. Population A (`5` Authentic Handheld Docs: `18` GT Lines, `57` GT Words)

| Configuration | Line P / R / F1 | False / Missed Lines | Word P / R / F1 | Splits / Merges | Full-Page CER | Full-Page WER | Exact Lines / Docs | Unicode Anomalies | Avg Seg / Rec / Total (`ms`) |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| **1. Orig M1 + Base Seg + Base Prep** *(Prod Default)* | `0.8571 / 1.0000 / 92.31%` | `3 / 0` | `74.32% / 96.49% / 83.97%` | `12 / 0` | `16.85%` | `78.95%` | `2 / 0` | `1` | `917.5 / 1122.0 / 2039.5` |
| **2. Orig M1 + Enh Seg + Base Prep** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | `91.67% / 96.49% / 94.02%` | **`3 / 0`** | `11.45%` | `49.12%` | `5 / 1` | `1` | `223.3 / 838.4 / 1061.8` |
| **3. Fine-Inf + Base Seg + Base Prep** | `0.8571 / 1.0000 / 92.31%` | `3 / 0` | `74.32% / 96.49% / 83.97%` | `12 / 0` | `15.55%` | `73.68%` | `2 / 0` | `3` | `268.1 / 1159.4 / 1427.4` |
| **4. Fine-Inf + Enh Seg + Base Prep** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | `91.67% / 96.49% / 94.02%` | **`3 / 0`** | `10.15%` | `45.61%` | `5 / 1` | `4` *(regressed)* | `248.8 / 948.3 / 1197.1` |
| **5. Orig M1 + Enh Seg + `C4` Prep** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | `91.67% / 96.49% / 94.02%` | **`3 / 0`** | `9.29%` | `42.11%` | `5 / 1` | `1` | `234.7 / 973.9 / 1208.6` |
| **6. Fine-Inf + Enh Seg + `C4` Prep** *(Recommended)* | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | `91.67% / 96.49% / 94.02%` | **`3 / 0`** | **`6.70%`** | **`36.84%`** | **`7 / 1`** | **`1`** | `233.7 / 934.1 / 1167.8` |

---

## 2. Population B (`6` Complete-Reference Docs incl. `U17_SMP_009`: `21` GT Lines, `65` GT Words)

| Configuration | Line P / R / F1 | False / Missed Lines | Word P / R / F1 | Splits / Merges | Full-Page CER | Full-Page WER | Exact Lines / Docs | Unicode Anomalies | Avg Seg / Rec / Total (`ms`) |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| **1. Orig M1 + Base Seg + Base Prep** | `0.8750 / 1.0000 / 93.33%` | `3 / 0` | `75.61% / 95.38% / 84.35%` | `12 / 0` | `16.15%` | `73.85%` | `3 / 0` | `1` | `765.0 / 1015.3 / 1780.3` |
| **2. Orig M1 + Enh Seg + Base Prep** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | `91.18% / 95.38% / 93.23%` | **`3 / 0`** | `11.35%` | `47.69%` | `6 / 1` | `1` | `186.5 / 774.0 / 960.5` |
| **3. Fine-Inf + Base Seg + Base Prep** | `0.8750 / 1.0000 / 93.33%` | `3 / 0` | `75.61% / 95.38% / 84.35%` | `12 / 0` | `15.00%` | `70.77%` | `2 / 0` *(regressed)* | `4` | `223.8 / 1062.7 / 1286.6` |
| **4. Fine-Inf + Enh Seg + Base Prep** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | `91.18% / 95.38% / 93.23%` | **`3 / 0`** | `10.19%` | `46.15%` | `5 / 1` *(regressed)* | `5` *(regressed)* | `207.8 / 867.5 / 1075.3` |
| **5. Orig M1 + Enh Seg + `C4` Prep** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | **`92.65% / 96.92% / 94.74%`** | **`3 / 0`** | `8.85%` | `40.00%` | `6 / 1` | `1` | `196.1 / 891.7 / 1087.8` |
| **6. Fine-Inf + Enh Seg + `C4` Prep** *(Recommended)* | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | **`92.65% / 96.92% / 94.74%`** | **`3 / 0`** | **`6.35%`** | **`35.38%`** | **`8 / 1`** | **`1`** | `195.3 / 873.5 / 1068.8` |

---

## 3. Clean Component Attribution

1. **Enhanced Segmentation (`Config 1 -> 2`):** `Line F1: 92.31% -> 100%`, `Word F1: 83.97% -> 94.02%`, Pop A CER **`-5.40 pp`** (`16.85% -> 11.45%`), WER **`-29.83 pp`**. (`gap_ratio = 0.25` confirmed clean across `0.20..0.36`; page deskew degraded line separation `6.70% -> 30.24%` and was rejected.)
2. **Fine-Tuned Weights (`Config 2 -> 4`):** Additional **`-1.30 pp` CER** (`11.45% -> 10.15%`), but without domain-matched preprocessing emitted out-of-domain vowel-mark anomalies (`1 -> 4/5`) and `U17_SMP_009 L2` dropped `திருக்குறள்`.
3. **`C4` Gated Otsu-White + `LANCZOS` Preprocessing (`Config 4 -> 6`):** Additional **`-3.45 pp` CER** (`10.15% -> 6.70%` Pop A) and **`-3.84 pp` CER** (`10.19% -> 6.35%` Pop B), **`-10.77 pp` WER** (`46.15% -> 35.38%`), **eliminated ALL Fine-Tuned extra anomalies (`4 -> 1`, `5 -> 1`)**, recovered `திருக்குறள்` on `U17_SMP_009 L2`, and achieved **`8/21` Exact Lines** (and also improved Original M1 `Config 2 -> 5` cleanly: `11.45% -> 9.29%` Pop A, `11.35% -> 8.85%` Pop B).
