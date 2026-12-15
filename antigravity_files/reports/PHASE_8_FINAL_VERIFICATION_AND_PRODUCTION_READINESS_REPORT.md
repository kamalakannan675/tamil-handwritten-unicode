# Phase 8 Final Verification and Production-Readiness Audit Report

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Repository:** `https://github.com/kamalakannan675/tamil-handwritten-unicode.git`  
**Audit Date (UTC):** 2026-12-13  
**Final Verified Branch / Commit:** `main` @ `d52d33a2fb063847b1f87d170fda7c3b78485532`  
**Report Location (External to Git):** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/antigravity_files/reports/PHASE_8_FINAL_VERIFICATION_AND_PRODUCTION_READINESS_REPORT.md`

---

## A. Executive Summary

- **Phase 8 Integration Status:** **Completed & Published to GitHub `main`**. Local `main` was fast-forwarded from `b8f2246c35a1290d81ce52d2a7b487452be75be3` to `d52d33a2fb063847b1f87d170fda7c3b78485532` and pushed cleanly to `origin/main` (verified via `git ls-remote`).
- **Final Main Commit:** `d52d33a2fb063847b1f87d170fda7c3b78485532` (test-only follow-up fixing three fresh-clone `FileNotFoundError` failures in `tests/test_render_ocr_production.py` via `tmp_path`/`monkeypatch` synthetic PIL fallback), parent `b8f2246c35a1290d81ce52d2a7b487452be75be3`, Phase 6 baseline `bc9b179640aecc4dcde5ba834e565492c4e49685`.
- **Android Verification Status:** All 15 Android-compatible suites pass (`139 passed, 3 skipped, 0 failed` in `47.42s` post-followup). With an in-memory `pdfplumber` stub and `MPLBACKEND=Agg`, the 3 fixed tests passed individually (`3 passed in 4.36s`) and the full `tests/test_render_ocr_production.py` passed (`10 passed in 5.47s`). Unstubbed Android verification of the 4 PDF suites and `sympy`-dependent CTC backward test remains blocked by missing Termux dependencies (`pdfplumber`, `sympy`).
- **Kaggle Verification Status:**
  - **Prior Run on `b8f2246c` (Observed):** `183` collected → `176 passed, 3 failed, 4 skipped, 0 errors` (`46.20s`), with all 5 previously Android-blocked suites executing cleanly except the 3 missing-fixture `FileNotFoundError` tests in `tests/test_render_ocr_production.py`.
  - **Post-Followup Run on `d52d33a2`:** **PENDING / NOT YET EXECUTED** — no `kaggle` CLI or desktop Linux x86_64 environment exists in this Android workspace. The external notebook (`antigravity_files/notebooks/phase8_verification.ipynb`) has been updated and validated to target `d52d33a2fb063847b1f87d170fda7c3b78485532` and is ready for execution on Kaggle CPU.
- **Production Asset Integrity:** All four locked model checkpoints and Tamil CTC vocabulary files are verified real binary/JSON assets matching exact expected SHA-256 checksums (`04a58203...`, `cb714704...`, `421a8911...`).
- **Overall Release Verdict:** **VERIFIED WITH LIMITATIONS** (see Section I for complete evidence-based rationale and pre-deployment conditions).

---

## B. Git History and Release Integrity

| Milestone / Reference | Expected SHA-1 | Observed SHA-1 | Status |
|---|---|---|---|
| Phase 6 Baseline (`bc9b1796`) | `bc9b179640aecc4dcde5ba834e565492c4e49685` | `bc9b179640aecc4dcde5ba834e565492c4e49685` | **MATCH** |
| Phase 8 Implementation (`b8f2246c`) | `b8f2246c35a1290d81ce52d2a7b487452be75be3` | `b8f2246c35a1290d81ce52d2a7b487452be75be3` | **MATCH** |
| Test-Only Follow-up (`d52d33a2`) | `d52d33a2fb063847b1f87d170fda7c3b78485532` | `d52d33a2fb063847b1f87d170fda7c3b78485532` | **MATCH** |
| Local `main` (`HEAD`) | `d52d33a2fb063847b1f87d170fda7c3b78485532` | `d52d33a2fb063847b1f87d170fda7c3b78485532` | **MATCH** |
| Remote `origin/main` (`git ls-remote origin refs/heads/main`) | `d52d33a2fb063847b1f87d170fda7c3b78485532` | `d52d33a2fb063847b1f87d170fda7c3b78485532` | **MATCH** |
| Parent of `main` (`HEAD^`) | `b8f2246c35a1290d81ce52d2a7b487452be75be3` | `b8f2246c35a1290d81ce52d2a7b487452be75be3` | **MATCH** |

### Exact Changed-File Inventory

1. **Follow-up Commit Diff (`b8f2246c` → `d52d33a2`):**
   - Exclusively 1 test file (`1 file changed, 54 insertions(+), 10 deletions(-)`):
     - `tests/test_render_ocr_production.py`
   - Zero production code, checkpoint, vocabulary, or private data changes.
2. **Cumulative Phase 8 Diff vs Phase 6 Baseline (`bc9b1796` → `d52d33a2`):**
   - Exclusively 8 authorized files (`8 files changed, 481 insertions(+), 73 deletions(-)`):
     1. `app/main.py` (`+2`)
     2. `src/ocr/full_page_ocr.py` (`+178 / -51`, net `229` diff lines)
     3. `src/ocr/page_segmentation.py` (`+2 / -3`, net `5` diff lines)
     4. `src/ocr/punctuation.py` (`33` diff lines)
     5. `tests/test_adaptive_word_segmentation.py` (`58` diff lines)
     6. `tests/test_punctuation_and_layout.py` (`49` diff lines)
     7. `tests/test_render_ocr_production.py` (`64` diff lines; `+54 / -10` in follow-up)
     8. `tests/test_word_refusion.py` (`114` diff lines)

- **Working Tree Status (`git status --short --branch`):** `## main...origin/main` with only preserved untracked `tests/fixtures/`.

