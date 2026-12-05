"""Comprehensive Phase 4/6/7/8 Full-Page Benchmark Evaluator & Diagnostics."""

import ctypes
import hashlib
import json
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import torch
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[3]
EXP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(EXP_ROOT / "src"))

from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama
from src.inference.ctc_decoder import ctc_greedy_decode, levenshtein_distance
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence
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


def get_process_memory_mb() -> Tuple[float, float]:
    """Return (current_rss_mb, peak_rss_mb) on Windows via K32GetProcessMemoryInfo."""
    try:
        import ctypes.wintypes as wt
        k32 = ctypes.WinDLL("kernel32")
        k32.GetCurrentProcess.restype = wt.HANDLE
        k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(_PROCESS_MEMORY_COUNTERS), wt.DWORD]
        k32.K32GetProcessMemoryInfo.restype = wt.BOOL
        pmc = _PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
        if k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
            return pmc.WorkingSetSize / (1024 * 1024), pmc.PeakWorkingSetSize / (1024 * 1024)
    except Exception:
        pass
    return 0.0, 0.0


def preprocess_variant(
    pil_crop: Image.Image,
    target_height: int = 64,
    max_width: int = 512,
    stretch_mode: str = "candidate_d",
    resample_mode: str = "bilinear",
    pad_x_white: int = 0,
) -> torch.Tensor:
    gray = pil_crop.convert("L")
    if pad_x_white > 0:
        padded = Image.new("L", (gray.width + 2 * pad_x_white, gray.height), color=255)
        padded.paste(gray, (pad_x_white, 0))
        gray = padded

    orig_w, orig_h = gray.size
    arr = np.array(gray, dtype=np.float32)

    if stretch_mode == "candidate_d":
        ink_density = float(np.mean(arr < 128.0))
        p_lo_pct, p_hi_pct = (2, 98) if ink_density < 0.05 else (5, 95)
        p_low, p_high = np.percentile(arr, (p_lo_pct, p_hi_pct))
        if (p_high - p_low) > 15:
            arr = np.clip((arr - p_low) / (p_high - p_low) * 255.0, 0, 255)
    elif stretch_mode == "gentle_1_99":
        p_low, p_high = np.percentile(arr, (1, 99))
        if (p_high - p_low) > 15:
            arr = np.clip((arr - p_low) / (p_high - p_low) * 255.0, 0, 255)
    elif stretch_mode == "none":
        pass

    gray = Image.fromarray(arr.astype(np.uint8))
    new_w = max(16, min(max_width, int(round(orig_w * target_height / max(1, orig_h)))))
    if new_w % 4 != 0:
        new_w = ((new_w // 4) + 1) * 4

    interp = Image.Resampling.BICUBIC if resample_mode == "bicubic" else Image.Resampling.BILINEAR
    resized = gray.resize((new_w, target_height), interp)
    img_np = (255.0 - np.array(resized, dtype=np.float32)) / 255.0
    return torch.from_numpy(img_np).unsqueeze(0).unsqueeze(0)


def run_config_on_sample(
    engine: TamilFullPageOCR,
    img_path: Path,
    gt_lines: List[str],
    stretch_mode: str = "candidate_d",
    resample_mode: str = "bilinear",
    pad_x_white: int = 0,
    decoder_mode: str = "greedy",
) -> Dict[str, Any]:
    page_img = Image.open(img_path).convert("RGB")
    t0 = time.perf_counter()
    segmented_lines = engine.segmenter.process_page(page_img)
    t_seg = time.perf_counter() - t0

    pred_lines_raw: List[str] = []
    pred_lines_norm: List[str] = []
    pred_word_tokens: List[str] = []
    line_anomalies_total = 0

    t_ocr0 = time.perf_counter()
    for line in segmented_lines:
        raw_words_in_line: List[str] = []
        norm_words_in_line: List[str] = []
        for w_item in line["words"]:
            tensor = preprocess_variant(
                w_item["crop"],
                target_height=engine.target_height,
                max_width=engine.max_width,
                stretch_mode=stretch_mode,
                resample_mode=resample_mode,
                pad_x_white=pad_x_white,
            ).to(engine.device)

            with torch.no_grad():
                logits = engine.model(tensor)
                if decoder_mode == "greedy":
                    raw_dec = ctc_greedy_decode(logits, engine.vocab, blank_idx=0)[0]
                elif decoder_mode == "beam_w3":
                    raw_dec = ctc_prefix_beam_search(logits, engine.vocab, beam_width=3, apply_virama_repair=False)[0]
                elif decoder_mode == "beam_w5":
                    raw_dec = ctc_prefix_beam_search(logits, engine.vocab, beam_width=5, apply_virama_repair=False)[0]
                else:
                    raise ValueError(f"Unknown decoder_mode: {decoder_mode}")

            raw_clean = raw_dec.strip()
            norm_word = unicodedata.normalize("NFC", repair_geminate_virama(raw_clean))
            if raw_clean:
                raw_words_in_line.append(raw_clean)
            if norm_word:
                norm_words_in_line.append(norm_word)
                pred_word_tokens.append(norm_word)

        raw_line_str = " ".join(raw_words_in_line)
        norm_line_str = engine.assemble_line_words(norm_words_in_line)
        if norm_line_str:
            pred_lines_raw.append(raw_line_str)
            pred_lines_norm.append(norm_line_str)
            line_anomalies_total += len(validate_tamil_unicode_sequence(norm_line_str))
    t_ocr = time.perf_counter() - t_ocr0
    total_ms = (time.perf_counter() - t0) * 1000.0

    gt_lines_nfc = [unicodedata.normalize("NFC", ln.strip()) for ln in gt_lines if ln.strip()]
    gt_full_text = "\n".join(gt_lines_nfc)
    pred_full_text = "\n".join(pred_lines_norm)
    pred_full_raw = "\n".join(pred_lines_raw)

    # Full-page CER & WER include all lines/words (missed or extra count directly as errors)
    char_edit = levenshtein_distance(list(pred_full_text), list(gt_full_text))
    gt_char_len = max(1, len(gt_full_text))
    raw_char_edit = levenshtein_distance(list(pred_full_raw), list(gt_full_text))

    gt_words = gt_full_text.split()
    pred_words = pred_full_text.split()
    word_edit = levenshtein_distance(pred_words, gt_words)
    gt_word_len = max(1, len(gt_words))

    # Approximate word detection TP/FP/FN via token-level LCS/DP alignment (strictly bounded by counts)
    # Using exact/Levenshtein sequence diff over word lists to measure missed vs false words
    n_g, n_p = len(gt_words), len(pred_words)
    missed_lines = max(0, len(gt_lines_nfc) - len(pred_lines_norm))
    false_lines = max(0, len(pred_lines_norm) - len(gt_lines_nfc))
    exact_lines = sum(
        1 for i in range(min(len(gt_lines_nfc), len(pred_lines_norm)))
        if gt_lines_nfc[i] == pred_lines_norm[i]
    )

    # Word detection exact/aligned overlap via character similarity >= 0.5 in DP alignment
    dp = [[0] * (n_p + 1) for _ in range(n_g + 1)]
    for i in range(1, n_g + 1):
        for j in range(1, n_p + 1):
            gw, pw = gt_words[i - 1], pred_words[j - 1]
            sim = 1.0 - (levenshtein_distance(list(pw), list(gw)) / max(1, len(gw), len(pw)))
            match_score = 1 if sim >= 0.5 else 0
            dp[i][j] = max(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1] + match_score)
    tp_words = dp[n_g][n_p]
    missed_words = n_g - tp_words
    false_words = n_p - tp_words

    return {
        "gt_lines": len(gt_lines_nfc),
        "pred_lines": len(pred_lines_norm),
        "exact_lines": exact_lines,
        "missed_lines": missed_lines,
        "false_lines": false_lines,
        "exact_doc_match": pred_full_text == gt_full_text,
        "gt_words": n_g,
        "pred_words": n_p,
        "tp_aligned_words": tp_words,
        "missed_words": missed_words,
        "false_words": false_words,
        "gt_chars": len(gt_full_text),
        "char_edit_distance": char_edit,
        "raw_char_edit_distance": raw_char_edit,
        "word_edit_distance": word_edit,
        "cer": char_edit / gt_char_len,
        "raw_cer": raw_char_edit / gt_char_len,
        "wer": word_edit / gt_word_len,
        "unicode_anomalies": line_anomalies_total,
        "seg_ms": round(t_seg * 1000.0, 2),
        "rec_ms": round(t_ocr * 1000.0, 2),
        "total_ms": round(total_ms, 2),
        "gt_text": gt_full_text,
        "pred_text": pred_full_text,
        "pred_raw": pred_full_raw,
    }


def aggregate_population(sample_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    gt_chars = sum(r["gt_chars"] for r in sample_results)
    char_ed = sum(r["char_edit_distance"] for r in sample_results)
    raw_char_ed = sum(r["raw_char_edit_distance"] for r in sample_results)
    gt_words = sum(r["gt_words"] for r in sample_results)
    pred_words = sum(r["pred_words"] for r in sample_results)
    word_ed = sum(r["word_edit_distance"] for r in sample_results)
    gt_lines = sum(r["gt_lines"] for r in sample_results)
    pred_lines = sum(r["pred_lines"] for r in sample_results)
    exact_lines = sum(r["exact_lines"] for r in sample_results)
    missed_lines = sum(r["missed_lines"] for r in sample_results)
    false_lines = sum(r["false_lines"] for r in sample_results)
    tp_words = sum(r["tp_aligned_words"] for r in sample_results)
    missed_words = sum(r["missed_words"] for r in sample_results)
    false_words = sum(r["false_words"] for r in sample_results)
    anomalies = sum(r["unicode_anomalies"] for r in sample_results)
    total_ms = sum(r["total_ms"] for r in sample_results)
    exact_docs = sum(1 for r in sample_results if r["exact_doc_match"])

    prec = tp_words / max(1, pred_words)
    rec = tp_words / max(1, gt_words)
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

    return {
        "doc_count": len(sample_results),
        "full_page_cer": char_ed / max(1, gt_chars),
        "full_page_raw_cer": raw_char_ed / max(1, gt_chars),
        "full_page_wer": word_ed / max(1, gt_words),
        "exact_line_match_rate": exact_lines / max(1, gt_lines),
        "exact_lines": exact_lines,
        "gt_lines": gt_lines,
        "pred_lines": pred_lines,
        "missed_lines": missed_lines,
        "false_lines": false_lines,
        "exact_doc_match_count": exact_docs,
        "word_detection_precision": prec,
        "word_detection_recall": rec,
        "word_detection_f1": f1,
        "gt_words": gt_words,
        "pred_words": pred_words,
        "missed_words": missed_words,
        "false_words": false_words,
        "unicode_anomalies": anomalies,
        "total_latency_ms": round(total_ms, 2),
        "avg_doc_latency_ms": round(total_ms / max(1, len(sample_results)), 2),
    }


def main():
    torch.set_num_threads(1)
    manifest_path = EXP_ROOT / "full_page_benchmark" / "benchmark_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    ckpt_path = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"
    ckpt_sha = hashlib.sha256(ckpt_path.read_bytes()).hexdigest().upper()

    t_load0 = time.perf_counter()
    engine = TamilFullPageOCR(
        checkpoint_path=str(ckpt_path),
        vocab_path=str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"),
        device="cpu",
    )
    load_sec = time.perf_counter() - t_load0

    configs = [
        {"name": "baseline_m1_greedy", "stretch": "candidate_d", "resample": "bilinear", "pad_x": 0, "decoder": "greedy"},
        {"name": "decoder_beam_w3", "stretch": "candidate_d", "resample": "bilinear", "pad_x": 0, "decoder": "beam_w3"},
        {"name": "decoder_beam_w5", "stretch": "candidate_d", "resample": "bilinear", "pad_x": 0, "decoder": "beam_w5"},
        {"name": "preproc_pad_x4", "stretch": "candidate_d", "resample": "bilinear", "pad_x": 4, "decoder": "greedy"},
        {"name": "preproc_bicubic", "stretch": "candidate_d", "resample": "bicubic", "pad_x": 0, "decoder": "greedy"},
        {"name": "preproc_gentle_1_99", "stretch": "gentle_1_99", "resample": "bilinear", "pad_x": 0, "decoder": "greedy"},
        {"name": "preproc_bicubic_gentle", "stretch": "gentle_1_99", "resample": "bicubic", "pad_x": 0, "decoder": "greedy"},
    ]

    all_results = {
        "evaluation_date": "2026-12-02",
        "checkpoint_path": "checkpoints/crnn/best_model.pt",
        "checkpoint_sha256": ckpt_sha,
        "engine_load_seconds": round(load_sec, 3),
        "configs": {},
    }

    pop_a_ids = set(manifest["populations"]["population_a_complete"]["sample_ids"])

    for cfg in configs:
        per_sample = {}
        for item in manifest["samples"]:
            sid = item["sample_id"]
            img_path = REPO_ROOT / item["image_path"]
            res = run_config_on_sample(
                engine=engine,
                img_path=img_path,
                gt_lines=item["ground_truth_lines"],
                stretch_mode=cfg["stretch"],
                resample_mode=cfg["resample"],
                pad_x_white=cfg["pad_x"],
                decoder_mode=cfg["decoder"],
            )
            per_sample[sid] = res

        pop_a_list = [per_sample[sid] for sid in manifest["populations"]["population_a_complete"]["sample_ids"]]
        pop_b_list = [per_sample[sid] for sid in manifest["populations"]["population_b_complete_all"]["sample_ids"]]
        cur_rss, peak_rss = get_process_memory_mb()

        all_results["configs"][cfg["name"]] = {
            "settings": cfg,
            "population_a_5_authentic_docs": aggregate_population(pop_a_list),
            "population_b_6_complete_docs": aggregate_population(pop_b_list),
            "process_rss_mb": round(cur_rss, 2),
            "process_peak_rss_mb": round(peak_rss, 2),
            "per_sample": per_sample,
        }
        pa = all_results["configs"][cfg["name"]]["population_a_5_authentic_docs"]
        print(
            f"[{cfg['name']}] PopA(5): CER={pa['full_page_cer']*100:.2f}%, "
            f"WER={pa['full_page_wer']*100:.2f}%, ExactLine={pa['exact_lines']}/{pa['gt_lines']}, "
            f"WordF1={pa['word_detection_f1']*100:.2f}%, Time={pa['total_latency_ms']:.0f}ms, PeakRSS={peak_rss:.1f}MB"
        )

    out_json = EXP_ROOT / "metrics" / "full_page_benchmark_results.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(all_results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved full-page benchmark results to {out_json}")


if __name__ == "__main__":
    main()
