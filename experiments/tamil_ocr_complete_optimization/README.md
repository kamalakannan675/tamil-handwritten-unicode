# Complete Tamil Handwritten Unicode OCR Optimization (`experiment/tamil-ocr-complete-optimization`)

- **Continuation Branch:** `experiment/tamil-ocr-complete-optimization` (branched cleanly from `experiment/m1-cloud-finetuning-phase2` `a07d5c352f30a04179320346e3a8355e1d1d2c65`)
- **Production Branch (`main`):** Untouched at `cfc04cb5ab5213e2a966a6a9b6f1672133c95288`
- **Locked Production Checkpoint:** `checkpoints/crnn/best_model.pt` (`17,421,557 bytes`, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, verified unchanged)
- **Active Dataset Archive:** `datasets/raw/tamil_word_dataset.zip` (`5,121,780,332 bytes`, SHA-256: `F40CD5286F65A0DC5E8726D9EA06D9F27C577A3C71F21FBCDA2CE277EF2AA269`, verified unchanged)

---

## Key Verified Improvements in This Phase

1. **Further Full-Page Segmentation Optimization (`src/ocr/page_segmentation.py::reattach_adjacent_ascender_bands`):**
   - Eliminated the remaining Phase 2 false line (`U17_SMP_005` detached 1px ascender strip) without absorbing genuine short numeral lines separated by >=3px (`U17_SMP_001` `'௮ ௭'`).
   - **Population A (`5` docs, `18` GT lines, `57` GT words, unchanged M1 weights):**
     - Line Precision / Recall / **Line F1**: `0.8571 -> 1.0000` / `1.0000 -> 1.0000` / **`92.31% -> 100.00%`** (`False Lines: 3 -> 0`, `Missed Lines: 0 -> 0`)
     - Word Precision / Recall / **Word F1**: `74.32% -> 91.67%` / `96.49% -> 96.49%` / **`83.97% -> 94.02%`** (`Word Splits: 12 -> 3`, `Word Merges: 0 -> 0`)
     - **Full-Page CER:** `16.85% -> 11.45%` (`-5.40 pp` / `-32.0%` relative)
     - **Full-Page WER:** `78.95% -> 49.12%` (`-29.83 pp` / `-37.8%` relative)
     - **Exact Line / Doc Match:** `2 -> 5` / `0 -> 1` (`U17_SMP_002`: `0.00% CER`, `0.00% WER`)
     - **Warm Average Document Latency:** `1,707.6 ms -> 1,036.3 ms`
   - **Population B (`6` docs):** Line F1 `93.33% -> 100.00%`, Word F1 `84.35% -> 93.23%`, Full-Page CER `16.15% -> 11.35%`, Full-Page WER `73.85% -> 47.69%`, Warm Average Latency `940.9 ms`.
2. **Resumable Cloud GPU Fine-Tuning Pipeline (`experiments/m1_accuracy_optimization/scripts/finetune_m1.py`):**
   - Added `--resume`, per-epoch `last_checkpoint.pt` + `final_checkpoint.pt` + `best_model_finetuned.pt` saving (`scheduler_state_dict`, `scaler_state_dict`, `optimizer_state_dict`), progressive `training_log.csv`, `environment_metadata.json`, `checkpoint_hashes.json`, explicit `normalize_unicode=True`, and `try/finally` dataset handle cleanup.
   - Verified 1 synthetic AdamW + `ReduceLROnPlateau` training step (`--dry_run`: `loss=7.2886`, SHA-256 unchanged).
3. **Dataset Streaming & Unicode Roundtrip Audit (`metrics/dataloader_unicode_audit.json`):**
   - Verified `103,518` total dataset records (`75,736` train / `11,598` val / `16,184` test), `13,294` raw vocab -> `13,290` unique NFC words (`41` non-NFC entries), and **`0` NFC character roundtrip mismatches** across all `13,290` words (`260.29 MB` Peak RSS streaming `val` + `test` ZIPs).
4. **Configurable CPU Thread Resource Setting (`app/main.py`):**
   - Added configurable `TORCH_NUM_THREADS` env override (`default = 1` for Render Free Tier safety; `2` threads measured optimal locally at `50.65 ms/word` vs `77.43 ms` at `1` thread).

---

## Primary Report & Artifacts

- Consolidated Final Report: [FINAL_ENGINEERING_REPORT.md](./FINAL_ENGINEERING_REPORT.md)
- API & Web Journey Validation: [API_AND_WEBSITE_VALIDATION.md](./API_AND_WEBSITE_VALIDATION.md)
- Metrics JSONs: `metrics/dataloader_unicode_audit.json`, `metrics/complete_segmentation_and_ocr_metrics.json`, `metrics/final_verification_metrics.json`
- Integration & Regression Suite: `tests/test_complete_optimization_suite.py`
