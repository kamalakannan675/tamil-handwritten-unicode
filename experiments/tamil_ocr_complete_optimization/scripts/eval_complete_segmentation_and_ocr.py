"""
Section 9 Complete Segmentation & Recognition Evaluator (Phase 3 / Complete Optimization).

Separately computes:
- Line Segmentation metrics (Line Precision, Recall, F1, TP/False/Missed lines)
- Word Segmentation metrics (Word Precision, Recall, F1, Word Split Count, Word Merge Count)
- End-to-End OCR Recognition metrics (CER, WER, Exact Line Match, Exact Doc Match, Unicode Anomalies)
- Controlled single-factor segmentation ablations starting from Baseline -> Phase 2 -> Phase 3 candidates.
"""

import json
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import torch
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.inference.ctc_decoder import levenshtein_distance
from src.ocr.full_page_ocr import TamilFullPageOCR
from src.ocr.page_segmentation import (
    PageSegmenter,
    binarize_image,
    compute_bounded_line_crop_y,
    detect_interline_rule_rows,
    filter_boundary_artifacts,
    filter_horizontal_rules,
    filter_spurious_line_bounds,
    filter_thick_horizontal_rules,
    segment_lines,
    segment_words_in_line,
)


def compute_splits_and_merges(gt_words: List[str], pred_words: List[str]) -> Tuple[int, int, int]:
    """
    Aligns GT word sequence vs predicted word sequence via DP supporting:
    - 1-to-1 match (cost based on edit distance if sim >= 0.45)
    - 1-to-k split (1 GT word -> k >= 2 consecutive predicted words concatenated)
    - m-to-1 merge (m >= 2 consecutive GT words concatenated -> 1 predicted word)
    Returns (tp_words, split_count, merge_count).
    """
    n_g, n_p = len(gt_words), len(pred_words)
    INF = 10 ** 9
    # dp[i][j] = (min_cost, splits, merges, tps)
    dp = [[(INF, 0, 0, 0) for _ in range(n_p + 1)] for _ in range(n_g + 1)]
    dp[0][0] = (0, 0, 0, 0)

    def char_ed(a: str, b: str) -> int:
        return levenshtein_distance(list(a), list(b))

    for i in range(n_g + 1):
        for j in range(n_p + 1):
            cur_c, cur_s, cur_m, cur_tp = dp[i][j]
            if cur_c >= INF:
                continue
            # Delete GT word (missed word)
            if i < n_g:
                cand = (cur_c + max(1, len(gt_words[i])), cur_s, cur_m, cur_tp)
                if cand < dp[i + 1][j]:
                    dp[i + 1][j] = cand
            # Insert pred word (false word)
            if j < n_p:
                cand = (cur_c + max(1, len(pred_words[j])), cur_s, cur_m, cur_tp)
                if cand < dp[i][j + 1]:
                    dp[i][j + 1] = cand
            # 1-to-1 substitution/match
            if i < n_g and j < n_p:
                gw, pw = gt_words[i], pred_words[j]
                ed = char_ed(gw, pw)
                sim = 1.0 - ed / max(1, len(gw), len(pw))
                cand = (cur_c + ed, cur_s, cur_m, cur_tp + (1 if sim >= 0.5 else 0))
                if cand < dp[i + 1][j + 1]:
                    dp[i + 1][j + 1] = cand
            # 1 GT -> k >= 2 pred words (split)
            if i < n_g:
                gw = gt_words[i]
                for k in range(2, min(8, n_p - j + 1)):
                    merged_p = "".join(pred_words[j:j + k])
                    ed = char_ed(gw, merged_p)
                    indiv_ed = char_ed(gw, pred_words[j]) + sum(len(x) for x in pred_words[j + 1:j + k])
                    if ed < indiv_ed:
                        cand = (cur_c + ed, cur_s + (k - 1), cur_m, cur_tp + 1)
                        if cand < dp[i + 1][j + k]:
                            dp[i + 1][j + k] = cand
            # m >= 2 GT -> 1 pred word (merge)
            if j < n_p:
                pw = pred_words[j]
                for m in range(2, min(4, n_g - i + 1)):
                    merged_g = "".join(gt_words[i:i + m])
                    ed = char_ed(merged_g, pw)
                    indiv_ed = char_ed(gt_words[i], pw) + sum(len(x) for x in gt_words[i + 1:i + m])
                    if ed < indiv_ed:
                        cand = (cur_c + ed, cur_s, cur_m + (m - 1), cur_tp + m)
                        if cand < dp[i + m][j + 1]:
                            dp[i + m][j + 1] = cand

    _, splits, merges, tps = dp[n_g][n_p]
    return tps, splits, merges


