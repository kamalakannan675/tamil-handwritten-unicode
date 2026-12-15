# 4. Installation and Execution Guide Outline (`antigravity_files/documentation_planning/04_installation_execution_outline.md`)

> Planning outline only — awaiting project owner authorization.

## Planned Sections
1. **System Requirements**
   - Python 3.10+ (Android verified on Python 3.14.10 / PyTorch 2.15.0; Kaggle verified on Python 3.13.16 / PyTorch 2.11.0+cu130)
   - Minimum ~2 GB RAM for single-worker CPU inference (470 MB peak HWM verified on 6 GB Redmi Note 10 Lite)
2. **Git Clone & Git LFS Model Retrieval**
   - Cloning repository + `git lfs pull` (with SHA-256 verification for `best_model_finetuned_inference_only.pt` and `best_model.pt`)
3. **Dependency Installation Profiles**
   - Runtime only: `requirements.txt` (Flask, PyTorch CPU, NumPy, Pillow, SciPy, Matplotlib, fonttools, python-docx, gunicorn)
   - Development / Testing: `requirements-dev.txt` (notes Android/Termux `pdfplumber` native CFFI skip via `platform_system != "Android"`)
   - Training / Kaggle GPU: `requirements-training.txt` & `training/kaggle/requirements-kaggle.txt` (`sympy`, `torchvision`, `scikit-learn`, `h5py`)
4. **Running Locally (Desktop & Linux/Windows)**
   - `python app/main.py` (`127.0.0.1:8000`) & `gunicorn app.main:app --config gunicorn.conf.py` (`0.0.0.0:$PORT`)
5. **Running on Android / Termux (`android_server.sh`)**
   - Native Termux packages (`python-torch`, `python-pillow`, `python-lxml`, etc.) vs pure-Python pip installs
   - `bash android_server.sh {start|stop|restart|status|logs}` with `TORCH_NUM_THREADS=1`
6. **Environment Variables Reference**
   - `HOST`, `PORT`, `M1_CHECKPOINT_PATH`, `TORCH_NUM_THREADS`, `MAX_CONTENT_LENGTH_MB`, `MAX_OCR_IMAGE_DIMENSION`, `ENABLE_ENHANCED_SEGMENTATION`, `ENABLE_ENHANCED_PREPROCESSING`, `ENABLE_DIAGNOSTIC_ROUTES`, `SECRET_KEY`
7. **Troubleshooting Guide**

## Items Needing Owner Confirmation
- Confirm exact minimum Windows/Python version you tested on desktop before publication.
