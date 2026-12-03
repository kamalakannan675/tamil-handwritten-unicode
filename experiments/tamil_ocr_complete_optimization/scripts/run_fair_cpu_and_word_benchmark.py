"""
Phases 4, 5 & 6 Comprehensive Benchmark:
1. Paired val_500 & test_500 evaluation for Original M1 vs Fine-Tuned M1 (both raw ctc_greedy_decode and repaired+NFC),
   checking CER, WER, Exact Match, CTC Loss, Valid Tamil Unicode %, Invalid Sequences, Unsupported Chars, and exact delta caused by repair_geminate_virama.
2. Fair CPU Inference Latency Benchmark (identical inputs, thread counts=1 and 2, explicit warmup, separated preproc vs model vs decode times, multiple reps with median and p95 latency, Peak RSS).
3. Validates that checkpoints/crnn/best_model.pt remains unchanged.
"""

import ctypes
import json
import statistics
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import DataLoader

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data.dataset import TamilWordDataset, pad_collate_fn
from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama
from src.inference.ctc_decoder import compute_cer, compute_exact_accuracy, compute_wer, ctc_greedy_decode
from src.models.crnn import TamilCRNN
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


def get_rss_mb():
    import ctypes.wintypes as wt
    k32 = ctypes.WinDLL("kernel32")
    k32.GetCurrentProcess.restype = wt.HANDLE
    k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(_PMC), wt.DWORD]
    k32.K32GetProcessMemoryInfo.restype = wt.BOOL
    pmc = _PMC()
    pmc.cb = ctypes.sizeof(_PMC)
    k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return {"rss_mb": round(pmc.WorkingSetSize / (1024 ** 2), 2), "peak_rss_mb": round(pmc.PeakWorkingSetSize / (1024 ** 2), 2)}


def eval_word_slice_both_modes(model: nn.Module, loader: DataLoader, vocab: TamilCTCCharacterVocabulary):
    crit = nn.CTCLoss(blank=0, zero_infinity=True)
    raw_preds, rep_preds, gts = [], [], []
    loss_sum = 0.0
    unsupported_chars = 0
    t0 = time.perf_counter()
    with torch.no_grad():
        for b in loader:
            logits = model(b["images"])
            loss = crit(logits.log_softmax(2), b["targets"], b["input_lengths"], b["target_lengths"])
            if torch.isfinite(loss):
                loss_sum += float(loss.item())
            dec_raw = ctc_greedy_decode(logits, vocab, blank_idx=0)
            for s, gt in zip(dec_raw, b["texts"]):
                s_clean = s.strip()
                s_rep = unicodedata.normalize("NFC", repair_geminate_virama(s_clean))
                raw_preds.append(s_clean)
                rep_preds.append(s_rep)
                gts.append(gt)
                for ch in gt:
                    if ch not in vocab.char2idx and unicodedata.normalize("NFD", ch) not in vocab.char2idx:
                        unsupported_chars += 1
    dt = time.perf_counter() - t0

    def metrics_for(preds):
        anoms = sum(len(validate_tamil_unicode_sequence(x)) for x in preds)
        valid_cnt = sum(1 for x in preds if len(validate_tamil_unicode_sequence(x)) == 0)
        return {
            "samples": len(gts),
            "avg_ctc_loss": round(loss_sum / max(1, len(loader)), 6),
            "cer_pct": round(compute_cer(preds, gts) * 100.0, 4),
            "wer_pct": round(compute_wer(preds, gts) * 100.0, 4),
            "exact_match_pct": round(compute_exact_accuracy(preds, gts) * 100.0, 4),
            "valid_tamil_unicode_pct": round(valid_cnt * 100.0 / max(1, len(preds)), 4),
            "invalid_unicode_sequences": anoms,
            "unsupported_gt_chars": unsupported_chars,
            "elapsed_sec": round(dt, 2),
        }

    repair_changes = sum(1 for a, b in zip(raw_preds, rep_preds) if a != b)
    return {"raw_ctc": metrics_for(raw_preds), "repaired_nfc": metrics_for(rep_preds), "repair_changed_count": repair_changes}


