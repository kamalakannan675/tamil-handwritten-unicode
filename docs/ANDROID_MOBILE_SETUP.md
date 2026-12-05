# Android Mobile Development & Runtime Guide

**Branch:** `mobile-development`  
**Verified Device Profile:** Redmi Note 10 Lite (ARM64 / `aarch64`, 6 GB RAM, Android 12, Antigravity / Termux-compatible userspace)  
**Verified Stack:** Python `3.14.10`, PyTorch `2.15.0`, NumPy `2.5.5`, Pillow `13.0.0`, SciPy `1.18.1`, Matplotlib `3.11.2`, `lxml 6.2.1`, Flask `3.1.3`, `fonttools 4.69.1`, `python-docx 1.2.0`, `pytest 9.2.0`, `pypdfium2 5.15.2`, `git-lfs 3.8.1`.

---

## 1. Why `requirements.txt` Must Not Be Installed Blindly on Android

`requirements.txt` targets x86_64/Linux glibc (`--extra-index-url https://download.pytorch.org/whl/cpu`) and includes offline training/legacy dependencies (`h5py`, `scikit-learn`, `torchvision`, `reportlab`) that are unnecessary for M1 CRNN full-page inference and either lack Android Bionic wheels or trigger heavy native compilation on Python 3.14.

Instead, install native pre-built ARM64 Termux packages first, then lightweight pure-Python / Android-wheel packages:

```bash
# 1. Native Android ARM64 packages (no compilation)
pkg update
pkg install git-lfs python-pip python-numpy python-pillow python-torch python-scipy matplotlib python-lxml
pkg clean

# 2. Pure-Python / pre-built runtime & test packages
pip install --no-cache-dir Flask fonttools python-docx pytest cycler pyparsing python-dateutil
# Optional: PDF rendering & text-extraction verification (no cffi compilation)
pip install --no-cache-dir --no-deps pypdfium2
agy-fix-paths
```

*(Note: `cycler`, `pyparsing`, and `python-dateutil` are required at runtime by Termux's `matplotlib` package for PDF export. Node.js is not required.)*

---

## 2. Git TLS & Selective Git LFS Setup on Antigravity Android

1. **TLS CA Bundle for Git:**
   ```bash
   git config --global http.sslCAInfo "$PREFIX/etc/tls/cert.pem"
   ```
2. **pip CA Symlink (if `pip` raises `PermissionError` in `certifi/cacert.pem`):**
   ```bash
   ln -sf "$PREFIX/etc/tls/cert.pem" "$PREFIX/lib/python3.14/site-packages/pip/_vendor/certifi/cacert.pem"
   ```
3. **Selective Git LFS Pull (Production M1 Weights Only, ~33.2 MB total):**
   ```bash
   git lfs install
   GODEBUG=netdns=cgo git lfs pull --include="checkpoints/crnn/best_model.pt,checkpoints/crnn/best_model_finetuned_inference_only.pt"
   ```
   - `GODEBUG=netdns=cgo` enables Android DNS resolution for Go-based `git-lfs`.
   - `model/checkpoints/best_model.pt` (`~154 MB`, legacy `/api/predict`) and training datasets (`datasets/`) are intentionally skipped to preserve storage.
4. **Known Termux `git` Filter-Process Note:**
   Termux's `git` binary has `/data/data/com.termux/files/usr/bin/sh` compiled as `SHELL_PATH`. As a result, `git status` may report `modified` on LFS `.pt` files because `git` cannot fork `git-lfs filter-process` / `git-lfs clean` under Antigravity's app sandbox. Verify integrity with `git lfs status` and `sha256sum checkpoints/crnn/*.pt` — do **not** run `git reset --hard` or overwrite the binaries.

---

## 3. Starting, Stopping & Checking the Mobile Server

Use [`android_server.sh`](../android_server.sh) (bound locally to `127.0.0.1:8000` with `TORCH_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`):

```bash
# Start server in background
bash android_server.sh start

# Check status and /health endpoint
bash android_server.sh status

# View recent logs
bash android_server.sh logs

# Restart or stop server
bash android_server.sh restart
bash android_server.sh stop
```

Open in your Android browser:
```text
http://127.0.0.1:8000
```

If port `8000` is occupied, override with `PORT=8080 bash android_server.sh start` (avoid reserved Antigravity ports `45157` and `45158`).

---

## 4. Mobile Optimizations & Limits

- **Memory Budget (6 GB RAM):** Single-worker Flask app using `torch.inference_mode()`, prompt word-crop release, `gc.collect()`, and automatic proportional downscaling (`LANCZOS`) for uploaded camera photos larger than `2200 px` (`MAX_OCR_IMAGE_DIMENSION`, configurable via env).
- **Offline Tamil Font:** `app/templates/index.html` loads `NotoSansTamil-Regular.ttf` strictly from local `/static/fonts/` via `@font-face` in `style.css` (no Google Fonts CDN dependency).
- **Mobile Camera & Gallery:** Supports both gallery/file selection and rear camera capture (`capture="environment"`), plus PNG/JPG/JPEG/BMP uploads up to `10 MB`.
- **Legacy `/api/predict`:** Returns HTTP `503` when `model/checkpoints/best_model.pt` is not pulled (request validation `400` runs first). Production full-page OCR endpoints (`/api/ocr/preflight`, `/api/ocr/document`, `/api/export/*`) do not depend on the legacy checkpoint.
