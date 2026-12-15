# User Experience & Mobile Responsiveness Audit — Phase 4

- **Files Inspected:** `app/templates/index.html`, `app/static/js/app.js`, `app/static/css/style.css`
- **Target Device Form Factor:** Redmi Note 10 Lite (mobile viewport ~393px CSS width) + desktop browsers

---

## Strengths Verified in Existing Implementation
- Clean two-panel responsive layout (`grid-template-columns: 1fr` below `840px`, `2-col` on desktop), zero external JS frameworks.
- Single upload button (`Upload Image` -> `Replace Image` after selection + `Remove` button).
- Single unified **Recognized Text** editable `<textarea id="tamil-editor" lang="ta">` using bundled `NotoSansTamil-Regular.ttf`.
- Token-scoped `AbortController` handling (`selectionToken`) prevents stale preflight/OCR responses from overwriting newer uploads.
- Minimum `44px` touch target height already styled on `.btn` for `<= 640px` viewports.

---

## Actionable UX & Accessibility Findings

### Medium
1. **Stale Image Preview Left Visible When Replacement File Fails Validation (`app/static/js/app.js`)**
   - Selecting an invalid format, `> 10 MB` file, or preflight-rejected (`413`/`415`) image after a previous valid image leaves the previous preview image & filename visible while disabling `Recognize Text`.
   - **Improvement:** Add a dedicated helper `clearSelectedImageState()` so invalid replacements cleanly hide `#preview-container`, clear `imagePreview.src` and `#file-meta`, and restore `#dropzone-prompt` without hiding the error alert.

2. **Missing Screen-Reader Label on Main Tamil Editor (`app/templates/index.html`)**
   - `#tamil-editor` (`<textarea id="tamil-editor" ...>`) has placeholder text only, without an explicit `aria-label` or `<label for="tamil-editor">`.
   - **Improvement:** Add `aria-label="Recognized Tamil Unicode text editor"` on `#tamil-editor` and keep `aria-busy` attributes synchronized during OCR/export operations.

3. **Unserialized Concurrent Exports & Silent Completion Feedback (`app/static/js/app.js`)**
   - Tapping `Download TXT`, `Export DOCX`, or `Export PDF` rapidly in sequence allows overlapping export fetches (e.g., triggering DOCX while 3s PDF export is still generating) and shows no status confirmation once download starts.
   - **Improvement:** Guard with `isExporting` (disabling export buttons cleanly during an active export, re-enabling via `setExportButtonsEnabled` in `finally`), keep edited text as single source of truth, and announce completion via `#ocr-status`.

4. **Mobile Error Visibility Below the Fold (`app/static/js/app.js`)**
   - On narrow mobile screens, `#error-alert` resides inside the upload panel above the results/export panel; an export error triggered from the bottom of the page can occur outside the visible viewport.
   - **Improvement:** Call `errorAlert.scrollIntoView({ behavior: 'smooth', block: 'nearest' })` when `showError()` fires.

### Low
5. **Dropzone File-Type Metadata & Mobile Wrapping Safety (`app/templates/index.html`, `app/static/css/style.css`)**
   - `#file-input` uses `accept="image/*,.png,.jpg,.jpeg,.bmp"` (appropriate for mobile gallery/camera picker); ensure `.ocr-workspace > .panel` has `min-width: 0` so long filenames or long unspaced Tamil tokens in `#tamil-editor` never widen grid tracks on `<= 400px` screens.
