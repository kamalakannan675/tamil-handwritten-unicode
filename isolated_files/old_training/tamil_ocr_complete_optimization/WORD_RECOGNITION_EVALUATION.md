# Word-Level Recognition Evaluation (`11,598` Val & `16,184` Held-Out Test)

- **Source Artifact (Complete GPU Evaluation):** `kaggle_outputs/validation_metrics.json` (`repair_geminate_virama + NFC` applied identically to both models)
- **Local CPU Parity Verification (`100`-word streaming subset):** `metrics/local_kaggle_candidate_verification.json`

---

## 1. Complete Split Evaluation (Kaggle `Tesla T4`, `batch_size=256`)

| Model | Split | Samples | Avg CTC Loss | CER | WER | Exact Word Match | Unicode Anomalies | GPU Latency (`ms/word`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Original M1 (`best_model.pt`)** | Full `val` | `11,598` | `0.061849` | `0.9609%` | `7.1305%` | `92.8695%` | `47` | `2.332` |
| **Fine-Tuned M1 (`Epoch 6`)** | Full `val` | `11,598` | **`0.056378`** | **`0.9150%`** | **`6.9322%`** | **`93.0678%`** | **`30`** | `2.338` |
| **Original M1 (`best_model.pt`)** | Full `test` | `16,184` | `0.061417` | `1.0842%` | `7.8164%` | `92.1836%` | `84` | `14.593` *(cold I/O)* |
| **Fine-Tuned M1 (`Epoch 6`)** | Full `test` | `16,184` | **`0.056127`** | **`1.0275%`** | **`7.4889%`** | **`92.5111%`** | **`64`** | **`2.348`** |

## 2. Local CPU `100`-Word Subset Parity Check (`TamilWordDataset` Streaming)

- `val` (`n=100` first samples): Orig `1.4301%` CER (`91.0%` exact) -> Fine-Tuned `1.5402%` CER (`89.0%` exact)
- `test` (`n=100` first samples): Orig `1.1000%` CER (`91.0%` exact) -> Fine-Tuned `1.1000%` CER (**`92.0%` exact**, WER `9.0% -> 8.0%`)

*Note: Only the complete `11,598`-val and `16,184`-test results above should be cited as full-split word accuracy; `val_500`/`test_500` and `val_100`/`test_100` are deterministic subsets.*
