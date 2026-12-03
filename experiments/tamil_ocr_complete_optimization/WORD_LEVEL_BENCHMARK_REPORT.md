# Word-Level Benchmark Report: Full Kaggle GPU Splits & Local CPU Subsets

- **Models Compared:**
  - **Original Production M1 (`best_model.pt`):** `17,421,557` bytes, SHA-256 `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`
  - **Fine-Tuned Candidate (`best_model_finetuned.pt`):** `52,255,836` bytes, SHA-256 `68C07DE42F665843971BBAA41C24C3DF43FFECFA709D67AC1E286C0339799851`
  - **Exported Inference-Only Candidate (`best_model_finetuned_inference_only.pt`):** `17,425,083` bytes, SHA-256 `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392` (`0.0` max logit diff; `500/500` exact parity on `val` & `test`)
- **Primary Source Artifacts:**
  - Complete Kaggle `Tesla T4` Splits: `kaggle_outputs/validation_metrics.json`, `training_log.csv`
  - Local `val_500` / `test_500` Paired Raw vs. Repaired & `C4` vs. Baseline Evaluations: `metrics/fair_cpu_and_word500_benchmark.json`, `metrics/ultimate_complete_benchmarks.json`

---

## 1. Complete Split Evaluation (Kaggle `Tesla T4`, `batch_size=256`, `11,598` Val & `16,184` Test)

*Full `11,598`-sample and `16,184`-sample evaluations were executed on Kaggle `Tesla T4` CUDA GPUs using identical `repair_geminate_virama + NFC` post-processing for both models.*

| Model | Split | Samples | Avg CTC Loss | CER | WER | Exact Word Match | Invalid Unicode Sequences | GPU Latency (`ms/word`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Original M1 (`best_model.pt`)** | Full `val` | `11,598` | `0.061849` | `0.9609%` | `7.1305%` | `92.8695%` | `47` | `2.332` |
| **Fine-Tuned M1 (`Epoch 6`)** | Full `val` | `11,598` | **`0.056378`** | **`0.9150%`** | **`6.9322%`** | **`93.0678%`** | **`30`** | `2.338` |
| **Original M1 (`best_model.pt`)** | Full `test` | `16,184` | `0.061417` | `1.0842%` | `7.8164%` | `92.1836%` | `84` | `14.593` *(cold FUSE I/O)* |
| **Fine-Tuned M1 (`Epoch 6`)** | Full `test` | `16,184` | **`0.056127`** | **`1.0275%`** | **`7.4889%`** | **`92.5111%`** | **`64`** | **`2.348`** |

---

## 2. Resolution of the `0.9141%` vs. `0.9150%` Validation CER Discrepancy

- `training_log.csv` (Epoch 6): `val_CER = 0.9141%`, `val_Exact = 93.0764%` (`10,795 / 11,598`). Computed inside `torch.amp.autocast("cuda", enabled=True)` (**FP16**) using raw `ctc_greedy_decode(...)` **without** `repair_geminate_virama` (`finetune_m1.py` lines `191–214`).
- `validation_metrics.json` (Final Eval): `val_CER = 0.9150%`, `val_Exact = 93.0678%` (`10,794 / 11,598` — exact **1-word difference** = `1 / 11,598 = 0.0086%` WER/exact delta). Computed in **FP32** with **`repair_geminate_virama` + NFC**. Paired CPU runs on `test_500` (`metrics/fair_cpu_and_word500_benchmark.json`) empirically confirmed `repair_changed_count = 1`, shifting `raw_ctc` `1.6857%` -> `repaired_nfc` `1.7051%`.

---

## 3. Local CPU `val_500` & Held-Out `test_500`: Baseline `Cand D` vs. New `C4` + Confidence Calibration

*Source: `metrics/ultimate_complete_benchmarks.json` (`best_model_finetuned_inference_only.pt`, raw images loaded via `TamilWordDataset` -> `TamilFullPageOCR.recognize_word_crop_detailed`).*

| Split (`n=500`) | Pipeline Config | CER | WER | Exact Match | Valid Tamil % | Invalid Sequences | Confident Words (`Exact %`) | Uncertain Words (`Exact %`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`val_500`** | Baseline `Cand D + BILINEAR` | `1.6988%` | `13.00%` | `87.00%` | `99.60%` | `3` | `453` (`92.27%`) | `47` (`36.17%`) |
| **`val_500`** | **`C4` Gated Otsu-White + `LANCZOS`** | **`1.6366%`** | **`12.60%`** | **`87.40%`** | `99.60%` | `3` | `448` (`91.96%`) | `52` (`48.08%`) |
| **`test_500`** | Baseline `Cand D + BILINEAR` | `1.7826%` | `12.40%` | `87.60%` | `99.20%` | `4` | `432` (`93.75%`) | `68` (`48.53%`) |
| **`test_500`** | **`C4` Gated Otsu-White + `LANCZOS`** | **`1.6857%`** | **`11.60%`** | **`88.40%`** | **`99.40%`** | **`3`** | `434` (**`94.47%`**) | `66` (`48.48%`) |

- **Additional Parity (`metrics/fair_cpu_and_word500_benchmark.json`, `TamilWordDataset` direct tensors):** `test_500` Original M1 (`1.8214%` CER, `87.00%` exact, `5` anom) -> Fine-Tuned Inf-Only (`1.7051%` repaired CER / `1.6857%` raw, `88.40%` exact, `3` anom). `val_500` deterministic slice shows `1.5745%` vs `1.5952%` CER (`0` repair diffs).
- **Beam Search Check (`metrics/diagnostic_fullpage_and_val500.json`):** Unconstrained `ctc_prefix_beam_search(beam=3)` matched greedy `1.5952%` CER / `87.40%` exact on `val_500` (`0` net gain, higher CPU cost), so greedy CTC remains the production default decoder.
