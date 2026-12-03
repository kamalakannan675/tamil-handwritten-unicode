"""
Phase 2 Full-Page Baseline vs Enhanced Pipeline + Local CPU Thread Benchmark.

Measures exact baseline M1 (enhanced_segmentation=False) vs Phase 2 M1 + Enhanced
Segmentation (enhanced_segmentation=True) directly via TamilFullPageOCR, plus
torch CPU thread scaling (1, 2, 4) and Peak RSS memory.
"""

import ctypes
import json
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Dict, List

import torch
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[3]
P2_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.inference.ctc_decoder import levenshtein_distance
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence


class _PMC(ctypes.Structure):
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


def get_rss_mb() -> Dict[str, float]:
    try:
        import ctypes.wintypes as wt
        k32 = ctypes.WinDLL("kernel32")
        k32.GetCurrentProcess.restype = wt.HANDLE
        k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(_PMC), wt.DWORD]
        k32.K32GetProcessMemoryInfo.restype = wt.BOOL
        pmc = _PMC()
        pmc.cb = ctypes.sizeof(_PMC)
        if k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
            return {
                "rss_mb": round(pmc.WorkingSetSize / (1024 * 1024), 2),
                "peak_rss_mb": round(pmc.PeakWorkingSetSize / (1024 * 1024), 2),
            }
    except Exception:
        pass
    return {"rss_mb": 0.0, "peak_rss_mb": 0.0}


def score_full_page(engine: TamilFullPageOCR, samples: List[Dict[str, Any]], label: str) -> Dict[str, Any]:
    # One-time warmup on small synthetic image so cold-start imports do not skew doc 1 latency
    warm_im = Image.new("RGB", (200, 60), color=(255, 255, 255))
    engine.process_document(warm_im, enable_word_refusion=False)

    rows = []
    for item in samples:
        sid = item["sample_id"]
        img = Image.open(REPO_ROOT / item["image_path"]).convert("RGB")
        t0 = time.perf_counter()
        res = engine.process_document(img, enable_word_refusion=False)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        pred_lines = [unicodedata.normalize("NFC", ln.strip()) for ln in res.get("full_text", "").splitlines() if ln.strip()]
        gt_lines = [unicodedata.normalize("NFC", ln.strip()) for ln in item["ground_truth_lines"] if ln.strip()]
        gt_text = "\n".join(gt_lines)
        pred_text = "\n".join(pred_lines)

        ced = levenshtein_distance(list(pred_text), list(gt_text))
        gw = gt_text.split()
        pw = pred_text.split()
        wed = levenshtein_distance(pw, gw)

        dp = [[0] * (len(pw) + 1) for _ in range(len(gw) + 1)]
        for i in range(1, len(gw) + 1):
            for j in range(1, len(pw) + 1):
                sim = 1.0 - levenshtein_distance(list(pw[j - 1]), list(gw[i - 1])) / max(1, len(gw[i - 1]), len(pw[j - 1]))
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1] + (1 if sim >= 0.5 else 0))
        tp_w = dp[len(gw)][len(pw)]
        anom = sum(len(validate_tamil_unicode_sequence(ln)) for ln in pred_lines)

        rows.append({
            "sample_id": sid,
            "gt_lines": len(gt_lines),
            "pred_lines": len(pred_lines),
            "missed_lines": max(0, len(gt_lines) - len(pred_lines)),
            "false_lines": max(0, len(pred_lines) - len(gt_lines)),
            "exact_lines": sum(1 for i in range(min(len(gt_lines), len(pred_lines))) if gt_lines[i] == pred_lines[i]),
            "exact_doc": pred_text == gt_text,
            "gt_words": len(gw),
            "pred_words": len(pw),
            "tp_words": tp_w,
            "missed_words": len(gw) - tp_w,
            "false_words": len(pw) - tp_w,
            "gt_chars": len(gt_text),
            "char_ed": ced,
            "word_ed": wed,
            "cer": round(ced / max(1, len(gt_text)), 4),
            "wer": round(wed / max(1, len(gw)), 4),
            "anomalies": anom,
            "latency_ms": round(elapsed_ms, 2),
        })

    def aggregate(pop_ids: List[str]) -> Dict[str, Any]:
        sub = [r for r in rows if r["sample_id"] in pop_ids]
        gc = sum(r["gt_chars"] for r in sub)
        ced = sum(r["char_ed"] for r in sub)
        gw = sum(r["gt_words"] for r in sub)
        pw = sum(r["pred_words"] for r in sub)
        wed = sum(r["word_ed"] for r in sub)
        tp = sum(r["tp_words"] for r in sub)
        prec = tp / max(1, pw)
        rec = tp / max(1, gw)
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        return {
            "docs": len(sub),
            "cer": round(ced / max(1, gc), 4),
            "wer": round(wed / max(1, gw), 4),
            "word_precision": round(prec, 4),
            "word_recall": round(rec, 4),
            "word_f1": round(f1, 4),
            "gt_lines": sum(r["gt_lines"] for r in sub),
            "pred_lines": sum(r["pred_lines"] for r in sub),
            "missed_lines": sum(r["missed_lines"] for r in sub),
            "false_lines": sum(r["false_lines"] for r in sub),
            "exact_lines": sum(r["exact_lines"] for r in sub),
            "exact_docs": sum(1 for r in sub if r["exact_doc"]),
            "gt_words": gw,
            "pred_words": pw,
            "missed_words": sum(r["missed_words"] for r in sub),
            "false_words": sum(r["false_words"] for r in sub),
            "anomalies": sum(r["anomalies"] for r in sub),
            "avg_doc_ms": round(sum(r["latency_ms"] for r in sub) / max(1, len(sub)), 2),
        }

    pop_a = ["U17_SMP_001", "U17_SMP_002", "U17_SMP_003", "U17_SMP_005", "U17_SMP_006"]
    pop_b = pop_a + ["U17_SMP_009"]
    return {
        "mode": label,
        "memory": get_rss_mb(),
        "population_a": aggregate(pop_a),
        "population_b": aggregate(pop_b),
        "per_sample": rows,
    }


