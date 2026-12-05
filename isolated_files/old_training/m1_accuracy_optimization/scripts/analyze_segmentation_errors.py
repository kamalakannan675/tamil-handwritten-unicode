"""Phase 7.4 Full-Page Segmentation Diagnostic Analyzer across Population A/B."""

import json, sys
from pathlib import Path
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[3]
EXP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.ocr.full_page_ocr import TamilFullPageOCR


def main():
    manifest = json.loads((EXP_ROOT / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    engine = TamilFullPageOCR(
        checkpoint_path=str(REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"),
        vocab_path=str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"),
        device="cpu",
    )

    diagnostics = []
    for item in manifest["samples"]:
        sid = item["sample_id"]
        img_p = REPO_ROOT / item["image_path"]
        im = Image.open(img_p).convert("RGB")
        seg_lines = engine.segmenter.process_page(im)
        preflight = engine.segmenter.assess_image_quality(im)
        ocr_res = engine.process_document(im)

        gt_lines = item["ground_truth_lines"]
        gt_words_total = sum(len(l.split()) for l in gt_lines)
        pred_lines_text = [l["line_text"] for l in ocr_res["lines"] if l["line_text"]]

        diag = {
            "sample_id": sid,
            "image_size": [im.width, im.height],
            "preflight_status": preflight["quality_status"],
            "median_line_height_px": preflight["median_line_height"],
            "gt_line_count": len(gt_lines),
            "pred_line_count": len(pred_lines_text),
            "gt_word_count": gt_words_total,
            "pred_word_count": ocr_res["total_words"],
            "word_count_ratio": round(ocr_res["total_words"] / max(1, gt_words_total), 2),
            "line_details": [
                {
                    "line_idx": l["line_idx"],
                    "bbox": l["bbox"],
                    "word_count": len(l["words"]),
                    "line_text": l["line_text"],
                    "word_widths_px": [w["bbox"][2] for w in l["words"]],
                }
                for l in ocr_res["lines"]
            ],
        }
        diagnostics.append(diag)
        print(
            f"{sid}: GT_lines={diag['gt_line_count']} vs Pred_lines={diag['pred_line_count']} | "
            f"GT_words={diag['gt_word_count']} vs Pred_words={diag['pred_word_count']} "
            f"(ratio={diag['word_count_ratio']}x) | median_h={diag['median_line_height_px']}"
        )

    out_p = EXP_ROOT / "metrics" / "segmentation_diagnostics.json"
    out_p.write_text(json.dumps(diagnostics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved segmentation diagnostics to {out_p}")


if __name__ == "__main__":
    main()
