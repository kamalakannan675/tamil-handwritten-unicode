# Android / Termux Performance & Export Validation Report

## 1. Device & Runtime Environment
- **Device:** Redmi Note 10 Lite, Android 12, 6 GB RAM (ARM64 / `aarch64`)
- **Runtime:** Python `3.14.10`, PyTorch `2.15.0` (CPU inference, `TORCH_NUM_THREADS=1`), Flask `3.1.3`
- **Active Checkpoint:** `checkpoints/crnn/best_model_finetuned_inference_only.pt` (`17,425,083` bytes, SHA-256 `04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392`)
- **Vocabulary:** `reports/tamil_ctc_char_vocab.json` (`73` classes, SHA-256 `421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7`)

## 2. Live HTTP Benchmark (`bash android_server.sh start`, PID `17318`, `127.0.0.1:8000`)
Process memory read directly from `/proc/17318/status` (`VmRSS` and `VmHWM` include native C++/PyTorch memory, not just Python heap allocations):
- **After Model Initialization (`/api/health` in `0.334s`):** `VmRSS = 268.05 MB`, `VmHWM = 284.37 MB`

| Sample | JPEG Draft / Size | Preflight (s) | Full-Page OCR (s) | TXT Export (s) | DOCX Export (s) | PDF Export (s) | Process `VmRSS` | Process `VmHWM` |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Sample 1 | `1/2` -> `1556x2200` | 1.46 | 9.08 | 0.01 | 0.25 | 3.28 | 336.40 MB | 376.61 MB |
| Sample 2 | `1/2` -> `1556x2200` | 1.16 | 9.22 | 0.01 | 0.12 | 1.26 | 336.49 MB | 424.57 MB |
| Sample 3 | `1/2` -> `1556x2200` | 1.11 | 8.75 | 0.01 | 0.12 | 1.16 | 337.84 MB | 424.57 MB |
| Sample 4 | `1/2` -> `1556x2200` | 1.10 | 10.75 | 0.01 | 0.13 | 1.34 | 338.85 MB | 426.73 MB |

*(Export timings include verifying edit reflection via appended `[Edited Check]`, UTF-8 TXT fidelity, A4 `8.27 x 11.69 in` DOCX & PDF page sizes, and valid vector rendering.)*

## 3. Production vs. Base M1 Inference Latency (`analyze_errors.py`, CPU direct)
- Production M1 Epoch 6 (`best_model_finetuned_inference_only.pt`): `8.90s` (S1), `8.35s` (S2), `7.98s` (S3), `10.14s` (S4)
- Base M1 Epoch 21 (`best_model.pt`): `8.56s` (S1), `8.21s` (S2), `8.10s` (S3), `10.29s` (S4)
- **Peak RSS Headroom:** Peak `VmHWM = 426.73 MB` remains safely within a 6 GB Android device budget (`~1,235 MB` Linux `MemAvailable` prior to run).
