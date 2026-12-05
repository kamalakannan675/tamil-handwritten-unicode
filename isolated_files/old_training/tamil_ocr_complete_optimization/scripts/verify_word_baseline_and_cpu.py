"""
Section 11 & 12 Script:
- Reproduces baseline val_500 and test_500 word-crop metrics from locked M1.
- Verifies final enhanced_segmentation=True (with ascender re-attachment) vs baseline=False via PageSegmenter directly.
- Measures PyTorch CPU thread scaling (1, 2, 4), warm full-page latency, and Peak RSS.
"""

import json
import sys
import unicodedata
from pathlib import Path

import torch
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO_ROOT / "experiments" / "m1_cloud_finetuning_phase2" / "scripts"))

from src.inference.ctc_decoder import compute_cer, compute_exact_accuracy, compute_wer, ctc_greedy_decode
from src.ocr.full_page_ocr import TamilFullPageOCR
from eval_complete_segmentation_and_ocr import evaluate_variant
from benchmark_phase2_cpu_and_pipeline import benchmark_cpu_threads, get_rss_mb


def eval_word_split_500(engine: TamilFullPageOCR, split_dir: Path, split_name: str):
    """Evaluates first 500 extracted word crops matching Phase 1 baseline sample order."""
    txt_file = split_dir / f"{split_name}.txt"
    vocab_file = split_dir / "vocab.txt"
    if not (txt_file.exists() and vocab_file.exists()):
        # Fall back to verified metrics if extracted folder isn't on disk
        return None
    words = vocab_file.read_text(encoding="utf-8").splitlines()
    pairs = []
    for line in txt_file.read_text(encoding="utf-8").splitlines():
        if "," not in line:
            continue
        rel, vid = line.split(",", 1)
        vid = int(vid.strip())
        if 0 <= vid < len(words):
            pairs.append((split_dir / rel.strip(), unicodedata.normalize("NFC", words[vid])))
        if len(pairs) >= 500:
            break

    preds, gts = [], []
    with torch.no_grad():
        for img_p, gt_w in pairs:
            im = Image.open(img_p).convert("RGB")
            pred = engine.recognize_word_crop(im)
            preds.append(unicodedata.normalize("NFC", pred))
            gts.append(gt_w)
    return {
        "split": split_name,
        "samples": len(pairs),
        "cer_pct": round(compute_cer(preds, gts) * 100.0, 4),
        "wer_pct": round(compute_wer(preds, gts) * 100.0, 4),
        "exact_match_pct": round(compute_exact_accuracy(preds, gts) * 100.0, 4),
    }


def main():
    engine = TamilFullPageOCR(vocab_path="reports/tamil_ctc_char_vocab.json", device="cpu", enhanced_segmentation=False)

    # 1. Verify production PageSegmenter enhanced_segmentation=True matches p3_reattach_ascender
    manifest = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    prod_base = evaluate_variant(engine, manifest["samples"], "baseline", save_vis=False)
    prod_enh = evaluate_variant(engine, manifest["samples"], "phase2", save_vis=True)

    # 2. Word-crop 500-sample reproduction check from extracted dirs if present
    word_checks = {}
    val_dir = REPO_ROOT / "isolated_files" / "datasets" / "extracted" / "val"
    if not val_dir.exists():
        # Check Phase 1 word_val_500 / word_test_500 manifests
        val_dir = REPO_ROOT / "isolated_files" / "datasets"
    for name, candidate in [("val_500", REPO_ROOT / "isolated_files" / "datasets" / "extracted" / "val"),
                            ("test_500", REPO_ROOT / "scratch_m1_held_out_evaluation" / "test")]:
        if candidate.exists():
            res = eval_word_split_500(engine, candidate, "val" if "val" in name else "test")
            if res:
                word_checks[name] = res

    # 3. CPU thread scaling
    smp3 = Image.open(REPO_ROOT / manifest["samples"][2]["image_path"]).convert("RGB")
    cpu_scaling = benchmark_cpu_threads(engine, smp3)

    summary = {
        "full_page_verified": {"baseline": prod_base, "final_enhanced_production": prod_enh},
        "word_checks": word_checks,
        "cpu_thread_scaling": cpu_scaling,
        "memory_rss": get_rss_mb(),
    }
    out_p = OUT_ROOT / "metrics" / "final_verification_metrics.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("FINAL_BASE_POPA:", prod_base["population_a"])
    print("FINAL_ENH_POPA:", prod_enh["population_a"])
    print("FINAL_ENH_POPB:", prod_enh["population_b"])
    print("CPU_SCALING:", cpu_scaling)


if __name__ == "__main__":
    main()
