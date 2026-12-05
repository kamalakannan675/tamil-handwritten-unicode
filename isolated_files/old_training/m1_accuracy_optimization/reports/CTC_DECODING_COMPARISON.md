# Phase 6 — CTC Decoding Optimization Comparison

- **Date:** 2026-12-02
- **Checkpoint:** `checkpoints/crnn/best_model.pt` (`CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, unmodified)
- **Decoder Implementation Evaluated:**
  - Baseline: `ctc_greedy_decode` (`src/inference/ctc_decoder.py`)
  - Candidates: `ctc_prefix_beam_search` (`experiments/m1_accuracy_optimization/src/ctc_beam_search.py`, `beam_width=3` and `beam_width=5`, top-K per-step pruning, blank-collapsed log-sum-exp beam merging, plus `repair_geminate_virama` & `NFC`)

---

## 1. Word-Crop Evaluation Results (`val` n=500 and `test` n=500)

| Split (`n=500`) | Decoder | CER | WER | Exact Word Match | Unicode Anomalies | Decode Time (`s`) |
|---|---|---:|---:|---:|---:|---:|
| **`val` (`n=500`)** | **Greedy CTC (Baseline)** | **`1.5745%`** | **`12.0000%`** | **`88.0000%`** | `2` | `0.0544 s` |
| **`val` (`n=500`)** | Prefix Beam Search (`w=3`) | `1.5952%` | `12.4000%` | `87.6000%` | `2` | `2.4688 s` |
| **`val` (`n=500`)** | Prefix Beam Search (`w=5`) | `1.5952%` | `12.4000%` | `87.6000%` | `2` | `5.0721 s` |
| **`test` (`n=500`)** | Greedy CTC (Baseline) | `1.8214%` | `13.0000%` | `87.0000%` | `5` | `0.2845 s` |
| **`test` (`n=500`)** | **Prefix Beam Search (`w=3`)** | **`1.7826%`** | **`12.8000%`** | **`87.2000%`** | `5` | `2.9929 s` |
| **`test` (`n=500`)** | Prefix Beam Search (`w=5`) | `1.7826%` | `12.8000%` | `87.2000%` | `5` | `5.1068 s` |

---

## 2. Full-Page Real-World Benchmark Results (`Population A` 5 Docs & `Population B` 6 Docs)

| Decoder (with Baseline `candidate_d` + `BILINEAR`) | Pop A CER (`5 docs`) | Pop A WER | Pop B CER (`6 docs`) | Pop B WER | Unicode Anomalies | Total Latency (`ms`) |
|---|---:|---:|---:|---:|---:|---:|
| **Greedy CTC (Baseline)** | **`16.85%`** | `78.95%` | **`16.15%`** | `73.85%` | **`1`** | `9,492` *(warm batch `~7.7s`)* |
| Prefix Beam Search (`w=3`) | `19.01%` | `78.95%` | `18.08%` | `73.85%` | `9` | `8,875` |
| Prefix Beam Search (`w=5`) | `19.22%` | `78.95%` | `18.27%` | `73.85%` | `9` | `7,894` |

---

## 3. Empirical Root-Cause Analysis & Verdict

1. **No Dictionary/LM Prior:** No vetted, out-of-vocabulary-safe Tamil language model exists in production, and forcing unknown handwritten compound words into a static wordlist violates accuracy on real proper nouns/inflections (`இரவிக்னேஷ்வரன்`, etc.).
2. **Beam Search Regression on Noisy Full-Page Crops:** On crisp handwritten words (`U17_SMP_003`), Greedy CTC and Beam Search (`w=3`/`w=5`) output identical Tamil words. However, on non-text artifacts or noisy edge crops (`U17_SMP_002` Line 0, `U17_SMP_005` Line 2), where probability mass is spread across blank and *virama* (`்`), uncalibrated prefix beam summation merges multiple blank/non-blank paths and **hallucinates repeated *virama* clusters** (`உிட் -> உிட்்ி்்்்`, `ப்ு -> ப்்்்ு`), raising Full-page CER from `16.85%` to `19.01–19.22%` and increasing structural Unicode anomalies from `1` to `9`.
3. **Clean Word Noise Floor:** Across `val_500` (`-0.40%` exact) and `test_500` (`+0.20%` exact), beam search without a lexicon sits inside single-sample statistical noise while costing `10x–90x` more decoding time (`0.05–0.28s` vs `2.47–5.11s`).
4. **Decision:** **Do NOT replace Greedy CTC (`ctc_greedy_decode`).** Keep Greedy CTC in production.
