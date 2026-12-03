# Model Comparison: Original M1 vs. Fine-Tuned M1 Candidate & Enhanced `C4` Pipeline

- **Original Production Model (`main`):** `checkpoints/crnn/best_model.pt` (`17,421,557` bytes, SHA-256 `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, untouched in production)
- **Full Kaggle Candidate (`Epoch 6`):** `experiments/tamil_ocr_complete_optimization/checkpoints/finetuned_candidate/best_model_finetuned.pt` (`52,255,836` bytes incl. optimizer/scheduler/scaler states, SHA-256 `68C07DE42F665843971BBAA41C24C3DF43FFECFA709D67AC1E286C0339799851`)
- **Exported Inference-Only Candidate:** `experiments/tamil_ocr_complete_optimization/checkpoints/finetuned_candidate/best_model_finetuned_inference_only.pt` (`17,425,083` bytes, SHA-256 `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`, bitwise parity `max_logit_abs_diff = 0.0`, `val 500/500`, `test 500/500`, `Pop B 6/6`)

---

## 1. 6-Configuration Full-Page & Full-Dataset Comparison (`metrics/ultimate_complete_benchmarks.json`)

| Metric | 1. Orig + Base Seg/Prep *(Prod)* | 2. Orig + Enh Seg + Base Prep | 3. Fine-Inf + Base Seg/Prep | 4. Fine-Inf + Enh Seg + Base Prep | 5. Orig + Enh Seg + `C4` Prep | **6. Fine-Inf + Enh Seg + `C4` Prep *(Best)*** |
|---|---:|---:|---:|---:|---:|---:|
| **Full `val` (`11,598`) CER** *(Kaggle)* | `0.9609%` | `0.9609%` | `0.9150%` | `0.9150%` | — | **`0.9150%`** *(`-0.0459 pp`)* |
| **Full `test` (`16,184`) CER / WER** *(Kaggle)* | `1.0842% / 7.8164%` | `1.0842% / 7.8164%` | `1.0275% / 7.4889%` | `1.0275% / 7.4889%` | — | **`1.0275% / 7.4889%`** *(`-20` anom)* |
| **Local `test_500` CER / Exact / Anom** | `1.8214% / 87.0% / 5` | — | — | `1.7826% / 87.6% / 4` | — | **`1.6857% / 88.4% / 3`** |
| **Pop A (`5` docs) CER** | `16.85%` | `11.45%` | `15.55%` | `10.15%` | `9.29%` | **`6.70%`** *(`-10.15 pp` vs Prod)* |
| **Pop A (`5` docs) WER** | `78.95%` | `49.12%` | `73.68%` | `45.61%` | `42.11%` | **`36.84%`** *(`-42.11 pp` vs Prod)* |
| **Pop A Exact Lines / Anomalies** | `2/18` / `1` | `5/18` / `1` | `2/18` / `3` | `5/18` / `4` | `5/18` / `1` | **`7/18` / `1`** |
| **Pop B (`6` docs) CER / WER** | `16.15% / 73.85%` | `11.35% / 47.69%` | `15.00% / 70.77%` | `10.19% / 46.15%` | `8.85% / 40.00%` | **`6.35% / 35.38%`** |
| **Pop B Exact Lines / Anomalies** | `3/21` / `1` | `6/21` / `1` | `2/21` / `4` | `5/21` / `5` | `6/21` / `1` | **`8/21` / `1`** |
| **CPU `t=1` Median Page (`U17_SMP_003`)** | — | `1,773.58 ms` | — | `1,766.18 ms` | — | **`1,815.11 ms`** *(`+48.9 ms`)* |
| **Isolated Peak RSS (`t=1` single model)** | `268.12 MB` | — | — | — | — | **`271.71 MB`** *(`< 512 MB`)* |

---

## 2. Independent Review & Promotion Verdict (`CONDITIONALLY READY`)

- **`C4` Gated Otsu-White + `LANCZOS` Preprocessing Resolved Earlier Regressions:** Pairing `best_model_finetuned_inference_only.pt` with `enhanced_segmentation=True` and `enhanced_preprocessing=True` eliminated all four Fine-Tuned extra full-page anomalies (`Pop A: 4 -> 1`, `Pop B: 5 -> 1`), recovered `U17_SMP_009 L2` (`திருக்குறள்`), pushed Pop B Exact Lines to **`8/21`**, and cut Pop A/B CER by **`-3.45 pp` / `-3.84 pp`**, while **improving held-out `test_500`** (`1.7826% -> 1.6857%`).
- **Why Still `CONDITIONALLY READY` (`MODEL_PROMOTION_READINESS_REPORT.md`):** Defaults remain `False` to preserve frozen Render snapshots until human approval; promotion to `main` requires enabling both `ENABLE_ENHANCED_SEGMENTATION=true` and `ENABLE_ENHANCED_PREPROCESSING=true` alongside updating Render E2E snapshots (`tests/test_render_ocr_production.py`) and accepting that Pop A/B (`11` docs) are development evaluation benchmarks rather than a large writer-disjoint held-out full-page corpus.