---

## C. Android Test Evidence

### 1. Historical Pre-Commit Phase 8 Android Verification (`b8f2246c`)
- **Command Scope:** 15 Android-compatible suites (`--ignore` applied to the 4 `pdfplumber` suites and `test_crnn_dataset.py`).
- **Observed Outcome (`task-2772`):** `139 passed, 3 skipped, 0 failed` in `49.16s` (note: earlier candidate branch full-suite run recorded approximately `75.33s` cold start).

### 2. Follow-Up Verification on `d52d33a2` (Post-Edit Observed)
- **Installed Android Runtime Versions:** Android 12 (`Android-12-aarch64-64bit-ELF`), Python `3.14.10`, `torch 2.15.0`, `numpy 2.5.5`, `Pillow 13.0.0`, `matplotlib 3.11.2`, `Flask 3.1.3`, `python-docx 1.2.0`, `pytest 9.2.0`.
- **Android Dependency Limitations:** `pdfplumber` and `sympy` are intentionally **not installed** in Android Termux. Unstubbed `pytest tests/test_render_ocr_production.py` fails collection on line 20 (`ModuleNotFoundError: No module named 'pdfplumber'`), and `test_crnn_dataset.py::test_ctc_loss_backward_step` fails without `sympy`.
- **Executed Post-Followup Checks:**
  1. **Three previously failing tests individually** (run under `MPLBACKEND=Agg` with an in-memory `pdfplumber` stub injected in `sys.modules`; real Flask routes + real M1 CRNN executed via `tmp_path` + `monkeypatch` synthetic JPEG):
     - `TestPreflightRoute::test_preflight_repeated_requests`: **PASSED**
     - `TestDocumentOCREndpoint::test_document_ocr_schema_and_serialization`: **PASSED**
     - `TestDocumentOCREndpoint::test_document_ocr_concurrency_lock`: **PASSED**
     - **Total:** `3 passed, 0 failed, 0 skipped` in `4.36s`.
  2. **Full `tests/test_render_ocr_production.py`** (under `MPLBACKEND=Agg` with in-memory `pdfplumber` stub):
     - **Total:** `10 passed, 0 failed, 0 skipped` in `5.47s` (note: `test_preflight_all_eight_samples` and `test_all_eight_samples_e2e_and_export_fidelity` iterate 0 disk loops when optional `outputs/verification/sample_testing_after_pdf_change/` is absent).
  3. **Android-Compatible 15-Suite Sweep (`pytest -v tests` ignoring the 5 blocked suites):**
     - **Total:** `139 passed, 3 skipped, 0 failed` in `47.42s`.
     - **Skipped Tests (3, conditional on absent local benchmark images):**
       - `tests/test_bounded_padding.py::TestBoundedInterLinePadding::test_06_real_notebook_regression_crop_boundaries`
       - `tests/test_preflight_image_quality.py::TestPreflightImageQuality::test_07_user_notebook_regression_example`
       - `tests/test_word_refusion.py::TestWordRefusionPrototype::test_incident_image_refusion_evaluation`

