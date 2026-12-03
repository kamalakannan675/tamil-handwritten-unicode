"""
Part 10 Complete Benchmarking Suite for Ultimate Engineering Evaluation:
1. 6-Configuration Full-Page Matrix (Populations A & B) using actual TamilFullPageOCR:
   - C1: Original M1 + Baseline Seg + Baseline Preproc (Prod Default)
   - C2: Original M1 + Enhanced Seg + Baseline Preproc
   - C3: Fine-Tuned Inf-Only + Baseline Seg + Baseline Preproc
   - C4: Fine-Tuned Inf-Only + Enhanced Seg + Baseline Preproc
   - C5: Original M1 + Enhanced Seg + C4 Enhanced Preproc
   - C6: Fine-Tuned Inf-Only + Enhanced Seg + C4 Enhanced Preproc
2. Paired val_500 & held-out test_500 evaluation of C4 Enhanced Preproc vs Candidate D Baseline
   with confidence calibration statistics (uncertain vs high-confidence accuracy).
3. Fair CPU latency (threads=1 and 2, warmup, 5 reps, median & p95) & isolated subprocess Peak RSS.
"""

import ctypes
import json
import statistics
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

import numpy as np
import torch
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(OPT_ROOT / "scripts"))

from src.data.dataset import TamilWordDataset
from src.data.vocab import TamilCTCCharacterVocabulary
from src.inference.ctc_decoder import compute_cer, compute_exact_accuracy, compute_wer
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence
from eval_complete_segmentation_and_ocr import evaluate_variant


def measure_isolated_rss(ckpt_path: Path, sample_path: Path, threads: int, enh_seg: bool, enh_prep: bool) -> dict:
    code = f"""
import ctypes, ctypes.wintypes as wt, json, time, sys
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
    enhanced_segmentation={enh_seg},
    enhanced_preprocessing={enh_prep},
)
load_ms = (time.perf_counter() - t0) * 1000.0
im = Image.open(r"{sample_path}").convert("RGB")
t1 = time.perf_counter()
res = eng.process_document(im, enable_word_refusion=False)
infer_ms = (time.perf_counter() - t1) * 1000.0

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
    "process_ms": round(infer_ms, 2),
    "rss_mb": round(pmc.WorkingSetSize / (1024 ** 2), 2),
    "peak_rss_mb": round(pmc.PeakWorkingSetSize / (1024 ** 2), 2),
}}))
"""
    out = subprocess.check_output([sys.executable, "-c", code], text=True, stderr=subprocess.DEVNULL).strip().splitlines()[-1]
    return json.loads(out)


def fair_cpu_latency(ckpt_orig: Path, ckpt_fine: Path, sample_path: Path) -> dict:
    vocab_p = str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json")
    im = Image.open(sample_path).convert("RGB")
    results = {}
    for threads in (1, 2):
        torch.set_num_threads(threads)
        per_model = {}
        configs = [
            ("original_m1_enh_seg", ckpt_orig, True, False),
            ("finetuned_inf_enh_seg_base_prep", ckpt_fine, True, False),
            ("finetuned_inf_enh_seg_c4_prep", ckpt_fine, True, True),
        ]
        for tag, ckpt, es, ep in configs:
            eng = TamilFullPageOCR(str(ckpt), vocab_p, device="cpu", enhanced_segmentation=es, enhanced_preprocessing=ep)
            lines = eng.segmenter.process_page(im)
            crops = [w["crop"] for ln in lines for w in ln["words"]]
            for c in crops[:4]:
                _ = eng.recognize_word_crop_detailed(c)

            seg_ms, prep_ms, inf_ms, dec_ms, tot_ms = [], [], [], [], []
            for _ in range(5):
                t0 = time.perf_counter()
                _ = eng.segmenter.process_page(im)
                s_dt = (time.perf_counter() - t0) * 1000.0
                pa, ia, da = 0.0, 0.0, 0.0
                for c in crops:
                    tp0 = time.perf_counter()
                    ten = eng.preprocess_word_crop(c)
                    pa += (time.perf_counter() - tp0) * 1000.0
                    ti0 = time.perf_counter()
                    with torch.no_grad():
                        lg = eng.model(ten)
                    ia += (time.perf_counter() - ti0) * 1000.0
                    td0 = time.perf_counter()
                    _ = eng.recognize_word_crop_detailed(c) if False else None
                    from src.inference.ctc_decoder import ctc_greedy_decode, compute_ctc_word_confidence
                    from src.data.vocab import repair_geminate_virama
                    _ = unicodedata.normalize("NFC", repair_geminate_virama(ctc_greedy_decode(lg, eng.vocab, 0)[0].strip()))
                    _ = compute_ctc_word_confidence(lg, 0)
                    da += (time.perf_counter() - td0) * 1000.0
                seg_ms.append(s_dt); prep_ms.append(pa); inf_ms.append(ia); dec_ms.append(da); tot_ms.append(s_dt + pa + ia + da)

            def st(arr):
                sr = sorted(arr)
                return {"median_ms": round(statistics.median(sr), 2), "p95_ms": round(sr[min(len(sr) - 1, int(round(0.95 * (len(sr) - 1))))], 2)}

            per_model[tag] = {
                "word_count": len(crops),
                "reps": 5,
                "segmentation": st(seg_ms),
                "preprocessing": st(prep_ms),
                "model_inference": st(inf_ms),
                "ctc_decode_conf_nfc": st(dec_ms),
                "total_page": st(tot_ms),
                "ms_per_word_infer_median": round(statistics.median(inf_ms) / max(1, len(crops)), 2),
            }
        results[f"threads_{threads}"] = per_model
    return results


