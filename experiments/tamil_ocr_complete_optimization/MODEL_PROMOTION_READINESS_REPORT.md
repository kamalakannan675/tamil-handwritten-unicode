# Production Model Promotion Readiness Report (Phase 9 Assessment)

- **Target Candidate:** `experiments/tamil_ocr_complete_optimization/checkpoints/finetuned_candidate/best_model_finetuned_inference_only.pt` (`17,425,083` bytes, SHA-256 `04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`)
- **Protected Baseline:** `checkpoints/crnn/best_model.pt` (`17,421,557` bytes, SHA-256 `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`, untouched on `main`)
- **Final Classification:** **`CONDITIONALLY READY`** *(Better overall accuracy and word-level Unicode validity, with two clearly documented out-of-domain full-page regressions requiring explicit human acceptance before promoting to `main`.)*

---

## Evaluation Against All 12 Promotion Criteria (Phase 9 Checklist)

| # | Promotion Criterion | Observed Result | Status |
|---:|---|---|---|
| `1` | Inference-only checkpoint exported (`<= ~18 MB`, no training state) | `17,425,083` bytes (`-34.8 MB`); `optimizer`/`scheduler`/`scaler` removed | **PASS** |
| `2` | Output/logit parity with full candidate verified | `max_logit_abs_diff = 0.0`; `val 500/500`, `test 500/500`, `Pop B 6/6` exact | **PASS** |
| `3` | Held-out test CER & WER improved vs original M1 | Full `test (16,184)`: CER `1.0842% -> 1.0275%` (`-0.0567 pp`), WER `7.8164% -> 7.4889%` (`-0.3275 pp`) | **PASS** |
| `4` | Validation CER & WER improved cleanly & discrepancy resolved | Full `val (11,598)`: CER `0.9609% -> 0.9150%`, WER `7.1305% -> 6.9322%`; `0.9141%` vs `0.9150%` traced to FP16 raw vs FP32+`repair_geminate_virama` | **PASS** |
| `5` | Full-page CER & WER improved on Population A & B vs baseline | Pop A CER `11.45% -> 10.15%` (`16.85%` vs prod), Pop B `11.35% -> 10.19%` (`16.15%` vs prod) | **PASS** |
| `6` | Invalid Tamil Unicode output does not increase materially | Isolated `val`/`test` improved (`47->30`, `84->64`), **BUT Full-Page Pop A (`1->4`) & Pop B (`1->5`) increased (`அில்`, `பொிளத`, `எெல்வானை`, `எெயல்`, `உலாு`)** | **CONDITIONAL / FAIL** |
| `7` | No justified regression without explanation (`U17_SMP_009`) | Explained at CTC frame level (`தருக்குறள்` missing `ி` on `24px` web crop); Pop B Exact Lines `6/21 -> 5/21` (Base `3->2`) | **DOCUMENTED** |
| `8` | Inference latency competitive with original M1 under fair CPU | Fair `t=1`: `78.74` vs `85.02 ms/word`; `t=2`: `62.58` vs `67.43 ms/word` (`~0` overhead; identical architecture) | **PASS** |
| `9` | Memory usage safe for deployment (`512 MB` budget) | Isolated single-model Peak RSS `266.86 MB` (`t=1`), `269.82 MB` (`t=2`) vs `266.23 MB` original | **PASS** |
| `10` | All automated regression tests pass | Verified across `test_complete_optimization_suite.py`, `test_render_ocr_production.py`, `test_crnn_dataset.py`, and full suite (`0` failures) | **PASS** |
| `11` | Production baseline (`main` & `best_model.pt`) untouched & recoverable | Verified `main` untouched & `best_model.pt` SHA-256 unchanged (`CB7147...`) | **PASS** |
| `12` | Documentation, benchmark artifacts & release metadata complete | All Phase 10 reports, JSON traces, and SHA manifests complete on `experiment/tamil-ocr-complete-optimization` | **PASS** |

---

## Promotion Decision & Required Next Human Acceptance Gates

- **Why Not Unconditionally `READY FOR PROMOTION`:** Criterion `#6` fails on the `11`-page full-page corpus (`Pop A` anomalies `1 -> 4`, `Pop B` anomalies `1 -> 5`) alongside the `U17_SMP_009 L2` exact-line drop (`6 -> 5` / `3 -> 2`). Lexicon-free FSM CTC post-filtering was tested and rejected because it degraded full-page CER (`10.19% -> 10.77%`).
- **Why `CONDITIONALLY READY` (Not `NOT READY`):** Across `27,782` word-dataset samples and all `4` full-page configurations, Fine-Tuned M1 reduces overall CER, WER, and word-level Unicode anomalies (`84 -> 64`) with zero architecture change, identical `17.4 MB` inference footprint, and `~267 MB` isolated Peak RSS.
- **Conditions Required Before Human Promotion to `main`:**
  1. Project owner explicitly accepts the out-of-domain handwritten ligature vowel-mark trade-off (`Pop A: 1->4`, `Pop B: 1->5` anomalies) and `U17_SMP_009 L2` exact-line trade-off in exchange for `-0.0567 pp` held-out test CER and `-1.30 pp` Pop A CER.
  2. Enable `ENABLE_ENHANCED_SEGMENTATION=true` alongside promotion (without enhanced segmentation, Baseline Seg still leaves `15.55%` CER and `3` false lines) and update frozen Render E2E snapshots (`tests/test_render_ocr_production.py`) via a dedicated release PR.
