# Local CPU Performance & Memory Optimization Report (Phase 2)

- **Artifact:** `metrics/cpu_benchmark_phase2.json`
- **Hardware:** Windows `win32`, `3.83 GB` RAM, `2` logical CPU threads (`torch 2.14.0+cpu`)
- **Production Budget Target:** Render Free Tier `512 MB` RAM limit

---

## 1. PyTorch CPU Thread Scaling (`U17_SMP_003`, `22` Words x `3` Repeats = `66` Forward Passes)

| `torch.set_num_threads` | Total Time (`ms`) | `ms / word` | Est. `ms / page` | Working Set RSS | Peak RSS |
|---:|---:|---:|---:|---:|---:|
| **`1`** | `5,535.30` | `83.87` | `1,845.10` | `210.21 MB` | **`392.95 MB`** |
| **`2` *(Optimal on 2-core host)*** | **`4,252.30`** | **`64.43`** | **`1,417.43`** | `214.65 MB` | **`392.95 MB`** |
| **`4` *(Oversubscribed)*** | `9,159.04` | `138.77` | `3,053.01` | `228.13 MB` | **`392.95 MB`** |

- Setting threads equal to physical core count (`2`) reduces inference latency by `23.2%` vs 1 thread (`83.87 -> 64.43 ms/word`) and avoids the `2.15x` thread-contention penalty seen at `4` threads (`138.77 ms/word`).

---

## 2. Full-Page Pipeline Memory & Latency (`full_page_phase2_comparison.json`)

- **Population B Warm Enhanced Pipeline (`6` docs):** **`1,214.26 ms/doc`** average (`479.12 ms` on `SMP_009`, `693.55 ms` on `SMP_002`, `843.48 ms` on `SMP_001`, `1,391.69 ms` on `SMP_003`, `1,763.10 ms` on `SMP_005`, `2,114.65 ms` on `SMP_006`).
- **Peak Process RSS:** **`392.95 MB`** across full multi-megapixel document inference (`<= 76.7%` of Render `512 MB` RAM limit, safely eliminating 502 OOM kills).

---

## 3. Dataset Streaming RAM Verification (`src/data/dataset.py`)

- Replacing `io.BytesIO` buffering (`~3.75 GB` nested ZIP risk) with disk-backed `4 MB` chunk streaming reduced end-to-end `val.zip` (`572 MB`) + `train` DataLoader (`batch_size=8`) Peak RSS to **`212.86 MB`** (`val`) and **`223.83 MB`** (`train`), easily running inside the `3.83 GB` local host and any `<= 2 GB` training container.
