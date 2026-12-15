# 9. Presentation Structure Outline (`antigravity_files/documentation_planning/09_presentation_structure_outline.md`)

> Planning outline only — awaiting project owner authorization.

## Suggested 12-Slide Deck Outline
1. **Title Slide:** Tamil Handwritten Character Recognition and Unicode Conversion System (author/guide placeholders)
2. **Problem Motivation:** Limitations of static isolated character recognition (`uTHCDNet`) vs. multi-line full-page Tamil Unicode transcription
3. **Dataset & Tamil Unicode Complexity:** `tamil-word-dataset` (`103,518` words, `13,294` vocab), combining marks & 73-class CTC encoding
4. **End-to-End M1 System Architecture:** Block diagram from camera/600 DPI upload to TXT/DOCX/PDF export
5. **600 DPI Mobile & Memory Engineering:** JPEG `Image.draft()` DCT downsampling + `LANCZOS` resize keeping peak RSS `~470 MB`
6. **Page, Line & Word Segmentation:** Otsu binarization, horizontal ruling suppression, border filtering, adaptive word gaps
7. **TamilCRNN M1 Model & CTC Decoding:** 4-stage CNN + 2-layer BiLSTM + greedy CTC + NFC repair & validation
8. **Two-Stage Tamil Punctuation:** Stage A geometric detection + Stage B rule-based contextual enhancement
9. **Web UI & Document Exports:** Mobile-responsive editor, single-source-of-truth editing, TXT / A4 DOCX / A4 PDF (`ToUnicode` CMap repair)
10. **Evaluation Results:** Word-level Kaggle test (`1.02%` CER) vs. held-out 4-page 600 DPI real-world benchmark + Kaggle experiment governance
11. **Reliability & Security Hardening:** Request-scoped SHA-256 verification, security headers, export sanitization
12. **Conclusion, Limitations & Future Work:** Domain adaptation, beam/LM rescoring, Q&A

## Items Needing Owner Confirmation
- Confirm slide count limit (e.g., 10 vs. 12–15 slides), presenter names/roll numbers, and whether live demo screenshots will be included.
