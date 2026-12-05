# Phase 2: Cloud-GPU Fine-Tuning, M1 Accuracy Improvement & Full-Page Tamil OCR Optimization

- **Experiment Branch:** `experiment/m1-cloud-finetuning-phase2`
- **Production Branch (`main`):** `cfc04cb5ab5213e2a966a6a9b6f1672133c95288` (untouched)
- **Prior Experiment Base (`experiment/m1-accuracy-optimization`):** `abc4bcd96966ee4f627436885ae55e6faa11e335`
- **Locked Production Checkpoint:** `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, verified unchanged)
- **Active Dataset Archive:** `datasets/raw/tamil_word_dataset.zip` (`5,121,780,332 bytes`, SHA-256: `F40CD5286F65A0DC70687...` -> `F40CD5286F65A0DC5E8726D9EA06D9F27C577A3C71F21FBCDA2CE277EF2AA269`, verified unchanged)

---

## Summary of Phase 2 Accomplishments

1. **Critical DataLoader RAM & Handle Fix (`src/data/dataset.py`):**
   - Replaced in-memory `io.BytesIO(self._main_zip.read(nested_name))` buffering (`~3.75 GB` nested `train.zip` hazard on a `3.83 GB` RAM machine) with disk-backed 4 MB chunk streaming (`_ensure_disk_cached_nested_zip`), PID-isolated worker ZIP handles, explicit `close()`/`__enter__`/`__exit__`, and `with Image.open(...)`.
   - Verified Peak RSS remains `212.86 MB` (`val`) / `223.83 MB` (`train` DataLoader batch) when streaming from `datasets/raw/tamil_word_dataset.zip`, and `RUN_SLOW_ZIP_TEST=1 pytest tests/test_crnn_dataset.py -v` passes **`7 / 7`**.
2. **Unicode 41 Non-NFC Label Audit & Dataset Normalization (`metrics/unicode_label_audit.json`):**
   - Audited all `13,294` raw entries in `vocab.txt`: `41` strings use decomposed Tamil sequences (forming `4` collision groups such as `கோடை` `U+0BC7 U+0BBE` vs `கோடை` `U+0BCB`, yielding `13,290` unique NFC words).
   - Verified `all_encode_identically_after_nfc: true` (`0` silent character drops) and enabled `normalize_unicode: bool = True` NFC normalization in `TamilWordDataset`.
3. **Controlled Full-Page Segmentation Improvements (`src/ocr/page_segmentation.py`, `src/ocr/full_page_ocr.py`):**
   - Added opt-in (`enhanced_segmentation: bool = False`, env `ENABLE_ENHANCED_SEGMENTATION`) Phase 2 segmentation combining `filter_thick_horizontal_rules`, `filter_spurious_line_bounds`, and tall-line adaptive word gap calibration (`0.25 * line_h`, boosted to `0.30 * line_h` when `line_h >= 120`).
   - **Population A (`5` authentic handheld docs, `18` lines, `57` words, `450` chars):**
     - **Full-Page CER:** **`16.85%` -> `12.53%`** (`-4.32 pp` / `-25.6%` relative)
     - **Full-Page WER:** **`78.95%` -> `52.63%`** (`-26.32 pp` / `-33.3%` relative)
     - **Word Detection F1:** **`79.39%` -> `92.44%`** (`+13.05 pp`)
     - **False Lines:** **`3` -> `1`** (`Missed Lines: 0 -> 0`; `U17_SMP_002` reached **`0.00% CER / 0.00% WER`** exact document match!)
   - **Population B (`6` complete docs incl. `U17_SMP_009`):** Full-Page CER **`16.15%` -> `12.31%`**, Full-Page WER **`73.85%` -> `50.77%`**.
   - Production default remains `enhanced_segmentation=False` so frozen `tests/test_render_ocr_production.py` snapshots pass without regression.
4. **Cloud GPU Fine-Tuning Status:**
   - **Blocked locally** due to CPU-only environment (`torch 2.14.0+cpu`, `CUDA: False`, zero cloud GPU CLI/API credentials). Training plan, configs, and RAM-safe dataset loader are ready for GPU execution.

---

## Directory Structure

- `checkpoints/m1_baseline_immutable_copy.pt` (gitignored immutable backup, SHA-256 matches `best_model.pt`)
- `metrics/` — JSON outputs (`unicode_label_audit.json`, `segmentation_geometry_analysis.json`, `segmentation_ablation_results.json`, `segmentation_gap_sweep.json`, `full_page_phase2_comparison.json`, `cpu_benchmark_phase2.json`)
- `scripts/` — Reproducible Python audit, geometry diagnostic, ablation sweep, and CPU benchmark scripts
- `tests/` — Phase 2 unit tests (`test_phase2_improvements.py`)
- `visualizations/` — Annotated bounding-box comparison PNGs (gitignored)
