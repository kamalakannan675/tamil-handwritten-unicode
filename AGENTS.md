# Antigravity Workspace Instructions — Tamil Handwritten OCR

This directory (`/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/`) is the permanent Antigravity development workspace parent.

## Fixed Directory Map

- **Active Git Project (`PROJECT_ROOT`):** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/`
- **External Working Area (`ANTIGRAVITY_ROOT`):** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/antigravity_files/`
- **Quarantine Archive (`ISOLATED_ROOT`):** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/isolated_files/`
- **Workspace & Git Records (`MANAGEMENT_ROOT`):** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/workspace_management/`

Full rules are maintained at `antigravity_files/instructions/PROJECT_WORKSPACE_RULES.md` and apply unconditionally:
- Edit only inside `Tamil-Handwritten-OCR/` (never edit `/storage/emulated/0/Tamil-Handwritten-OCR/`).
- Place all non-runtime working files, audits, plans, and logs inside `antigravity_files/`.
- Never make application imports depend on `antigravity_files/`, `isolated_files/`, or `workspace_management/`.
- Never modify production M1 checkpoints/vocabularies, never train models, never push to GitHub without explicit approval, and always run tests after edits.
