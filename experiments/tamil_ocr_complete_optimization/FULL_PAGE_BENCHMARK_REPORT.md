# Full-Page 4-Configuration Benchmark Report (Populations A & B)

- **Source Artifact:** `experiments/tamil_ocr_complete_optimization/metrics/four_config_and_isolated_rss.json`
- **Cross-Checked Against:** `experiments/tamil_ocr_complete_optimization/metrics/local_kaggle_candidate_verification.json`, `metrics/unicode_anomaly_deep_trace.json`
- **Inference Candidate Used:** `best_model_finetuned_inference_only.pt` (`17,425,083` bytes, SHA-256 `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`, bitwise identical to Epoch 6 full checkpoint) vs. Production `checkpoints/crnn/best_model.pt` (`CB714704...`).

---

## 1. Population A (`5` Authentic Handheld Docs: `18` GT Lines, `57` GT Words)

| Configuration | Line P / R / F1 | False / Missed Lines | Word P / R / F1 | Splits / Merges | Full-Page CER | Full-Page WER | Exact Lines / Docs | Unicode Anomalies | Avg Seg / Rec / Total (`ms`) |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| **1. Original M1 + Baseline Seg** *(Prod Default)* | `0.8571 / 1.0000 / 92.31%` | `3 / 0` | `74.32% / 96.49% / 83.97%` | `12 / 0` | `16.85%` | `78.95%` | `2 / 0` | `1` | `1650.4 / 1102.3 / 2752.7` |
| **2. Original M1 + Enhanced Seg** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | **`91.67% / 96.49% / 94.02%`** | **`3 / 0`** | `11.45%` | `49.12%` | **`5 / 1`** | **`1`** | `238.4 / 870.8 / 1109.2` |
| **3. Fine-Tuned Inf-Only + Baseline Seg** | `0.8571 / 1.0000 / 92.31%` | `3 / 0` | `74.32% / 96.49% / 83.97%` | `12 / 0` | `15.55%` | `73.68%` | `2 / 0` | `3` | `211.5 / 1007.8 / 1219.4` |
| **4. Fine-Tuned Inf-Only + Enhanced Seg** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | **`91.67% / 96.49% / 94.02%`** | **`3 / 0`** | **`10.15%`** | **`45.61%`** | **`5 / 1`** | `4` *(regression)* | `230.9 / 855.0 / 1085.9` |

---

## 2. Population B (`6` Complete-Reference Docs incl. `U17_SMP_009`: `21` GT Lines, `65` GT Words)

| Configuration | Line P / R / F1 | False / Missed Lines | Word P / R / F1 | Splits / Merges | Full-Page CER | Full-Page WER | Exact Lines / Docs | Unicode Anomalies | Avg Seg / Rec / Total (`ms`) |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| **1. Original M1 + Baseline Seg** | `0.8750 / 1.0000 / 93.33%` | `3 / 0` | `75.61% / 95.38% / 84.35%` | `12 / 0` | `16.15%` | `73.85%` | `3 / 0` | `1` | `1383.1 / 997.0 / 2380.1` |
| **2. Original M1 + Enhanced Seg** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | **`91.18% / 95.38% / 93.23%`** | **`3 / 0`** | `11.35%` | `47.69%` | **`6 / 1`** | **`1`** | `199.1 / 805.0 / 1004.1` |
| **3. Fine-Tuned Inf-Only + Baseline Seg** | `0.8750 / 1.0000 / 93.33%` | `3 / 0` | `75.61% / 95.38% / 84.35%` | `12 / 0` | `15.00%` | `70.77%` | `2 / 0` *(regression)* | `4` | `177.0 / 915.6 / 1092.5` |
| **4. Fine-Tuned Inf-Only + Enhanced Seg** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | **`91.18% / 95.38% / 93.23%`** | **`3 / 0`** | **`10.19%`** | **`46.15%`** | `5 / 1` *(regression)* | `5` *(regression)* | `192.9 / 791.4 / 984.3` |

---

## 3. Clean Effect Isolation & Honest Corpus Limitations

1. **Segmentation Contribution (Identical M1 Weights):**
   - `Config 1 -> Config 2`: **-5.40 pp CER** (`16.85% -> 11.45%`) and **-29.83 pp WER** (`78.95% -> 49.12%`) on Population A; **-4.80 pp CER** and **-26.16 pp WER** on Population B.
   - `Config 3 -> Config 4`: **-5.40 pp CER** (`15.55% -> 10.15%`) and **-28.07 pp WER** (`73.68% -> 45.61%`) on Population A; **-4.81 pp CER** on Population B.
2. **Fine-Tuning Contribution (Identical Segmentation):**
   - Under Baseline Segmentation (`Config 1 -> 3`): **-1.30 pp CER** (`16.85% -> 15.55%`) on Pop A, **-1.15 pp CER** on Pop B.
   - Under Enhanced Segmentation (`Config 2 -> 4`): **-1.30 pp CER** (`11.45% -> 10.15%`) & **-3.51 pp WER** on Pop A, **-1.16 pp CER** & **-1.54 pp WER** on Pop B.
3. **Full-Page Regressions Observed:**
   - **Unicode Anomalies Increased:** `1 -> 3` (Pop A Base), `1 -> 4` (Pop A Enh), `1 -> 4` (Pop B Base), `1 -> 5` (Pop B Enh) due to out-of-domain CRNN vowel-mark emission shifts (`அில்`, `பொிளத`, `எெல்வானை`, `எெயல்`, `உலாு`).
   - **Exact Line Match Dropped on Pop B (`U17_SMP_009 L2`):** `3 -> 2` (Base Seg) and `6 -> 5` (Enh Seg) because Fine-Tuned M1 predicted `தருக்குறள்` vs. GT `திருக்குறள்` on a `24px`-tall thumbnail (`ி` mark missed).
4. **Statistical Limitations:** The benchmark comprises only **`5`** docs (`57` words) in Population A and **`6`** docs (`65` words) in Population B (combined **`11`** samples in manifest `benchmark_manifest.json` subsets), so single-word changes (`U17_SMP_009 L2`) cause ~16% relative swings in exact-line counts.