def reattach_adjacent_ascender_bands(
    binary: np.ndarray,
    line_bounds: List[Tuple[int, int]],
    max_gap_px: int = 2,
) -> List[Tuple[int, int]]:
    """
    Re-attaches tiny detached ascender/diacritic horizontal strips (<= max_gap_px
    from a major adjacent line band) without absorbing distinct short numeral lines
    separated by >= 3px.
    """
    if len(line_bounds) <= 1:
        return line_bounds
    heights = [y2 - y1 for (y1, y2) in line_bounds]
    major_heights = [lh for lh in heights if lh >= max(16, int(0.3 * max(heights)))]
    ref_h = float(np.median(major_heights)) if major_heights else float(np.median(heights))
    fgs = [int(np.sum(binary[y1:y2, :])) for (y1, y2) in line_bounds]
    ref_fg = float(np.median([fg for lh, fg in zip(heights, fgs) if lh >= 0.5 * ref_h])) if any(lh >= 0.5 * ref_h for lh in heights) else 1.0

    merged: List[Tuple[int, int]] = []
    skip_next = False
    for i, (y1, y2) in enumerate(line_bounds):
        if skip_next:
            skip_next = False
            continue
        lh = y2 - y1
        fg = fgs[i]
        # Candidate tiny detached upper ascender directly above next major line
        if lh < 0.16 * ref_h and fg < 0.03 * ref_fg and i + 1 < len(line_bounds):
            ny1, ny2 = line_bounds[i + 1]
            if (ny1 - y2) <= max_gap_px and (ny2 - ny1) >= 0.5 * ref_h:
                merged.append((y1, ny2))
                skip_next = True
                continue
        # Or directly below previous major line within max_gap_px
        if lh < 0.16 * ref_h and fg < 0.03 * ref_fg and merged:
            py1, py2 = merged[-1]
            if (y1 - py2) <= max_gap_px and (py2 - py1) >= 0.5 * ref_h:
                merged[-1] = (py1, y2)
                continue
        merged.append((y1, y2))
    return merged


def drop_distant_tiny_specks_words(
    line_binary: np.ndarray,
    line_h: int,
    gap_ratio: float = 0.25,
    adaptive_tall_boost: bool = True,
) -> List[Tuple[int, int]]:
    """
    Segments words with Phase 2 adaptive gap rules, but avoids stretching a word box
    across blank margins to absorb distant (< 2% ink) isolated edge specks (> 0.65 * line_h away).
    """
    h, w = line_binary.shape
    vproj = np.sum(line_binary, axis=0)
    col_thresh = max(0.0, h * 0.03)
    is_blank = vproj <= col_thresh

    effective_gap = max(7, int(round(line_h * gap_ratio)))
    if adaptive_tall_boost and line_h >= 120:
        effective_gap = max(effective_gap, int(round(line_h * 0.30)))
    effective_min_word = max(12, int(round(line_h * 0.22)))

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
                if blank_counter >= effective_gap:
                    segments.append((start_x, x - blank_counter + 1))
                    in_word = False
                    blank_counter = 0
    if in_word:
        segments.append((start_x, w - blank_counter))

    total_line_fg = max(1, int(np.sum(line_binary)))
    merged_words = []
    for sx, ex in segments:
        seg_w = ex - sx
        seg_fg = int(np.sum(line_binary[:, sx:ex]))
        if not merged_words:
            # Skip tiny isolated leading margin noise speck only if far from anything else
            if len(segments) > 1 and seg_w < effective_min_word and (segments[1][0] - ex) > max(effective_gap * 2, int(line_h * 0.65)) and seg_fg < 0.02 * total_line_fg:
                continue
            merged_words.append([sx, ex])
        else:
            prev_sx, prev_ex = merged_words[-1]
            prev_w = prev_ex - prev_sx
            gap_to_prev = sx - prev_ex
            # Do NOT stretch word box over huge blank space (> 0.65 * line_h) to absorb a tiny speck
            if seg_w < effective_min_word and gap_to_prev > max(effective_gap * 2, int(line_h * 0.65)) and seg_fg < 0.02 * total_line_fg:
                continue
            if gap_to_prev < effective_gap or seg_w < effective_min_word or prev_w < effective_min_word:
                merged_words[-1][1] = ex
            else:
                merged_words.append([sx, ex])

    boxes = [(int(b[0]), int(b[1])) for b in merged_words if (b[1] - b[0]) >= 8]
    if not boxes and np.sum(line_binary) > 10:
        active = np.where(vproj > 0)[0]
        if len(active) > 0:
            boxes.append((int(active[0]), int(active[-1]) + 1))
    return boxes


