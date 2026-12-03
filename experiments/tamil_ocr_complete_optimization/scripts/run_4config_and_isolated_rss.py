"""
Phase 6 (4-Configuration Full-Page Matrix) & Isolated Render-Style Peak RSS Benchmark:
Evaluates all 4 (Model x Segmentation) pairs across Population A (5 docs) and Population B (6 docs)
using Original M1 (`checkpoints/crnn/best_model.pt`) and Fine-Tuned Inference-Only M1
(`best_model_finetuned_inference_only.pt`), plus isolated subprocess Peak RSS for single-model deployment.
"""

import ctypes
import json
import subprocess
import sys
from pathlib import Path

import torch

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO_ROOT / "experiments" / "m1_cloud_finetuning_phase2" / "scripts"))

from src.ocr.full_page_ocr import TamilFullPageOCR
from eval_complete_segmentation_and_ocr import evaluate_variant


def measure_isolated_rss(ckpt_path: Path, sample_path: Path, threads: int = 1) -> dict:
    code = f"""
import ctypes, ctypes.wintypes as wt, json, time, sys
from pathlib import Path
import torch
from PIL import Image
torch.set_num_threads({threads})
sys.path.insert(0, r"{REPO_ROOT}")
from src.ocr.full_page_ocr import TamilFullPageOCR

class PMC(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
    ]

t0 = time.perf_counter()
eng = TamilFullPageOCR(
    checkpoint_path=r"{ckpt_path}",
    vocab_path=r"{REPO_ROOT / 'reports' / 'tamil_ctc_char_vocab.json'}",
    device="cpu",
    enhanced_segmentation=True,
)
load_ms = (time.perf_counter() - t0) * 1000.0
im = Image.open(r"{sample_path}").convert("RGB")
res = eng.process_document(im, enable_word_refusion=False)

k32 = ctypes.WinDLL("kernel32")
k32.GetCurrentProcess.restype = wt.HANDLE
k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(PMC), wt.DWORD]
k32.K32GetProcessMemoryInfo.restype = wt.BOOL
pmc = PMC()
pmc.cb = ctypes.sizeof(PMC)
k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
print(json.dumps({{
    "threads": {threads},
    "load_ms": round(load_ms, 2),
    "inference_ms": round(res.get("inference_ms", 0.0), 2),
    "rss_mb": round(pmc.WorkingSetSize / (1024 ** 2), 2),
    "peak_rss_mb": round(pmc.PeakWorkingSetSize / (1024 ** 2), 2),
}}))
"""
    out = subprocess.check_output([sys.executable, "-c", code], text=True, stderr=subprocess.DEVNULL).strip().splitlines()[-1]
    return json.loads(out)


def main():
    torch.set_num_threads(2)
    vocab_p = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    orig_ckpt = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"
    fine_inf_ckpt = OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned_inference_only.pt"
    manifest = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))

    orig_base_eng = TamilFullPageOCR(str(orig_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=False)
    orig_enh_eng = TamilFullPageOCR(str(orig_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=True)
    fine_base_eng = TamilFullPageOCR(str(fine_inf_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=False)
    fine_enh_eng = TamilFullPageOCR(str(fine_inf_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=True)

    r_orig_base = evaluate_variant(orig_base_eng, manifest["samples"], "baseline", save_vis=False)
    r_orig_enh = evaluate_variant(orig_enh_eng, manifest["samples"], "phase2", save_vis=False)
    r_fine_base = evaluate_variant(fine_base_eng, manifest["samples"], "baseline", save_vis=False)
    r_fine_enh = evaluate_variant(fine_enh_eng, manifest["samples"], "phase2", save_vis=False)

    smp3 = REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change" / "sample_3" / "sample_3.jpg"
    isolated_rss = {
        "original_m1_t1": measure_isolated_rss(orig_ckpt, smp3, threads=1),
        "finetuned_inf_only_t1": measure_isolated_rss(fine_inf_ckpt, smp3, threads=1),
        "finetuned_inf_only_t2": measure_isolated_rss(fine_inf_ckpt, smp3, threads=2),
    }

    report = {
        "four_config_matrix": {
            "orig_m1_baseline_seg": {"population_a": r_orig_base["population_a"], "population_b": r_orig_base["population_b"]},
            "orig_m1_enhanced_seg": {"population_a": r_orig_enh["population_a"], "population_b": r_orig_enh["population_b"]},
            "finetuned_m1_inf_only_baseline_seg": {"population_a": r_fine_base["population_a"], "population_b": r_fine_base["population_b"]},
            "finetuned_m1_inf_only_enhanced_seg": {"population_a": r_fine_enh["population_a"], "population_b": r_fine_enh["population_b"]},
        },
        "isolated_single_model_rss_u17_smp_003": isolated_rss,
    }
    out_p = OPT_ROOT / "metrics" / "four_config_and_isolated_rss.json"
    out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("4CONFIG_OK")
    for k, v in report["four_config_matrix"].items():
        pa, pb = v["population_a"], v["population_b"]
        print(f"  {k}: PopA CER={pa['full_page_cer']} WER={pa['full_page_wer']} Anom={pa['unicode_anomalies']} | PopB CER={pb['full_page_cer']} ExactL={pb['exact_line_match']} Anom={pb['unicode_anomalies']}")
    print("ISOLATED_RSS:", isolated_rss)


if __name__ == "__main__":
    main()
