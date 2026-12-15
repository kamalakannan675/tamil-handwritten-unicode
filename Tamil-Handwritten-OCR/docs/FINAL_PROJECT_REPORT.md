# Final Consolidated Project Report

**Project Title:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Production Model:** TamilCRNN M1 (`checkpoints/crnn/best_model.pt`)  
**Repository:** [https://github.com/kamalakannan675/tamil-handwritten-unicode.git](https://github.com/kamalakannan675/tamil-handwritten-unicode.git)  
**Live Application:** [https://tamil-handwritten-unicode.onrender.com](https://tamil-handwritten-unicode.onrender.com)

---

## 1. Introduction

The **Tamil Handwritten Character Recognition and Unicode Conversion System** converts handwritten Tamil documents into standards-compliant, editable Tamil Unicode (`UTF-8`, normalized to Unicode `NFC`) and downloadable document formats (TXT, DOCX, PDF). While the initial baseline phase addressed isolated handwritten Tamil glyph classification (`uTHCDNet` across 156 classes), the final production system (**TamilCRNN M1**) integrates classical layout segmentation with sequence-to-sequence deep learning (`CNN + BiLSTM + CTC`) to support full-page multi-line handwritten Tamil documents inside a lightweight Flask web application.

---

## 2. Problem Statement

Handwritten Tamil digitization requires more than recognizing isolated glyphs cleanly centered on synthetic canvases:
1. Natural documents contain multiple lines, variable word spacing, ruled paper lines, edge shadows, and touching ascenders/descenders.
2. Tamil orthography encodes syllables through base consonants combined with independent vowel signs (`ா`, `ி`, `ீ`, `ு`, `ூ`, `ெ`, `ே`, `ை`, `ொ`, `ோ`, `ௌ`), *virama* / *pulli* (`்`), and Grantha conjuncts; splitting an intra-word pen lift isolates orphaned combining marks.
3. Educational and free-tier cloud environments impose strict CPU and RAM limits (4 GB RAM locally; single-worker 512 MB-class cloud deployment on Render).

---

## 3. Objectives

1. Establish an isolated-character baseline grounded in the IEEE Access **uTHCD** benchmark (`uTHCDNet`, 156 classes).
2. Scale to unconstrained word-level sequence recognition using **TamilCRNN M1** (`CNN + BiLSTM + CTCLoss`) trained on the **IIIT-INDIC-HW Tamil Word Dataset**.
3. Build a dependency-light **PageSegmenter** (`NumPy` + `Pillow` + `SciPy`) capable of line/word extraction without heavy CV frameworks.
4. Ensure standards-compliant Tamil Unicode reconstruction (`NFC`) and reliable `.txt`, `.docx`, and `.pdf` export with complex-script font shaping.
5. Lock M1 as the authoritative production model, isolate and remove obsolete/legacy assets cleanly from the M1-only repository, and verify regression tests and GitHub synchronization.

---

## 4. Existing System (Historical Context)

The initial prototype implemented **uTHCDNet** (historically `model/model.py`, `13,469,724` trainable parameters) trained on HDF5 `uTHCD` glyphs. As recorded in historical repository benchmarks, scaling `uTHCDNet` from the 5K baseline (`71.84%` Top-1) to full 55K light augmentation achieved `93.28%` Top-1 (`98.73%` Top-3) across the 28,080 isolated uTHCD test samples, but it only classified single isolated glyphs and lacked multi-line or multi-word page segmentation. Both the legacy `uTHCDNet` code/checkpoint (`154 MB`) and archived `isolated_files/` assets have since been removed from the active M1-only repository; `POST /api/predict` is retired and returns HTTP `503` (`LEGACY_MODEL_REMOVED`) after input validation (`400`/`413`/`415`).

---

## 5. Proposed System

The production system (**TamilCRNN M1** + `PageSegmenter`) introduces a two-stage full-page OCR architecture:
1. **Layout & Segmentation (`PageSegmenter`):** Binarizes the page (Otsu threshold), filters horizontal ruling lines and edge blobs/shadows, segments lines via horizontal projection and smoothed valley splitting, creates bounded non-overlapping vertical crops, and segments words via adaptive horizontal spacing.
2. **Word Sequence Recognition (`TamilCRNN M1`):** Normalizes each word crop proportionally to `H = 64` (width in `[16, 512]`, multiple of `4`) with ink-density-gated percentile contrast stretching, passes it through the 4-stage CNN + linear projection + 2-layer BiLSTM + CTC classification head (`73` tokens), and decodes via greedy CTC (`blank_idx = 0`).
3. **Unicode Assembly & Web Export:** Repairs geminate virama artifacts (`repair_geminate_virama`), attaches orphaned combining marks during line joining, normalizes lines to `NFC`, flags orthographic anomalies non-destructively, and exports `.txt`, `.docx`, or `.pdf`.

---

## 6. System Architecture

The system runs on Flask (`app/main.py`) served in production by Gunicorn (`gunicorn.conf.py`: `workers = 1`, `threads = 2`, `timeout = 120`, `max_requests = 0`). PyTorch threads are capped (`1`), OCR calls serialize under `_ocr_processing_lock`, and `release_system_memory()` (`gc.collect()` + Linux `malloc_trim(0)`) reclaims temporary arrays after every request. Frontend interactions (`app/templates/index.html`, `app/static/js/app.js`) trigger automatic advisory `POST /api/ocr/preflight` checks upon file upload before submitting full OCR to `POST /api/ocr/document`. See [SYSTEM_ARCHITECTURE.md](./SYSTEM_ARCHITECTURE.md) for the complete architecture diagram.

---

## 7. Dataset

- **Sole Active Production Dataset:** `datasets/raw/tamil_word_dataset.zip` (`5,121,780,332 bytes`), containing the **IIIT-INDIC-HW Tamil Word Dataset**:
  - **Train:** `75,736` word images (`train.zip` / `train.txt`)
  - **Validation:** `11,598` word images (`val.zip` / `val.txt`)
  - **Test:** `16,184` word images (`test.zip` / `test.txt`)
  - **Total:** `103,518` word instances across `13,294` unique Tamil words (`72` unique characters + `<blank>` = `73` CTC tokens).
- **Word-Level vs. Retired Legacy uTHCD Separation & Clone Availability:** The IIIT-INDIC-HW dataset is a word-level dataset used to train M1 (`73` CTC tokens) for post-segmentation word recognition; it is distinct from the isolated-character **uTHCD** dataset (`156` fixed classes previously used by the retired `uTHCDNet` model). Neither `datasets/raw/tamil_word_dataset.zip` nor legacy uTHCD HDF5 datasets are included in a fresh GitHub clone.

---

## 8. M1 Model Architecture

Implemented as `TamilCRNN` in `src/models/crnn.py` and persisted in `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`17,425,083 bytes`, SHA-256 `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`) alongside the base Epoch-21 checkpoint `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256 `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`):
- **CNN Feature Extractor:** Four `Conv2d + BatchNorm2d + ReLU + MaxPool2d` blocks (`1 -> 64 -> 128 -> 256 -> 512`), reducing vertical height `64 -> 1` and width `W -> W/4`.
- **Projection Layer:** `Linear(512, 256)`.
- **Recurrent Sequence Encoder:** 2-layer Bidirectional LSTM (`input_size=256`, `hidden_size=256`, `bidirectional=True`, `dropout=0.2`).
- **CTC Output Head:** `Linear(512, 73)`.
- **Parameters:** `4,350,153` trainable parameters (`4,352,077` total state-dictionary tensor elements).

---

## 9. Implementation

| Module Path | Responsibility |
|---|---|
| `src/models/crnn.py` | `TamilCRNN` neural network architecture |
| `src/data/vocab.py`, `src/data/dataset.py` | 73-token CTC vocabulary, `repair_geminate_virama`, nested ZIP streaming dataset loader, `pad_collate_fn` |
| `src/training/train_crnn.py`, `src/inference/ctc_decoder.py`, `src/inference/evaluate_crnn.py` | CTC training loop, greedy decoder, word-level CER/WER/accuracy evaluation |
| `src/ocr/page_segmentation.py` | Otsu binarization, rule suppression, border artifact removal, line/word segmentation, preflight quality estimator |
| `src/ocr/full_page_ocr.py` | `TamilFullPageOCR` end-to-end word crop normalization, recognition, Unicode line assembly, anomaly validator |
| `app/main.py`, `app/unicode_converter.py` | Hardened Flask endpoints, thread-safe lazy M1 loading, strict image/base64/export bounds, TXT/DOCX/PDF export, retired `503` `/api/predict` handler |

---

## 10. API Functionality

The application exposes `GET /`, `GET /health` (liveness `200`), `GET /api/health` (readiness `200`/`503`), `POST /api/ocr/preflight`, `POST /api/ocr/document`, diagnostic-only `GET /api/ocr/test_sample` (`404 DIAGNOSTIC_DISABLED` unless debug/testing/`ENABLE_DIAGNOSTIC_ROUTES=1`), `POST /api/export/txt`, `POST /api/export/docx`, `POST /api/export/pdf`, and retired `POST /api/predict` (`400`/`413`/`415` on invalid input, `503 LEGACY_MODEL_REMOVED` otherwise). Request schemas, status codes, `10 MB` / pixel-bound upload caps, and JSON payloads are documented in [API_DOCUMENTATION.md](./API_DOCUMENTATION.md).

---

## 11. Testing and Evaluation

Active tests reside in `tests/` covering Flask endpoints, input/security hardening, M1 CRNN architecture, CTC decoding, segmentation, preflight quality, full-page OCR, exports, and Android/Termux compatibility. Four PDF-rendering suites (`test_export_alignment.py`, `test_export_concurrency.py`, `test_pdf_unicode_rendering.py`, `test_render_ocr_production.py`) require `pdfplumber` and run in desktop Python environments with `cffi`/wheels installed.

---

## 12. Results

### A. TamilCRNN M1 Word-Crop Evaluation (Not Full-Page OCR Accuracy)

> [!IMPORTANT]
> The metrics below evaluate **isolated word-crop recognition** on the IIIT-INDIC-HW validation and test splits. They are **NOT** full-page OCR accuracy measurements. In full-page usage, end-to-end quality depends separately on:
> 1. **Line segmentation performance** (`segment_lines` / `compute_bounded_line_crop_y`)
> 2. **Word segmentation performance** (`segment_words_in_line`)
> 3. **Word recognition performance** (`TamilCRNN M1`, table below)
> 4. **Unicode reconstruction accuracy** (`repair_geminate_virama`, `assemble_line_words`, `NFC` normalization)
> 5. **Full-page OCR performance** (combined result of all stages; no quantitative full-page accuracy benchmark percentage is claimed)

| Metric | Validation (`11,598` words, `epoch = 21`) | Test (`16,184` words, local archived record) |
|---|---:|---:|
| **Character Error Rate (CER)** | `1.0057%` (`0.010057`) | `1.1254%` (`0.011254`) |
| **Word Error Rate (WER)** | `7.3461%` (`0.073461`) | `8.0264%` (`0.080264`) |
| **Exact Word Match Accuracy** | `92.6539%` (`0.926539`) | `91.9736%` (`0.919736`) |
| **Average CTC Loss** | `0.063329` | `0.063609` |

*Archived Source Clarification:* Validation metrics above are stored directly inside `checkpoints/crnn/best_model.pt` (`val_metrics`). The original full split JSON logs (`evaluation_crnn_val.json` and `evaluation_crnn_test.json`) were excluded from the clean M1-only GitHub tree and are not needed for runtime inference.

### B. Retired Legacy uTHCDNet Benchmark (Historical Only)
- Historical isolated-character benchmarks measured `71.84%` Top-1 (5K / 5 epochs, no augmentation) and `93.28%` Top-1 (`98.73%` Top-3) on `28,080` uTHCD test glyphs. Both `uTHCDNet` and its `154 MB` LFS checkpoint have since been removed from this M1-only repository.

### C. Production Verification Snapshot (`reports/phase_u13_render_ocr_production_verification_report.md`)
- Historical live Render verification across 8 user-supplied sample documents (`sample_1.jpg` to `sample_8.jpeg`) recorded HTTP 200 OK across `/api/ocr/preflight`, `/api/ocr/document`, and TXT/DOCX/PDF export endpoints (`7.20 s – 24.10 s` document inference latency reported on Render).

---

## 13. Limitations

Key limitations include sensitivity to extreme handwriting slant, page skew/shadows, and fine *pulli*/vowel-sign diacritics; reliance on heuristic projection segmentation; greedy CTC decoding without dictionary/LM correction; `512 px` horizontal width cap; 73-token vocabulary scope; CPU cold-start module loading; and the intentionally retired `/api/predict` HTTP `503` stub. See [PROJECT_LIMITATIONS.md](./PROJECT_LIMITATIONS.md).

---

## 14. Conclusion

The system fulfills its objective of delivering an inspectable, reproducible, and reliable handwritten Tamil OCR web application centered on the locked **TamilCRNN M1** model. By combining adaptive full-page layout segmentation with CTC word recognition, canonical Unicode `NFC` assembly, and multi-format export—while removing obsolete legacy `uTHCDNet` artifacts and hardening input/runtime validation—the repository is structured for academic review, Android execution, and maintainable deployment.

---

## 15. Future Improvements

1. Skew/perspective rectification and connected-component line-following segmentation for slanted or multi-column handwritten sheets.
2. Lexicon-constrained or beam-search CTC decoding with calibrated Tamil spell/diacritic post-processing.
3. Multi-page PDF input ingestion and batch page processing.
4. ONNX / INT8 quantization to reduce CPU cold-start memory and per-word inference latency.

---

## 16. References

*(References verified from existing repository artifacts; no external unverified citations added.)*

1. **Shaffi, N., & Hajamohideen, F.** (2021). *"uTHCD: A New Benchmarking for Tamil Handwritten OCR"*. *IEEE Access*, Vol. 9, pp. 101469–101493. DOI: `10.1109/ACCESS.2021.3096823`.
2. **IIIT-INDIC-HW Tamil Word Dataset**. Audited internally in `reports/dataset_audit.md` and external workspace record `../antigravity_files/DATASET_INVENTORY.md`.
3. **Internal Project Technical & Verification Records:** `reports/phase_u13_render_ocr_production_verification_report.md`, `docs/PRODUCTION_M1_BACKUP.md`, and `docs/GITHUB_PRODUCTION_M1_BACKUP_REPORT.md`.
