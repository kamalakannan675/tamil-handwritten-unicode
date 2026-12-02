"""Phase 10 Local CPU Inference Profiling Benchmark (Intel Pentium, 4 GB RAM Host)."""

import ctypes
import gc
import json
import sys
import time
from pathlib import Path

import torch

REPO_ROOT = Path(__file__).resolve().parents[3]
EXP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.ocr.full_page_ocr import TamilFullPageOCR


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def get_rss_mb():
    import ctypes.wintypes as wt
    k32 = ctypes.WinDLL("kernel32")
    k32.GetCurrentProcess.restype = wt.HANDLE
    k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(_PROCESS_MEMORY_COUNTERS), wt.DWORD]
    k32.K32GetProcessMemoryInfo.restype = wt.BOOL
    pmc = _PROCESS_MEMORY_COUNTERS()
    pmc.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
    k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return round(pmc.WorkingSetSize / (1024 * 1024), 2), round(pmc.PeakWorkingSetSize / (1024 * 1024), 2)


def main():
    ckpt = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"
    vocab = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    sample_imgs = [
        REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change" / "sample_1" / "sample_1.jpg",
        REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change" / "sample_3" / "sample_3.jpg",
        REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change" / "sample_5" / "sample_5.jpg",
    ]

    rss_before_load, peak_before = get_rss_mb()
    t0 = time.perf_counter()
    engine = TamilFullPageOCR(checkpoint_path=str(ckpt), vocab_path=str(vocab), device="cpu")
    load_sec = round(time.perf_counter() - t0, 3)
    rss_after_load, peak_after_load = get_rss_mb()

    # Warm once
    _ = engine.process_document(str(sample_imgs[0]))

    thread_results = {}
    for n_threads in (1, 2, 4):
        torch.set_num_threads(n_threads)
        per_doc_ms = []
        for p in sample_imgs:
            td0 = time.perf_counter()
            res = engine.process_document(str(p))
            gc.collect()
            per_doc_ms.append({
                "sample": p.name,
                "lines": res["total_lines"],
                "words": res["total_words"],
                "ms": round((time.perf_counter() - td0) * 1000.0, 2),
            })
        rss_now, peak_now = get_rss_mb()
        thread_results[f"threads_{n_threads}"] = {
            "num_threads": n_threads,
            "docs": per_doc_ms,
            "total_ms": round(sum(d["ms"] for d in per_doc_ms), 2),
            "rss_mb": rss_now,
            "peak_rss_mb": peak_now,
        }
        print(f"[threads={n_threads}] total_ms={thread_results[f'threads_{n_threads}']['total_ms']}, peak_rss={peak_now} MB")

    out = {
        "benchmark_date": "2026-12-02",
        "model_load_seconds": load_sec,
        "rss_before_load_mb": rss_before_load,
        "rss_after_load_mb": rss_after_load,
        "peak_after_load_mb": peak_after_load,
        "thread_benchmarks": thread_results,
    }
    out_p = EXP_ROOT / "metrics" / "local_cpu_profile.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Saved CPU profile to {out_p}")


if __name__ == "__main__":
    main()
