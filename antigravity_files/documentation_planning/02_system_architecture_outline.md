# 2. System Architecture Outline (`antigravity_files/documentation_planning/02_system_architecture_outline.md`)

> Planning outline only — awaiting project owner authorization.

## Planned Sections
1. **High-Level Data Flow**
   - Client upload -> `/api/ocr/preflight` (optional non-blocking quality probe) -> `/api/ocr/document`
   - Backend decode pipeline (`_decode_and_prepare_image_with_meta` -> JPEG `Image.draft()` -> EXIF transpose -> RGB -> `LANCZOS` `<=2200 px`)
   - `PageSegmenter` (Otsu, horizontal ruling suppression, border filtering, line/word crops)
   - `analyze_word_crop_punctuation()` (Stage A geometric punctuation)
   - `TamilCRNN` (`H=64`, `(255-px)/255`, 4-stage CNN -> Linear 512->256 -> 2-layer BiLSTM -> Linear 512->73) + `ctc_greedy_decode`
   - `repair_geminate_virama()` + `assemble_line_words()` + `unicodedata.normalize('NFC')`
   - `restore_tamil_punctuation()` (Stage B finite-predicate rules) + `validate_tamil_unicode_sequence()`
   - Export pipeline (`sanitize_export_text()` -> TXT UTF-8 / DOCX `Nirmala UI` A4 / Matplotlib `NotoSansTamil` PDF A4 `parse_math=False` + OpenType `ToUnicode` CMap patch)
2. **Concurrency, Memory & Request Isolation**
   - `_ocr_init_lock`, `_ocr_processing_lock`, `_pdf_export_lock`, `_font_lock`
   - Frontend `selectionToken` + `AbortController` + `isExporting` lock
   - `gc.collect()` + `malloc_trim(0)` via `libc.so.6` when available
3. **Security Architecture**
   - Header validation (`ALLOWED_IMAGE_FORMATS`), decompression-bomb protection (`Image.MAX_IMAGE_PIXELS`), response security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store`).

## Items Needing Owner Confirmation
- Confirm target diagram format (Mermaid flowcharts vs. static diagrams) for final architecture docs.