---

## D. Kaggle Linux Environment

Versions directly observed in the Phase 8 Kaggle CPU verification session (`b8f2246c` run):

| Component | Observed Kaggle Version |
|---|---|
| Operating System | Ubuntu `24.04.5 LTS` (`Linux-6.18.55+-x86_64-with-glibc2.39`) |
| Python | `3.13.18` (`GCC 13.3.0`) |
| PyTorch | `2.11.0+cpu` (`CUDA available: False`) |
| NumPy | `2.1.3` |
| Pillow | `13.0.0` |
| Matplotlib | `3.10.0` |
| pdfplumber | `0.11.11` |
| pypdfium2 | `5.15.2` |
| python-docx | `1.2.0` |
| Flask | `3.1.3` |
| pytest | `8.4.2` |
| sympy | `1.14.0` |

---

## E. Kaggle Test Results

### 1. Observed Run on `b8f2246c35a1290d81ce52d2a7b487452be75be3` (Baseline Prior to Test-Only Follow-up)

| Suite / Command | Collected | Passed | Failed | Skipped | Errors | Pytest / Wrapper Duration | Notes |
|---|---:|---:|---:|---:|---:|---|---|
| `tests/test_export_alignment.py` | 10 | 10 | 0 | 0 | 0 | `5.74s` / `9.39s` | DOCX/PDF alignment & ToUnicode pass on Matplotlib 3.10.0 |
| `tests/test_export_concurrency.py` | 4 | 4 | 0 | 0 | 0 | `7.55s` / `10.17s` | Concurrent PDF exports pass without race/StyleFlags issues |
| `tests/test_pdf_unicode_rendering.py` | 10 | 10 | 0 | 0 | 0 | `8.22s` / `10.19s` | `pdfplumber` Unicode extraction & `/FontFile2` verified |
| `tests/test_render_ocr_production.py` | 10 | 7 | 3 | 0 | 0 | `3.84s` / `6.41s` | 3 `FileNotFoundError` for untracked `sample_3/sample_3.jpg` |
| `tests/test_crnn_dataset.py` | 7 | 6 | 0 | 1 | 0 | `5.94s` / `8.76s` | `test_ctc_loss_backward_step` PASSED (`sympy 1.14.0`); `test_real_dataset_loader` skipped |
| **Full Suite (`pytest -v tests`)** | **183** | **176** | **3** | **4** | **0** | **`46.20s` / `49.55s`** | Only the 3 `sample_3.jpg` failures above |

- **Exact 3 Failures on `b8f2246c`:**
  1. `tests/test_render_ocr_production.py::TestPreflightRoute::test_preflight_repeated_requests` (`FileNotFoundError`)
  2. `tests/test_render_ocr_production.py::TestDocumentOCREndpoint::test_document_ocr_schema_and_serialization` (`FileNotFoundError`)
  3. `tests/test_render_ocr_production.py::TestDocumentOCREndpoint::test_document_ocr_concurrency_lock` (`FileNotFoundError`)
- **Exact 4 Skips on `b8f2246c` (explicitly guarded on absent optional datasets/private fixtures):**
  1. `tests/test_bounded_padding.py::TestBoundedInterLinePadding::test_06_real_notebook_regression_crop_boundaries`
  2. `tests/test_crnn_dataset.py::TestTamilCRNNPipeline::test_real_dataset_loader`
  3. `tests/test_preflight_image_quality.py::TestPreflightImageQuality::test_07_user_notebook_regression_example`
  4. `tests/test_word_refusion.py::TestWordRefusionPrototype::test_incident_image_refusion_evaluation`

