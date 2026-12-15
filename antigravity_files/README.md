# Antigravity Working Files & Governance Hub

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System  
**Directory Purpose:** Centralized location for all Antigravity-generated working documents, plans, audits, verification reports, execution logs, backup manifests, and future task prompts.

---

## Directory Structure

```text
antigravity_files/
│
├── README.md                       # This index and governance overview
├── PROJECT_STATUS.md               # Authoritative live project state & verified facts
├── PRODUCTION_MODEL_LOCK.md        # Formal lock & cryptographic spec for TamilCRNN M1
├── DATASET_INVENTORY.md            # Provenance & disposition of all repository datasets
├── PROJECT_FILE_INVENTORY.md       # Complete classification of active vs isolated files
├── CLEANUP_REPORT.md               # Summary of cleanup actions & structure changes
├── PRODUCTION_PROTECTION_RULES.md  # Non-negotiable file, model, and API protection rules
├── FUTURE_WORK_GUIDELINES.md       # Mandatory pre-task checklist & operating rules
│
├── prompts/                        # Saved Antigravity prompts and prompt templates
│   ├── README.md
│   ├── MASTER_PROMPT_TEMPLATE.md
│   └── u20a_master_prompt.txt
│
├── reports/
│   ├── audits/                     # Security, architecture, and file audits
│   ├── cleanup/                    # Detailed cleanup & reorganization reports
│   │   └── FINAL_PROJECT_CLEANUP_REPORT.md
│   └── verification/               # Post-change regression & runtime verification logs
│
├── plans/                          # Task execution & cleanup plans
├── logs/                           # Machine-readable & plain-text move/verification logs
└── backups/                        # Pre-change manifests & Git state snapshots
```

---

## Mandatory Antigravity File & Operating Rules

1. **Centralized Storage:** Every new Antigravity-generated project plan, prompt, instruction, working document, audit report, and task-specific log **must** be stored inside `antigravity_files/`.
2. **Pre-Task Reading Requirement:** Before starting any future task, Antigravity **must** read:
   - `antigravity_files/README.md`
   - `antigravity_files/PROJECT_STATUS.md`
   - `antigravity_files/PRODUCTION_MODEL_LOCK.md`
   - `antigravity_files/FUTURE_WORK_GUIDELINES.md`
   - Relevant files in `antigravity_files/prompts/`, `plans/`, and `reports/`.
3. **Prompt Archival:** All new master prompts and task prompts must be saved under `antigravity_files/prompts/`.
4. **Report Archival:** Audit reports must be saved under `antigravity_files/reports/audits/`, cleanup reports under `antigravity_files/reports/cleanup/`, and verification reports under `antigravity_files/reports/verification/`.
5. **No Root Clutter:** Do not scatter Antigravity working documents, temporary prompts, notes, or logs across the project root.
6. **Production Separation:** Do not move application source code (`app/`, `src/`) or runtime configuration into `antigravity_files/`.
7. **Zero Runtime Coupling:** Production runtime components (`app/`, `src/`, `gunicorn`, Render deployment) must never depend on files inside `antigravity_files/`.
8. **Historical Reports Note:** Subdirectories under `antigravity_files/reports/` (`audits/`, `cleanup/`, `branch_audit/`, `model_audit/`, etc.) preserve point-in-time historical snapshots created before final M1-only cleanup and should not be treated as permission to restore removed `model/` or `isolated_files/` trees.
