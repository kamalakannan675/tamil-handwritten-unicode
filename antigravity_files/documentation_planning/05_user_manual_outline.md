# 5. User Manual Outline (`antigravity_files/documentation_planning/05_user_manual_outline.md`)

> Planning outline only — awaiting project owner authorization.

## Planned Sections
1. **Supported Inputs & Capture Best Practices**
   - Formats: `.png`, `.jpg`, `.jpeg`, `.bmp` (max `10 MB`; JPEG scans supported up to `100 MP` raw via decoder downsampling; PNG/BMP up to `25 MP`)
   - Lighting, focus, and framing tips for mobile camera & 600 DPI flatbed scans
2. **Uploading & Replacing Images**
   - Using `Upload Image`, `Replace Image` (keeping previous image if picker is cancelled), `Remove`, and drag-and-drop
   - Reading pre-flight quality warnings (`good`, `caution_low_res`, `severe_low_res`, `no_text_detected`)
3. **Running OCR & Understanding Output**
   - Clicking `Recognize Text`, progress feedback, live stats (`lines`, `words`, `chars`)
   - Reviewing punctuation-enhanced Unicode Tamil inside `#tamil-editor`
4. **Editing & Exporting Results**
   - Editing text directly before copying/exporting (editor is always the single source of truth)
   - `Copy Text`, `Download TXT`, `Export DOCX` (A4 `Nirmala UI`), `Export PDF` (A4 `NotoSansTamil`)
5. **Common Errors & How to Resolve Them**
   - `413` oversized file/image, `415` unsupported media, `400` corrupted image, `503` missing LFS model weights

## Items Needing Owner Confirmation
- Confirm whether annotated mobile UI screenshots should be captured and embedded when final user manual is written.
