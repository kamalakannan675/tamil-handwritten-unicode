# Handwriting Generalization & Error Taxonomy Report (Part 7)

- **Scope & Dataset Discipline:** Analyzed across the **11,598-word** `val` subset (`val_500` confusion trace in `metrics/diagnostic_fullpage_and_val500.json`), **Population A (`5` docs, `18` lines, `57` words)**, and **Population B (`6` docs, `21` lines, `65` words)** from `experiments/m1_accuracy_optimization/full_page_benchmark/benchmark_manifest.json`.
- **Important Evaluation Disclosure (Part 7 Discipline):** Populations A and B served as **iterative development/diagnostic evaluation populations** during preprocessing (`C4`), segmentation, and post-processing experiments; therefore, they MUST be labeled **development evaluation benchmarks**, NOT claimed as untouched independent held-out full-page test data. A dedicated **writer-disjoint full-page held-out corpus** does not yet exist in the repo and is recommended below.

---

## 1. Domain Shift Root Cause: Why In-Domain Word Accuracy (`~1%` CER) vs. Full-Page (`6.35%–10.19%` CER) Differ

1. **Paper Reflectance Distribution Mismatch:** Auditing `50` `IIIT-INDIC-HW` validation images (`run_controlled_ocr_ablations.py`) measured `paper_p95 median = 254.5` (clean white background `~255`) and `vertical_ink_fill median = 1.000`. Mobile camera photos had paper gray `p95 = 136–195` (`U17_SMP_006`: `p5=46..73, p95=136..167`), causing raw Candidate D stretching to feed shaded paper grain into `TamilCRNN` (`P1_raw_dataset_match` even scored `43.63%` CER!).
2. **Resampling Blur on Faint Thin Strokes:** Downsampling large line heights (`227–330 px -> 64 px`, `~4–5x` shrink) or tiny thumbnails (`24 px -> 64 px`, `U17_SMP_009`) with `BILINEAR` softened `1px` `ி` / `ு` marks. Introducing **Gated Otsu-White Normalization + `LANCZOS` (`C4`)** lowered Pop A CER from `10.15% -> 6.70%`, Pop B CER from `10.19% -> 6.35%`, cut anomalies `5 -> 1`, and improved Pop B Exact Lines `5/21 -> 8/21` *(and Orig M1 `11.35% -> 8.85%`)*.
3. **Ligature Visual Reordering & Co-Articulation:** Continuous handwritten cursives join adjacent characters across syllable boundaries (e.g., `பொருளிலார்க்கு`, `செய்வானை`, `நீரோடை`), differing from isolated word crops.

---

## 2. Systematic Character Confusion Matrix (`val_500`, Fine-Tuned Inf-Only)

Observed in `metrics/diagnostic_fullpage_and_val500.json` (`top_val500_confusions`):

| Operation | Ground Truth | Predicted | Freq (`val_500`) | Primary Linguistic / Visual Mechanism | Observed Examples |
|---|---|---|---:|---|---|
| `DEL` | `்` *(pulli)* | `<eps>` | `6` | Small over-dot erased or skipped between frames | `அவர்தான் -> அவர்தான`, `வாஷி்ங்டன் -> வாஷிங்ன்`, `பின்னர்ச் -> பின்னர்ச` |
| `DEL` | `ு` | `<eps>` | `5` | Compact bottom hook merged into base stroke | `விதிக்கு -> விதிக்க`, `விளம்பரமும் -> விளம்பரமம்` |
| `DEL` | `ி` | `<eps>` | `4` | Thin top curve missed by CTC `<blank>` dominance | `வெற்றிபெற்றவர்களுக்கான -> வெற்றபற்றவர்களுக்கான` |
| `SUB` | `க` | `ச` | `3` | Open left loop similarity in fast cursive writing | `வரப்போக -> வரப்போச`, `கோவிக்காதே -> சோவித்காதே` |
| `SUB` | `வ` | `ல` | `3` | Single-stroke rounded base overlap | `தவிர்த்து -> தலிர்த்து`, `குழுவை -> குழுலை` |
| `INS` | `<eps>` | `ு` | `3` | Descending tail tail-off misread as `ு` | `அத்தகவல்கள் -> அத்துகவல்கள்` |
| `SUB` | `ஐ` / `அ` / `ர` | `ஜ` / `௮` / `ா` | `2` each | Rare Grantha/numeral ambiguity & vertical bar `ர` vs `ா` | `ஐம்பெரும் -> ஜம்பெரும்`, `அ -> ௮`, `தரட்டுமா -> தாட்டுமா` |

