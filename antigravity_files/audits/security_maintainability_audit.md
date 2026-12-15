# Security & Maintainability Audit — Phase 6

- **Measured Results:** `antigravity_files/test_results/security_results.json`
- **Files Inspected:** `app/main.py`, `app/unicode_converter.py`, `android_server.sh`, `gunicorn.conf.py`, `render.yaml`, `requirements*.txt`

---

## Findings by Severity

### Medium
1. **Missing Defensive HTTP Security Headers (`app/main.py`)**
   - **Evidence:** Live `GET /` and `GET /api/health` return `Cache-Control` and `Pragma`, but omit `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, and `Referrer-Policy: same-origin`.
   - **Fix:** Add these baseline headers inside `_apply_no_store_cache_headers` (`@app.after_request`) across all responses without restricting bundled assets/blobs.

2. **Missing Upload Content-Length / Exception Guard Hygiene in Export Routes (`app/main.py`, `app/unicode_converter.py`)**
   - **Evidence:** As verified in Phase 3, unvalidated control characters (`\x00`..`\x1f` except `\t`, `\n`) passed to `/api/export/docx` leak an unhandled `ValueError: All strings must be XML compatible...` exception traceback to logs and HTTP `500` to clients.
   - **Maintainability:** Explicitly closing `TTFont(font_path)` in `_ensure_tamil_unicode_patch()` prevents lingering open font file descriptors.

---

### Low / Informational (Verified Compliant)
3. **Upload & Path Safety:**
   - Extension allowlist (`png`, `jpg`, `jpeg`, `bmp`), strict content-format header inspection (`ALLOWED_IMAGE_FORMATS`), `Image.MAX_IMAGE_PIXELS` decompression-bomb guard, `MAX_OCR_RAW_DIMENSION=12000`, `10 MB` byte cap, and `os.path.basename` log sanitization prevent path traversal and image-bomb DoS.
   - Spoofed SVG (`<svg ...>.png`) and corrupted JPEGs fail closed (`400`) on `/api/ocr/document` and `/api/predict`.
4. **Secret / Debug / Production Surface:**
   - `app.run(..., debug=False)` in `__main__`; `SECRET_KEY` is read strictly from environment when needed (`SESSION_COOKIE_HTTPONLY=True`, `SESSION_COOKIE_SAMESITE='Lax'`).
   - Diagnostic route `/api/ocr/test_sample` returns `404` (`DIAGNOSTIC_DISABLED`) unless `app.debug`, `app.testing`, or `ENABLE_DIAGNOSTIC_ROUTES` is active.
   - Error sanitizer `_sanitize_public_error()` masks filesystem paths with `[internal-path]`.
5. **Dependencies & Android/Termux Compatibility:**
   - `requirements.txt` separates runtime packages from `requirements-dev.txt` (`pdfplumber; platform_system != "Android"`) and `requirements-training.txt` (`sympy`, `torchvision`, `scikit-learn`, `h5py`). No new packages are required.
6. **File-System Safety in Scripts (`android_server.sh`):**
   - Verifies `/proc/$pid/cmdline` matches `app/main.py` before stopping processes and uses safe quoted paths (`"$PROJECT_ROOT/..."`).
