# Phase 10 — Local CPU Inference Performance Report

- **Benchmark Date:** 2026-12-02
- **Hardware Verified:** Intel64 Family 6 Model 165 Stepping 3 (4 logical cores, Pentium-class CPU), `3.83 GB` physical RAM, Windows 11, PyTorch `2.14.0+cpu`
- **Production Model Evaluated:** `checkpoints/crnn/best_model.pt` (`CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB`)
- **Benchmark Script:** `experiments/m1_accuracy_optimization/scripts/benchmark_cpu_inference.py`
- **Machine-Readable Metrics:** `experiments/m1_accuracy_optimization/metrics/local_cpu_profile.json`

---

## 1. Model Loading & Memory Footprint

Measured using Windows `K32GetProcessMemoryInfo` (`WorkingSetSize` / `PeakWorkingSetSize`):
- **Before `TamilFullPageOCR` load:** `191.27 MB` RSS
- **Model + Vocab load duration (`TamilFullPageOCR`):** `1.191 s` (after PyTorch already imported)
- **After M1 weight load:** `226.50 MB` RSS (`+35.23 MB` incremental RAM for M1 weights + structures)

---

## 2. Full-Page Multi-Thread CPU Scaling Benchmark (`sample_1`, `sample_3`, `sample_5`)

All three representative multi-line full-page captures (`48` total segmented word boxes across `12` lines) were executed sequentially (`batch_size=1`, explicit `gc.collect()` after each document) across `torch.set_num_threads(1 | 2 | 4)`:

| Setting | `sample_1.jpg` (3L/12W) | `sample_3.jpg` (5L/24W) | `sample_5.jpg` (4L/12W) | Total (3 Docs) | Final RSS | Peak RSS |
|---|---:|---:|---:|---:|---:|---:|
| `threads=1` *(Prod Default)* | `868.01 ms` | `2011.76 ms` | `4179.44 ms` | **`7059.21 ms`** | `329.17 MB` | `460.63 MB` |
| `threads=2` | `1510.12 ms` | `1760.22 ms` | `2405.41 ms` | **`5675.75 ms`** | `260.72 MB` | `460.63 MB` |
| `threads=4` | `1154.33 ms` | `1976.97 ms` | `1783.00 ms` | **`4914.30 ms`** | `312.00 MB` | `460.63 MB` |

---

## 3. Word-Crop Throughput on Local CPU

Measured via `eval_word_baseline_and_ablations.py` on `val` (`n=500`, `batch_size=32`, `torch.set_num_threads(1)`):
- **Throughput:** `3.05 samples/sec` (`163.679 s` total; `139.455 s` model forward)
- **Peak RSS:** `777.82 MB`

---

## 4. Compatibility Conclusions for 4 GB RAM Systems

1. **Full-Page Single-Document Inference Fits Safely Inside 4 GB RAM:** Sequential execution with `batch_size=1` and `gc.collect()` maintains **`460.63 MB` Peak RSS** (~`11.7%` of `3.83 GB` physical RAM) across high-resolution captures (`2991x3756` `sample_5.jpg`), confirming compatibility with 4 GB RAM laptops and 512 MB–1 GB cloud containers when cold-loaded.
2. **Thread Tuning Insight:** On a 4-core local Windows CPU, `torch.set_num_threads(4)` reduces total 3-page latency by **`30.4%`** (`7059.21 ms -> 4914.30 ms`) with **no increase in Peak RSS** (`460.63 MB`), whereas single-thread `torch.set_num_threads(1)` remains preferable on single-vCPU 512 MB Render free-tier containers (`gunicorn.conf.py`) to avoid thread-pool memory overhead.
3. **Training & Large Batch Dataset Loading Do NOT Fit Locally:** Streaming `datasets/raw/tamil_word_dataset.zip`'s `3.75 GB` nested `train.zip` via `io.BytesIO` in `src/data/dataset.py` exceeds 3.83 GB host RAM, requiring either pre-extracted `extracted_dir` or cloud GPU hardware for full evaluation/training.
