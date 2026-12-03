# Phase 7 — Full-Page OCR Evaluation & Segmentation Diagnostics Report

- **Date:** 2026-12-02
- **Engine:** `TamilFullPageOCR` (`src/ocr/full_page_ocr.py`, `PageSegmenter` in `src/ocr/page_segmentation.py`, `TamilCRNN` in `src/models/crnn.py`)
- **Checkpoint:** `checkpoints/crnn/best_model.pt` (`CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`)
- **Benchmark Manifest:** `experiments/m1_accuracy_optimization/full_page_benchmark/benchmark_manifest.json`
- **Artifacts:** `metrics/full_page_benchmark_results.json`, `metrics/segmentation_diagnostics.json`

---

## 1. Benchmark Population Definition (Verified Ground Truth Only)

Ground truth originates exclusively from verified owner-approved complete transcripts matching SHA-256-verified images under `outputs/verification/`:
- **Population A (5 Authentic Handheld/Camera Documents):** `U17_SMP_001` (`sample_1.jpg`), `U17_SMP_002` (`sample_2.jpg`), `U17_SMP_003` (`sample_3.jpg`), `U17_SMP_005` (`sample_5.jpg`), `U17_SMP_006` (`sample_6.jpg`) — **18 GT lines, 57 GT words, 450 GT chars**.
- **Population B (6 Complete-Reference Documents):** Population A + `U17_SMP_009` (`hand-written.png`, `240x135` low-res web UI snippet) — **21 GT lines, 65 GT words, 505 GT chars**.
- *Excluded from Quantitative Aggregates:* Partial-reference samples (`sample_4`, `sample_7`, `sample_8`) are excluded to avoid computing partial CER while ignoring unreadable lines.

---

## 2. Full-Page Baseline Metrics (`baseline_m1_greedy`)

| Population | Exact Doc Match | Exact Line Match | Full-Page CER | Full-Page WER | Word Detection F1 | Missed / False Lines | Missed / False Words | Unicode Anomalies |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Population A (5 docs)** | `0 / 5` | `2 / 18` (`11.11%`) | **`16.85%`** (`16.89%` raw) | **`78.95%`** | `79.39%` (`P=66.67%`, `R=91.23%`) | `0 / 3` | `5 / 22` | `1` |
| **Population B (6 docs)** | `0 / 6` | `3 / 21` (`14.29%`) | **`16.15%`** | **`73.85%`** | — | — | — | `1` |

*(Missed words and false/noise lines count directly against Full-page CER and WER.)*

---

## 3. Sample-by-Sample Segmentation & Recognition Diagnostics (`segmentation_diagnostics.json`)

| Sample | Image WxH | Median Line H | GT vs Pred Lines | GT vs Pred Words (Ratio) | Primary Error Drivers Observed |
|---|---|---:|---:|---:|---|
| **`U17_SMP_001`** | `3219x984` | `243.0 px` | `3` vs `3` | `4` vs `12` (**3.00x**) | Large natural intra-word letter gaps over-segmented single words into syllables (`இரவிக்னேஷ்வரன் -> இர விக் னே ஷ் வர ன்`, `திருபுவனம் -> திரு பு வண ன`), inflating WER (`>100%`) despite low CER! |
| **`U17_SMP_002`** | `2643x1487` | `168.0 px` | `3` vs `4` | `8` vs `9` (`1.12x`) | Line 0 (`bbox=[0, 332, 2643, 24]`) is a 24px full-width ruled-line/header artifact decoded as spurious `உிட்` (+1 Unicode anomaly). |
| **`U17_SMP_003`** | `956x471` | `55.0 px` | `5` vs `5` | `21` vs `24` (`1.14x`) | Word splits (`நீ ரடை`, `ப யணம்`) plus character confusions (`ஒடும்/ஓடும்`, `உண்கான/உனக்கான`, `அரில்/அதில்`). |
| **`U17_SMP_005`** | `2991x3756` | `77.5 px` | `3` vs `4` | `10` vs `12` (`1.20x`) | Line 2 (`bbox=[273, 894, 236, 14]`) isolates a 14px stray dot/scribble between text lines as false text (`ப்ு ௮`). |
| **`U17_SMP_006`** | `4160x1393` | `167.0 px` | `4` vs `5` | `14` vs `17` (`1.21x`) | Line 4 (`bbox=[217, 1365, 2795, 12]`) captures a 12px bottom-edge ruling/margin line as false text (`இ ௮`), alongside character substitutions (`அகளில்`, `டெய்வானை`). |
| **`U17_SMP_009`** | `240x135` | `22.0 px` (`caution_low_res`) | `3` vs `3` | `8` vs `8` (`1.00x`) | Low resolution causes stroke detail loss (`முதல்/முதல`, `பவன்/பகவன்`, `உலரு/உலகு`), though `திருக்குறள்` matches exactly. |

### Top Prioritized Improvement Opportunities Discovered
1. **Spurious Thin Rule / Edge-Line Rejection (`FalseL = 3`):** Filtering outlier sub-bands that span full image width at `< 0.20 * median_line_height` or sit on extreme image borders could eliminate 3 false lines without hurting genuine text lines (`U17_SMP_001` line 2 has narrow width `613 px` vs `2643 px` full-page rule!). Requires larger multi-page test validation before editing `page_segmentation.py`.
2. **Word Over-Segmentation (`FalseW = 22` across `57` GT words):** Adaptive `space_gap` (`0.18 * line_h`) under-estimates intra-word spacing on large-font handwriting (`243 px` height).
3. **Domain-Gap M1 Fine-Tuning:** Requires cloud GPU fine-tuning (`finetune_m1.py`) on handwriting with realistic lighting, skew, and diacritic variation.
