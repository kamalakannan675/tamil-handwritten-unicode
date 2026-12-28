# Documentation Quality Report — v5

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System (MCA Mini Project Report)  
**Date:** 2026-12-28  
**Workspace:** `D:\Tamil-Handwritten-OCR-Workspace\`  
**Baseline:** `Tamil_Handwritten_OCR_Mini_Project_Report_Final_v4.docx` (84 pages, untouched)  
**Reference Used:** `documentation that my friend completed fully\Project_Content_3.pdf` (pp. 10–13, Sections `3.5` and `3.6`)

---

## 1. File Preservation and Version Hashes

| Role | Filename | Size (bytes) | SHA-256 | Status |
|---|---|---:|---|---|
| Original DOCX (untouched) | `Tamil_Handwritten_OCR_Mini_Project_Report_new.docx` | 2,316,339 | `656622904C9E49A91004BFE14291329FC07893D5D90933CA2B1A48E052DC2F6D` | Verified untouched |
| Previous v1 DOCX (untouched) | `Tamil_Handwritten_OCR_Mini_Project_Report_Final.docx` | 2,172,468 | `64970D4D3F81048CBBFEE02F1181E7CDBF40B94EF8D840F17DD921B0EC08A586` | Verified untouched |
| Previous v1 PDF (untouched) | `Tamil_Handwritten_OCR_Mini_Project_Report_Final.pdf` | 1,881,109 | `98C92AAE41AD9ACE0B27EAA98F78D473ED0012D7040805A7AB9C038C1DDE6C9E` | Verified untouched |
| Previous v2 DOCX (untouched) | `Tamil_Handwritten_OCR_Mini_Project_Report_Final_v2.docx` | 6,705,478 | `F616E683A9981B913EBA3CC4D9BD98A8164F7926242E42D59A3E4D7B53E589E7` | Verified untouched |
| Previous v2 PDF (untouched) | `Tamil_Handwritten_OCR_Mini_Project_Report_Final_v2.pdf` | 2,160,423 | `599C7B46C92A0CC3131D0AA6F5A13B8F26498C046198C13596662581D4013C95` | Verified untouched |
| Previous v3 DOCX (untouched) | `Tamil_Handwritten_OCR_Mini_Project_Report_Final_v3.docx` | 6,874,558 | `8B16AD0C6F117BD53CB2FE1FE2B2AE8C925269DBDBB56B863B7BBD5917E07F7C` | Verified untouched |
| Previous v3 PDF (untouched) | `Tamil_Handwritten_OCR_Mini_Project_Report_Final_v3.pdf` | 2,100,522 | `18CC0274A8316D1BEE9AFE79B2B3589DBB21F511CB4A6F0BF3C17FD154882B57` | Verified untouched |
| Previous v4 DOCX (untouched) | `Tamil_Handwritten_OCR_Mini_Project_Report_Final_v4.docx` | 6,876,447 | `D9855436861E8A88EC0C92C7CD25F69FD8231B6E945FC598C21EF21CC6C654CA` | Verified untouched |
| Previous v4 PDF (untouched) | `Tamil_Handwritten_OCR_Mini_Project_Report_Final_v4.pdf` | 2,207,521 | `B7500F9C78AFDC2F800BF51F59BAAC0798866145E5773B7D4F72238850500228` | Verified untouched |
| **Final v5 DOCX** | `Tamil_Handwritten_OCR_Mini_Project_Report_Final_v5.docx` | 6,875,385 | `01CB37EDB8F55AD5B234B3A93FA5A3BB919A3233F06281D0052CC57A36DFB04E` | Verified (84 pages) |
| **Final v5 PDF** | `Tamil_Handwritten_OCR_Mini_Project_Report_Final_v5.pdf` | 2,237,869 | `F7158DA4C41AD6BFF976AAC78F07200A1419157B2FAEE2EE41637E62B5B69E44` | Verified (84 pages) |

All working scripts, reference page renders, logs, and preview PNGs are stored under `antigravity_files/report_cleanup_v5/`.

---

## 2. Reproduced Friend-Style Calculations (Pages 16 & 17)

Reference: `documentation that my friend completed fully\Project_Content_3.pdf`, pp. 10–13 (`3.5 PROJECT SIZE` & `3.6 PROJECT ESTIMATION`).

### Page 16 — `3.5 PROJECT SIZE` (printed `7`)
- Native Word OMML equations with Cambria Math stacked fraction:
  - `LOC = 3,500`
  - `KLOC = 3,500 / 1000 = 3.5`
- Compact 2-column table: `Total Estimated Code LOC: 3,500`, `Number of Developers: 2 Persons`.
- Preserved `Fig 3.5.1 Functional Decomposition` with concise friend-style bullets (`Width = 5 functional modules`, `Height = 3 levels: system, module and operation`).

### Page 17 — `3.6 PROJECT ESTIMATION` (printed `8`)
- Single intro sentence matching friend's format; **no extra summary table, no extra explanatory paragraphs, no guide/repo notes.**
- Native Word OMML equations with Cambria Math superscripts and stacked fractions:

| Step | Formula / Substitution | Independent Verification | Displayed Result |
|---|---|---|---|
| Given | `KLOC = 3.5` | `3,500 / 1000 = 3.5` | `3.5` |
| Exponent (E) | `(3.5)^1.05` | `3.726245` | `≈ 3.7262` |
| Effort (`E`) | `E = 2.4 × 3.7262` | `8.942880` (exact `8.942989`) | **`8.94 Person-Months`** |
| Exponent (D) | `(8.94)^0.38` | `2.298837` (exact `2.299129`) | `≈ 2.2988` |
| Development Time (`D`) | `D = 2.5 × 2.2988` | `5.747000` (exact `5.747824`) | **`5.75 Months`** |
| Developers (`N`) | `N = E / D = 8.94 / 5.75` | `1.554783` (exact `1.555891`) | **`1.55 ~ 2 Developers`** |

- Definitions (`Where,`): `KLOC`, `E`, `D`, and `N = Estimated average staffing (2 Persons).`
- Note on consistency: The friend's reference PDF rounded `2.5 × 2.20 = 5.50` to `6 Months` in the display line while dividing by `5.50` in `N`. Here `5.75 Months` is used consistently in both `D` and `N = 8.94 / 5.75 = 1.55 ~ 2 Developers`.

---

## 3. Final QA, Index & Strict Diff Results

| Check | Result |
|---|---|
| Word Print Layout page count (`wdPrintView`, `ComputeStatistics` & `Panes.Pages`) | **84 pages** |
| Final PDF page count | **84 pages** (exact match) |
| Page dimensions | Uniform A4 (`595.44 × 841.68 pt`) |
| Page numbering continuity | Roman `iii`–`ix` (PDF pp. 3–9), Arabic `1`–`75` (PDF pp. 10–84) |
| Blank / sparse pages | **0** |
| Index entries checked (`TOC` + `LOT` + `LOF`) | **99 checked / 0 updated needed / 0 mismatches** |
| Unwanted prose/terms in Sec `3.5`–`3.6` (`guide`, `measured`, `repository`, `excluded`, `4,798`, `organic`, `cross-check`, `capacity`) | **0** |
| Strict v4-vs-v5 diff audit | **PASS** — all **133** elements before `3.5` and all **255** elements from `3.7` to end are **identical** |
| Tamil Unicode rendering (`அ`) | **Verified** |
| Visual inspection | Inspected rendered PNGs of PDF pp. `16`, `17`, and `18` |
| Unresolved issues | **None** |
