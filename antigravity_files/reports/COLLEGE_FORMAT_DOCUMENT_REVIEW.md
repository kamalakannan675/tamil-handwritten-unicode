# College Format Document & Presentation Review

**Project:** Tamil Handwritten Character Recognition and Unicode Conversion System (MCA Mini Project)  
**Primary College Reference Archives:** `sample documents send from clg side.zip` (`Record_Front_1.pdf`, `Record_Front_2.docx`, `Record_Content_3.docx`) & `Mini Project PPT Format.ppt`  
**Secondary Reference Archive:** `documentation that my friend completed fully.zip` (`Project_Front_1.pdf`, `Project_Front_2.pdf`, `Project_Content_3.pdf`)  
**Review Date (Local):** 2026-12-16  

---

## 1. Official DOCX Compliance (`Tamil_Handwritten_OCR_MCA_Project_Report_College_Format_Final.docx`)

- **Paper Size & Standardized Margins:** All three Word sections strictly enforce A4 dimensions (`8.27 in x 11.69 in`) and `1.00 in` Left, Right, Top, and Bottom margins, resolving the `0.75 in` vs `1.00 in` front-vs-content margin mismatch present in the raw college samples.
- **Typography & Script Integrity:**
  - Chapter titles: `14 pt` Times New Roman Bold Centered (`CHAPTER - 1`..`CHAPTER - 8`, `BIBLIOGRAPHY`, `APPENDIX - A`..`C`).
  - Section & Subsection headings: `12 pt` Times New Roman Bold Left-aligned with `keep_with_next = True`.
  - Body paragraphs: `12 pt` Times New Roman Black, `1.5` line spacing, Justified.
  - Complex Tamil Unicode runs: Isolated via character-level script splitting (`add_mixed_runs`) so Tamil glyphs render in **`Nirmala UI`** while English text remains in **`Times New Roman`** and code listings remain in **`Consolas`**.
- **Page Numbering & Front Matter:**
  - Section 1 (Cover Page + Bonafide Certificate): Unnumbered footer.
  - Section 2 (Declaration `i`, Acknowledgement `ii`, Abstract `iii`, Table of Contents `iv`–`v`, List of Tables `vi`, List of Figures `vii`): Lowercase Roman numerals centered in footer.
  - Section 3 (Chapters 1–8 `1`–`22`, Bibliography `23`, Appendix A `24`, Appendix B `25`–`38`, Appendix C `39`–`46`): Arabic numerals centered in footer with subtle right-aligned running title header.
- **Automatic Word Navigation Lists:** Real Word `TOC` and `SEQ Table` / `SEQ Figure` fields were populated and updated via Microsoft Word COM (`Fields.Update()`, `TablesOfContents.Update()`, `TablesOfFigures.Update()`), producing accurate dot-leader page numbers (`iv`–`vii`).
- **Academic Structural Fidelity & Honest Design Disclosures:**
  - Institutional name consistently formatted as `Christ College of Engineering & Technology`.
  - Chapter 3 keeps `3.6 Project Estimation` and `3.7 Project Scheduling` as distinct subsections.
  - Chapter 4 separates `4.1.1 Purpose`, `4.1.2 Scope`, `4.2 Hardware Requirements`, `4.3 Software Requirements`, `4.7.1 Reliability`, `4.7.2 Maintainability`, and `4.7.3 Usability`.
  - Chapter 5 separates `5.2 Basic Design Approach`, `5.3.1 Modularity`, `5.3.2 Coupling`, `5.3.3 Cohesion`, `5.4 User Interface Design`, and explicitly replaces Database/ER sections with **`5.5 Stateless In-Memory Architecture (No Database / No ER Diagram)`** (`io.BytesIO`, zero SQL/NoSQL store).
  - Chapter 7 aligns testing strictly under `7.2.1 Unit`, `7.2.2 Integration`, `7.2.3 UI`, `7.2.4 Performance`, `7.2.5 System`, `7.2.6 Recovery`, and `7.2.7 Acceptance`.

---

## 2. Official PowerPoint Compliance (`Tamil_Handwritten_OCR_MCA_Presentation_College_Format_Final.pptx`)

- **Template Preservation:** `Mini Project PPT Format.ppt` (`587,776` B) remained untouched read-only; the Flow SlideMaster, `4:3` (`720 x 540 pt`) geometry, white + curved cyan wave header, `#04617B` Algerian title styling, `#045C75` Arial `12 pt` slide numbering at `(624.0, 500.5)`, and extracted Christ College crest (`ref_s1_sh2.png` / `ref_s2_sh4.png`) were preserved authentically.
- **23-Slide Sequence:** Preserves all `20` core topics in exact relative order (`1. Project Title` through `20. Thank You`), plus the `3` required supplementary technical slides (`21. TamilCRNN OCR Architecture`, `22. Tamil Unicode & Output Generation`, `23. Testing & Demonstration Results`).

---

