# Workspace Operations & Maintenance Guide

- **Active Antigravity Workspace Folder (open in IDE):** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/`
- **Active Git Repository:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/`

## Daily Development Workflow
1. Ensure Antigravity has `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/` opened as the active workspace so `AGENTS.md` and `antigravity_files/instructions/PROJECT_WORKSPACE_RULES.md` apply automatically.
2. Run Flask/pytest/Git commands inside `Tamil-Handwritten-OCR/`.
3. Store temporary verification scripts, audit outputs, and notes under `antigravity_files/` rather than inside the Git tree.
4. Keep `/storage/emulated/0/Tamil-Handwritten-OCR/` untouched as the clean reference backup.
5. Before any GitHub push, update `workspace_management/git_release/RELEASE_REVIEW.md` and obtain explicit owner approval.