def run_segmenter_variant(pil_image: Image.Image, mode: str) -> List[Dict[str, Any]]:
    if mode in ("baseline", "phase2"):
        seg = PageSegmenter(enhanced_segmentation=(mode == "phase2"))
        return seg.process_page(pil_image)

    raw_binary = binarize_image(pil_image)
    binary = filter_thick_horizontal_rules(filter_horizontal_rules(raw_binary))
    gray_np = np.array(pil_image.convert("L"), dtype=np.uint8)
    binary = filter_boundary_artifacts(binary, gray=gray_np)
    del gray_np

    line_bounds = segment_lines(binary, min_line_height=12)
    line_bounds = filter_spurious_line_bounds(binary, line_bounds)
    if mode in ("p3_reattach_ascender", "p3_combined"):
        line_bounds = reattach_adjacent_ascender_bands(binary, line_bounds, max_gap_px=2)

    rule_rows = detect_interline_rule_rows(raw_binary, line_bounds)
    del raw_binary

    result_lines = []
    for line_idx, (y1, y2) in enumerate(line_bounds):
        line_binary = binary[y1:y2, :]
        line_h = y2 - y1
        if mode in ("p3_speck_guard", "p3_combined"):
            word_bounds = drop_distant_tiny_specks_words(line_binary, line_h=line_h, gap_ratio=0.25, adaptive_tall_boost=True)
        else:
            gap = max(7, int(round(line_h * 0.25)))
            if line_h >= 120:
                gap = max(gap, int(round(line_h * 0.30)))
            word_bounds = segment_words_in_line(line_binary, line_h=line_h, min_word_width=max(12, int(round(line_h * 0.22))), space_gap=gap)

        crop_y1, crop_y2 = compute_bounded_line_crop_y(line_bounds, line_idx, pil_image.height, rule_rows=rule_rows)
        line_words = []
        for word_idx, (x1, x2) in enumerate(word_bounds):
            pad_x = max(3, int(round(line_h * 0.10)))
            cx1, cx2 = max(0, x1 - pad_x), min(pil_image.width, x2 + pad_x)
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
    if im.width > 1200:
        im = im.resize((1200, max(1, int(im.height * 1200.0 / im.width))), Image.Resampling.BILINEAR)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path)


