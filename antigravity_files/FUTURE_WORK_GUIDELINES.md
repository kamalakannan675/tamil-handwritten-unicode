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
6. Inspect the actual current source files in `app/`, `src/`, `model/`, and `tests/` before making any claims or assumptions.

---

## 2. Production Model Rules

- **M1 is the final production model** (`TamilCRNN` in `src/models/crnn.py`, checkpoint `checkpoints/crnn/best_model.pt`).
- **Never** replace, overwrite, fine-tune, or retrain M1 without explicit user authorization.
- **Never** modify `checkpoints/crnn/best_model.pt` (SHA-256 must remain `CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`).
- **Never** move or alter `datasets/raw/tamil_word_dataset.zip` (the verified original M1 training dataset).
- **Never** introduce experimental models, decoders, or rescorers from `isolated_files/` into production APIs.
- Always preserve existing production API endpoints (`/`, `/health`, `/api/health`, `/api/ocr/preflight`, `/api/ocr/document`, `/api/predict`, `/api/export/*`) and OCR behavior.

---

## 3. File Management Rules

- Store **all** future Antigravity prompts, task plans, working notes, audits, verification reports, and logs inside `antigravity_files/`.
- Save new task prompts under `antigravity_files/prompts/`.
- Save new audit/verification reports under `antigravity_files/reports/`.
- Store inactive research, obsolete reports, old backups, and alternative datasets inside `isolated_files/`.
- Keep active production source files in their canonical application directories (`app/`, `src/`, `model/`, `checkpoints/crnn/`, `datasets/raw/`).
- **Do NOT** create new temporary scripts, reports, or prompt `.txt`/`.md` files in the project root.
- **Never** delete existing files without verifying both production imports and test dependencies first; prefer archiving under `isolated_files/` when unsure.

---

## 4. Git & Deployment Rules

- Always inspect `git status` and `git branch` before modifying files.
- Preserve existing commit history (`7577229`, `3160358`, etc.) and branches.
- **Never** rewrite Git history (`git reset --hard`, `git rebase` on pushed commits) or force-push (`git push --force`).
- **Never** commit secrets (`.env`, tokens, credentials) or unignored multi-gigabyte raw datasets/binaries outside Git LFS policy.
- **Never** push cleanup or experimental changes automatically unless explicitly authorized by the user.
- Do **not** trigger Render deployments unless explicitly asked.

---

## 5. Verification Standards

- Only report a test or check as passing if it was executed after the final change and observed to pass completely.
- Always re-verify `checkpoints/crnn/best_model.pt` SHA-256 after any checkpoint-adjacent or Git LFS operation.
- Confirm that zero production imports or tests reference `isolated_files/` or `antigravity_files/`.
