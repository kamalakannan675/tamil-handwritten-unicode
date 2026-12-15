# Permanent Antigravity Project Workspace Rules

## Fixed Workspace Paths

- **PROJECT_ROOT:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/`
- **ANTIGRAVITY_ROOT:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/antigravity_files/`
- **ISOLATED_ROOT:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/isolated_files/`
- **MANAGEMENT_ROOT:** `/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/workspace_management/`

---

## Mandatory Workspace Rules

1. Always treat `Tamil-Handwritten-OCR/` (`/storage/emulated/0/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/`) as the only active project repository.
2. Never use the original project directory (`/storage/emulated/0/Tamil-Handwritten-OCR/`) for editing.
3. Use `antigravity_files/` for all non-runtime working files (audits, inventories, reports, test logs, generated scripts, screenshots, session notes, documentation planning).
4. Use `isolated_files/` for confirmed obsolete or quarantined files, logging every item in `isolated_files/ISOLATION_MANIFEST.md`.
5. Use `workspace_management/` for workspace structure records, migration manifests, and Git release review records.
6. Never place temporary scripts, logs, or audit outputs in the project root unless the project genuinely requires them.
7. Never make application imports or runtime paths depend on `antigravity_files/`.
8. Never use `isolated_files/` as an active runtime dependency.
9. Do not train models.
10. Never modify production checkpoints (`checkpoints/crnn/best_model_finetuned_inference_only.pt`, `checkpoints/crnn/best_model.pt`) or production vocabularies (`reports/tamil_ctc_char_vocab.json`, `checkpoints/crnn/tamil_ctc_char_vocab.json`).
11. Preserve the existing 73-class M1 architecture and inference behavior unless a verified defect is explicitly approved for change.
12. Run relevant tests after changes.
13. Never push to GitHub without explicit user confirmation.
14. Never delete or discard user changes.
15. Report all file movements and modifications accurately.