def benchmark_cpu_threads(engine: TamilFullPageOCR, sample_img: Image.Image) -> List[Dict[str, Any]]:
    lines = engine.segmenter.process_page(sample_img)
    tensors = [engine.preprocess_word_crop(w["crop"]) for ln in lines for w in ln["words"]]
    # Warmup
    with torch.no_grad():
        for t in tensors[:3]:
            engine.model(t)

    thread_results = []
    for nt in [1, 2, 4]:
        torch.set_num_threads(nt)
        t0 = time.perf_counter()
        with torch.no_grad():
            for _ in range(3):
                for t in tensors:
                    engine.model(t)
        total_ms = (time.perf_counter() - t0) * 1000.0
        n_calls = 3 * len(tensors)
        thread_results.append({
            "num_threads": nt,
            "words_evaluated": n_calls,
            "total_ms": round(total_ms, 2),
            "ms_per_word": round(total_ms / max(1, n_calls), 2),
            "ms_per_page_est": round((total_ms / 3.0), 2),
            "memory": get_rss_mb(),
        })
    return thread_results


def main():
    manifest = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    base_engine = TamilFullPageOCR(vocab_path="reports/tamil_ctc_char_vocab.json", device="cpu", enhanced_segmentation=False)
    enh_engine = TamilFullPageOCR(vocab_path="reports/tamil_ctc_char_vocab.json", device="cpu", enhanced_segmentation=True)

    res_base = score_full_page(base_engine, manifest["samples"], "production_baseline_m1")
    res_enh = score_full_page(enh_engine, manifest["samples"], "phase2_enhanced_segmentation_m1")

    fp_out = P2_ROOT / "metrics" / "full_page_phase2_comparison.json"
    fp_out.parent.mkdir(parents=True, exist_ok=True)
    fp_out.write_text(json.dumps({"baseline": res_base, "enhanced": res_enh}, indent=2), encoding="utf-8")

    # CPU thread scaling on U17_SMP_003 (5 lines, ~21 words)
    smp3 = Image.open(REPO_ROOT / manifest["samples"][2]["image_path"]).convert("RGB")
    cpu_bench = {
        "cpu_count_logical": torch.get_num_threads(),
        "torch_version": torch.__version__,
        "thread_scaling_u17_smp_003": benchmark_cpu_threads(enh_engine, smp3),
        "memory_after_benchmark": get_rss_mb(),
    }
    cpu_out = P2_ROOT / "metrics" / "cpu_benchmark_phase2.json"
    cpu_out.write_text(json.dumps(cpu_bench, indent=2), encoding="utf-8")

    for tag, d in [("BASELINE", res_base), ("ENHANCED", res_enh)]:
        pa, pb = d["population_a"], d["population_b"]
        print(f"{tag:10s} | PopA CER={pa['cer']*100:.2f}% WER={pa['wer']*100:.2f}% WF1={pa['word_f1']*100:.2f}% FL={pa['false_lines']} | PopB CER={pb['cer']*100:.2f}% WER={pb['wer']*100:.2f}% WF1={pb['word_f1']*100:.2f}% avg_ms={pb['avg_doc_ms']}")
    print("CPU_THREADS:", cpu_bench["thread_scaling_u17_smp_003"])


if __name__ == "__main__":
    main()
