# Dependency Inventory & Android ARM64 Audit

**Audit Date:** 2026-12-05  
**Platform:** Android 12 (ARM64 / `aarch64`, Redmi Note 10 Lite, 6 GB RAM)  
**Python:** `3.14.10`

---

## 1. Installed & Verified Android Environment

### Native Android ARM64 Packages (`pkg`)
| Package | Version | Purpose | Required for Runtime? |
|---|---|---|---|
| `python` | `3.14.10-2` | Core Python interpreter | Yes |
| `python-pip` | `26.3-1` | Pure-Python package installer | Dev/Setup |
| `git` | `2.56.0` | Version control (with `git-lfs-filter-process` wrapper in `$PREFIX/bin`) | Dev/Setup |
| `git-lfs` | `3.8.1` | Large checkpoint retrieval (`GODEBUG=netdns=cgo`) | Setup |
| `python-torch` | `2.15.0` | CPU PyTorch inference (`TamilCRNN`, `uTHCDNet`) | **Yes** |
| `python-numpy` | `2.5.5` | Array operations & Otsu/projection segmentation | **Yes** |
| `python-pillow` | `13.0.0` | Image decoding, EXIF transpose, resizing | **Yes** |
| `python-scipy` | `1.18.1-1` | `scipy.ndimage.label` connected components | Optional speedup (BFS fallback exists) |
| `matplotlib` | `3.11.2-2` | `Agg`/`PdfPages` vector PDF export engine | **Yes** (PDF export) |
| `python-lxml` | `6.2.1` | XML engine required by `python-docx` | **Yes** (DOCX export) |
| `python-cryptography` | `51.0.1` | Installed during PDF audit | Optional |

### Pure-Python & Pre-Built Android Wheels (`pip`)
| Package | Version | Purpose | Required for Runtime? |
|---|---|---|---|
| `Flask` (+ `Werkzeug`, `Jinja2`, `MarkupSafe 3.0.4`, `click`, `blinker`, `itsdangerous`) | `3.1.3` | Web server, templates & REST APIs | **Yes** |
| `fonttools` | `4.69.1` | OpenType `GSUB`/CMap inspection for Tamil PDF `/ToUnicode` repair | **Yes** (PDF export) |
| `python-docx` (+ `typing_extensions 4.16.0`) | `1.2.0` | Word `.docx` export with `w:cs` complex-script XML | **Yes** (DOCX export) |
| `cycler`, `pyparsing`, `python-dateutil`, `tzdata` | `0.12.1` / `3.3.3` / `4.0.0` / `2026.6` | Runtime dependencies of Termux `matplotlib` | **Yes** (PDF export) |
| `pytest` (+ `iniconfig`, `packaging`, `pluggy`, `pygments`) | `9.2.0` | Automated unit/integration test runner | Testing |
| `pypdfium2` (+ `charset-normalizer`) | `5.15.2` / `3.5.3` | Android-wheel PDF rendering & Tamil text extraction verification | Testing |

---

## 2. `requirements.txt` Audit (Desktop/Render vs. Android)

`requirements.txt` remains preserved for Render (`Python 3.10.12` + `gunicorn app.main:app --config gunicorn.conf.py`), while Android uses `docs/ANDROID_MOBILE_SETUP.md`:
- **`torch>=2.0.0` CPU index (`--extra-index-url https://download.pytorch.org/whl/cpu`):** Does not ship Android Bionic ARM64 wheels; satisfied by Termux `pkg install python-torch`.
- **`h5py>=3.8.0`:** Only used by legacy uTHCD HDF5 loader/scripts (`model/dataset.py`, `model/train.py`, `model/evaluate.py`, `tests/test_dataset.py`, `scripts/*`). Not needed for M1 runtime; omitted on mobile.
- **`scikit-learn>=1.2.0`:** Only used by `model/evaluate.py` metrics. Not needed for M1 runtime; omitted on mobile.
- **`torchvision>=0.15.0`:** Only used by `model/augmentation.py` (`tests/test_augmentation.py`). Pulls `ffmpeg`; omitted on mobile.
- **`reportlab>=4.0.0`:** Declared in `requirements.txt` but has **0 imports** across `app/`, `src/`, `model/`, and `tests/`. Omitted on mobile.
- **`gunicorn>=21.2.0`:** Production Linux WSGI container runner (Render); local Android development uses Flask via `android_server.sh` on `127.0.0.1:8000`.
- **Test-only missing deps:** `sympy` (triggered inside `torch.optim.Adam` during 2 backward-pass unit tests) and `pdfplumber` (depends on `pdfminer.six` $\to$ `cffi` compilation; replaced in Android verification by `pypdfium2`).
