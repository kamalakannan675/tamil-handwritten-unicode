"""Phase 4/6/8 Word-Crop Baseline & Ablation Evaluator on IIIT-INDIC-HW Splits."""

import ctypes
import hashlib
import json
import sys
import time
import unicodedata
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

REPO_ROOT = Path(__file__).resolve().parents[3]
EXP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(EXP_ROOT / "src"))

from src.data.dataset import TamilWordDataset, pad_collate_fn
from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama
from src.inference.ctc_decoder import (
    compute_cer,
    compute_exact_accuracy,
    compute_wer,
    ctc_greedy_decode,
    levenshtein_distance,
)
from src.models.crnn import TamilCRNN
from src.ocr.full_page_ocr import validate_tamil_unicode_sequence
from ctc_beam_search import ctc_prefix_beam_search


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


def get_peak_rss_mb() -> float:
    try:
        import ctypes.wintypes as wt
        k32 = ctypes.WinDLL("kernel32")
        k32.GetCurrentProcess.restype = wt.HANDLE
        k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(_PROCESS_MEMORY_COUNTERS), wt.DWORD]
        k32.K32GetProcessMemoryInfo.restype = wt.BOOL
        pmc = _PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
        if k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
            return pmc.PeakWorkingSetSize / (1024 * 1024)
    except Exception:
        pass
    return 0.0


