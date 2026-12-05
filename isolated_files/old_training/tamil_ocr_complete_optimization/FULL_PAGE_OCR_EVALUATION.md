# Full-Page OCR Evaluation Report (Original vs. Enhanced Segmentation vs. Fine-Tuned M1)

- **Local Paired Benchmark Artifact:** `metrics/local_kaggle_candidate_verification.json`
- **Kaggle CUDA Parity Reference:** `kaggle_outputs/validation_metrics.json`

---

## 1. Separated Segmentation & Recognition Results (Identical Documents)

### Population A (`5` Authentic Handheld Documents: `18` GT Lines, `57` GT Words, `450` GT Chars)

| Pipeline Stage | Line P / R / F1 | False / Missed Lines | Word P / R / F1 | Splits / Merges | Full-Page CER | Full-Page WER | Exact Lines / Docs | Anomalies | Avg CPU Latency (`ms/doc`) |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| **Original M1 + Baseline Seg** | `0.8571 / 1.0000 / 92.31%` | `3 / 0` | `74.32% / 96.49% / 83.97%` | `12 / 0` | `16.85%` | `78.95%` | `2 / 0` | `1` | `2,098.6` |
| **Original M1 + Enhanced Seg** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | **`91.67% / 96.49% / 94.02%`** | **`3 / 0`** | `11.45%` | `49.12%` | **`5 / 1`** | **`1`** | **`1,068.6`** |
| **Fine-Tuned M1 + Enhanced Seg** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | **`91.67% / 96.49% / 94.02%`** | **`3 / 0`** | **`10.15%`** | **`45.61%`** | **`5 / 1`** | `4` | `1,071.3` |

### Population B (`6` Complete-Reference Documents incl. `U17_SMP_009`: `21` GT Lines, `65` GT Words)

| Pipeline Stage | Line P / R / F1 | False / Missed Lines | Word P / R / F1 | Splits / Merges | Full-Page CER | Full-Page WER | Exact Lines / Docs | Anomalies | Avg CPU Latency (`ms/doc`) |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| **Original M1 + Baseline Seg** | `0.8750 / 1.0000 / 93.33%` | `3 / 0` | `75.61% / 95.38% / 84.35%` | `12 / 0` | `16.15%` | `73.85%` | `3 / 0` | `1` | `1,832.5` |
| **Original M1 + Enhanced Seg** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | **`91.18% / 95.38% / 93.23%`** | **`3 / 0`** | `11.35%` | `47.69%` | **`6 / 1`** | **`1`** | **`969.7`** |
| **Fine-Tuned M1 + Enhanced Seg** | **`1.0000 / 1.0000 / 100.00%`** | **`0 / 0`** | **`91.18% / 95.38% / 93.23%`** | **`3 / 0`** | **`10.19%`** | **`46.15%`** | `5 / 1` | `5` | `976.9` |

---

## 2. Attribution Separation & Anomaly Audit

- **Segmentation Attribution:** Eliminating `3 -> 0` false lines (`100.00% Line F1`) and collapsing intra-word syllable over-segmentation (`12 -> 3` splits, `Word F1: 83.97% -> 94.02%`) accounts for **`-5.40 pp` CER (`16.85% -> 11.45%`)** and **`-29.83 pp` WER (`78.95% -> 49.12%`)**.
- **Fine-Tuned Weight Attribution:** Fine-tuned `best_model_finetuned.pt` accounts for an additional **`-1.30 pp` CER (`11.45% -> 10.15%`)** and **`-3.51 pp` WER (`49.12% -> 45.61%`)** on Population A (`-1.16 pp` CER / `-1.54 pp` WER on Population B) under identical segmentation boxes.
- **Full-Page Anomalies Observed (`4` Pop A / `5` Pop B):** `U17_SMP_003 L4` (`அில்`), `U17_SMP_006 L0/L2/L3` (`பொிளத`, `எெல்வானை`, `எெயல்`), and `U17_SMP_009 L1` (`உலாு`).