### 2. Status on Final `main` Commit `d52d33a2fb063847b1f87d170fda7c3b78485532`
- **Status:** **BLOCKED / PENDING EXECUTION IN INTERACTIVE KAGGLE SESSION**.
- **Blocker Reason:** This Android agent environment has no Kaggle execution CLI or Ubuntu x86_64 Python 3.13 + `pdfplumber` + `sympy` sandbox.
- **Prepared Artifact:** [phase8_verification.ipynb](file:///storage/emulated/0/Tamil-Handwritten-OCR-Workspace/antigravity_files/notebooks/phase8_verification.ipynb) (`34,574` bytes) has been updated and AST-validated to clone `main` at `d52d33a2fb063847b1f87d170fda7c3b78485532`, check all 8 cumulative files vs `bc9b1796`, verify `tests/test_render_ocr_production.py` as the follow-up vs `b8f2246c`, verify Git LFS pointer absence/checksums, and run all 5 blocked suites + full `pytest -v tests` (expected on execution: `179 passed, 4 skipped, 0 failed` out of `183` collected).

---

## F. Production Asset Integrity & Git LFS Verification

- **`.gitattributes` Rule:** `*.pt filter=lfs diff=lfs merge=lfs -text`
- **Local Workspace Binary Check:**
  - `checkpoints/crnn/best_model_finetuned_inference_only.pt`: `17,425,083` bytes, ZIP/PyTorch header `504b030400000808`, `is_lfs_ptr=False`.
  - `checkpoints/crnn/best_model.pt`: `17,421,557` bytes, ZIP/PyTorch header `504b030400000808`, `is_lfs_ptr=False`.
- **SHA-256 Verification Table:**

| Asset Path | Size (Bytes) | Expected SHA-256 | Local Actual SHA-256 | Kaggle Observed (`b8f2246c`) | Status |
|---|---|---|---|---|---|
| `checkpoints/crnn/best_model_finetuned_inference_only.pt` | `17,425,083` | `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392` | `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392` | **MATCH** (hydrated via GitHub LFS Batch API) | **MATCH** |
| `checkpoints/crnn/best_model.pt` | `17,421,557` | `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb` | `cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb` | **MATCH** (hydrated via GitHub LFS Batch API) | **MATCH** |
| `reports/tamil_ctc_char_vocab.json` | `2,427` | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` | **MATCH** (`73` classes intact) | **MATCH** |
| `checkpoints/crnn/tamil_ctc_char_vocab.json` | `2,427` | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` | `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7` | **MATCH** | **MATCH** |

- **Git LFS Hydration Finding (`Kaggle CPU`):** `git-lfs` CLI binary is not preinstalled in the default Kaggle Ubuntu image (`NOT INSTALLED`); clean `git clone` leaves `.pt` files as `version https://git-lfs.github.com/spec/v1` LFS pointers until hydrated. Any fresh container deployment without `git-lfs` installed must run `git lfs pull` or fetch objects via the GitHub LFS Batch API; otherwise PyTorch checkpoint loading will fail.

---

## G. Private Data and Repository Hygiene

- Private benchmark dataset (`Full_page_sample_test_newest.zip`, `gt_sample_1.txt`–`gt_sample_4.txt`) remains exclusively local under `tests/fixtures/` (`untracked`) and was never committed to GitHub or uploaded to Kaggle.
- `antigravity_files/` remains strictly outside `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/`.
- Original workspace `/storage/emulated/0/Tamil-Handwritten-OCR/` remains unmodified.
- No `__pycache__/`, `.pytest_cache/`, or temporary logs were staged or committed.

---

## H. Read-Only Production-Readiness Audit

### 1. Full-Page OCR Reliability (`src/ocr/full_page_ocr.py`, `src/models/crnn.py`, `src/inference/ctc_decoder.py`)
- **Architecture & Flow:** `TamilCRNN` (4-block VGG CNN + 2-layer BiLSTM `hidden_size=256` + 73-class linear head, `~4.35M` params) + greedy CTC decode (`ctc_greedy_decode`, `blank_idx=0`, Unicode `NFC`) + evidence-gated `guard_consecutive_virama_with_logits` (`peak < 0.85` or `margin < 0.50`) + Stage A/B punctuation + bounded Phase 8 word refusion (`Feature Flag`).
- **Measured Accuracy — PRIVATE LOCAL BENCHMARK RESULTS** (`antigravity_files/reports/phase8_verification/real_world_ocr_evaluation.json` & Phase 8 evaluation):
  - **Overall Normalized CER:** `4.00%` (`96 / 2,399` chars) | **Raw NFC CER:** `4.34%` (`105 / 2,420`) | **Punctuation-Insensitive CER:** `3.34%` (`78 / 2,332`)
  - **Overall Normalized WER:** `24.84%` (`76 / 306` words) | **Punctuation-Insensitive WER:** `21.57%` (`66 / 306`)
  - **Exact Words / Lines:** `243 / 306` words | `19 / 65` lines
  - **Segmentation & Punctuation:** Splits `3`, Merges `5`, Boundary `F1 = 0.9833`, Punctuation `F1 = 0.7455` (`41 TP, 2 FP, 26 FN`)
  - **Per-Page Norm CER / WER:** Sample 1 `3.76% / 31.43%`, Sample 2 `3.76% / 21.74%`, Sample 3 `6.36% / 31.88%`, Sample 4 `2.52% / 17.35%`.
- **Strengths:** Safe `weights_only=True` loading, explicit uncalibrated confidence disclaimer surfaced in API responses, line/word PIL crop cleanup (`crop.close()`), graceful empty-page/no-text structured responses.
- **Findings / Warnings:**
  - **WARNING — Word-level accuracy / domain sensitivity:** `24.84%` WER and `3.34%–6.36%` CER on unconstrained handwriting mean human review/editing via the web UI remains essential before final export.
  - **WARNING — Greedy decoding without LM/beam search & sequential page execution:** Single-page 600 DPI latency is `8.66s–10.84s` on Android CPU; greedy decoding emits occasional high-confidence vowel/consonant substitutions.

### 2. Image Preprocessing & Page/Word Segmentation (`app/main.py`, `src/ocr/page_segmentation.py`)
- **Validation & Safety (`_decode_and_prepare_image_with_meta`):** Pre-decompression format validation (`PNG`, `JPEG`, `BMP`), edge limit (`MAX_OCR_RAW_DIMENSION=12000`), JPEG raw limit (`100M` px) + `Image.draft()` libjpeg DCT 1/2/4/8 downsampling (`4960x7014 -> 2480x3507` on 600 DPI scans), decoded limit (`25M` px), `DecompressionBombWarning` escalated to exception during `.load()`, `ImageOps.exif_transpose()`, RGBA white-background alpha compositing, and `LANCZOS` resize to `MAX_OCR_IMAGE_DIMENSION=2200`.
- **Segmentation:** Projection-based horizontal rule filtering, boundary artifact filtering, smoothed valley-refinement line splitting, bounded inter-line crops, adaptive gap-peak word splitting, and Phase 8 refusion safeguards.
- **Findings / Warnings:**
  - **WARNING — Non-JPEG high-res scan limit:** PNG and BMP lack `Image.draft()` DCT downsampling; inputs `> 25M` decoded pixels are rejected cleanly with HTTP `413` rather than downsampled.
  - **WARNING — Geometric skew / multi-column sensitivity:** Projection-profile line segmentation and bounded crops assume mostly horizontal single-column lines; severely skewed photos or dense multi-column layouts can degrade line/word boundaries.

### 3. Tamil Unicode Normalization & Integrity (`src/data/vocab.py`, `src/ocr/full_page_ocr.py`, `app/unicode_converter.py`)
- **Verification:** `unicodedata.normalize('NFC', ...)` is enforced consistently across CTC decode, `assemble_line_words`, `repair_geminate_virama`, `_prepare_export_paragraphs`, and `export_to_txt`. The 73-class vocabulary (`SHA256: 421a8911...`) is intact. Non-destructive `validate_tamil_unicode_sequence` flags 4 orthographic anomaly classes (`LEADING_COMBINING_MARK`, `INVALID_VOWEL_COMBINATION`, `CONSECUTIVE_VIRAMA`, `MULTIPLE_VOWEL_SIGNS`), while `guard_consecutive_virama_with_logits` suppresses only low-confidence duplicate pullis.
- **Findings / Warnings:**
  - **WARNING — Residual high-confidence orthographic anomalies:** Validated advisory warnings remain non-destructive by design (`Sample 3: 1 anomaly`, `Sample 4` pre-P0 had 2; Sample 4 consecutive virama resolved by Phase 6 P0, while high-confidence `INVALID_VOWEL_COMBINATION` / `MULTIPLE_VOWEL_SIGNS` if emitted by CRNN still rely on user inspection in the editable output box).

### 4. DOCX & PDF Export (`app/unicode_converter.py`, `app/main.py`)
- **Implementation:** Strictly in-memory `io.BytesIO()` buffers (`send_file`); **no temporary export files written to disk**. XML C0 control chars stripped via `sanitize_export_text`. `MAX_EXPORT_TEXT_CHARS=500_000` enforced with HTTP `413` above limit.
- **DOCX:** A4 geometry (`210x297 mm`), 1.0" margins, Nirmala UI OpenXML `w:rFonts` (`w:cs`, `w:ascii`, `w:hAnsi`, `w:eastAsia`), `12.5pt` body / `13.5pt` heading (`w:sz` & `w:szCs` match), `keep_with_next`.
- **PDF:** Bundled `NotoSansTamil-Regular.ttf`, `pdf.fonttype = 42` TrueType embedding (`/FontFile2`), GSUB-aware `/ToUnicode` CMap repair (`_ensure_tamil_unicode_patch`), margin-aware wrapping, anti-orphan pagination, `fig.clear()` cleanup in `finally`, and `_pdf_export_lock` + `_pdf_style_flags_compat()` (`threading.local()` + lock protecting Matplotlib 3.10.x `StyleFlags` while preserving italic/bold bits).
- **Findings / Warnings:**
  - **WARNING — Serialized PDF rendering & Matplotlib compatibility:** `_pdf_export_lock` prevents concurrent PDF corruption (`4/4` concurrency tests passed on `b8f2246c`), meaning concurrent PDF exports serialize behind one lock; `d52d33a2` Kaggle `pdfplumber` verification is pending re-execution.
  - **WARNING — Client DOCX font availability:** Generated DOCX specifies `Nirmala UI`; systems lacking `Nirmala UI` rely on viewer fallback fonts for Tamil shaping.

### 5. Flask API Reliability, Security & Concurrency (`app/main.py`)
- **Routes & Validation:** Clean separation of `/health` (non-blocking liveness without loading PyTorch) and `/api/health` (readiness with `OCR_INIT_RETRY_COOLDOWN_SEC=5.0` cooldown); strict multipart extension & decoded content format checks + strict base64 validation (`binascii` + data-URI whitelist); diagnostic `/api/ocr/test_sample` disabled unless `debug`/`testing`/`ENABLE_DIAGNOSTIC_ROUTES=1`; retired `/api/predict` safely returns HTTP `503 LEGACY_MODEL_REMOVED`.
- **Security Headers (`_apply_no_store_cache_headers`):** Sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: same-origin`, `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`, `Pragma: no-cache`, `SESSION_COOKIE_HTTPONLY=True`, `SESSION_COOKIE_SAMESITE='Lax'`, and path-redacted error responses (`[internal-path]`). *(Note: supersedes earlier stale Dec 10 `antigravity_files/test_results/reliability_results.json` flags prior to `2dd11da`.)*
- **Findings / Warnings:**
  - **WARNING — Unauthenticated endpoints & `SECRET_KEY` configuration:** No built-in user authentication or rate limiting exists in Flask (intended behind a trusted reverse proxy or local Android binding); `SECRET_KEY` is unset unless supplied via environment variable (`SECRET_KEY` / `FLASK_SECRET_KEY`).
  - **WARNING — Concurrency serialization & preflight parallelism:** `/api/ocr/document` serializes on `_ocr_processing_lock` (~9–11s per 600 DPI scan on mobile CPU), so WSGI worker timeouts must be `>= 60s`; `/api/ocr/preflight` runs without `_ocr_processing_lock` (`~1–2s` per scan), so simultaneous large-image uploads share process RAM. Also an unused `app/static/uploads` folder is created at startup even though uploads are processed in memory.

### 6. Android Performance & Memory
- **Device & Live Resource Baseline:** Redmi Note 10 Lite, Android 12, **6 GB RAM** (`MemTotal: 5,714,600 kB`, `MemFree: 274,876 kB`, `MemAvailable: 1,668,184 kB`), `/storage/emulated/0` `105G` total / `10G` free (`91%` used).
- **Historical Measurements (`antigravity_files/test_results/performance_results.json`, 4× 600 DPI JPEGs `4960x7014`, `2.88–3.50 MB`):**
  - Pre-model RSS / HWM: `265.31 MB` / `265.36 MB`
  - Model init (`0.498s`): RSS `288.20 MB` / HWM `304.53 MB` (`+22.89 MB` RSS)
  - Preflight latency: `1.028s – 2.044s`
  - Document OCR latency: `8.661s – 10.835s` (15–19 lines, 70–97 words)
  - Export latency: TXT `0.002–0.003s`, DOCX `0.103–0.119s`, PDF `3.099s` (first cold call) / `1.109–1.360s` (subsequent calls)
  - Memory stability across 4 sequential full-page requests: final RSS `366.91 MB`, peak HWM `470.30 MB` (bounded by `release_system_memory()` calling `gc.collect()` and `libc.malloc_trim(0)`).
- **Explicitly Unmeasured (`NOT TESTED` / `NOT MEASURED`):** Multi-worker Gunicorn concurrent peak RSS stress test, extended thermal throttling under sustained Android background load, and >100-page PDF export soak latency were not run on the phone to avoid memory/storage exhaustion.

---

## I. Audit Findings & Production-Readiness Scorecard

### Detailed Warning Register
1. **Kaggle Verification Pending on Final Commit (`WARNING` / `NOT TESTED` on `d52d33a2`)**
   - *Component:* Test Infrastructure / Release Verification
   - *Evidence:* `b8f2246c` ran on Kaggle (`176 passed, 3 failed`), followed by `d52d33a2` (`tests/test_render_ocr_production.py` fix only). `d52d33a2` is pushed to `origin/main` and passed Android tests (`10/10` with `pdfplumber` stub), but has not yet executed on Kaggle CPU.
   - *Impact:* Full unstubbed verification of `test_render_ocr_production.py` alongside `test_pdf_unicode_rendering.py` / `test_crnn_dataset.py` on Linux x86_64 is unconfirmed for `d52d33a2`.
   - *Action:* Run the updated `antigravity_files/notebooks/phase8_verification.ipynb` in Kaggle CPU (`Internet=On`, `GPU=None`).
2. **Git LFS Deployment Requirement (`WARNING`)**
   - *Component:* Deployment / Asset Hydration
   - *Evidence:* `.pt` models are tracked via Git LFS (`*.pt filter=lfs`); Kaggle's default Ubuntu image lacked `git-lfs` CLI and required GitHub LFS Batch API fallback.
   - *Impact:* A naive `git clone` in a host or PaaS buildpack without `git-lfs` leaves 130-byte pointer files and causes `/api/health` (`503`) failures.
   - *Action:* Ensure `git-lfs` (`git lfs pull`) and SHA-256 verification run in any deployment build/startup pipeline.
3. **Handwriting Accuracy & Skew / Column Sensitivity (`WARNING`)**
   - *Component:* OCR & Page/Word Segmentation
   - *Evidence:* Private local benchmark: `4.00%` Norm CER, `24.84%` Norm WER, `3` splits / `5` merges, `0.7455` Punctuation F1; greedy decoding without beam-search/LM; no explicit de-skewing.
   - *Impact:* Manual user review/editing in UI remains required for noisy, skewed, or out-of-vocabulary handwriting.
   - *Action:* Keep UI review workflow and uncalibrated confidence disclaimer prominent; treat as human-in-the-loop OCR.
4. **Sequential CPU Inference Lock & Concurrency Bottlenecks (`WARNING`)**
   - *Component:* Flask API / Concurrency / Performance
   - *Evidence:* `_ocr_processing_lock` in `app/main.py` (`~8.7s–10.8s` per 600 DPI page); `_pdf_export_lock` in `app/unicode_converter.py`.
   - *Impact:* Multi-user bursts queue sequentially; Gunicorn worker timeouts `< 30s` risk 502 timeouts if multiple requests queue.
   - *Action:* Deploy behind a single/low-worker reverse proxy with `>= 60s–120s` upstream timeout, rate limiting, and `SECRET_KEY` configured if hosted beyond localhost.
5. **Android Storage & Dependency Constraints (`WARNING`)**
   - *Component:* Android Runtime / Storage
   - *Evidence:* `/storage/emulated/0` has `~10 GB` free (`91%` used); Termux lacks `pdfplumber` and `sympy`.
   - *Impact:* Phone should serve inference/runtime only (no training, heavy caching, or dataset storage).
   - *Action:* Maintain clean workspace and avoid installing heavyweight desktop verification deps on Android.

### 12-Category Production-Readiness Scorecard

| # | Category | Rating | Summary Evidence |
|---|---|---|---|
| 1 | Full-page OCR | **PASS** (with **WARNING** on greedy WER) | M1 `TamilCRNN` + Phase 8 refusion verified (`4.00%` CER / `24.84%` WER local benchmark); human review needed for unconstrained handwriting. |
| 2 | Image preprocessing | **PASS** | Header/bomb guards, `Image.draft()` 600 DPI downsampling, EXIF transpose, RGBA compositing, LANCZOS resize verified. |
| 3 | Page and word segmentation | **PASS** (with **WARNING** on skew/columns) | Boundary F1 `0.9833` (`3` splits / `5` merges) on private benchmark; horizontal single-column assumption. |
| 4 | Tamil Unicode correctness | **PASS** | End-to-end NFC normalization, 73-class vocab locked (`421a8911...`), evidence-gated duplicate-virama suppression (`P0`). |
| 5 | DOCX export | **PASS** | Verified in-memory `.docx` XML (`12.5pt` body, `w:szCs`, `Nirmala UI`, A4 layout); client requires Tamil-capable font for rendering. |
| 6 | PDF export | **PASS** (pending `d52d33a2` Kaggle rerun) | Verified on `b8f2246c` Matplotlib 3.10.0 (`10/10` alignment, `10/10` Unicode, `4/4` concurrency); Matplotlib 3.10 `StyleFlags` compat + ToUnicode CMap patch verified. |
| 7 | Flask API | **PASS** | Request validation (`400`/`413`/`415`/`503`), security headers, no-store cache headers, sanitized errors, non-blocking `/health`. |
| 8 | Concurrency | **PASS** (with **WARNING** on queue latency) | Thread-safe `_ocr_init_lock`, `_ocr_processing_lock`, `_pdf_export_lock`, `threading.local()` StyleFlags guard; bursts serialize on CPU. |
| 9 | Android compatibility | **PASS** | Verified on Redmi Note 10 Lite (Android 12, 6 GB RAM): `139 passed, 3 skipped, 0 failed` (`47.42s`); `pdfplumber`/`sympy` intentionally absent. |
| 10 | Memory management | **PASS** (stress soak **NOT TESTED**) | `release_system_memory()` (`gc.collect()` + `malloc_trim(0)`) keeps 4-page 600 DPI RSS `288 -> 367 MB` (HWM `470.3 MB`). |
| 11 | Git and asset integrity | **PASS** | `main` & `origin/main` matched at `d52d33a2`; exact 8 authorized files vs `bc9b1796`; all 4 asset SHA-256 checksums matched (`git-lfs` needed on deploy). |
| 12 | Test coverage | **WARNING** (`d52d33a2` Kaggle run pending) | `139 passed, 3 skipped` on Android + `10 passed` on stubbed `test_render_ocr_production.py`; final unstubbed Kaggle `pytest -v tests` run on `d52d33a2` pending execution. |

---

## J. Final Release Verdict

**Verdict: `VERIFIED WITH LIMITATIONS`**

**Evidence-Based Justification:**
1. Source & release integrity for `main` (`d52d33a2fb063847b1f87d170fda7c3b78485532`) on both local and remote `origin/main` is **100% verified** (`8` authorized files vs `bc9b1796`, only `tests/test_render_ocr_production.py` in follow-up `d52d33a2` vs `b8f2246c`), and all 4 locked production assets match their exact SHA-256 hashes as real binary/JSON files.
2. The OCR engine, preprocessing, segmentation, Tamil Unicode normalization, DOCX export, security hardening, and Android execution pass every executable Android check (`139 passed, 3 skipped` + `10 passed` on stubbed `test_render_ocr_production.py`).
3. Two clear conditions prevent an unqualified `VERIFIED` stamp until closed:
   - **Required Verification Closure:** Execute the updated [phase8_verification.ipynb](file:///storage/emulated/0/Tamil-Handwritten-OCR-Workspace/antigravity_files/notebooks/phase8_verification.ipynb) on Kaggle CPU (`main` @ `d52d33a2`) to independently confirm all `183` collected tests (specifically the 3 updated `test_render_ocr_production.py` tests plus the 4 unstubbed PDF suites and `sympy`-dependent CTC backward test) pass with `0` failures and hydrated Git LFS binaries.
   - **Operational Deployment Controls:** Ensure production containers install/run `git lfs pull`, configure WSGI timeouts `>= 60s` for sequential `_ocr_processing_lock` OCR requests, and front the app with TLS/auth/rate-limiting if exposed beyond localhost.
