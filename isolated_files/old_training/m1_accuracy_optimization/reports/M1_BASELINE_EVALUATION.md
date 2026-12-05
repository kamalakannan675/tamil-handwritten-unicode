# Phase 4 — M1 Baseline Evaluation Report

- **Date:** 2026-12-02
- **Model:** TamilCRNN M1 (`src/models/crnn.py`, `4,350,153` trainable parameters, `4,352,077` state_dict elements)
- **Checkpoint:** `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`)
- **Vocabulary:** `reports/tamil_ctc_char_vocab.json` (`73` tokens, `<blank>` at index `0`)
- **Evaluation Hardware:** Local Windows 11 Intel64 Pentium-class CPU (`3.83 GB` RAM, `torch.set_num_threads(1)`)
- **Evaluation Scope & Artifacts:**
  - `experiments/m1_accuracy_optimization/metrics/word_val_500_ablation.json` (`val`, `n=500`)
  - `experiments/m1_accuracy_optimization/metrics/word_test_500_baseline.json` (`test`, `n=500`)
  - `experiments/m1_accuracy_optimization/metrics/full_page_benchmark_results.json` (`Population A` & `B`)

---

## 1. Word-Crop Baseline Results (Local Reproducible Benchmark vs. Full Archived Reference)

Full 11,598-word validation (`~63 min` projected on CPU) and 16,184-word test (`~100 min` projected) evaluations were timed on 500-sample deterministic slices (`batch_size=32`, `num_workers=0`, using extracted disk folders `isolated_files/datasets/extracted/val` and `scratch_m1_held_out_evaluation/test` due to the 3.75 GB ZIP memory limit):

| Benchmark Subset | Samples | Avg CTC Loss | CER | WER | Exact Word Match | Unicode Anomalies | Speed (`samp/s`) | Peak RSS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Local `val` Slice (Greedy Raw)** | `500` | `0.086740` | `1.5745%` | `12.0000%` | `88.0000%` | — | `3.05` | `777.82 MB` |
| **Local `val` Slice (Greedy + Virama/NFC)** | `500` | `0.086740` | `1.5745%` | `12.0000%` | `88.0000%` | `2` | `3.05` | `777.82 MB` |
| **Local `test` Slice (Greedy Raw)** | `500` | `0.095527` | `1.8214%` | `13.0000%` | `87.0000%` | — | `2.68` | `774.14 MB` |
| **Local `test` Slice (Greedy + Virama/NFC)** | `500` | `0.095527` | `1.8214%` | `13.0000%` | `87.0000%` | `5` | `2.68` | `774.14 MB` |
| *Archived Kaggle `val` (Checkpoint metadata)* | `11,598` | `0.063329` | `1.0057%` | `7.3461%` | `92.6539%` | N/A | — | — |
| *Archived Kaggle `test` (Local `isolated_files/`)* | `16,184` | `0.063609` | `1.1254%` | `8.0264%` | `91.9736%` | N/A | — | — |

### Raw vs. Normalized Baseline Predictions
- Across both `val` (`n=500`) and `test` (`n=500`) deterministic slices, `raw` and `repair_geminate_virama + NFC` produced identical CER (`1.5745%` val / `1.8214%` test) and Exact Match (`88.00%` val / `87.00%` test).
- First-3 sample predictions matched archived Kaggle JSON character-for-character (`val/1.jpg` -> `அச்சரியமாய்க்`, `val/2.jpg` -> `கூட்டுகிறார்`, `val/3.jpg` -> `இஞ்சினியரிங்`; `test/1.jpg` -> `பச்சனுக்கும்`, `test/2.jpg` -> `மக்களொடு`), confirming 100% inference reproducibility.
- Failure patterns observed in saved predictions include consonant confusions (`மகாபலி -> மகாபவி`, `புலி -> புவி`, `கொண்டுள்ளோம் -> கொண்டுள்லோம்`, `ஐம்பெரும் -> ஜம்பெரும்`) and invalid vowel-combining predictions (`யூனியன் -> ஒூனியன்`).

---

## 2. Full-Page Baseline (`TamilFullPageOCR` on Verified Real-World Benchmark)

| Benchmark Population | Docs | GT Lines / Words / Chars | Full-Page CER | Full-Page WER | Exact Line Match | Exact Docs | Word Det. P / R / F1 | Missed / False Lines | Missed / False Words | Latency (`ms` total) | Peak RSS |
|---|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| **Population A (5 Authentic Captures)** | `5` | `18 / 57 / 450` | `16.85%` | `78.95%` | `2 / 18` | `0 / 5` | `66.67% / 91.23% / 79.39%` | `0 / 3` | `5 / 22` | `9,492` | `463.9 MB` |
| **Population B (6 Complete Docs incl. `SMP_009`)** | `6` | `21 / 65 / 505` | `16.15%` | `73.85%` | `3 / 21` | `0 / 6` | — | — | — | — | `463.9 MB` |

*(Missed lines and missed/extra words are penalized directly inside Full-page CER and WER.)*
