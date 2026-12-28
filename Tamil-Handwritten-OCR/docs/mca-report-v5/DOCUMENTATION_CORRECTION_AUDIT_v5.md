# Documentation Correction Audit — v5

**Baseline (v4, untouched):** `Tamil_Handwritten_OCR_Mini_Project_Report_Final_v4.docx` / `.pdf` (84 pages)  
**Final Output (v5):** `Tamil_Handwritten_OCR_Mini_Project_Report_Final_v5.docx` / `.pdf` (84 pages)  
**Direct Reference:** `documentation that my friend completed fully\Project_Content_3.pdf` (pp. 10–13)  
**Date:** 2026-12-28

---

## Change Audit

| # | Section / Page | v4 Baseline State | v5 Change Applied | Final Printed (PDF Page) | Verification |
|---|---|---|---|---|---|
| 1 | `3.5 PROJECT SIZE` | Longer planning paragraph, 4-row table, inline ASCII `KLOC` line, prose `Width/Height` sentence. | Replaced with friend-style concise intro, 2-column table (`Total Estimated Code LOC: 3,500`, `Number of Developers: 2 Persons`), native Word OMML `LOC = 3,500` and stacked fraction `KLOC = 3,500 / 1000 = 3.5`, preserved `Fig 3.5.1`, and `Width`/`Height` bullets. | Printed `7` (PDF p. `16`) | PASS — visual & OMML |
| 2 | `3.6 PROJECT ESTIMATION` | Multi-paragraph Organic-mode discussion, cross-check notes, step 4 reconciliation, and 7-row summary table. | Replaced with exact friend-style calculation sequence using native Word OMML superscripts & stacked fractions: `KLOC = 3.5` → `E = 2.4 × (3.5)^1.05 = 8.94 Person-Months` → `D = 2.5 × (8.94)^0.38 = 5.75 Months` → `N = E / D = 8.94 / 5.75 = 1.55 ~ 2 Developers` → `Where,` legend (`2 Persons`). Zero extra paragraphs or tables. | Printed `8` (PDF p. `17`) | PASS — math & visual |
| 3 | Index tables (`TOC`, `LOT`, `LOF`) | 99 entries verified for 84-page v4. | Re-verified all 99 entries against final 84-page v5 PDF. Zero page numbers shifted. | `v–ix` (PDF pp. `5–9`) | PASS — 99/99, 0 mismatches |

---

## Strict v4-vs-v5 Preservation Verification

- Elements `body[0..132]` (front matter, `TOC`, `LOT`, `LOF`, Chapters `1`–`3.4`, heading `3.5`): **133 / 133 IDENTICAL**
- Elements from `3.7 PROJECT SCHEDULING` through end of `APPENDIX - C`: **255 / 255 IDENTICAL**
- Baseline SHA-256 hashes (`new.docx`, v1, v2, v3, v4 DOCX & PDF): **9 / 9 UNTOUCHED**
- Unauthorised changes detected: **0**
