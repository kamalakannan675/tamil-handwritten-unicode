"""
Phase 5 Release Backup & Snapshot Preview:
1. Backs up existing Render E2E reference text snapshots (`sample_1..8/tamil_handwritten_ocr.txt`)
   into `experiments/tamil_ocr_complete_optimization/backups/pre_promotion_render_snapshots/`.
2. Runs the promoted OCR configuration (`best_model_finetuned_inference_only.pt` +
   enhanced_segmentation=True + enhanced_preprocessing=True) across sample_1..sample_8
   to verify outputs side-by-side cleanly before regenerating reference snapshots.
"""

import json
import shutil
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.ocr.full_page_ocr import TamilFullPageOCR


def main():
    backup_dir = OPT_ROOT / "backups" / "pre_promotion_render_snapshots"
    backup_dir.mkdir(parents=True, exist_ok=True)
    sample_dir = REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change"

    eng = TamilFullPageOCR(
        checkpoint_path=str(OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned_inference_only.pt"),
        vocab_path=str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"),
        device="cpu",
        enhanced_segmentation=True,
        enhanced_preprocessing=True,
    )

    diffs = []
    for s in range(1, 9):
        ext = "jpeg" if s == 8 else "jpg"
        sdir = sample_dir / f"sample_{s}"
        img_p = sdir / f"sample_{s}.{ext}"
        txt_p = sdir / "tamil_handwritten_ocr.txt"
        if not img_p.exists():
            continue

        old_txt = ""
        if txt_p.exists():
            shutil.copy2(txt_p, backup_dir / f"sample_{s}_tamil_handwritten_ocr.txt")
            old_txt = txt_p.read_text(encoding="utf-8").strip()

        t0 = time.perf_counter()
        res = eng.process_document(str(img_p))
        dt = time.perf_counter() - t0
        new_txt = res.get("full_text", "").strip()
        if "--apply" in sys.argv:
            txt_p.write_text(new_txt + ("\n" if new_txt else ""), encoding="utf-8")
        diffs.append({
            "sample": s,
            "elapsed_sec": round(dt, 2),
            "lines": res["total_lines"],
            "words": res["total_words"],
            "anomalies": len(res.get("anomalies", [])),
            "uncertain_words": res.get("uncertain_words_count", 0),
            "old_text": old_txt,
            "new_text": new_txt,
        })
        print(f"=== SAMPLE {s} ({dt:.2f}s | lines={res['total_lines']} | words={res['total_words']} | anoms={len(res.get('anomalies', []))}) ===", flush=True)
        print("  OLD:", old_txt.replace("\n", " / "), flush=True)
        print("  NEW:", new_txt.replace("\n", " / "), flush=True)

    (backup_dir / "promoted_vs_archived_samples_1_to_8.json").write_text(
        json.dumps(diffs, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print("BACKUP_AND_PREVIEW_OK", flush=True)


if __name__ == "__main__":
    main()
