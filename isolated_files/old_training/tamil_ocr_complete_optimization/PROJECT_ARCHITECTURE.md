# Tamil Handwritten Character Recognition and Unicode Conversion System — Technical Architecture & MCA Defense Guide

- **Repository:** [kamalakannan675/tamil-handwritten-unicode](https://github.com/kamalakannan675/tamil-handwritten-unicode)
- **Live Web Application:** [https://tamil-handwritten-unicode.onrender.com](https://tamil-handwritten-unicode.onrender.com)
- **Active Experiment Branch:** `experiment/tamil-ocr-complete-optimization`
- **Production Branch (`main`):** `cfc04cb5ab5213e2a966a6a9b6f1672133c95288` *(protected, untouched)*

---

## 1. Problem Statement & System Motivation

Handwritten Tamil OCR presents challenges distinct from Latin scripts due to:
1. **Rich Compound Graphemes (*Uyirmei*):** Base consonants combine with dependent left, right, wrap-around, and over-dot (*pulli* `்`) diacritics whose visual stroke order (`[ெ][ச]`) differs from logical Unicode codepoint order (`ச(U+0B9A) + ெ(U+0BC6)` -> `செ`).
2. **Pen Lifts & Detachments:** Detached left-side *kombu* (`ெ`, `ே`, `ை`) and floating *pulli* dots often create white-space columns between strokes of the same word.
3. **Real-World Mobile Captures:** Camera skew, shadow gradients, notebook ruling lines, borders/fingers, and low-resolution crops introduce domain shift relative to clean scanned word-crop datasets.

### Existing System vs. Proposed Enhanced System
- **Existing Baseline System (`main`):** Two decoupled models — legacy isolated-character `uTHCDNet` (`156` static classes on `/api/predict`) and production full-page `TamilCRNN M1` (`73` CTC tokens) paired with baseline projection segmentation and Candidate D + `BILINEAR` crop resizing (`16.85%` Pop A CER, `78.95%` Pop A WER).
- **Proposed Complete Optimization (`experiment/tamil-ocr-complete-optimization`):** Retains the exact `4,350,153`-parameter `TamilCRNN` architecture (`best_model_finetuned_inference_only.pt`, `17.43 MB`), pairs it with opt-in **Enhanced Segmentation** (`filter_thick_horizontal_rules`, `filter_spurious_line_bounds`, `reattach_adjacent_ascender_bands`, `gap_ratio=0.25`, `tall_boost=0.30`), **EXIF Orientation Normalization** (`ImageOps.exif_transpose`), **Gated Otsu-White + `LANCZOS` Word Preprocessing** (`C4`), **Per-Word Softmax Margin Confidence Indicators** (`compute_ctc_word_confidence`), and **Non-Destructive Tamil Unicode Validation** (`validate_tamil_unicode_sequence`).

---

## 2. End-to-End System Architecture & Data Flow

```mermaid
flowchart TD
    U[User Upload / Canvas Image] --> API[Flask Backend app/main.py]
    API -->|POST /api/predict| LEG["Legacy 156-Class uTHCDNet\n(64x64 isolated glyphs)"]
    API -->|POST /api/ocr/preflight| PF["Pre-Flight Line Height Check\n(Otsu + Line Bounds, <1s)"]
    API -->|POST /api/ocr/document| EXIF["EXIF Transpose + RGB Decode"]

    EXIF --> SEG["PageSegmenter\n(Otsu Binarize, Rule & Border Filter,\nValley Line Split, Gap Word Boxes)"]
    SEG --> CROP["Word Crop Preprocessing\n(Clean-White Fast-Path vs. C4 Otsu-White + LANCZOS, H=64)"]
    CROP --> CRNN["TamilCRNN M1\n(4-Stage CNN -> 2x BiLSTM -> 73-Class CTC Logits)"]
    CRNN --> DEC["Greedy CTC Decode + compute_ctc_word_confidence\n+ repair_geminate_virama + NFC Normalization"]
    DEC --> ASM["Line Assembly\n(Attach Orphan Combining Marks, Natural Reading Order)"]
    ASM --> VAL["validate_tamil_unicode_sequence\n(Non-Destructive Advisory Taxonomy)"]
    VAL --> UI["Web Editor (#tamil-editor)\n+ Review Advisory (#ocr-quality-advisory)"]
    UI --> EXP["Exports: UTF-8 TXT / OpenXML DOCX / Vector PDF (NotoSansTamil)"]
```

---

## 3. Core Technical Components & Implementation Roles

1. **Dataset (`datasets/raw/tamil_word_dataset.zip`):** IIIT-INDIC-HW Tamil word-level corpus (`103,518` labeled images: `75,736` train / `11,598` val / `16,184` test across `13,290` unique NFC words, `73` CTC tokens with `<blank>` at index `0`). `TamilWordDataset` (`src/data/dataset.py`) streams nested ZIPs via disk cache (`< 20 MB` RAM overhead on CPU) and enforces `NFC` label normalization (`0` roundtrip mismatches).
2. **CRNN Architecture (`src/models/crnn.py`):**
   - **4-Stage VGG-Style CNN:** `1 -> 64 -> 128 -> 256 -> 512` channels (`MaxPool2d(2,2)` x2, then `(4,1)` x2), collapsing height `64 -> 1` while preserving horizontal sequence steps `T = W / 4` (`W` padded to multiple of 4).
   - **Sequence Encoder & CTC Head:** `Linear(512, 256)` -> 2-layer Bidirectional LSTM (`hidden_size=256`, `dropout=0.2`) -> `Linear(512, 73)`. BiLSTM models visual context across left-to-right ligatures (`ெ` before consonant) and variable word lengths without explicit character pre-segmentation.
3. **CTC Loss, Decoding & Confidence (`src/inference/ctc_decoder.py`):**
   - Trained end-to-end with `nn.CTCLoss(blank=0, zero_infinity=True)`.
   - `ctc_greedy_decode` collapses repeated tokens and removes `<blank>`, followed by `repair_geminate_virama` (fixing `[VOWEL_SIGN]+[VIRAMA]+[C]+[VOWEL_SIGN]`) and canonical Unicode `NFC`.
   - `compute_ctc_word_confidence` computes per-character-run peak probability and `(top1 - top2)` margin, flagging `uncertain=True` (`min_char_prob < 0.85` or `mean_char_prob < 0.92`) with an explicit uncalibrated-softmax disclaimer.
4. **Page & Word Segmentation (`src/ocr/page_segmentation.py`):**
   - Otsu adaptive binarization -> thin/thick horizontal notebook rule suppression -> perimeter shadow/finger filtering (`_label_components` 8-connected components) -> horizontal valley line segmentation -> spurious border filter & `<=2px` ascender re-attachment -> vertical projection word segmentation (`gap_ratio=0.25`, `tall_boost=0.30` for `line_h >= 120`, minimum fragment merging) -> bounded non-overlapping `crop_y1..y2`.
5. **Tamil Unicode Reconstruction & Validation (`src/ocr/full_page_ocr.py`):**
   - `assemble_line_words` stitches leading combining marks cleanly onto the preceding token before applying `NFC`.
   - `validate_tamil_unicode_sequence` flags `LEADING_COMBINING_MARK`, `INVALID_VOWEL_COMBINATION`, `CONSECUTIVE_VIRAMA`, and `MULTIPLE_VOWEL_SIGNS` **non-destructively** (never deleting characters or masking errors).
6. **Training Strategy & Fine-Tuning (`kaggle_outputs/` & `C4` Preprocessing Choice):**
   - Kaggle 10-epoch `2x Tesla T4` fine-tuning (`AdamW`, `lr=4e-5 -> 2e-5 -> 1e-5`, `batch_size=256`) improved full `test (16,184)` CER from `1.0842% -> 1.0275%`.
   - Stripping optimizer/scheduler/scaler states yielded `best_model_finetuned_inference_only.pt` (`17,425,083` bytes, `max_logit_abs_diff = 0.0`).
   - Instead of retraining again on the identical clean white-background `IIIT-INDIC-HW` corpus (`paper_p95 = 254.5`), introducing **`C4` Gated Otsu-White + `LANCZOS` preprocessing** bridged real-world mobile paper domain shift directly (`Pop A CER: 10.15% -> 6.70%`, `Pop B CER: 10.19% -> 6.35%`, anomalies `5 -> 1`).
7. **Deployment & Resource Envelope (`app/main.py`, `gunicorn.conf.py`, `render.yaml`):**
   - Single-worker Gunicorn (`workers=1`, `threads=2`, `timeout=120`, `TORCH_NUM_THREADS=1`, `_ocr_processing_lock`, `malloc_trim(0)`).
   - Isolated single-model Peak RSS ~`267 MB` (within Render `512 MB` free tier).

---

## 4. Implementation Contributions vs. Established Foundations (Viva Clarity)

- **Established / Third-Party Methods Reused:** PyTorch CRNN (Shi et al., 2016 backbone design), Bidirectional LSTM + CTC Loss (Graves et al., 2006), Otsu global thresholding, morphological rule suppression, IIIT-INDIC-HW Tamil word dataset, `uTHCDNet` baseline (Shaffi & Hajamohideen, IEEE Access 2021).
- **Project-Specific Engineering Contributions Implemented Here:** Multi-stage zero-OpenCV ruled-paper full-page segmenter (`filter_thick_horizontal_rules`, boundary shadow Laplacian filter, `reattach_adjacent_ascender_bands`), EXIF-safe pipeline & Gated Otsu-White + `LANCZOS` domain-bridging crop preprocessor (`C4`), Tamil Unicode anomaly validator & non-destructive UI advisory, CTC run-margin uncertainty reporting, inference-only weight stripping with bitwise parity, and OpenType `NotoSansTamil` PDF `/ToUnicode` CMap export patch.

---

## 5. Known Limitations & Future Improvements

1. **Out-of-Domain Handwriting Generalization:** Fine-tuning used word-level `IIIT-INDIC-HW` data only; visual `[ெ][ச]` ligatures on tight handwriting (`எெல்`) and severe horizontal cursive spacing (`இர விக்னேஷ்வரன்`) still cause errors on full pages.
2. **Future Data Collection Needed:** Expanding full-page accuracy toward `<3%` CER requires collecting and annotating a **writer-disjoint `500+` full-page camera dataset** across diverse pens, lined/unlined notebooks, skewed lighting, and curved baselines (keeping true held-out writers isolated from Pop A/B).
3. **Evaluation Metrics:** CER, WER, Exact Match (all `NFC`-normalized), Line/Word Precision-Recall-F1, Word Splits/Merges, Valid Unicode %, Peak RSS, and Median/p95 CPU latency.
