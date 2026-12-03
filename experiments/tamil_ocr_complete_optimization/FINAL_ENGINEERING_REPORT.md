# Final Consolidated Engineering Report: Tamil Handwritten OCR Optimization & Promotion Readiness Review

- **Experiment Branch:** `experiment/tamil-ocr-complete-optimization`
- **Production Branch (`main`):** `cfc04cb5ab5213e2a966a6a9b6f1672133c95288` *(untouched)*
- **Production M1 Checkpoint (Immutable):** `checkpoints/crnn/best_model.pt` (`17,421,557` bytes, SHA-256: `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`)
- **Primary Dataset Archive:** `datasets/raw/tamil_word_dataset.zip` (`5,121,780,332` bytes, SHA-256: `F40CD5286F65A0DC5E8726D9EA06D9F27C577A3C71F21FBCDA2CE277EF2AA269`)
- **Final Promotion Verdict:** **`CONDITIONALLY READY`** *(See `MODEL_PROMOTION_READINESS_REPORT.md`: passes 10/12 readiness criteria strictly, documents the out-of-domain full-page Unicode anomaly increase & `U17_SMP_009` exact-line regression at CTC emission level, exports a bitwise-identical `17.43 MB` inference-only checkpoint, and requires explicit human acceptance + `ENABLE_ENHANCED_SEGMENTATION=true` before merging to `main`.)*

---

## 1. Completed Engineering Work & Artifacts Delivered

1. **Unicode Anomaly & `U17_SMP_009` Regression Root-Cause Investigation (`UNICODE_ANOMALY_INVESTIGATION.md`, `UNICODE_VALIDATION_REPORT.md`):**
   - Traced all `5` full-page anomalies (`அில்`, `பொிளத`, `எெல்வானை`, `எெயல்`, `உலாு`) and `U17_SMP_009 L2` (`திருக்குறள் -> தருக்குறள்`) stage-by-stage (`metrics/unicode_anomaly_deep_trace.json`, `visualizations/anomaly_crops/*.png`).
   - Confirmed all `5` anomalies and the exact-line drop occur inside out-of-domain CRNN CTC emission frames (`raw_before_nfc == after_ctc_greedy_decode == after_repair_geminate_virama == after_nfc`), not in segmentation clipping or NFC conversion.
   - Benchmarked lexicon-free orthographic FSM CTC beam search (`10.19% -> 10.77%` CER regression on Population B) and rejected unsafe heuristic post-editing per project accuracy rules.
2. **Inference-Only Checkpoint Export & Bitwise Parity Verification (`metrics/checkpoint_parity_verification.json`):**
   - Exported `experiments/tamil_ocr_complete_optimization/checkpoints/finetuned_candidate/best_model_finetuned_inference_only.pt` (`17,425,083` bytes, SHA-256: `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`, vocab SHA-256 `FFCB81E578E9AEC59C53FD42D5418B8E29D2D36246C130CFCFA3E39EA5DA4005`), stripping `34,830,753` bytes of optimizer/scheduler/scaler states from `best_model_finetuned.pt` (`52,255,836` bytes).
   - Verified **`max_logit_abs_diff = 0.0`**, **`val` `500/500` exact parity**, **`test` `500/500` exact parity**, and **`6/6` full-page Pop B parity**.
3. **Word-Level Discrepancy Resolution & Fair Benchmarks (`WORD_LEVEL_BENCHMARK_REPORT.md`, `metrics/fair_cpu_and_word500_benchmark.json`):**
   - **Kaggle Full `val` (`11,598`) & `test` (`16,184`):** Held-out test improved across all metrics: CER `1.0842% -> 1.0275%` (`-0.0567 pp`), WER `7.8164% -> 7.4889%`, Exact `92.1836% -> 92.5111%`, Unicode anomalies `84 -> 64`.
   - **Validation CER Discrepancy (`0.9141%` vs. `0.9150%`) Resolved:** Epoch 6 in `training_log.csv` (`0.9141%`, `10,795/11,598`) ran under FP16 `autocast` raw `ctc_greedy_decode`, whereas `validation_metrics.json` (`0.9150%`, `10,794/11,598`) ran in FP32 with `repair_geminate_virama + NFC` (`1`-word difference confirmed empirically by `test_500` `repair_changed_count = 1`).
4. **4-Configuration Full-Page Matrix & Isolated CPU Resource Benchmarks (`FULL_PAGE_BENCHMARK_REPORT.md`, `LATENCY_AND_RESOURCE_REPORT.md`, `metrics/four_config_and_isolated_rss.json`):**
   - Pop A (`5` docs): `16.85%` (Orig+Base) -> `11.45%` (Orig+Enh) -> `15.55%` (Fine+Base) -> **`10.15%`** (Fine+Enh); anomalies `1 -> 1 -> 3 -> 4`.
   - Pop B (`6` docs): `16.15%` -> `11.35%` -> `15.00%` -> **`10.19%`**; exact lines `3 -> 6 -> 2 -> 5`; anomalies `1 -> 1 -> 4 -> 5`.
   - Fair CPU inference (`U17_SMP_003`, `t=1` Render default): `78.74 ms/word` (`1,766.50 ms` total median) vs `85.02 ms/word` (`1,905.98 ms` original); `t=2`: `62.58` vs `67.43 ms/word`.
   - Isolated Single-Model Peak RSS: **`266.86 MB`** (`t=1`) / **`269.82 MB`** (`t=2`) vs **`266.23 MB`** Original M1 (`<= 512 MB` budget). Explained Kaggle `test_full` GPU `14.593 -> 2.348 ms` as cold remote `/kaggle/input` FUSE I/O vs warm OS cache.
5. **Regression Testing (`REGRESSION_TEST_REPORT.md`):** **`163` unique passing tests, `4` optional HDF5 skips, `0` failures** across all suites.

---

## 2. Sub-Reports & Artifact Index (`experiments/tamil_ocr_complete_optimization/`)

- [UNICODE_ANOMALY_INVESTIGATION.md](./UNICODE_ANOMALY_INVESTIGATION.md)
- [UNICODE_VALIDATION_REPORT.md](./UNICODE_VALIDATION_REPORT.md)
- [MODEL_COMPARISON.md](./MODEL_COMPARISON.md)
- [WORD_LEVEL_BENCHMARK_REPORT.md](./WORD_LEVEL_BENCHMARK_REPORT.md)
- [FULL_PAGE_BENCHMARK_REPORT.md](./FULL_PAGE_BENCHMARK_REPORT.md)
- [LATENCY_AND_RESOURCE_REPORT.md](./LATENCY_AND_RESOURCE_REPORT.md)
- [REGRESSION_TEST_REPORT.md](./REGRESSION_TEST_REPORT.md)
- [MODEL_PROMOTION_READINESS_REPORT.md](./MODEL_PROMOTION_READINESS_REPORT.md)
- [API_AND_WEBSITE_VALIDATION.md](./API_AND_WEBSITE_VALIDATION.md)
- [GPU_ENVIRONMENT_REPORT.md](./GPU_ENVIRONMENT_REPORT.md)
- [TRAINING_RESULTS.md](./TRAINING_RESULTS.md)
- [WORD_RECOGNITION_EVALUATION.md](./WORD_RECOGNITION_EVALUATION.md)
- [FULL_PAGE_OCR_EVALUATION.md](./FULL_PAGE_OCR_EVALUATION.md)