---

## 3. Complete 10-Category Handwriting Error Taxonomy (Observed Full-Page & Word Evidence)

| # | Taxonomy Category | Observed Status After `C4 + Enh Seg` | Real Concrete Example(s) & Explanation |
|---:|---|---|---|
| `1` | **Segmentation Error (Word Split)** | **`3` splits** on Pop A/B (`Merges = 0`) | `U17_SMP_001 L0` (`இரவிக்னேஷ்வரன் -> இர விக்னேஷ்வரன்`, physical pen gap `0.40 * line_h`), `U17_SMP_003 L1` (`ஓடி கொண்டேதான்`), `U17_SMP_006 L0` (`அளு ல்லார்க்கு`). Sweeping `gap_ratio` `0.20..0.36` did not safely bridge wider natural gaps without risking merges. |
| `2` | **Crop Truncation** | Mitigated (`0` line truncation errors on Pop B) | `compute_bounded_line_crop_y` + ruling clamp avoids clipping adjacent lines (`Enh Seg False Lines: 3 -> 0`). Tight horizontal `pad_x` preserves boundary glyphs cleanly. |
| `3` | **Character Recognition Error** | Reduced, remains primary error source | Visually close consonants in cursive flow: `U17_SMP_001 L1` (`திருபுவனம் -> திருபுவனை`), `U17_SMP_003 L0` (`நீரோடை -> நீரேடை`), `U17_SMP_003 L3` (`தேடி -> ஈக`). |
| `4` | **Vowel-Sign Recognition Error** | Major improvement via `C4` (`5->1` anom) | Before `C4`: `U17_SMP_009 L2` (`திருக்குறள் -> தருக்குறள்`), `U17_SMP_009 L1` (`உலகு -> உலாு`), `U17_SMP_003 L4` (`அதில் -> அில்`). After `C4`: `திருக்குறள்`, `உலகு`, `அதில்` all recovered! |
| `5` | **CTC Alignment Error** | Remaining edge case | Visual `[ெ][ச]` ordering confused at initial frame `t=0`: `U17_SMP_006 L3` (`செயல் -> எெல்`, `INVALID_VOWEL_COMBINATION`). |
| `6` | **Unicode Reconstruction Error** | `0` pipeline reconstruction bugs | `raw_before_nfc == after_ctc_greedy_decode == after_repair_geminate_virama == after_nfc` verified (`metrics/unicode_anomaly_deep_trace.json`); `assemble_line_words` safely attaches combining marks and enforces `NFC`. |
| `7` | **Line-Order Error** | `0` errors (`100% Line F1`) | Vertical projection top-to-bottom ordering preserved `18/18` lines on Pop A and `21/21` on Pop B. (Deskew test `-2..+2 deg` degraded line separation `6.70% -> 30.24%` and was rejected.) |
| `8` | **Word-Boundary Error** | `Word F1 = 94.02%` (Pop A), `93.23%` (Pop B) | `2` missed / `2` false word matches alongside the `3` intra-word splits when handwritten word gaps fall inside `~0.35–0.40 * line_h`. |
| `9` | **Low-Resolution Failure** | Dramatically improved via `LANCZOS` | `U17_SMP_009` (`240x135`, `24px` line height) dropped from `11.1%` / `9.1%` CER (with `உலாு`, `தருக்குறள்`) to **`2/57` (`3.51%` CER) and `0` anomalies** under `C4`. |
| `10` | **Out-of-Domain Camera Handwriting** | Primary motivation for future data collection | Uneven paper darkness (`U17_SMP_006` brown sheet `p95=136..167`), pen thickness, and non-IIIT stroke styles. `C4` cut total Pop B CER from `10.19% -> 6.35%`. |

---

## 4. Training Sufficiency Verdict & Recommended Writer-Disjoint Dataset

- **Is retraining on `IIIT-INDIC-HW` alone justified?** **No.** Epoch 6 already converged (`0.9141% -> 0.9150%` val CER, early stopped at Epoch 10). Training longer on identical white-paper `IIIT-INDIC-HW` crops (`paper_p95=254.5`) risks memorizing dataset style and worsening out-of-domain ligatures without addressing real multi-line notebook variability.
- **Recommended Independent Full-Page Dataset (Future Work):** Curate a **writer-disjoint `500+` page multi-line dataset** (`>= 25` distinct writers, ruled + unlined paper, ballpoint/gel/fountain ink, varied camera shadows/angles), keeping **`200+` held-out writer-disjoint pages** strictly untouched for final generalization scoring before promoting any retrained checkpoint.
