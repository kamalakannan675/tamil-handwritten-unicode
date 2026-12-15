# Android Mobile Development & Runtime Guide

**Branch:** `main`  
**Verified Device Profile:** Redmi Note 10 Lite (ARM64 / `aarch64`, 6 GB RAM, Android 12, Antigravity / Termux-compatible userspace)  
**Verified Stack:** Python `3.14.10`, PyTorch `2.15.0`, NumPy `2.5.5`, Pillow `13.0.0`, SciPy `1.18.1`, Matplotlib `3.11.2`, `lxml 6.2.1`, Flask `3.1.3`, `fonttools 4.69.1`, `python-docx 1.2.0`, `pytest 9.2.0`, `pypdfium2 5.15.2`, `git-lfs 3.8.1`.

---

## 1. Installing Only Runtime Dependencies on Android

On desktop/Linux hosts, runtime dependencies are separated into `requirements.txt`, training-only packages (`sympy`, `torchvision`, `scikit-learn`, `h5py`) into `requirements-training.txt`, and test tooling (`pytest`, `pypdfium2`, `pdfplumber`) into `requirements-dev.txt`.

On Android Termux/Antigravity, do **not** run a blind `pip install -r requirements.txt` over prebuilt ARM64 PyTorch/NumPy binaries — `torch` and `numpy` must come from Termux's native ARM64 `pkg` repository (and `pdfplumber` in `requirements-dev.txt` requires `cffi`/`cryptography` compilation avoided on Android; `pypdfium2` is used instead for PDF verification):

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

## 2. Git TLS & Git LFS Setup on Antigravity Android

1. **TLS CA Bundle for Git:**
   ```bash
   git config --global http.sslCAInfo "$PREFIX/etc/tls/cert.pem"
   ```
2. **pip CA Symlink (if `pip` raises `PermissionError` in `certifi/cacert.pem`):**
   ```bash
   ln -sf "$PREFIX/etc/tls/cert.pem" "$PREFIX/lib/python3.14/site-packages/pip/_vendor/certifi/cacert.pem"
   ```
3. **Git LFS Pull for Active M1 Checkpoints (~33.2 MB total):**
   ```bash
   git lfs install
   GODEBUG=netdns=cgo SSL_CERT_FILE="$PREFIX/etc/tls/cert.pem" git lfs pull
   ```
   - `GODEBUG=netdns=cgo` enables Android DNS resolution for Go-based `git-lfs`.
   - The legacy 154 MB `uTHCDNet` model has been removed from the repository, so `git lfs pull` only downloads the two M1 checkpoints (`best_model_finetuned_inference_only.pt` and `best_model.pt`).
4. **Known Termux `git` Filter-Process Note:**
   Termux's `git` binary has `/data/data/com.termux/files/usr/bin/sh` compiled as `SHELL_PATH`. Use a direct executable wrapper (without `!sh`) such as `$PREFIX/bin/git-lfs-filter-process` for `filter.lfs.process`, and verify binary integrity with `git lfs status` and `sha256sum checkpoints/crnn/*.pt`.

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

- **Memory Budget, 600 DPI Scans & Input Hardening:** Single-worker Flask app using `torch.inference_mode()`, prompt word-crop release, `gc.collect()`, pre-decompression format checks (`415` on non-PNG/JPEG/BMP bytes), strict `25,000,000`-pixel / `12,000 px`-edge caps for PNG/BMP, and libjpeg `Image.draft()` DCT downsampling (`1/2`, `1/4`, `1/8`) for high-resolution 600 DPI JPEGs up to `100,000,000` raw pixels so decoded memory stays under `25,000,000` pixels before `LANCZOS` resizing above `2200 px` (`MAX_OCR_IMAGE_DIMENSION`, configurable via env).
- **Offline Tamil Font:** `app/templates/index.html` loads `NotoSansTamil-Regular.ttf` strictly from local `/static/fonts/` via `@font-face` in `style.css` (no Google Fonts CDN dependency).
- **Single `Upload Image` / `Replace Image` System Picker:** Uses one accessible file control (`<input type="file" accept="image/*,.png,.jpg,.jpeg,.bmp">`) labeled `Upload Image` before selection and `Replace Image` afterwards, allowing Android users to choose from Gallery, Photos, Downloads, Files, or Camera via the system picker (`PNG`, `JPG`, `JPEG`, `BMP` up to `10 MB`).
- **Final Enhanced Tamil Output & A4 Exports:** Automatically presents punctuation-enhanced Tamil Unicode output in the editable text area (`original_text` remains preserved in API responses) and exports consistent user-edited text to UTF-8 TXT, A4 DOCX, and A4 vector PDF.
- **Diagnostic Route & Retired `/api/predict`:** `GET /api/ocr/test_sample` is disabled by default (`404 DIAGNOSTIC_DISABLED`) unless `ENABLE_DIAGNOSTIC_ROUTES=1` or debug/testing mode is active. Retired `POST /api/predict` validates malformed/oversized/unsupported inputs (`400`/`413`/`415`) and otherwise returns HTTP `503` (`LEGACY_MODEL_REMOVED`). All full-page OCR features use `/api/ocr/preflight`, `/api/ocr/document`, and `/api/export/*`.
- **Termux `platform.system()` Note:** Antigravity Python 3.14 reports `platform.system() == 'Android'`, so `pdfplumber` in `requirements-dev.txt` (`platform_system != "Android"`) is automatically skipped; on standard Termux builds that report `'Linux'`, install only pure-Python packages from Step 1 rather than `pip install -r requirements-dev.txt`.