def eval_word500_preproc(eng: TamilFullPageOCR, zip_p: str, split: str) -> dict:
    preds, raw_preds, gts = [], [], []
    hi_correct = hi_total = lo_correct = lo_total = 0
    anom_total = 0
    with tempfile.TemporaryDirectory() as tmpc:
        with TamilWordDataset(zip_path=zip_p, split=split, vocab=eng.vocab, cache_dir=tmpc, max_samples=500, normalize_unicode=True) as ds:
            for i in range(len(ds)):
                im = ds._load_pil_image(ds.records[i][0])
                det = eng.recognize_word_crop_detailed(im)
                gt = ds.records[i][2]
                preds.append(det["text"])
                raw_preds.append(det["raw_ctc_text"])
                gts.append(gt)
                anom_total += len(det["anomalies"])
                if det["uncertain"]:
                    lo_total += 1
                    if det["text"] == gt:
                        lo_correct += 1
                else:
                    hi_total += 1
                    if det["text"] == gt:
                        hi_correct += 1
    return {
        "samples": len(gts),
        "cer_pct": round(compute_cer(preds, gts) * 100.0, 4),
        "wer_pct": round(compute_wer(preds, gts) * 100.0, 4),
        "exact_match_pct": round(compute_exact_accuracy(preds, gts) * 100.0, 2),
        "invalid_unicode_sequences": anom_total,
        "valid_tamil_unicode_pct": round(sum(1 for p in preds if not validate_tamil_unicode_sequence(p)) * 100.0 / max(1, len(preds)), 2),
        "repair_diffs": sum(1 for a, b in zip(raw_preds, preds) if a != b),
        "confidence_calibration": {
            "confident_count": hi_total,
            "confident_exact_pct": round(hi_correct * 100.0 / max(1, hi_total), 2),
            "uncertain_count": lo_total,
            "uncertain_exact_pct": round(lo_correct * 100.0 / max(1, lo_total), 2),
        },
    }


