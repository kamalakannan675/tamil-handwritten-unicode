# Project Overview — Tamil Handwritten Character Recognition and Unicode Conversion System

## 1. Project Identity

- **Project Title:** Tamil Handwritten Character Recognition and Unicode Conversion System
- **Academic Level:** Master of Computer Applications (MCA) Mini Project
- **Primary Demonstration Environment:** Windows 11 Pro (`http://127.0.0.1:8000`)
- **Authoritative Runtime Model:** `TamilCRNN M1` (`73` CTC classes, frozen CPU inference weights)

## 2. Purpose

The **Tamil Handwritten Character Recognition and Unicode Conversion System** enables users to upload scanned or photographed pages of handwritten Tamil documents via a web browser, process the page through an automated computer vision and deep learning OCR pipeline, review and edit the recognized **UTF-8 NFC-normalized Tamil Unicode** text in an interactive editor, and export the final document as **TXT**, **DOCX**, or **PDF** files.

## 3. Problem Statement

Digitizing handwritten Tamil documents poses distinct technical challenges compared to printed English OCR:
1. **Rich Tamil Orthography & Grapheme Complexity:** Tamil script uses base vowels, consonants, compound *uyirmei* syllables formed with combining vowel signs (`ா`–`ௌ`), *pulli* (virama `்`), and Grantha letters, where pre-base vowel markers (`ெ`, `ே`, `ை`) visually precede the consonant they logically follow.
2. **Full-Page Layout Challenges:** Real handwritten pages contain variable line spacing, tight ascenders/descenders, ruled notebook lines, page border shadows, and mixed word spacing.
3. **Manual Transcription Bottleneck:** Manual re-typing of handwritten Tamil notes or records into Unicode documents is slow, error-prone, and lacks immediate multi-format export.
4. **Desktop Accessibility:** Many academic OCR prototypes rely on command-line scripts or cloud GPUs rather than a self-contained local CPU web application usable on a standard Windows laptop.

## 4. Objectives

1. Provide a browser-based local web interface supporting drag-and-drop and file-picker upload for `PNG`, `JPG`, `JPEG`, and `BMP` handwritten page images (up to `10 MB`).
2. Safely decode high-resolution (600 DPI) scans on memory-constrained Windows hardware using libjpeg DCT downsampling (`Image.draft()`) and `LANCZOS` scaling (`max_dim = 2200 px`).
3. Perform zero-OpenCV page binarization, ruled-line suppression, line segmentation, and adaptive word segmentation (`src/ocr/page_segmentation.py`).
4. Recognize segmented Tamil word crops using the frozen 4-stage CNN + 2-layer BiLSTM + CTC neural model (`TamilCRNN M1`, `src/models/crnn.py`).
5. Reconstruct standards-compliant UTF-8 NFC Tamil Unicode output with geometric and contextual punctuation support (`src/ocr/punctuation.py`, `src/ocr/full_page_ocr.py`).
6. Allow human-in-the-loop editing in the browser and export to formatted **TXT**, **DOCX** (`Nirmala UI`), and **PDF** (`NotoSansTamil-Regular.ttf`) documents.
7. Verify the entire pipeline on Windows 11 Pro through automated `pytest` suites, browser UI workflows, export inspection, and performance profiling.

## 5. Existing System vs. Proposed System

### Existing Manual / Legacy Approaches
- Manual typing using Tamil phonetic/Tamil99 keyboards (slow, non-automated).
- Legacy isolated single-character classifiers (e.g., retired `uTHCDNet` 156-class single-character baseline) that cannot segment or transcribe full handwritten pages and require manual character cropping.
- Heavy external dependencies or cloud-only APIs unsuitable for offline local college demonstrations.

### Proposed System
- **End-to-End Stateless Web Application:** Runs locally on Windows via Flask (`app/main.py`) with zero database, zero user login, and zero external cloud calls.
- **Full-Page Segmentation + Word-Level CRNN:** Automatically segments pages into lines and words before batch/sequential recognition with `TamilCRNN M1` (`4,350,153` trainable parameters).
- **Pre-Flight Quality Advisory:** Estimates median line height (`POST /api/ocr/preflight`) before running neural inference.
- **Human-in-the-Loop Editing & A4 Document Export:** Interactive `<textarea lang="ta">` editor paired with instant TXT, A4 DOCX, and A4 vector PDF export (`app/unicode_converter.py`).

## 6. Verified Windows Summary (Stage 2 Evidence)

- **Automated Test Suite (`pytest -v tests -ra --tb=short`):** `183` collected -> `181 passed`, `2 skipped`, `0 failed`, `0 errors` (`141.00s` pytest duration, exit code `0`).
- **Authorized 600 DPI Demonstration (`sample_1.jpg`, `4960 x 7014`):** Recognized `15` lines, `71` words, `560` characters; interactive edit (`திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.`) updated to `16` lines, `76` words, `598` characters and exported cleanly to `.txt`, `.docx`, and `.pdf`.