def evaluate_word_split(split: str, extracted_dir: Path, max_samples: int, run_decoders: bool = True):
    torch.set_num_threads(1)
    ckpt_path = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"
    vocab_path = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    ckpt_sha = hashlib.sha256(ckpt_path.read_bytes()).hexdigest().upper()

    vocab = TamilCTCCharacterVocabulary()
    vocab.load_from_json(str(vocab_path))

    ckpt = torch.load(ckpt_path, map_location="cpu")
    model = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=ckpt.get("hidden_size", 256))
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    ds = TamilWordDataset(
        split=split,
        extracted_dir=str(extracted_dir),
        vocab=vocab,
        max_samples=max_samples if max_samples > 0 else None,
    )
    loader = DataLoader(ds, batch_size=32, shuffle=False, num_workers=0, collate_fn=pad_collate_fn)
    criterion = nn.CTCLoss(blank=0, zero_infinity=True)

    preds_raw_greedy: List[str] = []
    preds_norm_greedy: List[str] = []
    preds_beam3: List[str] = []
    preds_beam5: List[str] = []
    targets: List[str] = []
    sample_records: List[Dict] = []

    total_loss = 0.0
    loss_batches = 0
    t_greedy_sec = 0.0
    t_beam3_sec = 0.0
    t_beam5_sec = 0.0
    t_forward_sec = 0.0
    anomalies_greedy = 0

    t0 = time.perf_counter()
    with torch.no_grad():
        for b_idx, batch in enumerate(loader):
            images = batch["images"]
            tgts = batch["targets"]
            tgt_lens = batch["target_lengths"]
            inp_lens = batch["input_lengths"]
            texts = batch["texts"]
            paths = batch["img_paths"]

            tf0 = time.perf_counter()
            logits = model(images)
            t_forward_sec += time.perf_counter() - tf0

            log_probs = logits.log_softmax(2)
            loss = criterion(log_probs, tgts, inp_lens, tgt_lens)
            if torch.isfinite(loss):
                total_loss += float(loss.item())
                loss_batches += 1

            tg0 = time.perf_counter()
            dec_g = ctc_greedy_decode(logits, vocab, blank_idx=0)
            t_greedy_sec += time.perf_counter() - tg0

            if run_decoders:
                tb3 = time.perf_counter()
                dec_b3 = ctc_prefix_beam_search(logits, vocab, beam_width=3, apply_virama_repair=True)
                t_beam3_sec += time.perf_counter() - tb3

                tb5 = time.perf_counter()
                dec_b5 = ctc_prefix_beam_search(logits, vocab, beam_width=5, apply_virama_repair=True)
                t_beam5_sec += time.perf_counter() - tb5
            else:
                dec_b3, dec_b5 = dec_g, dec_g

            for i, (pg, gt, pth) in enumerate(zip(dec_g, texts, paths)):
                pg_raw = pg
                pg_norm = unicodedata.normalize("NFC", repair_geminate_virama(pg.strip()))
                preds_raw_greedy.append(pg_raw)
                preds_norm_greedy.append(pg_norm)
                targets.append(gt)
                anomalies_greedy += len(validate_tamil_unicode_sequence(pg_norm))
                if run_decoders:
                    preds_beam3.append(dec_b3[i])
                    preds_beam5.append(dec_b5[i])
                if len(sample_records) < 100 or pg_norm != gt:
                    if len(sample_records) < 300:
                        sample_records.append({
                            "image_path": pth,
                            "ground_truth": gt,
                            "greedy_raw": pg_raw,
                            "greedy_norm": pg_norm,
                            "beam_w3": dec_b3[i] if run_decoders else None,
                            "exact_match": pg_norm == gt,
                            "edit_distance": levenshtein_distance(list(pg_norm), list(gt)),
                        })

    total_elapsed = time.perf_counter() - t0
    peak_rss = get_peak_rss_mb()

    out = {
        "split": split,
        "num_samples": len(targets),
        "checkpoint_sha256": ckpt_sha,
        "avg_ctc_loss": total_loss / max(1, loss_batches),
        "greedy_raw": {
            "cer": compute_cer(preds_raw_greedy, targets),
            "wer": compute_wer(preds_raw_greedy, targets),
            "exact_match_accuracy": compute_exact_accuracy(preds_raw_greedy, targets),
        },
        "greedy_normalized": {
            "cer": compute_cer(preds_norm_greedy, targets),
            "wer": compute_wer(preds_norm_greedy, targets),
            "exact_match_accuracy": compute_exact_accuracy(preds_norm_greedy, targets),
            "unicode_anomalies": anomalies_greedy,
            "decode_seconds": round(t_greedy_sec, 4),
        },
        "forward_seconds": round(t_forward_sec, 3),
        "total_elapsed_seconds": round(total_elapsed, 3),
        "samples_per_second": round(len(targets) / max(1e-6, total_elapsed), 2),
        "peak_rss_mb": round(peak_rss, 2),
        "sample_predictions_head_and_errors": sample_records,
    }
    if run_decoders:
        out["beam_width_3"] = {
            "cer": compute_cer(preds_beam3, targets),
            "wer": compute_wer(preds_beam3, targets),
            "exact_match_accuracy": compute_exact_accuracy(preds_beam3, targets),
            "unicode_anomalies": sum(len(validate_tamil_unicode_sequence(p)) for p in preds_beam3),
            "decode_seconds": round(t_beam3_sec, 4),
        }
        out["beam_width_5"] = {
            "cer": compute_cer(preds_beam5, targets),
            "wer": compute_wer(preds_beam5, targets),
            "exact_match_accuracy": compute_exact_accuracy(preds_beam5, targets),
            "unicode_anomalies": sum(len(validate_tamil_unicode_sequence(p)) for p in preds_beam5),
            "decode_seconds": round(t_beam5_sec, 4),
        }
    return out


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["val", "test"], default="val")
    parser.add_argument("--max_samples", type=int, default=1000)
    parser.add_argument("--no_decoders", action="store_true")
    parser.add_argument("--out_json", type=str, required=True)
    args = parser.parse_args()

    ext_dir = REPO_ROOT / "isolated_files" / "datasets" / "extracted"
    if args.split == "test":
        ext_dir = REPO_ROOT / "isolated_files" / "datasets" / "scratch_m1_held_out_evaluation"

    res = evaluate_word_split(args.split, ext_dir, args.max_samples, run_decoders=not args.no_decoders)
    out_p = Path(args.out_json)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"[{args.split} n={res['num_samples']}] Loss={res['avg_ctc_loss']:.4f}, "
        f"GreedyCER={res['greedy_normalized']['cer']*100:.4f}%, "
        f"GreedyExact={res['greedy_normalized']['exact_match_accuracy']*100:.2f}%, "
        f"Speed={res['samples_per_second']} samp/s, PeakRSS={res['peak_rss_mb']} MB"
    )
    if "beam_width_3" in res:
        print(
            f"  Beam3 CER={res['beam_width_3']['cer']*100:.4f}%, Exact={res['beam_width_3']['exact_match_accuracy']*100:.2f}% ({res['beam_width_3']['decode_seconds']}s) | "
            f"Beam5 CER={res['beam_width_5']['cer']*100:.4f}%, Exact={res['beam_width_5']['exact_match_accuracy']*100:.2f}% ({res['beam_width_5']['decode_seconds']}s)"
        )


if __name__ == "__main__":
    main()