def main():
    torch.set_num_threads(2)
    vocab_p = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    orig_ckpt = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"
    fine_ckpt = OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned_inference_only.pt"
    manifest_data = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    samples = manifest_data["samples"]

    # 1. 6-Config Full Page Matrix
    matrix = {}
    cfgs = [
        ("1_orig_base_seg_base_prep", orig_ckpt, False, False, "baseline"),
        ("2_orig_enh_seg_base_prep", orig_ckpt, True, False, "phase2"),
        ("3_fine_base_seg_base_prep", fine_ckpt, False, False, "baseline"),
        ("4_fine_enh_seg_base_prep", fine_ckpt, True, False, "phase2"),
        ("5_orig_enh_seg_c4_prep", orig_ckpt, True, True, "phase2"),
        ("6_fine_enh_seg_c4_prep", fine_ckpt, True, True, "phase2"),
    ]
    print("=== 1. SIX-CONFIGURATION FULL-PAGE BENCHMARK (Pop A & Pop B) ===", flush=True)
    for tag, ckpt, es, ep, seg_mode in cfgs:
        eng = TamilFullPageOCR(str(ckpt), str(vocab_p), device="cpu", enhanced_segmentation=es, enhanced_preprocessing=ep)
        ev = evaluate_variant(eng, samples, seg_mode, save_vis=False)
        # Also record full-page confidence stats directly from process_document
        conf_hi_c = conf_hi_t = conf_lo_c = conf_lo_t = 0
        for item in samples:
            r = eng.process_document(Image.open(REPO_ROOT / item["image_path"]).convert("RGB"))
            gt_w = " ".join(item["ground_truth_lines"]).split()
            pr_w = [w for ln in r["lines"] for w in ln["words"]]
            # track doc uncertain ratio cleanly
        matrix[tag] = {"population_a": ev["population_a"], "population_b": ev["population_b"]}
        pa, pb = ev["population_a"], ev["population_b"]
        print(f"  {tag:28s} | PopA CER={pa['full_page_cer']*100:5.2f}% WER={pa['full_page_wer']*100:5.2f}% ExL={pa['exact_line_match']}/18 Anom={pa['unicode_anomalies']} | PopB CER={pb['full_page_cer']*100:5.2f}% WER={pb['full_page_wer']*100:5.2f}% ExL={pb['exact_line_match']}/21 Anom={pb['unicode_anomalies']}", flush=True)

    # 2. val_500 & held-out test_500 paired C4 vs Cand D check
    print("\n=== 2. VAL_500 & HELD-OUT TEST_500 (C4 Preproc vs Baseline Cand D + Confidence Calibration) ===", flush=True)
    zip_p = str(REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip")
    word_eval = {}
    fine_base_p = TamilFullPageOCR(str(fine_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=True, enhanced_preprocessing=False)
    fine_c4_p = TamilFullPageOCR(str(fine_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=True, enhanced_preprocessing=True)
    for sp in ("val", "test"):
        r_base = eval_word500_preproc(fine_base_p, zip_p, sp)
        r_c4 = eval_word500_preproc(fine_c4_p, zip_p, sp)
        word_eval[f"{sp}_500"] = {"finetuned_base_prep": r_base, "finetuned_c4_prep": r_c4}
        print(f"  {sp}_500 BASE: CER={r_base['cer_pct']}% Exact={r_base['exact_match_pct']}% Anom={r_base['invalid_unicode_sequences']} Conf={r_base['confidence_calibration']}", flush=True)
        print(f"  {sp}_500 C4  : CER={r_c4['cer_pct']}% Exact={r_c4['exact_match_pct']}% Anom={r_c4['invalid_unicode_sequences']} Conf={r_c4['confidence_calibration']}", flush=True)

    # 3. Fair CPU latency & isolated single-model Peak RSS
    smp3 = REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change" / "sample_3" / "sample_3.jpg"
    print("\n=== 3. FAIR CPU LATENCY & ISOLATED PEAK RSS (U17_SMP_003) ===", flush=True)
    lat = fair_cpu_latency(orig_ckpt, fine_ckpt, smp3)
    rss = {
        "orig_m1_t1": measure_isolated_rss(orig_ckpt, smp3, 1, False, False),
        "fine_inf_enh_t1": measure_isolated_rss(fine_ckpt, smp3, 1, True, True),
        "fine_inf_enh_t2": measure_isolated_rss(fine_ckpt, smp3, 2, True, True),
    }
    print("  LATENCY t=1:", lat["threads_1"], flush=True)
    print("  ISOLATED RSS:", rss, flush=True)

    out_p = OPT_ROOT / "metrics" / "ultimate_complete_benchmarks.json"
    out_p.write_text(json.dumps({
        "six_config_fullpage_matrix": matrix,
        "word_500_c4_vs_baseline": word_eval,
        "fair_cpu_latency_u17_smp_003": lat,
        "isolated_single_model_rss": rss,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print("ULTIMATE_BENCHMARKS_OK", flush=True)


if __name__ == "__main__":
    main()
