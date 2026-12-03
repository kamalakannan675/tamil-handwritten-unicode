# Word-Level Benchmark Report: Full Kaggle GPU Splits & Local CPU Subsets

- **Models Compared:**
  - **Original Production M1 (`best_model.pt`):** `17,421,557` bytes, SHA-256 `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`
  - **Fine-Tuned Candidate (`best_model_finetuned.pt`):** `52,255,836` bytes, SHA-256 `68C07DE42F665843971BBAA41C24C3DF43FFECFA709D67AC1E286C0339799851`
  - **Exported Inference-Only Candidate (`best_model_finetuned_inference_only.pt`):** `17,425,083` bytes, SHA-256 `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392` (`0.0` max logit diff; `500/500` exact parity on `val` & `test`)
- **Primary Source Artifacts:**
  - Full Splits (Kaggle `Tesla T4` CUDA): `experiments/tamil_ocr_complete_optimization/kaggle_outputs/validation_metrics.json`, `training_log.csv`
  - Local Paired Subsets (`val_500`, `test_500`, CPU): `experiments/tamil_ocr_complete_optimization/metrics/fair_cpu_and_word500_benchmark.json`
  - Local `100`-Word & Parity Checks: `experiments/tamil_ocr_complete_optimization/metrics/local_kaggle_candidate_verification.json`, `metrics/checkpoint_parity_verification.json`

---

## 1. Full Validation (`11,598`) & Full Held-Out Test (`16,184`) Results (Kaggle `Tesla T4`)

*Note: Full `11,598`-sample and `16,184`-sample evaluations were executed on Kaggle `Tesla T4` GPU (`batch_size=256`, `repair_geminate_virama + NFC` applied identically to both models). Local CPU runs covered paired deterministic `500`-word and `100`-word subsets plus `6`-page full-page parity.*

| Model | Split | Samples | Avg CTC Loss | CER | WER | Exact Word Match | Invalid Unicode Sequences | GPU Latency (`ms/word`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Original M1 (`best_model.pt`)** | Full `val` | `11,598` | `0.061849` | `0.9609%` | `7.1305%` | `92.8695%` | `47` | `2.332` |
| **Fine-Tuned M1 (`Epoch 6`)** | Full `val` | `11,598` | **`0.056378`** | **`0.9150%`** | **`6.9322%`** | **`93.0678%`** | **`30`** | `2.338` |
| **Original M1 (`best_model.pt`)** | Full `test` | `16,184` | `0.061417` | `1.0842%` | `7.8164%` | `92.1836%` | `84` | `14.593` *(cold FUSE I/O)* |
| **Fine-Tuned M1 (`Epoch 6`)** | Full `test` | `16,184` | **`0.056127`** | **`1.0275%`** | **`7.4889%`** | **`92.5111%`** | **`64`** | **`2.348`** |

- **Net Held-Out `test` (`16,184`) Gain:** `-0.0567 pp` CER (`-5.23%` relative), `-0.3275 pp` WER (`-4.19%` relative), `+0.3275 pp` Exact Match (`~53` additional exact words), and `-20` Unicode anomalies (`-23.8%`).

---

## 2. Resolution of the `0.9141%` vs. `0.9150%` Validation CER Discrepancy

- **Observed Numbers:**
  - `training_log.csv` (Epoch 6): `val_loss = 0.056382`, `val_CER = 0.9141%`, `val_WER = 6.9236%`, `val_Exact = 93.0764%` (`10,795 / 11,598` exact words).
  - `kaggle_outputs/validation_metrics.json` (Final Eval): `avg_ctc_loss = 0.056378`, `val_CER = 0.9150%`, `val_WER = 6.9322%`, `val_Exact = 93.0678%` (`10,794 / 11,598` exact words).
- **Verified Exact Code Cause:**
  1. During training (`experiments/m1_accuracy_optimization/scripts/finetune_m1.py` lines `191–214`), Epoch 6 validation executed inside `torch.amp.autocast("cuda", enabled=True)` (**FP16** on `nn.DataParallel`) using raw `ctc_greedy_decode(logits.float(), vocab, blank_idx=0)` **without** `repair_geminate_virama`.
  2. During post-training evaluation (`validation_metrics.json`), Kaggle Cell 7 reloaded `best_model_finetuned.pt` on a single GPU in **FP32 (no autocast)** and enabled **`repair_geminate_virama` + Unicode `NFC` normalization**.
  3. The difference spans **exactly `1` word out of `11,598`** (`1 / 11,598 = 0.0086%` WER/exact delta; `~0.0009 pp` CER). Paired local testing on `test_500` (`fair_cpu_and_word500_benchmark.json`) independently demonstrated this mechanism: `repair_geminate_virama` modified `1` word out of `500` (`repair_changed_count = 1`), shifting `test_500` CER from `1.6857%` (`raw_ctc`) to `1.7051%` (`repaired_nfc`). Both `0.9141%` (raw FP16 training log) and `0.9150%` (FP32 + full production post-processing pipeline) are authentic; `0.9150%` matches the deployed production post-processing stack.

---

## 3. Local CPU Paired Verification on Deterministic `val_500` & `test_500` Subsets

*Source: `metrics/fair_cpu_and_word500_benchmark.json` (executed locally on CPU from `datasets/raw/tamil_word_dataset.zip`, `0` unsupported GT characters across all slices).*

| Model & Decode Mode | Split (`n=500`) | Avg CTC Loss | CER | WER | Exact Match | Valid Tamil Unicode % | Invalid Sequences | Repair Edits |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Original M1 (`best_model.pt`) — Raw & Repaired+NFC** | `val_500` | `0.085122` | `1.5745%` | `12.00%` | `88.00%` | `99.60%` | `2` | `0` |
| **Fine-Tuned Inf-Only — Raw & Repaired+NFC** | `val_500` | `0.086640` | `1.5952%` | `12.60%` | `87.40%` | `99.60%` | `3` | `0` |
| **Original M1 (`best_model.pt`) — Raw & Repaired+NFC** | `test_500` | `0.093678` | `1.8214%` | `13.00%` | `87.00%` | `99.00%` | `5` | `0` |
| **Fine-Tuned Inf-Only — Raw CTC** | `test_500` | **`0.082383`** | **`1.6857%`** | **`11.60%`** | **`88.40%`** | **`99.40%`** | **`3`** | `—` |
| **Fine-Tuned Inf-Only — Repaired + NFC** | `test_500` | **`0.082383`** | `1.7051%` | **`11.60%`** | **`88.40%`** | **`99.40%`** | **`3`** | `1` |

- **Additional `100`-Word Local Parity (`local_kaggle_candidate_verification.json`):** `val_100` (`Orig 1.4301%` vs `Fine 1.5402%` CER) and `test_100` (`1.1000%` CER on both, `91.0% -> 92.0%` exact match). Because sorted first-`N` slices from ZIP manifests are non-representative compared to the full stratified dataset, promotion evaluation relies on the complete `11,598`-val and `16,184`-test results for word accuracy.
