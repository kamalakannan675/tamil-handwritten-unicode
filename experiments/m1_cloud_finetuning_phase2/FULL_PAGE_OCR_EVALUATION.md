# Full-Page OCR Evaluation Report (Phase 2)

- **Date:** 2026-12-02
- **Engine:** `TamilFullPageOCR` (`src/ocr/full_page_ocr.py` + `PageSegmenter` in `src/ocr/page_segmentation.py`)
- **Model Checkpoint:** Locked `checkpoints/crnn/best_model.pt` (`CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, unchanged)
- **Measured Artifacts:** `metrics/full_page_phase2_comparison.json`

---

## 1. Benchmark Summary: Production Baseline vs. Phase 2 Enhanced Segmentation (`enhanced_segmentation=True`)

### Population A (`5` Authentic Handheld Documents: `18` GT Lines, `57` GT Words, `450` GT Chars)

| Configuration | Exact Docs | Exact Lines | Full-Page CER | Full-Page WER | Word Precision | Word Recall | Word F1 | Missed / False Lines | Missed / False Words | Unicode Anomalies |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Baseline (`enhanced_segmentation=False`)** | `0 / 5` | `2 / 18` (`11.11%`) | `16.85%` | `78.95%` | `70.27%` | `91.23%` | `79.39%` | `0 / 3` | `5 / 22` | `1` |
| **Phase 2 Enhanced (`enhanced_segmentation=True`)** | **`1 / 5`** | **`5 / 18` (`27.78%`)** | **`12.53%`** | **`52.63%`** | **`88.71%`** | **`96.49%`** | **`92.44%`** | **`0 / 1`** | **`2 / 7`** | `1` |
| **Delta (Phase 2 vs. Baseline)** | `+1 doc` | **`+3 lines`** | **`-4.32 pp`** | **`-26.32 pp`** | **`+18.44 pp`** | **`+5.26 pp`** | **`+13.05 pp`** | **`-2 false lines`** | **`-3 missed / -15 false`** | `0` |

### Population B (`6` Complete-Reference Documents incl. `U17_SMP_009`: `21` GT Lines, `65` GT Words)

| Configuration | Exact Docs | Exact Lines | Full-Page CER | Full-Page WER | Word Precision | Word Recall | Word F1 | Missed / False Lines | Avg Latency (`ms/doc`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Baseline (`enhanced_segmentation=False`)** | `0 / 6` | `3 / 21` (`14.29%`) | `16.15%` | `73.85%` | `71.95%` | `90.77%` | `80.27%` | `0 / 3` | `11,096.14` *(incl. 1st-run cold imports)* |
| **Phase 2 Enhanced (`enhanced_segmentation=True`)** | **`1 / 6`** | **`6 / 21` (`28.57%`)** | **`12.31%`** | **`50.77%`** | **`88.57%`** | **`95.38%`** | **`91.85%`** | **`0 / 1`** | **`1,214.26`** |

---

## 2. Per-Sample Comparison (`Baseline` -> `Phase 2 Enhanced Segmentation`)

| Sample | GT vs Pred Lines | GT vs Pred Words | Baseline CER -> Enhanced CER | Baseline WER -> Enhanced WER | Primary Observed Effect |
|---|---:|---:|---:|---:|---|
| **`U17_SMP_001`** | `3` vs `3` -> `3` | `4` vs `12` -> `5` | `34.48%` -> **`10.34%`** | `250.00%` -> **`75.00%`** | Large headline intra-word syllable splits collapsed (`இர விக் னே ஷ் வர ன்` -> `இர விக்னேஷ்வரன்`; `திரு பு வண ன` -> `திருபுவனை`); genuine numeral line `௮ ௭` preserved (`0` missed lines). |
| **`U17_SMP_002`** | `3` vs `4` -> **`3`** | `8` vs `9` -> **`8`** | `10.53%` -> **`0.00%`** | `25.00%` -> **`0.00%`** | Full-width top ruling bar `உிட்` (+1 anomaly) eliminated -> **100% Exact Document Match**! |
| **`U17_SMP_003`** | `5` vs `5` -> `5` | `21` vs `24` -> `22` | `13.13%` -> **`11.87%`** | `66.67%` -> **`52.38%`** | Merged split word fragments (`நீ ரடை` -> `நீரேடை`, `ப யணம்` -> `பயணம்`) while keeping separate short words **`நீ தான்` intact**. |
| **`U17_SMP_005`** | `3` vs `4` -> `4` | `10` vs `12` -> `12` | `12.36%` -> `12.36%` | `60.00%` -> `60.00%` | Remaining `FalseL=1` is detached upper ascender sliver `ப்ு ௮` (`1 px` gap above `வாழ்க்கை`). |
| **`U17_SMP_006`** | `4` vs `5` -> **`4`** | `14` vs `17` -> `15` | `23.44%` -> **`19.53%`** | `92.86%` -> **`71.43%`** | Bottom border hairline `இ ௮` eliminated cleanly; remaining `19.53%` CER comes from CRNN domain errors (`டெய்வானை/செய்வானை`). |
| **`U17_SMP_009`** | `3` vs `3` -> `3` | `8` vs `8` -> `8` | `10.53%` -> `10.53%` | `37.50%` -> `37.50%` | Unchanged (240x135 low-resolution snippet). |

---

## 3. Production Compatibility Note

`enhanced_segmentation` defaults to **`False`** (`ENABLE_ENHANCED_SEGMENTATION=true` or `PageSegmenter(enhanced_segmentation=True)`) on this branch because frozen production regression suite `tests/test_render_ocr_production.py` asserts exact byte-for-byte text parity against legacy snapshots under `outputs/verification/sample_testing_after_pdf_change/sample_*/tamil_handwritten_ocr.txt` (which contain legacy artifacts `'உிட்'` and `'இ ௮'`).
