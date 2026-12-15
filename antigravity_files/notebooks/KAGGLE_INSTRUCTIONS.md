# Kaggle Phase 8 CPU Verification Instructions

## 1. Purpose
Independently verify the Phase 8 OCR changes (`verification/phase8-kaggle`) in a clean Kaggle **CPU-only** Linux environment, running the five test suites blocked on Android (`pdfplumber` / `sympy`) plus the complete project regression suite.

## 2. Target Repository & Branch
- **Repository:** `https://github.com/kamalakannan675/tamil-handwritten-unicode.git`
- **Verification Branch:** `verification/phase8-kaggle`
- **Expected Commit SHA:** `c0b42b91d4d495a294539be4f1249399e407d70b`
- **Parent Baseline SHA:** `bc9b179640aecc4dcde5ba834e565492c4e49685`

> [!IMPORTANT]
> If `git push` was not yet executed from your authenticated Android/desktop terminal, push the prepared verification branch first before running the notebook:
> ```bash
> git push -u origin verification/phase8-kaggle
> ```

## 3. Manual Kaggle Import Steps (No ZIPs, No Uploads Needed)
1. Open [Kaggle Notebooks](https://www.kaggle.com/code) and click **New Notebook**.
2. Go to **File -> Import Notebook** and select `phase8_verification.ipynb`.
3. In Kaggle **Notebook Options** (right sidebar):
   - **Accelerator:** Select **None (CPU only)** — do NOT attach GPU.
   - **Internet:** Turn **On** (required to `git clone` the public GitHub repository, install `pdfplumber`/`sympy`, and fetch public Git LFS `.pt` checkpoints).
   - **Data / Inputs:** Do **NOT** upload any ZIP archive, patch file, checkpoint, or private benchmark data.
4. Click **Run All**.

## 4. What the Notebook Verifies
- **Section A:** Confirms Kaggle Ubuntu `x86_64` CPU Linux and prints installed Python, PyTorch, NumPy, Pillow, Matplotlib, `pytest`, and Git versions.
- **Section B:** Clones `https://github.com/kamalakannan675/tamil-handwritten-unicode.git`, checks out `verification/phase8-kaggle`, and asserts exact `HEAD == c0b42b91d4d495a294539be4f1249399e407d70b` and `HEAD^ == bc9b179640aecc4dcde5ba834e565492c4e49685`.
- **Section C:** Confirms only the **exact 7 authorized Phase 8 files** changed relative to `bc9b179640aecc4dcde5ba834e565492c4e49685` and no checkpoints, vocabulary, or private fixtures were modified or added.
- **Section D:** Inspects `requirements*.txt`, installs only missing test dependencies (`pdfplumber`, `sympy`, etc.), and hydrates public Git LFS `.pt` objects if pointers are present.
- **Section E:** Runs all 5 previously Android-blocked suites (`test_export_alignment.py`, `test_export_concurrency.py`, `test_pdf_unicode_rendering.py`, `test_render_ocr_production.py`, `test_crnn_dataset.py`).
- **Section F:** Runs the complete `pytest -v tests` suite and captures exact counts, timings, failures, and skips.
- **Section G:** Verifies exact SHA-256 checksums of all 4 production checkpoints and vocabulary files.
- **Section H:** Produces `/kaggle/working/phase8_verification_report.json` and `/kaggle/working/phase8_verification_report.md` with final status (`PASS`, `PARTIAL`, or `BLOCKED`).
