# 7. Limitations and Future Enhancements Outline (`antigravity_files/documentation_planning/07_limitations_future_outline.md`)

> Planning outline only — awaiting project owner authorization.

## Planned Sections
1. **Verified Technical Limitations**
   - **73-Class Vocabulary Constraint:** Model outputs `<blank>`, `-`, and 71 Tamil characters; punctuation marks (`.`, `,`, `?`, `"`) are not predicted natively by CRNN and rely on Stage A geometric detection + Stage B rule restoration.
   - **Segmentation Dependency:** Intra-word pen lifts or tightly spaced adjacent words can split or merge tokens (`WER` > `CER` gap).
   - **Greedy CTC Decoding:** No beam search or external Tamil language model rescoring in active production path.
   - **Domain Gap:** `tamil-word-dataset` (`0.91%` val CER) differs in background texture, pen thickness, and crop framing from camera/600 DPI scanned full pages (`baseline_error_analysis.md`).
   - **Single-Worker CPU Serialization:** `_ocr_processing_lock` serializes concurrent full-page OCR requests (~8.6–10.8s per 600 DPI page on Android CPU) to protect mobile/free-tier RAM bounds.
2. **Future Enhancements (Scoped & Evidence-Based)**
   - Scanner/handwriting domain augmentation during GPU fine-tuning + expanding real pen-and-paper labeled word crops.
   - Optional lexicon/beam-search CTC decoding evaluated cleanly behind held-out 4-page CER/WER gates.
   - Browser-driven mobile viewport testing (Playwright/Selenium) alongside Flask unit tests.

## Items Needing Owner Confirmation
- Confirm which future work items belong in your academic submission scope vs. long-term roadmap.
