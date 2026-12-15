# Performance & Android Stability Audit — Phase 5

- **Test Environment:** Android 12 ARM64 (`Redmi Note 10 Lite`, `5,580 MB` total RAM, `1,484 MB` available RAM before test, `7.5 GB` free `/storage/emulated/0`)
- **Settings:** `TORCH_NUM_THREADS=1`, CPU-only `torch.inference_mode()`
- **Raw Metrics:** `antigravity_files/test_results/performance_results.json`

---

## Measured Android Timings & Memory Profile (4 Sequential 600 DPI JPEG Pages)

- **Baseline Process RSS / HWM (before M1 model load):** `265.31 MB` RSS / `265.36 MB` HWM
- **M1 Model Initialization (`GET /api/health`):** **`0.498 s`** -> `288.20 MB` RSS (`+22.89 MB`), `304.53 MB` HWM

| Page | Raw Input (`4960 x 7014`, 34.8 MP) | JPEG Draft (`1/2`) -> Prepared | Pre-Flight | Full OCR | Lines / Words | TXT Export | DOCX Export | PDF Export | End RSS | Peak HWM |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sample 1 | `3,042,807 B` | `2480x3507` -> `1556x2200` | `2.044s` | `9.460s` | `15` / `72` | `0.003s` | `0.119s` | `3.099s` *(cold font patch)* | `359.93 MB` | `417.18 MB` |
| Sample 2 | `2,988,317 B` | `2480x3507` -> `1556x2200` | `1.028s` | `8.743s` | `15` / `74` | `0.002s` | `0.103s` | `1.173s` | `365.22 MB` | `463.91 MB` |
| Sample 3 | `2,876,510 B` | `2480x3507` -> `1556x2200` | `1.072s` | `8.661s` | `16` / `70` | `0.003s` | `0.105s` | `1.109s` | `365.23 MB` | `469.03 MB` |
| Sample 4 | `3,496,437 B` | `2480x3507` -> `1556x2200` | `1.142s` | `10.835s` | `19` / `97` | `0.003s` | `0.115s` | `1.360s` | `366.91 MB` | `470.30 MB` |

---

## Analysis & Findings

1. **No Unbounded Memory Growth Across Sequential Uploads:**
   - Resident RSS plateaued around `360–367 MB` across Samples 1 through 4 (`+6.98 MB` net delta from Sample 1 to Sample 4) due to explicit `pil_img.close()`, `trimmed_crop.close()`, tensor deletion, and `gc.collect()` + `malloc_trim(0)`.
   - Overall peak `VmHWM` remained `470.30 MB`, well within the Android 6 GB RAM envelope and Render 512 MB limit.
2. **600 DPI JPEG DCT Downsampling Verified Effective:**
   - Decoder-level `Image.draft()` (`1/2`) reduced decoded pixels 4x (`34,789,440 px` -> `8,697,360 px`) prior to pixel allocation, followed by `LANCZOS` scaling to `1556x2200` (`3.42 MP`).
3. **Minor Maintainability / Resource Observation (`app/unicode_converter.py` PDF Font Initialization):**
   - First-page PDF export took `3.099s` (parsing `NotoSansTamil-Regular.ttf` GSUB tables once via `fontTools.ttLib.TTFont`), dropping to `1.109–1.360s` thereafter; closing `TTFont(font_path)` explicitly after building `_tamil_glyph_to_unicode` is good cleanup hygiene (`tt.close()`).
4. **No Temporary File Sprawl on Disk:**
   - Upload preflight, OCR decoding, and TXT/DOCX/PDF exports operate in bounded in-memory `io.BytesIO` buffers without writing orphan temp files to `app/static/uploads/` or `outputs/exports/`.
