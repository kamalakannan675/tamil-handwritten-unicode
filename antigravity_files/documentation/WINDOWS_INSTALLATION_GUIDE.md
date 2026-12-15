# Windows Installation Guide

This guide covers installing and verifying the **Tamil Handwritten Character Recognition and Unicode Conversion System** on **Windows 10 / Windows 11 (64-bit)**.

## 1. Tested Windows Environment

- **Operating System:** Microsoft Windows 11 Pro (`10.0.26200`, 64-bit)
- **Processor:** Intel(R) Pentium(R) Gold G6400 CPU @ 4.00 GHz (2 cores / 4 logical processors)
- **Memory:** ~3.83 GB installed RAM (`4 GB` minimum; `8 GB` recommended for comfortable multitasking)
- **Python:** `3.11.7` (64-bit AMD64)
- **Git:** `git version 2.52.0.windows.1` (with Git LFS for `.pt` checkpoints)
- **Browsers:** Google Chrome or Microsoft Edge

## 2. Repository & Model Weights Setup

1. Open PowerShell and navigate to the project directory:
   ```powershell
   cd D:\Tamil-Handwritten-OCR-Workspace\Tamil-Handwritten-OCR
   ```
2. Verify Git LFS weights are hydrated (each `.pt` file must be ~16.6 MB, not a small pointer text file):
   - `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`17,425,083` bytes)
   - `checkpoints/crnn/best_model.pt` (`17,421,557` bytes)
   If cloning fresh from GitHub:
   ```powershell
   git lfs install
   git lfs pull
   ```

## 3. Python Dependencies Installation

Create or activate a Python 3.10–3.11 virtual environment (or use the verified system Python 3.11.7 installation) and install runtime dependencies:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Verified Package Versions on Windows 11 Pro

- **Runtime (`requirements.txt`):** `torch==2.14.0+cpu`, `numpy==2.4.6`, `Pillow==12.1.1`, `scipy==1.17.1`, `matplotlib==3.11.2`, `fonttools==4.65.0`, `python-docx==1.2.0`, `Flask==3.1.0` *(Note: `gunicorn` is listed in `requirements.txt` for Linux/container deployments and is not used on Windows).*
- **Testing (`requirements-dev.txt`):** `pytest==9.2.0`, `pypdfium2==5.6.0`, `pdfplumber==0.11.9`:
  ```powershell
  python -m pip install -r requirements-dev.txt
  ```
- **Optional Training Packages (`requirements-training.txt`):** `sympy==1.14.0`, `torchvision==0.29.0+cpu`, `scikit-learn==1.9.1`, `h5py==3.16.0` (only needed for `test_ctc_loss_backward_step` or offline training):
  ```powershell
  python -m pip install -r requirements-training.txt
  ```

## 4. Optional Manual Dataset Placement (College Submission)

The runtime application does **not** require `tamil_word_dataset.zip`. For final college submission archival, manually copy `tamil_word_dataset.zip` into:

```text
D:\Tamil-Handwritten-OCR-Workspace\Tamil-Handwritten-OCR\datasets\tamil_word_dataset.zip
```
