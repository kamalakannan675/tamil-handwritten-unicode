# Model Comparison: Original M1 vs. Fine-Tuned M1 Candidate

- **Original Production Model (`main`):** `checkpoints/crnn/best_model.pt` (`17,421,557` bytes, SHA-256 `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, retained in production)
- **Fine-Tuned Candidate (`Epoch 6`):** `experiments/tamil_ocr_complete_optimization/checkpoints/finetuned_candidate/best_model_finetuned.pt` (`52,255,836` bytes incl. optimizer/scheduler states, SHA-256 `68C07DE42F665843971BBAA41C24C3DF43FFECFA709D67AC1E286C0339799851`)

---

## 1. Side-by-Side Quantitative Comparison

| Benchmark Metric | Original M1 (Baseline Seg) | Original M1 (Enhanced Seg) | Fine-Tuned M1 (Enhanced Seg) | Net Change (`Fine-Tuned` vs `Orig M1 + Enh Seg` / vs `Prod`) |
|---|---:|---:|---:|---|
| **Full `val` (`11,598`) CER** | `0.9609%` | `0.9609%` | **`0.9150%`** | **`-0.0459 pp`** (`-4.78%` relative) |
| **Full `val` (`11,598`) Exact Match** | `92.8695%` | `92.8695%` | **`93.0678%`** | **`+0.1983 pp`** |
| **Full `val` (`11,598`) Anomalies** | `47` | `47` | **`30`** | **`-17`** (`-36.2%` fewer) |
| **Held-Out `test` (`16,184`) CER** | `1.0842%` | `1.0842%` | **`1.0275%`** | **`-0.0567 pp`** (`-5.23%` relative) |
| **Held-Out `test` (`16,184`) WER** | `7.8164%` | `7.8164%` | **`7.4889%`** | **`-0.3275 pp`** (`-4.19%` relative) |
| **Held-Out `test` (`16,184`) Exact Match** | `92.1836%` | `92.1836%` | **`92.5111%`** | **`+0.3275 pp`** (`~53` more exact words) |
| **Held-Out `test` (`16,184`) Anomalies** | `84` | `84` | **`64`** | **`-20`** (`-23.8%` fewer) |
| **Full-Page Pop A (`5` docs) CER** | `16.85%` | `11.45%` | **`10.15%`** | **`-1.30 pp` vs Enh / `-6.70 pp` vs Prod** |
| **Full-Page Pop A (`5` docs) WER** | `78.95%` | `49.12%` | **`45.61%`** | **`-3.51 pp` vs Enh / `-33.34 pp` vs Prod** |
| **Full-Page Pop A Line F1 / Word F1** | `92.31%` / `83.97%` | `100.00%` / `94.02%` | `100.00%` / `94.02%` | **`+7.69 pp` Line / `+10.05 pp` Word** |
| **Full-Page Pop A Anomalies** | `1` | `1` | `4` *(regression)* | **`+3` invalid vowel combinations on cropped edge tokens** |
| **Full-Page Pop B (`6` docs) CER / WER** | `16.15%` / `73.85%` | `11.35%` / `47.69%` | **`10.19%` / `46.15%`** | **`-1.16 pp` CER / `-5.96 pp` vs Prod** |
| **Full-Page Pop B Exact Lines / Anom** | `3` / `1` | **`6`** / **`1`** | `5` / `5` | `-1` exact line (`U17_SMP_009` `லகு->லாு`), `+4` anomalies |
| **Local CPU Latency (Pop A `ms/doc`)** | `2,098.6` | **`1,068.6`** | `1,071.3` | `~49%` faster than baseline segmentation |
| **Local CPU Peak RSS** | — | — | `415.86 MB` | Within `512 MB` budget (`local_kaggle_candidate_verification.json`) |

## 2. Independent Review Assessment & Trade-Off Note

- **Recommendation (`FINE-TUNED MODEL READY FOR INDEPENDENT REVIEW`):** Fine-tuning consistently reduced CTC loss, CER, WER, and Unicode anomalies across all **`27,782`** validation + held-out test word crops AND dropped full-page Population A CER/WER by **`-1.30 pp` / `-3.51 pp`** beyond enhanced segmentation alone (`-6.70 pp` CER / `-33.34 pp` WER below baseline).
- **Documented Trade-Off:** On out-of-domain full-page handwriting crops (`Pop A/B`), the fine-tuned weights emitted `4` (Pop A) / `5` (Pop B) illegal Tamil vowel sequences (`அி`, `பொி`, `எெ`, `உலாு`) vs `1` on original M1 (`U17_SMP_006` `'செய்வானை' -> 'எெல்வானை'`, `'அதில்' -> 'அில்'`). Reviewers should decide whether to accept this trade-off alongside `enhanced_segmentation=True` (and optionally add CTC vowel-sign post-decoding suppression or strip optimizer state before deploying to reduce `.pt` size from `52.2 MB` back to `17.4 MB`).
