# Windows Execution Guide

## 1. Starting the Application on Windows

1. Open PowerShell and change into the application directory:
   ```powershell
   cd D:\Tamil-Handwritten-OCR-Workspace\Tamil-Handwritten-OCR
   ```
2. *(Optional)* Bound PyTorch CPU threads on low-RAM laptops (default in `app/main.py` is already `1`):
   ```powershell
   $env:TORCH_NUM_THREADS = "1"
   ```
3. Start the Flask application server:
   ```powershell
   python app/main.py
   ```
4. Wait for the terminal output:
   ```text
   * Serving Flask app 'main'
   * Running on http://127.0.0.1:8000
   ```
   *(Note: Cold `import app.main` on a 4 GB RAM Pentium laptop took `29.71s` during Stage 2 verification.)*

## 2. Accessing the Web Interface

Open Google Chrome or Microsoft Edge and visit:

```text
http://127.0.0.1:8000
```

*(Note: If testing via CLI tools like `urllib` behind a Windows system proxy, bypass the proxy for `127.0.0.1`. Browsers access `127.0.0.1:8000` directly.)*

## 3. Step-by-Step Demonstration Workflow

1. **Upload an Authorized Sample:** Click **Upload Image** (or drag and drop) and select a page from `Tamil-Handwritten-OCR/samples/600dpi_full_page_samples/` (e.g., `sample_1.jpg`).
2. **Pre-Flight Quality Advisory:** Wait briefly while `/api/ocr/preflight` checks line height and optimizes high-resolution JPEGs (`4960×7014 → 1556×2200`).
3. **Run Full-Page OCR:** Click **Recognize Text**. Wait ~6–10 seconds for `TamilCRNN M1` inference to complete.
4. **Review & Edit Tamil Unicode:** Inspect the recognized Tamil text inside the **Recognized Text** editor (`#tamil-editor`). Edit or append Tamil text directly; the line, word, and character counters update live.
5. **Export Documents:**
   - Click **Copy Text** to copy UTF-8 NFC text to the clipboard.
   - Click **Download TXT** to download `tamil_handwritten_ocr.txt` (`UTF-8`).
   - Click **Export DOCX** to download `tamil_handwritten_ocr.docx` (A4 Word document with `Nirmala UI`).
   - Click **Export PDF** to download `tamil_handwritten_ocr.pdf` (A4 vector PDF with bundled `NotoSansTamil-Regular.ttf`).

## 4. Stopping the Server

Press `Ctrl + C` in the PowerShell window running `python app/main.py` when finished.
