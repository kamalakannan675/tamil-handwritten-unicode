# CTC Decoder Comparison Report (Phase 2 Reference)

- **Decoders Compared:** Greedy CTC (`src/inference/ctc_decoder.py`) vs. Lexicon-Free Prefix Beam Search (`experiments/m1_accuracy_optimization/src/ctc_beam_search.py`, widths `3` & `5`) + `repair_geminate_virama` + Unicode `NFC`.

---

## Observed Empirical Results

| Dataset / Scope | Decoder | CER | WER | Exact Match | Unicode Anomalies | Decode Overhead | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| **`val_500` Words** | **Greedy CTC** | **`1.5745%`** | **`12.0000%`** | **`88.0000%`** | `2` | `0.0544 s` | **Winner** |
| **`val_500` Words** | Prefix Beam (`w=3, 5`) | `1.5952%` | `12.4000%` | `87.6000%` | `2` | `2.47–5.07 s` | Slower, slight drop |
| **`test_500` Words** | Greedy CTC | `1.8214%` | `13.0000%` | `87.0000%` | `5` | `0.2845 s` | Safe baseline |
| **`test_500` Words** | Prefix Beam (`w=3`) | `1.7826%` | `12.8000%` | `87.2000%` | `5` | `2.9929 s` | Within noise floor |
| **Pop A Full Pages (`5` docs)** | **Greedy CTC** | **`16.85%`** *(base seg)* | `78.95%` | — | **`1`** | Baseline | **Retain in Production** |
| **Pop A Full Pages (`5` docs)** | Prefix Beam (`w=3`) | `19.01%` *(-2.16 pp worse)* | `78.95%` | — | `9` *(-8 worse)* | `10x–90x` decode | **Rejected** — amplifies *virama* clusters (`்்்`) on uncertain crops |

## Decision
Retain `ctc_greedy_decode` + `repair_geminate_virama` + Unicode `NFC` cleanly; do not introduce uncalibrated prefix beam search without a proper open-vocabulary Tamil character/subword LM.