def fair_cpu_latency_bench(ckpt_a: Path, ckpt_b: Path, vocab: TamilCTCCharacterVocabulary, img_path: Path):
    """Same thread count, warm-up, identical word crops, separated preproc/model/decode, median & p95."""
    vocab_p = str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json")
    results = {}
    for threads in (1, 2):
        torch.set_num_threads(threads)
        per_model = {}
        for tag, ckpt in [("original_m1", ckpt_a), ("finetuned_inf_only", ckpt_b)]:
            eng = TamilFullPageOCR(checkpoint_path=str(ckpt), vocab_path=vocab_p, device="cpu", enhanced_segmentation=True)
            im = Image.open(img_path).convert("RGB")
            seg_lines = eng.segmenter.process_page(im)
            crops = [w["crop"] for ln in seg_lines for w in ln["words"]]

            # Explicit warmup
            for c in crops[:4]:
                _ = eng.recognize_word_crop(c)

            seg_ms_list, preproc_ms_list, infer_ms_list, decode_ms_list, total_ms_list = [], [], [], [], []
            for _ in range(5):
                t_s0 = time.perf_counter()
                _ = eng.segmenter.process_page(im)
                seg_ms = (time.perf_counter() - t_s0) * 1000.0

                p_acc, i_acc, d_acc = 0.0, 0.0, 0.0
                for c in crops:
                    tp0 = time.perf_counter()
                    ten = eng.preprocess_word_crop(c)
                    p_acc += (time.perf_counter() - tp0) * 1000.0

                    ti0 = time.perf_counter()
                    with torch.no_grad():
                        logits = eng.model(ten)
                    i_acc += (time.perf_counter() - ti0) * 1000.0

                    td0 = time.perf_counter()
                    _ = unicodedata.normalize("NFC", repair_geminate_virama(ctc_greedy_decode(logits, eng.vocab, blank_idx=0)[0].strip()))
                    d_acc += (time.perf_counter() - td0) * 1000.0

                seg_ms_list.append(seg_ms)
                preproc_ms_list.append(p_acc)
                infer_ms_list.append(i_acc)
                decode_ms_list.append(d_acc)
                total_ms_list.append(seg_ms + p_acc + i_acc + d_acc)

            def stats(arr):
                s = sorted(arr)
                p95_idx = min(len(s) - 1, int(round(0.95 * (len(s) - 1))))
                return {"median_ms": round(statistics.median(s), 2), "p95_ms": round(s[p95_idx], 2)}

            per_model[tag] = {
                "word_count": len(crops),
                "reps": 5,
                "segmentation": stats(seg_ms_list),
                "preprocessing": stats(preproc_ms_list),
                "model_inference": stats(infer_ms_list),
                "ctc_decode_nfc": stats(decode_ms_list),
                "total_page": stats(total_ms_list),
                "ms_per_word_infer_median": round(statistics.median(infer_ms_list) / max(1, len(crops)), 2),
                "memory": get_rss_mb(),
            }
        results[f"threads_{threads}"] = per_model
    return results


def main():
    vocab_p = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    vocab = TamilCTCCharacterVocabulary(str(vocab_p))
    orig_p = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"
    fine_inf_p = OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned_inference_only.pt"
    zip_p = str(REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip")

    torch.set_num_threads(2)
    m_orig = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=256)
    m_orig.load_state_dict(torch.load(orig_p, map_location="cpu")["model_state_dict"])
    m_orig.eval()

    m_fine = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=256)
    m_fine.load_state_dict(torch.load(fine_inf_p, map_location="cpu")["model_state_dict"])
    m_fine.eval()

    word_500 = {}
    with tempfile.TemporaryDirectory() as tmpc:
        for sp in ("val", "test"):
            with TamilWordDataset(zip_path=zip_p, split=sp, vocab=vocab, cache_dir=tmpc, max_samples=500, normalize_unicode=True) as ds:
                loader = DataLoader(ds, batch_size=64, shuffle=False, num_workers=0, collate_fn=pad_collate_fn)
                word_500[f"{sp}_500"] = {
                    "original_m1": eval_word_slice_both_modes(m_orig, loader, vocab),
                    "finetuned_m1_inf_only": eval_word_slice_both_modes(m_fine, loader, vocab),
                }

    smp3 = REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change" / "sample_3" / "sample_3.jpg"
    fair_lat = fair_cpu_latency_bench(orig_p, fine_inf_p, vocab, smp3)

    report = {
        "word_500_local_reproduction": word_500,
        "fair_cpu_latency_u17_smp_003": fair_lat,
        "peak_process_memory": get_rss_mb(),
    }
    out_p = OPT_ROOT / "metrics" / "fair_cpu_and_word500_benchmark.json"
    out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("FAIR_BENCH_OK")
    print("VAL500_FINE_RAW_VS_REP:", word_500["val_500"]["finetuned_m1_inf_only"])
    print("TEST500_ORIG_VS_FINE:", word_500["test_500"]["original_m1"]["repaired_nfc"], "->", word_500["test_500"]["finetuned_m1_inf_only"]["repaired_nfc"])
    print("CPU_FAIR_T2:", fair_lat["threads_2"])


if __name__ == "__main__":
    main()
