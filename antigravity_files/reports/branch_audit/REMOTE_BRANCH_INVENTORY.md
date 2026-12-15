# Remote Branch Inventory

**Audit Date:** 2026-12-05  
**Repository Root:** `/storage/emulated/0/Tamil-Handwritten-OCR`  
**Remote:** `origin` (`https://github.com/kamalakannan675/tamil-handwritten-unicode.git`)  
**Tags:** None (`git tag -l` returned 0 tags)

---

## 1. Live Remote Branches Verified via `git fetch --all --tags --prune`

| Branch | Tip Commit SHA | Commit Date | Merge Base vs `origin/main` | Ahead / Behind `main` | Merged into `main`? | Disposition |
|---|---|---|---|---:|---|---|
| `origin/main` | `8183c6073adfe30ad14bef8d29ed330f659df8a8` | `2026-12-04 01:52:40 +0530` | `8183c607` | `0 / 0` | Baseline | **Active Production Baseline** |
| `origin/experiment/tamil-ocr-complete-optimization` | `876b575a68760b01abf2083abc9251ebab437f5c` | `2026-12-03 22:57:15 +0530` | `876b575a` | `0 / 2` | **Yes** (merged at `a47a156`) | **Retained in `main`** |
| `origin/experiment/m1-cloud-finetuning-phase2` | `a07d5c352f30a04179320346e3a8355e1d1d2c65` | `2026-12-02 20:09:15 +0530` | `a07d5c35` | `0 / 9` | **Yes** | **Retained in `main`** |
| `origin/experiment/m1-accuracy-optimization` | `abc4bcd96966ee4f627436885ae55e6faa11e335` | `2026-12-02 18:36:26 +0530` | `abc4bcd9` | `0 / 10` | **Yes** | **Retained in `main`** |
| `origin/feature/real-world-ocr-enhancements` | `9e99e69de5737d1bb6fbf2ba85f0a4ffbc2f2c23` | `2026-10-20 23:36:22 +0530` | `9e99e69d` | `0 / 27` | **Yes** | **Retained in `main`** |
| `origin/feature/crnn-tamil-word-recognition` | `d5fd04ecfededdc26a8b3195b18fc91c2889f5cd` | `2026-10-18 21:25:29 +0530` | `d5fd04ec` | `0 / 37` | **Yes** | **Retained in `main`** |
| `origin/experiment/u14-iiit-indic-hw-uc` | `accebcc2373ffce4e534a300b53fcd03ec4997fa` | `2026-11-04 21:57:45 +0530` | `3691f05d` | `7 / 15` | **No** | **Excluded / Archived on Remote** |
| `origin/feature/four-model-ensemble` | `2388f835e0d620c00b07bf518052bfcd79d6d4fe` | `2026-10-18 14:51:54 +0530` | `c2f062c9` | `1 / 48` | **No** | **Superseded / Excluded** |

---

## 2. Local Branches

- `main` (`8183c60`): Untouched mirror of `origin/main`.
- `mobile-development` (active working branch): Branched from `main` for Android migration, memory/security optimizations, mobile camera/gallery UX, offline Tamil font fixes, and verification reports.

All original remote branches remain untouched and preserved on `origin`.
