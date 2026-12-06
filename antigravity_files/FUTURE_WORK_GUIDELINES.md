# Future Antigravity Work Guidelines

**Mandatory Operating Protocol for All Future Antigravity Sessions**

---

## 1. Mandatory Pre-Task Reading Checklist

**Before starting ANY future task in this repository, read:**

1. `antigravity_files/README.md`
2. `antigravity_files/PROJECT_STATUS.md`
3. `antigravity_files/PRODUCTION_MODEL_LOCK.md`
4. `antigravity_files/PRODUCTION_PROTECTION_RULES.md`
5. Relevant files inside `antigravity_files/prompts/`, `antigravity_files/plans/`, and `antigravity_files/reports/`.
6. Inspect the actual current source files in `app/`, `src/`, and `tests/` before making any claims or assumptions.

---

## 2. Production Model Rules

- **M1 is the final production model** (`TamilCRNN` in `src/models/crnn.py`, active runtime checkpoint `checkpoints/crnn/best_model_finetuned_inference_only.pt`, base Epoch-21 checkpoint `checkpoints/crnn/best_model.pt`).
- **Never** replace, overwrite, fine-tune, or retrain M1 without explicit user authorization.
- **Never** modify `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`04A582030B804BE8A2E1FCA3E9611195689A72B70C7325AEA29E4F08F5CFA392`) or `checkpoints/crnn/best_model.pt` (`CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`).
- **Never** restore removed legacy `model/`, `app/inference.py`, `uTHCDNet`, or `isolated_files/`.
- Always preserve existing production API endpoints (`/`, `/health`, `/api/health`, `/api/ocr/preflight`, `/api/ocr/document`, retired `503` `/api/predict`, `/api/export/*`) and OCR behavior.

---

## 3. File Management Rules

- Store **all** future Antigravity prompts, task plans, working notes, audits, verification reports, and logs inside `antigravity_files/`.
- Save new task prompts under `antigravity_files/prompts/`.
- Save new audit/verification reports under `antigravity_files/reports/`.
- Keep active production source files in their canonical application directories (`app/`, `src/`, `checkpoints/crnn/`).
- **Do NOT** create new temporary scripts, reports, or prompt `.txt`/`.md` files in the project root.
- **Never** delete existing files without verifying both production imports and test dependencies first.

---

## 4. Git & Deployment Rules

- Always inspect `git status` and `git branch` before modifying files.
- Preserve existing commit history on `main`.
- **Never** rewrite Git history (`git reset --hard`, `git rebase` on pushed commits) or force-push (`git push --force`).
- **Never** commit secrets (`.env`, tokens, credentials) or unignored multi-gigabyte raw datasets/binaries outside Git LFS policy.
- **Never** push cleanup or experimental changes automatically unless explicitly authorized by the user.
- Do **not** trigger Render deployments unless explicitly asked.

---

## 5. Verification Standards

- Only report a test or check as passing if it was executed after the final change and observed to pass completely.
- Always re-verify M1 checkpoint SHA-256 hashes after any checkpoint-adjacent or Git LFS operation.
- Confirm that zero production imports or tests reference `antigravity_files/` or removed `isolated_files/` / `model/`.
