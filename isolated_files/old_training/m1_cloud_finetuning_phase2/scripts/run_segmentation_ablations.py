"""
Phase 2 Segmentation Ablation Runner & Bounding-Box Diagnostics.

Evaluates baseline vs controlled single-factor segmentation ablations
(without modifying locked M1 model weights or production defaults yet)
across Population A (5 authentic captures) and Population B (6 complete docs).
"""

import json
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import torch
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[3]
P2_ROOT = Path(__file__).resolve().parents[1]
EXP1_SRC = REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "src"
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(EXP1_SRC))

from src.data.vocab import repair_geminate_virama
from src.inference.ctc_decoder import ctc_greedy_decode, levenshtein_distance
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence
from src.ocr.page_segmentation import (
    binarize_image,
    compute_bounded_line_crop_y,
    detect_interline_rule_rows,
    filter_boundary_artifacts,
    filter_horizontal_rules,
    segment_lines,
    segment_words_in_line,
)


def preprocess_crop_m1(pil_crop: Image.Image, target_height: int = 64, max_width: int = 512) -> torch.Tensor:
    """Exact Phase 1/Production preprocessing transform for isolated crop comparison."""
    gray = pil_crop.convert("L")
    orig_w, orig_h = gray.size
    arr = np.array(gray, dtype=np.float32)
    ink_density = float(np.mean(arr < 128.0))
    p_lo, p_hi = (2, 98) if ink_density < 0.05 else (5, 95)
    p_low, p_high = np.percentile(arr, (p_lo, p_hi))
    if (p_high - p_low) > 15:
        arr = np.clip((arr - p_low) / (p_high - p_low) * 255.0, 0, 255)
    gray = Image.fromarray(arr.astype(np.uint8))
    new_w = max(16, min(max_width, int(round(orig_w * target_height / max(1, orig_h)))))
    if new_w % 4 != 0:
        new_w = ((new_w // 4) + 1) * 4
    resized = gray.resize((new_w, target_height), Image.Resampling.BILINEAR)
    img_np = (255.0 - np.array(resized, dtype=np.float32)) / 255.0
    return torch.from_numpy(img_np).unsqueeze(0).unsqueeze(0)


def filter_thick_horizontal_rules(binary: np.ndarray, min_run_ratio: float = 0.45, max_thickness: int = 5) -> np.ndarray:
    """Suppress horizontal ruling bars (1 to max_thickness px thick) spanning >= min_run_ratio of width."""
    h, w = binary.shape
    filtered = binary.copy()
    row_sums = np.sum(binary, axis=1)
    min_run = int(w * min_run_ratio)

    y = 0
    while y < h:
        if row_sums[y] >= min_run:
            y_end = y
            while y_end + 1 < h and row_sums[y_end + 1] >= min_run * 0.7:
                y_end += 1
            thickness = y_end - y + 1
            if thickness <= max_thickness:
                # Only clear columns that belong to this thin horizontal band (no tall stroke through it)
                y_above = max(0, y - 2)
                y_below = min(h - 1, y_end + 2)
                for col in range(w):
                    col_in_band = np.any(filtered[y:y_end + 1, col] > 0)
                    if col_in_band and filtered[y_above, col] == 0 and filtered[y_below, col] == 0:
                        filtered[y:y_end + 1, col] = 0
            y = y_end + 1
        else:
            y += 1
    return filtered


def filter_spurious_line_bounds(
    binary: np.ndarray,
    line_bounds: List[Tuple[int, int]],
    enable_rule_band_filter: bool = False,
) -> List[Tuple[int, int]]:
    """Filter non-text rule/edge sub-bands while preserving genuine short lines (e.g., numerals)."""
    if not enable_rule_band_filter or len(line_bounds) <= 1:
        return line_bounds

    img_h, img_w = binary.shape
    heights = [y2 - y1 for (y1, y2) in line_bounds]
    # Use upper-half median so multiple noise strips do not drag down median height
    major_heights = [lh for lh in heights if lh >= max(16, int(0.3 * max(heights)))]
    ref_h = float(np.median(major_heights)) if major_heights else float(np.median(heights))

    kept = []
    for (y1, y2) in line_bounds:
        lh = y2 - y1
        strip = binary[y1:y2, :]
        row_sums = np.sum(strip, axis=1)
        max_row_ratio = float(np.max(row_sums) / max(1, img_w)) if lh > 0 else 0.0
        col_sums = np.sum(strip, axis=0)
        active_cols = np.where(col_sums > 0)[0]
        span_w = int(active_cols[-1] - active_cols[0] + 1) if len(active_cols) > 0 else 0
        span_ratio = span_w / max(1, img_w)
        fg_pixels = int(np.sum(strip))
        fg_density = fg_pixels / max(1, lh * max(1, span_w))

        is_thin_vs_page = (lh < 0.22 * ref_h) and (ref_h >= 40.0)
        # 1. Wide solid/thick horizontal ruling line (spans >= 45% width with dense horizontal bar)
        is_wide_rule = is_thin_vs_page and span_ratio >= 0.45 and (max_row_ratio >= 0.42 or fg_density < 0.025)
        # 2. Extreme bottom/top image border hairline noise strip within 3% of edge with wide sparse span
        near_edge = (y1 <= max(8, int(0.02 * img_h))) or (y2 >= img_h - max(18, int(0.03 * img_h)))
        is_edge_hairline = is_thin_vs_page and near_edge and span_ratio >= 0.35 and fg_density < 0.035

        if is_wide_rule or is_edge_hairline:
            continue
        kept.append((y1, y2))

    return kept if kept else line_bounds


def segment_words_custom(
    line_binary: np.ndarray,
    line_h: int,
    gap_ratio: float = 0.18,
    min_word_ratio: float = 0.22,
    col_thresh_mode: str = "baseline",
    adaptive_gap_mode: str = "fixed",
) -> List[Tuple[int, int]]:
    """Parameterized word segmentation for controlled single-factor ablations."""
    h, w = line_binary.shape
    vproj = np.sum(line_binary, axis=0)

    if col_thresh_mode == "baseline":
        col_thresh = max(0.0, h * 0.03)
    elif col_thresh_mode == "capped2":
        col_thresh = min(2.0, max(0.0, h * 0.03))
    elif col_thresh_mode == "zero":
        col_thresh = 0.0
    else:
        raise ValueError(col_thresh_mode)

    is_blank = vproj <= col_thresh

    effective_space_gap = max(7, int(round(line_h * gap_ratio)))
    if adaptive_gap_mode == "tall_boost" and line_h >= 120:
        # Large headline handwriting (>120px tall) has wider physical intra-word letter breaks
        effective_space_gap = max(effective_space_gap, int(round(line_h * 0.30)))

    effective_min_word = max(12, int(round(line_h * min_word_ratio)))

    segments = []
    in_word = False
    start_x = 0
    blank_counter = 0
    for x in range(w):
        if not is_blank[x]:
            if not in_word:
                in_word = True
                start_x = x
            blank_counter = 0
        else:
            if in_word:
                blank_counter += 1
                if blank_counter >= effective_space_gap:
                    segments.append((start_x, x - blank_counter + 1))
                    in_word = False
                    blank_counter = 0
    if in_word:
        segments.append((start_x, w - blank_counter))

    merged_words = []
    for sx, ex in segments:
        seg_w = ex - sx
        if not merged_words:
            merged_words.append([sx, ex])
        else:
            prev_sx, prev_ex = merged_words[-1]
            prev_w = prev_ex - prev_sx
            if (sx - prev_ex) < effective_space_gap or seg_w < effective_min_word or prev_w < effective_min_word:
                merged_words[-1][1] = ex
            else:
                merged_words.append([sx, ex])

    boxes = [(int(b[0]), int(b[1])) for b in merged_words if (b[1] - b[0]) >= 8]
    if not boxes and np.sum(line_binary) > 10:
        active_cols = np.where(vproj > 0)[0]
        if len(active_cols) > 0:
            boxes.append((int(active_cols[0]), int(active_cols[-1]) + 1))
    return boxes


def custom_process_page(
    pil_image: Image.Image,
    thick_rule_filter: bool = False,
    spurious_line_filter: bool = False,
    gap_ratio: float = 0.18,
    min_word_ratio: float = 0.22,
    col_thresh_mode: str = "baseline",
    adaptive_gap_mode: str = "fixed",
) -> List[Dict[str, Any]]:
    raw_binary = binarize_image(pil_image)
    binary = filter_horizontal_rules(raw_binary)
    if thick_rule_filter:
        binary = filter_thick_horizontal_rules(binary)
    gray_np = np.array(pil_image.convert("L"), dtype=np.uint8)
    binary = filter_boundary_artifacts(binary, gray=gray_np)
    del gray_np

    line_bounds = segment_lines(binary, min_line_height=12)
    line_bounds = filter_spurious_line_bounds(binary, line_bounds, enable_rule_band_filter=spurious_line_filter)
    rule_rows = detect_interline_rule_rows(raw_binary, line_bounds)
    del raw_binary

    result_lines = []
    for line_idx, (y1, y2) in enumerate(line_bounds):
        line_binary = binary[y1:y2, :]
        line_h = y2 - y1
        word_bounds = segment_words_custom(
            line_binary,
            line_h=line_h,
            gap_ratio=gap_ratio,
            min_word_ratio=min_word_ratio,
            col_thresh_mode=col_thresh_mode,
            adaptive_gap_mode=adaptive_gap_mode,
        )
        crop_y1, crop_y2 = compute_bounded_line_crop_y(line_bounds, line_idx, pil_image.height, rule_rows=rule_rows)
        line_words = []
        for word_idx, (x1, x2) in enumerate(word_bounds):
            pad_x = max(3, int(round(line_h * 0.10)))
            cx1 = max(0, x1 - pad_x)
            cx2 = min(pil_image.width, x2 + pad_x)
            line_words.append({
                "word_idx": word_idx,
                "bbox": [int(cx1), int(crop_y1), int(cx2 - cx1), int(crop_y2 - crop_y1)],
                "crop": pil_image.crop((cx1, crop_y1, cx2, crop_y2)).copy(),
            })
        if line_words:
            min_x = min(w["bbox"][0] for w in line_words)
            max_x = max(w["bbox"][0] + w["bbox"][2] for w in line_words)
            result_lines.append({
                "line_idx": line_idx,
                "bbox": [int(min_x), int(y1), int(max_x - min_x), int(y2 - y1)],
                "words": line_words,
            })
    return result_lines


def save_overlay(img_path: Path, lines: List[Dict[str, Any]], out_path: Path):
    im = Image.open(img_path).convert("RGB")
    draw = ImageDraw.Draw(im)
    for ln in lines:
        x, y, w, h = ln["bbox"]
        draw.rectangle([x, y, x + w, y + h], outline=(220, 40, 40), width=max(2, im.width // 500))
        for wd in ln["words"]:
            wx, wy, ww, wh = wd["bbox"]
            draw.rectangle([wx, wy, wx + ww, wy + wh], outline=(30, 110, 230), width=max(1, im.width // 800))
    # Resize large visualizations for crisp inspection
    if im.width > 1200:
        scale = 1200.0 / im.width
        im = im.resize((1200, max(1, int(im.height * scale))), Image.Resampling.BILINEAR)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path)


def evaluate_config(
    engine: TamilFullPageOCR,
    samples: List[Dict[str, Any]],
    cfg_name: str,
    use_engine_default: bool = False,
    save_vis_prefix: Optional[str] = None,
    **seg_kwargs,
) -> Dict[str, Any]:
    per_sample = []
    for item in samples:
        sid = item["sample_id"]
        img_path = REPO_ROOT / item["image_path"]
        pil_img = Image.open(img_path).convert("RGB")

        t0 = time.perf_counter()
        if use_engine_default:
            seg_lines = engine.segmenter.process_page(pil_img)
        else:
            seg_lines = custom_process_page(pil_img, **seg_kwargs)
        seg_ms = (time.perf_counter() - t0) * 1000.0

        if save_vis_prefix:
            save_overlay(img_path, seg_lines, P2_ROOT / "visualizations" / f"{save_vis_prefix}_{sid}.png")

        t1 = time.perf_counter()
        pred_lines = []
        anomalies = 0
        for line in seg_lines:
            norm_words = []
            for w_item in line["words"]:
                tensor = preprocess_crop_m1(w_item["crop"], engine.target_height, engine.max_width).to(engine.device)
                with torch.no_grad():
                    logits = engine.model(tensor)
                    raw_dec = ctc_greedy_decode(logits, engine.vocab, blank_idx=0)[0].strip()
                norm_word = unicodedata.normalize("NFC", repair_geminate_virama(raw_dec))
                if norm_word:
                    norm_words.append(norm_word)
            line_str = engine.assemble_line_words(norm_words)
            if line_str:
                pred_lines.append(line_str)
                anomalies += len(validate_tamil_unicode_sequence(line_str))
        rec_ms = (time.perf_counter() - t1) * 1000.0

        gt_lines = [unicodedata.normalize("NFC", ln.strip()) for ln in item["ground_truth_lines"] if ln.strip()]
        gt_text = "\n".join(gt_lines)
        pred_text = "\n".join(pred_lines)

        char_ed = levenshtein_distance(list(pred_text), list(gt_text))
        gt_words = gt_text.split()
        pred_words = pred_text.split()
        word_ed = levenshtein_distance(pred_words, gt_words)

        n_g, n_p = len(gt_words), len(pred_words)
        dp = [[0] * (n_p + 1) for _ in range(n_g + 1)]
        for i in range(1, n_g + 1):
            for j in range(1, n_p + 1):
                gw, pw = gt_words[i - 1], pred_words[j - 1]
                sim = 1.0 - (levenshtein_distance(list(pw), list(gw)) / max(1, len(gw), len(pw)))
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1] + (1 if sim >= 0.5 else 0))
        tp_w = dp[n_g][n_p]
        exact_lines = sum(1 for i in range(min(len(gt_lines), len(pred_lines))) if gt_lines[i] == pred_lines[i])

        per_sample.append({
            "sample_id": sid,
            "gt_lines": len(gt_lines),
            "pred_lines": len(pred_lines),
            "missed_lines": max(0, len(gt_lines) - len(pred_lines)),
            "false_lines": max(0, len(pred_lines) - len(gt_lines)),
            "exact_lines": exact_lines,
            "exact_doc": pred_text == gt_text,
            "gt_words": n_g,
            "pred_words": n_p,
            "tp_words": tp_w,
            "missed_words": n_g - tp_w,
            "false_words": n_p - tp_w,
            "gt_chars": len(gt_text),
            "char_ed": char_ed,
            "word_ed": word_ed,
            "cer": round(char_ed / max(1, len(gt_text)), 4),
            "wer": round(word_ed / max(1, n_g), 4),
            "anomalies": anomalies,
            "seg_ms": round(seg_ms, 1),
            "rec_ms": round(rec_ms, 1),
            "total_ms": round(seg_ms + rec_ms, 1),
            "pred_lines_text": pred_lines,
        })

    def agg(pop_ids: List[str]) -> Dict[str, Any]:
        sub = [r for r in per_sample if r["sample_id"] in pop_ids]
        gc = sum(r["gt_chars"] for r in sub)
        ced = sum(r["char_ed"] for r in sub)
        gw = sum(r["gt_words"] for r in sub)
        pw = sum(r["pred_words"] for r in sub)
        wed = sum(r["word_ed"] for r in sub)
        tp = sum(r["tp_words"] for r in sub)
        gl = sum(r["gt_lines"] for r in sub)
        pl = sum(r["pred_lines"] for r in sub)
        prec = tp / max(1, pw)
        rec = tp / max(1, gw)
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        return {
            "cer": round(ced / max(1, gc), 4),
            "wer": round(wed / max(1, gw), 4),
            "word_prec": round(prec, 4),
            "word_rec": round(rec, 4),
            "word_f1": round(f1, 4),
            "gt_lines": gl,
            "pred_lines": pl,
            "missed_lines": sum(r["missed_lines"] for r in sub),
            "false_lines": sum(r["false_lines"] for r in sub),
            "exact_lines": sum(r["exact_lines"] for r in sub),
            "exact_docs": sum(1 for r in sub if r["exact_doc"]),
            "gt_words": gw,
            "pred_words": pw,
            "missed_words": sum(r["missed_words"] for r in sub),
            "false_words": sum(r["false_words"] for r in sub),
            "anomalies": sum(r["anomalies"] for r in sub),
            "avg_ms": round(sum(r["total_ms"] for r in sub) / max(1, len(sub)), 1),
        }

    pop_a = ["U17_SMP_001", "U17_SMP_002", "U17_SMP_003", "U17_SMP_005", "U17_SMP_006"]
    pop_b = pop_a + ["U17_SMP_009"]
    return {
        "config": cfg_name,
        "params": seg_kwargs,
        "population_a": agg(pop_a),
        "population_b": agg(pop_b),
        "per_sample": per_sample,
    }


def main():
    manifest = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    engine = TamilFullPageOCR(vocab_path="reports/tamil_ctc_char_vocab.json", device="cpu")

    configs = [
        ("baseline_current", dict(use_engine_default=True, save_vis_prefix="baseline")),
        ("abl_1_line_filter_only", dict(thick_rule_filter=True, spurious_line_filter=True, gap_ratio=0.18, col_thresh_mode="baseline", adaptive_gap_mode="fixed")),
        ("abl_2a_col_thresh_capped2", dict(thick_rule_filter=False, spurious_line_filter=False, gap_ratio=0.18, col_thresh_mode="capped2", adaptive_gap_mode="fixed")),
        ("abl_2b_gap_0.22", dict(thick_rule_filter=False, spurious_line_filter=False, gap_ratio=0.22, col_thresh_mode="baseline", adaptive_gap_mode="fixed")),
        ("abl_2c_gap_0.25", dict(thick_rule_filter=False, spurious_line_filter=False, gap_ratio=0.25, col_thresh_mode="baseline", adaptive_gap_mode="fixed")),
        ("abl_2d_gap_0.28", dict(thick_rule_filter=False, spurious_line_filter=False, gap_ratio=0.28, col_thresh_mode="baseline", adaptive_gap_mode="fixed")),
        ("abl_2e_tall_boost_0.22", dict(thick_rule_filter=False, spurious_line_filter=False, gap_ratio=0.22, col_thresh_mode="capped2", adaptive_gap_mode="tall_boost")),
        ("abl_3_combined_rule_capped2_g0.25", dict(thick_rule_filter=True, spurious_line_filter=True, gap_ratio=0.25, col_thresh_mode="capped2", adaptive_gap_mode="fixed", save_vis_prefix="combined")),
        ("abl_4_combined_rule_capped2_g0.22_tall", dict(thick_rule_filter=True, spurious_line_filter=True, gap_ratio=0.22, col_thresh_mode="capped2", adaptive_gap_mode="tall_boost", save_vis_prefix="combined_tall")),
    ]

    results = []
    for name, kwargs in configs:
        res = evaluate_config(engine, manifest["samples"], name, **kwargs)
        results.append(res)
        pa, pb = res["population_a"], res["population_b"]
        print(
            f"{name:38s} | "
            f"PopA CER={pa['cer']*100:5.2f}% WER={pa['wer']*100:6.2f}% WF1={pa['word_f1']*100:5.2f}% FL={pa['false_lines']} ML={pa['missed_lines']} PW={pa['pred_words']}/{pa['gt_words']} Anom={pa['anomalies']} | "
            f"PopB CER={pb['cer']*100:5.2f}% WER={pb['wer']*100:6.2f}%"
        )

    out_p = P2_ROOT / "metrics" / "segmentation_ablation_results.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