## 3. Source-Code Excerpts Selected & Visual Formatting Audit

All **11 verbatim, contiguous listings** in Appendix B were read directly from `Tamil-Handwritten-OCR/`:

| Listing | Module & Line Range | Technical Purpose Demonstrated |
|---|---|---|
| `Listing B.1` | `app/main.py` (`112–153`) | Flask initialization, 10 MB upload ceiling, dimension limits & cache/security headers |
| `Listing B.2` | `app/main.py` (`416–468`) | Multipart & strict base64 upload extraction and MIME/size validation |
| `Listing B.3` | `app/main.py` (`727–814`) | Full-page `/api/ocr/document` request lock, SHA-256 logging & memory cleanup |
| `Listing B.4` | `src/models/crnn.py` (`17–83`) | 4-block CNN (`64->512`), Linear projection, 2-layer BiLSTM & 73-class CTC head |
| `Listing B.5` | `src/ocr/page_segmentation.py` (`362–442`) | Horizontal histogram projection line segmentation with valley splitting |
| `Listing B.6` | `src/ocr/page_segmentation.py` (`507–564`) | Vertical projection word segmentation calibrated for Tamil modifier gaps |
| `Listing B.7` | `src/ocr/full_page_ocr.py` (`241–333`) | Weight loading and H=64 word crop normalization / intensity inversion |
| `Listing B.8` | `src/inference/ctc_decoder.py` (`98–135`) | Greedy CTC duplicate/blank collapse and Unicode NFC normalization |
| `Listing B.9` | `src/ocr/full_page_ocr.py` (`86–155`) | Non-destructive Tamil orthographic anomaly detector |
| `Listing B.10` | `app/unicode_converter.py` (`247–367`) | UTF-8 NFC TXT exporter and A4 complex-script `Nirmala UI` DOCX exporter |
| `Listing B.11` | `app/static/js/app.js` (`310–385`) | Abortable browser `fetch('/api/ocr/document')` workflow & live counters |

- **Code Formatting Inspection:** Rendered pages (`Pages 34–47` of the PDF / Arabic `25–38`) were visually inspected: Consolas `8.0 pt`, left-aligned, single-spaced, light `#F8FAFC` shaded container with teal left rule (`#04617B`). Initial visual review caught tofu glyphs (`□□`) inside a Tamil comment in `Listing B.6`; this was resolved by splitting Tamil spans to `Nirmala UI 8.0 pt` while retaining `Consolas 8.0 pt` on ASCII code.

---

## 4. Model Training & Inference Verification Disclosure

- **Verified Architecture & Codebase:** `src/models/crnn.py` (`TamilCRNN`, `73` classes, `hidden_size=256`), `src/training/train_crnn.py` (`Adam`, `nn.CTCLoss(blank=0, zero_infinity=True)`, `ReduceLROnPlateau`), `reports/dataset_audit.md` (`IIIT-INDIC-HW`: `103,518` words = `75,736` train / `11,598` val / `16,184` test), and `notebooks/kaggle_tamil_crnn_training.ipynb`.
- **Verified Checkpoint Embedded Metadata (Read-Only `torch.load`):**
  - `best_model.pt`: `epoch=21`, `val_loss=0.063329`, `val_cer=0.010057`, `val_wer=0.073461`, `val_acc=0.926539`, `num_samples=11598`.
  - `best_model_finetuned_inference_only.pt`: `epoch=6`, `train_loss=0.010329`, `val_loss=0.056382`, `val_cer=0.009141`, `val_wer=0.069236`, `val_acc=0.930764`, `lr=2e-05`, `duration_sec=468.59`, `base_checkpoint_sha256` pointing to `best_model.pt`, with optimizer/scaler state intentionally omitted for inference-only deployment.
- **Unavailable / Not-Performed Disclosure:** Full per-epoch Kaggle training logs (`training_log.json` / `latest_checkpoint.pt`) are absent from the repository; `experiments/m1_accuracy_improvement/logs/finetune_feasibility_probe.log` confirms `"training_executed": false` on local device runs; no training or fine-tuning was run by the student during Windows verification.

---

## 5. Remaining Placeholders & Limitations

- **Kept Explicit Placeholders:** `[STUDENT NAME]`, `[REGISTER NUMBER]`, `[INTERNAL GUIDE NAME]`, `[HOD / DEAN NAME]`, `[PRINCIPAL NAME]`, `[ACADEMIC PERIOD]`, `[MONTH AND YEAR]`.
- **Technical / Verification Caveats:** Automated browser JS console check remains **`NOT TESTED`** (`429 RESOURCE_EXHAUSTED` during Stage 2 subagent run); `2` pytest skips (`hand-written.png` missing; slow 5.1 GB ZIP test disabled); `pdfplumber` pre-base vowel sign `ை` extraction order quirk; minor `/favicon.ico` 404 & corrupt-image `BytesIO` string; `tamil_word_dataset.zip` awaiting manual copy after completion.
