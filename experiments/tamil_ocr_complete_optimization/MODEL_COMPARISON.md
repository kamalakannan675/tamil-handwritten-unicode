# Model Comparison: Original M1 vs. Fine-Tuned M1 Candidate

- **Original Production Model (`main`):** `checkpoints/crnn/best_model.pt` (`17,421,557` bytes, SHA-256 `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, untouched in production)
- **Kaggle Training Candidate (`Epoch 6`):** `experiments/tamil_ocr_complete_optimization/checkpoints/finetuned_candidate/best_model_finetuned.pt` (`52,255,836` bytes incl. optimizer/scheduler/scaler states, SHA-256 `68C07DE42F665843971BBAA41C24C3DF43FFECFA709D67AC1E286C0339799851`)
- **Exported Inference-Only Candidate:** `experiments/tamil_ocr_complete_optimization/checkpoints/finetuned_candidate/best_model_finetuned_inference_only.pt` (`17,425,083` bytes, SHA-256 `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`, bitwise identical `max_logit_abs_diff = 0.0`, `500/500` `val`/`test` parity, `6/6` Pop B parity)

---

## 1. Side-by-Side Quantitative Comparison (Full Splits + 4 Full-Page Configurations)

| Benchmark Metric | 1. Orig M1 (Base Seg) | 2. Orig M1 (Enh Seg) | 3. Fine-Tuned Inf-Only (Base Seg) | 4. Fine-Tuned Inf-Only (Enh Seg) | Net Change (`4` vs `2` / vs `1` Prod) |
|---|---:|---:|---:|---:|---|
| **Checkpoint Size (Inference)** | `17,421,557 B` | `17,421,557 B` | `17,425,083 B` | `17,425,083 B` | `+3,526 B` *(SHA metadata only; `-34.83 MB` vs full)* |
| **Full `val` (`11,598`) CER** | `0.9609%` | `0.9609%` | `0.9150%` | **`0.9150%`** | **`-0.0459 pp`** (`-4.78%` relative) |
| **Full `val` (`11,598`) Exact / Anom** | `92.8695%` / `47` | `92.8695%` / `47` | `93.0678%` / `30` | **`93.0678%` / `30`** | **`+0.1983 pp`** / **`-17` anomalies** |
| **Held-Out `test` (`16,184`) CER** | `1.0842%` | `1.0842%` | `1.0275%` | **`1.0275%`** | **`-0.0567 pp`** (`-5.23%` relative) |
| **Held-Out `test` (`16,184`) WER** | `7.8164%` | `7.8164%` | `7.4889%` | **`7.4889%`** | **`-0.3275 pp`** (`-4.19%` relative) |
| **Held-Out `test` (`16,184`) Exact / Anom** | `92.1836%` / `84` | `92.1836%` / `84` | `92.5111%` / `64` | **`92.5111%` / `64`** | **`+0.3275 pp`** / **`-20` anomalies** |
| **Full-Page Pop A (`5` docs) CER** | `16.85%` | `11.45%` | `15.55%` | **`10.15%`** | **`-1.30 pp` vs Enh / `-6.70 pp` vs Prod** |
| **Full-Page Pop A (`5` docs) WER** | `78.95%` | `49.12%` | `73.68%` | **`45.61%`** | **`-3.51 pp` vs Enh / `-33.34 pp` vs Prod** |
| **Full-Page Pop A Line / Word F1** | `92.31% / 83.97%` | `100.00% / 94.02%` | `92.31% / 83.97%` | **`100.00% / 94.02%`** | **`+7.69 pp` Line / `+10.05 pp` Word** |
| **Full-Page Pop A Anomalies** | **`1`** | **`1`** | `3` | `4` *(regression)* | `+3` illegal vowel combos (`அில்`, `பொிளத`, `எெல்வானை`, `எெயல்`) |
| **Full-Page Pop B (`6` docs) CER / WER** | `16.15%` / `73.85%` | `11.35%` / `47.69%` | `15.00%` / `70.77%` | **`10.19%` / `46.15%`** | **`-1.16 pp` CER vs Enh / `-5.96 pp` vs Prod** |
| **Full-Page Pop B Exact Lines / Anom** | `3` / **`1`** | **`6`** / **`1`** | `2` / `4` | `5` / `5` | `-1` exact line (`U17_SMP_009` `திருக்குறள்->தருக்குறள்`), `+4` anom |
| **Fair CPU Infer (`U17_SMP_003`, `t=1`)** | — | `85.02 ms/word` | — | `78.74 ms/word` | Parity (identical `4,350,153`-param `TamilCRNN`) |
| **Isolated Peak RSS (`t=1` single model)** | — | `266.23 MB` | — | `266.86 MB` | `+0.63 MB` (safely `< 512 MB` budget) |

---

## 2. Independent Review Assessment & Promotion Decision (`CONDITIONALLY READY`)

- **Classification:** **`CONDITIONALLY READY`** (see `MODEL_PROMOTION_READINESS_REPORT.md` for all 12 criteria).
- **Why:** Fine-tuning lowers CER, WER, and anomalies across all `27,782` dataset word images and improves raw CER/WER across all 4 full-page configurations without increasing checkpoint size (`17.43 MB` inference-only), CPU inference cost, or RSS (`266.86 MB`). However, out-of-domain full-page anomalies increase (`Pop A: 1->4`, `Pop B: 1->5`) and `U17_SMP_009 L2` loses 1 exact line (`6->5`). Promotion to `main` requires explicit human acceptance of those two full-page trade-offs plus enabling `enhanced_segmentation=True` and updating Render E2E snapshots.
