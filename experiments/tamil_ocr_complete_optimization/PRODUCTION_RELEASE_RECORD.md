# Production Release & Rollback Record (`experiment/tamil-ocr-complete-optimization` -> `main`)

- **Release Date:** `2026-12-04`
- **Repository:** `https://github.com/kamalakannan675/tamil-handwritten-unicode.git`
- **Production URL:** `https://tamil-handwritten-unicode.onrender.com`

---

## 1. Version & Checkpoint Provenance

| Artifact / Ref | Identifier / Hash | Size | Notes |
|---|---|---:|---|
| **Previous Production `main`** | `cfc04cb5ab5213e2a966a6a9b6f1672133c95288` | — | Protected pre-promotion rollback target |
| **Promoted Experiment Commit** | `876b575a68760b01abf2083abc9251ebab437f5c` | — | Verified on `experiment/tamil-ocr-complete-optimization` |
| **Original M1 Checkpoint *(Preserved)*** | `checkpoints/crnn/best_model.pt` (`CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`) | `17,421,557 B` | Retained untouched in Git LFS & repo |
| **Promoted Inference-Only M1** | `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`) | `17,425,083 B` | Bitwise parity (`0.0` logit diff vs `52.2 MB` candidate) |
| **Pre-Promotion Live Render Health** | `200` (`checkpoint_size_bytes: 17421557`, `timestamp: 2026-12-03T19:38:34.695554`) | — | Captured via HTTPS GET `/api/health` |
| **Pre-Promotion Full Test Suite** | `165` passed, `4` skipped (`tests/test_dataset.py` legacy HDF5), `0` failed | — | Executed directly on commit `876b575` |
| **Local Snapshot Backups** | `experiments/tamil_ocr_complete_optimization/backups/pre_promotion_render_snapshots/` | — | Copies of `sample_1..8/tamil_handwritten_ocr.txt` |

---

## 2. Promoted Production Configuration (`app/main.py` & `render.yaml`)

- **Model Checkpoint (`M1_CHECKPOINT_PATH`):** `checkpoints/crnn/best_model_finetuned_inference_only.pt`
- **Enhanced Segmentation (`ENABLE_ENHANCED_SEGMENTATION`):** `true`
- **C4 Enhanced Preprocessing (`ENABLE_ENHANCED_PREPROCESSING`):** `true`
- **Thread Bound (`TORCH_NUM_THREADS` / `OMP_NUM_THREADS` / `MKL_NUM_THREADS`):** `1`
- **Server:** `gunicorn app.main:app --config gunicorn.conf.py` (`workers=1, threads=2, timeout=120`, Python `3.10.12`)
- **Database / Uploads:** Zero destructive DB migration or upload wipe; `app/static/uploads` and existing data remain untouched.

---

## 3. Verified Rollback Procedure (Zero Data Loss)

1. **Instant Config-Only Rollback on Render (No Code Revert Needed):**
   Set Render environment variables to:
   - `M1_CHECKPOINT_PATH=checkpoints/crnn/best_model.pt`
   - `ENABLE_ENHANCED_SEGMENTATION=false`
   - `ENABLE_ENHANCED_PREPROCESSING=false`
   and redeploy / restart service.
2. **Full Git Rollback (Non-Destructive):**
   - `git checkout main && git revert --no-edit HEAD && git push origin main` (restores `cfc04cb5ab5213e2a966a6a9b6f1672133c95288` semantics without rewriting Git history).
   - Restore local snapshots from `experiments/tamil_ocr_complete_optimization/backups/pre_promotion_render_snapshots/` if reverting locally.