def evaluate_variant(engine: TamilFullPageOCR, samples: List[Dict[str, Any]], mode: str, save_vis: bool = False) -> Dict[str, Any]:
    rows = []
    # Warmup once
    if samples:
        _ = engine.recognize_word_crop(Image.new("RGB", (64, 32), color=(255, 255, 255)))

    for item in samples:
        sid = item["sample_id"]
        img_path = REPO_ROOT / item["image_path"]
        pil_img = Image.open(img_path).convert("RGB")

        t0 = time.perf_counter()
        seg_lines = run_segmenter_variant(pil_img, mode)
        seg_ms = (time.perf_counter() - t0) * 1000.0

        if save_vis:
            save_overlay(img_path, seg_lines, OUT_ROOT / "visualizations" / f"{mode}_{sid}.png")

        t1 = time.perf_counter()
        pred_lines = []
        for ln in seg_lines:
            words_txt = [engine.recognize_word_crop(w["crop"]) for w in ln["words"]]
            words_txt = [w for w in words_txt if w]
            line_txt = engine.assemble_line_words(words_txt)
            if line_txt:
                pred_lines.append(unicodedata.normalize("NFC", line_txt))
        rec_ms = (time.perf_counter() - t1) * 1000.0

        gt_lines = [unicodedata.normalize("NFC", ln.strip()) for ln in item["ground_truth_lines"] if ln.strip()]
        gt_text = "\n".join(gt_lines)
        pred_text = "\n".join(pred_lines)

        tp_lines = min(len(gt_lines), len(pred_lines))
        false_lines = max(0, len(pred_lines) - len(gt_lines))
        missed_lines = max(0, len(gt_lines) - len(pred_lines))
        exact_lines = sum(1 for i in range(tp_lines) if gt_lines[i] == pred_lines[i])

        gt_words = gt_text.split()
        pred_words = pred_text.split()
        tp_words, splits, merges = compute_splits_and_merges(gt_words, pred_words)

        char_ed = levenshtein_distance(list(pred_text), list(gt_text))
        word_ed = levenshtein_distance(pred_words, gt_words)
        from src.ocr.full_page_ocr import validate_tamil_unicode_sequence
        anoms = sum(len(validate_tamil_unicode_sequence(ln)) for ln in pred_lines)

        rows.append({
            "sample_id": sid,
            "gt_lines": len(gt_lines),
            "pred_lines": len(pred_lines),
            "tp_lines": tp_lines,
            "false_lines": false_lines,
            "missed_lines": missed_lines,
            "exact_lines": exact_lines,
            "exact_doc": pred_text == gt_text,
            "gt_words": len(gt_words),
            "pred_words": len(pred_words),
            "tp_words": tp_words,
            "false_words": max(0, len(pred_words) - tp_words - splits),
            "missed_words": max(0, len(gt_words) - tp_words),
            "word_splits": splits,
            "word_merges": merges,
            "gt_chars": len(gt_text),
            "char_ed": char_ed,
            "word_ed": word_ed,
            "cer": round(char_ed / max(1, len(gt_text)), 4),
            "wer": round(word_ed / max(1, len(gt_words)), 4),
            "anomalies": anoms,
            "seg_ms": round(seg_ms, 1),
            "rec_ms": round(rec_ms, 1),
            "total_ms": round(seg_ms + rec_ms, 1),
        })

    def aggregate(pop_ids: List[str]) -> Dict[str, Any]:
        sub = [r for r in rows if r["sample_id"] in pop_ids]
        gl = sum(r["gt_lines"] for r in sub)
        pl = sum(r["pred_lines"] for r in sub)
        tpl = sum(r["tp_lines"] for r in sub)
        lp = tpl / max(1, pl)
        lr = tpl / max(1, gl)
        lf1 = (2 * lp * lr / (lp + lr)) if (lp + lr) > 0 else 0.0

        gw = sum(r["gt_words"] for r in sub)
        pw = sum(r["pred_words"] for r in sub)
        tpw = sum(r["tp_words"] for r in sub)
        wp = min(1.0, tpw / max(1, pw))
        wr = min(1.0, tpw / max(1, gw))
        wf1 = (2 * wp * wr / (wp + wr)) if (wp + wr) > 0 else 0.0

        gc = sum(r["gt_chars"] for r in sub)
        ced = sum(r["char_ed"] for r in sub)
        wed = sum(r["word_ed"] for r in sub)

        return {
            "docs": len(sub),
            "line_precision": round(lp, 4),
            "line_recall": round(lr, 4),
            "line_f1": round(lf1, 4),
            "gt_lines": gl,
            "pred_lines": pl,
            "false_lines": sum(r["false_lines"] for r in sub),
            "missed_lines": sum(r["missed_lines"] for r in sub),
            "word_precision": round(wp, 4),
            "word_recall": round(wr, 4),
            "word_f1": round(wf1, 4),
            "gt_words": gw,
            "pred_words": pw,
            "tp_words": tpw,
            "false_words": sum(r["false_words"] for r in sub),
            "missed_words": sum(r["missed_words"] for r in sub),
            "word_split_count": sum(r["word_splits"] for r in sub),
            "word_merge_count": sum(r["word_merges"] for r in sub),
            "full_page_cer": round(ced / max(1, gc), 4),
            "full_page_wer": round(wed / max(1, gw), 4),
            "exact_line_match": sum(r["exact_lines"] for r in sub),
            "exact_doc_match": sum(1 for r in sub if r["exact_doc"]),
            "unicode_anomalies": sum(r["anomalies"] for r in sub),
            "avg_seg_ms": round(sum(r["seg_ms"] for r in sub) / max(1, len(sub)), 1),
            "avg_rec_ms": round(sum(r["rec_ms"] for r in sub) / max(1, len(sub)), 1),
            "avg_total_ms": round(sum(r["total_ms"] for r in sub) / max(1, len(sub)), 1),
        }

    pop_a = ["U17_SMP_001", "U17_SMP_002", "U17_SMP_003", "U17_SMP_005", "U17_SMP_006"]
    pop_b = pop_a + ["U17_SMP_009"]
    return {"mode": mode, "population_a": aggregate(pop_a), "population_b": aggregate(pop_b), "per_sample": rows}


def main():
    manifest = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    engine = TamilFullPageOCR(vocab_path="reports/tamil_ctc_char_vocab.json", device="cpu")
    variants = [
        ("baseline", False),
        ("phase2", False),
        ("p3_reattach_ascender", False),
        ("p3_speck_guard", False),
        ("p3_combined", True),
    ]
    results = []
    for mode, vis in variants:
        res = evaluate_variant(engine, manifest["samples"], mode, save_vis=vis)
        results.append(res)
        pa, pb = res["population_a"], res["population_b"]
        print(
            f"{mode:21s} | PopA LF1={pa['line_f1']*100:5.2f}% FL={pa['false_lines']} WF1={pa['word_f1']*100:5.2f}% "
            f"Splits={pa['word_split_count']} Merges={pa['word_merge_count']} CER={pa['full_page_cer']*100:5.2f}% WER={pa['full_page_wer']*100:5.2f}% ExL={pa['exact_line_match']} ExD={pa['exact_doc_match']} Anom={pa['unicode_anomalies']} | "
            f"PopB CER={pb['full_page_cer']*100:5.2f}% WER={pb['full_page_wer']*100:5.2f}%"
        )
    out_p = OUT_ROOT / "metrics" / "complete_segmentation_and_ocr_metrics.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
