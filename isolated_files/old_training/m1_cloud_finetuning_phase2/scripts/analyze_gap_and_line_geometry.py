"""Phase 8.1 Diagnostic: Measure line band geometry and horizontal word gap runs across Population A & B."""

import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[3]
P2_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.ocr.page_segmentation import (
    binarize_image,
    detect_interline_rule_rows,
    filter_boundary_artifacts,
    filter_horizontal_rules,
    segment_lines,
)


def main():
    manifest = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    report = []

    for item in manifest["samples"]:
        sid = item["sample_id"]
        im = Image.open(REPO_ROOT / item["image_path"]).convert("RGB")
        raw_bin = binarize_image(im)
        filt_bin = filter_horizontal_rules(raw_bin)
        gray_np = np.array(im.convert("L"), dtype=np.uint8)
        clean_bin = filter_boundary_artifacts(filt_bin, gray=gray_np)
        lines = segment_lines(clean_bin, min_line_height=12)

        line_heights = [y2 - y1 for (y1, y2) in lines]
        med_h = float(np.median(line_heights)) if line_heights else 0.0

        line_stats = []
        for idx, (y1, y2) in enumerate(lines):
            strip = clean_bin[y1:y2, :]
            lh = y2 - y1
            fg_cols = np.where(np.sum(strip, axis=0) > max(0.0, lh * 0.03))[0]
            span_w = int(fg_cols[-1] - fg_cols[0] + 1) if len(fg_cols) > 0 else 0
            fg_pixels = int(np.sum(strip))
            row_coverage = float(np.mean(np.sum(strip, axis=1) > 0))
            max_row_density = float(np.max(np.sum(strip, axis=1)) / max(1, im.width))

            # Horizontal blank gap runs inside active span
            blank_runs = []
            if len(fg_cols) > 0:
                vproj = np.sum(strip[:, fg_cols[0]:fg_cols[-1] + 1], axis=0)
                is_blank = vproj <= max(0.0, lh * 0.03)
                run = 0
                for b in is_blank:
                    if b:
                        run += 1
                    else:
                        if run > 0:
                            blank_runs.append(run)
                            run = 0

            line_stats.append({
                "line_idx": idx,
                "y1": int(y1),
                "y2": int(y2),
                "height": int(lh),
                "h_over_median": round(lh / max(1.0, med_h), 3),
                "active_span_w": span_w,
                "span_width_ratio": round(span_w / max(1, im.width), 3),
                "fg_pixels": fg_pixels,
                "fg_density_in_span": round(fg_pixels / max(1, lh * max(1, span_w)), 4),
                "max_row_ink_ratio": round(max_row_density, 3),
                "num_gaps": len(blank_runs),
                "sorted_blank_gaps_px": sorted(blank_runs, reverse=True)[:15],
                "current_space_gap_thresh": max(7, int(round(lh * 0.18))),
            })

        report.append({
            "sample_id": sid,
            "img_size": [im.width, im.height],
            "gt_lines": len(item["ground_truth_lines"]),
            "gt_words": sum(len(l.split()) for l in item["ground_truth_lines"]),
            "detected_lines": len(lines),
            "median_line_h": med_h,
            "lines": line_stats,
        })
        print(f"=== {sid} ({im.width}x{im.height}, GT lines={len(item['ground_truth_lines'])}, Det={len(lines)}, medH={med_h:.1f}) ===")
        for ls in line_stats:
            print(f"  L{ls['line_idx']}: y=[{ls['y1']}..{ls['y2']}] h={ls['height']} ({ls['h_over_median']}x) span={ls['active_span_w']} ({ls['span_width_ratio']}) fg={ls['fg_pixels']} maxRow={ls['max_row_ink_ratio']} thresh={ls['current_space_gap_thresh']} top_gaps={ls['sorted_blank_gaps_px'][:8]}")

    out_p = P2_ROOT / "metrics" / "segmentation_geometry_analysis.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
