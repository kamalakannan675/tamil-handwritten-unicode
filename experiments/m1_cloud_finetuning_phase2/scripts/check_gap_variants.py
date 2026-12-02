"""Quick targeted sweep comparing rule-filter + gap_ratio [0.25..0.28] + tall_boost + capped2 vs baseline col_thresh."""
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.ocr.full_page_ocr import TamilFullPageOCR
from run_segmentation_ablations import evaluate_config, P2_ROOT


def main():
    manifest = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    engine = TamilFullPageOCR(vocab_path="reports/tamil_ctc_char_vocab.json", device="cpu")

    variants = [
        ("rule_base_g0.25_tall", dict(thick_rule_filter=True, spurious_line_filter=True, gap_ratio=0.25, col_thresh_mode="baseline", adaptive_gap_mode="tall_boost")),
        ("rule_base_g0.26_tall", dict(thick_rule_filter=True, spurious_line_filter=True, gap_ratio=0.26, col_thresh_mode="baseline", adaptive_gap_mode="tall_boost")),
        ("rule_base_g0.27_tall", dict(thick_rule_filter=True, spurious_line_filter=True, gap_ratio=0.27, col_thresh_mode="baseline", adaptive_gap_mode="tall_boost")),
        ("rule_base_g0.28_tall", dict(thick_rule_filter=True, spurious_line_filter=True, gap_ratio=0.28, col_thresh_mode="baseline", adaptive_gap_mode="tall_boost", save_vis_prefix="cand_g28")),
        ("rule_cap2_g0.26_tall", dict(thick_rule_filter=True, spurious_line_filter=True, gap_ratio=0.26, col_thresh_mode="capped2", adaptive_gap_mode="tall_boost")),
    ]
    out = []
    for name, kw in variants:
        r = evaluate_config(engine, manifest["samples"], name, **kw)
        out.append(r)
        pa, pb = r["population_a"], r["population_b"]
        print(f"{name:24s} | PopA CER={pa['cer']*100:5.2f}% WER={pa['wer']*100:6.2f}% WF1={pa['word_f1']*100:5.2f}% FL={pa['false_lines']} PW={pa['pred_words']}/{pa['gt_words']} Anom={pa['anomalies']} | PopB CER={pb['cer']*100:5.2f}% WER={pb['wer']*100:6.2f}%")
        for s in r["per_sample"]:
            if s["sample_id"] in ("U17_SMP_001", "U17_SMP_003", "U17_SMP_006"):
                print(f"   {s['sample_id']}: PW={s['pred_words']}/{s['gt_words']} CER={s['cer']*100:.2f}% WER={s['wer']*100:.2f}% Anom={s['anomalies']} lines={s['pred_lines_text']}")

    (P2_ROOT / "metrics" / "segmentation_gap_sweep.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
