"""
Phase 1 & 2 Deep Investigation Script:
Traces every single Unicode anomaly and U17_SMP_009 regression ('லகு' -> 'லாு')
stage by stage through segmentation, crop geometry, preprocessed tensor stats,
raw CTC per-timestep argmax & top-3 softmax probabilities, ctc_greedy_decode,
repair_geminate_virama, and Unicode NFC normalization.
"""

import json
import sys
import unicodedata
from pathlib import Path

import torch
import torch.nn.functional as F

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from PIL import Image
from src.data.vocab import repair_geminate_virama
from src.inference.ctc_decoder import ctc_greedy_decode
from src.ocr.full_page_ocr import (
    TAMIL_INDEPENDENT_VOWELS,
    TAMIL_VOWEL_SIGNS,
    TAMIL_VIRAMA,
    TamilFullPageOCR,
    validate_tamil_unicode_sequence,
)


def codepoint_repr(s: str) -> str:
    return " ".join(f"{ch}(U+{ord(ch):04X})" for ch in s)


def trace_word_logits(engine: TamilFullPageOCR, crop: Image.Image) -> dict:
    t = engine.preprocess_word_crop(crop).to(engine.device)
    with torch.no_grad():
        logits = engine.model(t)  # (T, 1, C)
    probs = F.softmax(logits[:, 0, :], dim=-1)  # (T, C)
    top3_p, top3_i = torch.topk(probs, k=3, dim=-1)
    argmax_ids = top3_i[:, 0].tolist()

    # Track per-timestep emissions (skipping runs of blank unless interesting, keep all non-blank transitions)
    frames = []
    collapsed_ids = []
    prev = None
    for step_idx, tok in enumerate(argmax_ids):
        if tok != prev:
            if tok != 0:
                collapsed_ids.append(tok)
                frames.append({
                    "t": int(step_idx),
                    "top3": [
                        {
                            "token": engine.vocab.idx2char.get(int(top3_i[step_idx, k]), ""),
                            "id": int(top3_i[step_idx, k]),
                            "prob": round(float(top3_p[step_idx, k]), 4),
                        }
                        for k in range(3)
                    ],
                })
            prev = tok

    raw_no_nfc = "".join(engine.vocab.idx2char.get(i, "") for i in collapsed_ids)
    raw_greedy = ctc_greedy_decode(logits, engine.vocab, blank_idx=0)[0]
    repaired = repair_geminate_virama(raw_greedy.strip())
    nfc_out = unicodedata.normalize("NFC", repaired)
    anoms = validate_tamil_unicode_sequence(nfc_out)

    return {
        "tensor_shape": list(t.shape),
        "raw_collapsed_tokens": [engine.vocab.idx2char.get(i, "") for i in collapsed_ids],
        "raw_before_nfc": raw_no_nfc,
        "raw_before_nfc_cp": codepoint_repr(raw_no_nfc),
        "after_ctc_greedy_decode": raw_greedy,
        "after_repair_geminate_virama": repaired,
        "after_nfc": nfc_out,
        "after_nfc_cp": codepoint_repr(nfc_out),
        "anomalies": anoms,
        "non_blank_emission_frames": frames,
    }


def main():
    manifest = json.loads(
        (REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json")
        .read_text(encoding="utf-8")
    )
    vocab_path = str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json")
    orig_engine = TamilFullPageOCR(
        checkpoint_path=str(REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"),
        vocab_path=vocab_path,
        device="cpu",
        enhanced_segmentation=True,
    )
    fine_engine = TamilFullPageOCR(
        checkpoint_path=str(OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned.pt"),
        vocab_path=vocab_path,
        device="cpu",
        enhanced_segmentation=True,
    )

    crops_dir = OPT_ROOT / "visualizations" / "anomaly_crops"
    crops_dir.mkdir(parents=True, exist_ok=True)

    detailed_cases = []
    for item in manifest["samples"]:
        sid = item["sample_id"]
        img = Image.open(REPO_ROOT / item["image_path"]).convert("RGB")
        seg_lines = fine_engine.segmenter.process_page(img)
        gt_lines = item["ground_truth_lines"]

        for li, line in enumerate(seg_lines):
            gt_ln = gt_lines[li] if li < len(gt_lines) else ""
            gt_words = gt_ln.split()
            for wi, w_item in enumerate(line["words"]):
                orig_trace = trace_word_logits(orig_engine, w_item["crop"])
                fine_trace = trace_word_logits(fine_engine, w_item["crop"])
                has_anom = bool(orig_trace["anomalies"] or fine_trace["anomalies"])
                # Also force-capture U17_SMP_009 L1 all words to inspect 'லகு' -> 'லாு' context cleanly
                is_smp009_l1 = (sid == "U17_SMP_009" and li == 1)
                if has_anom or is_smp009_l1:
                    crop_file = crops_dir / f"{sid}_L{li}_W{wi}.png"
                    w_item["crop"].save(crop_file)
                    detailed_cases.append({
                        "sample_id": sid,
                        "line_idx": li,
                        "word_idx": wi,
                        "line_bbox": line["bbox"],
                        "word_bbox": w_item["bbox"],
                        "crop_size": list(w_item["crop"].size),
                        "crop_saved": str(crop_file.relative_to(REPO_ROOT)),
                        "gt_line": gt_ln,
                        "gt_word_pos_approx": gt_words[wi] if wi < len(gt_words) else "",
                        "orig_m1_trace": orig_trace,
                        "fine_m1_trace": fine_trace,
                    })

    out_p = OPT_ROOT / "metrics" / "unicode_anomaly_deep_trace.json"
    out_p.write_text(json.dumps(detailed_cases, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"TRACED {len(detailed_cases)} crops -> {out_p}")
    for c in detailed_cases:
        print(
            f"{c['sample_id']} L{c['line_idx']}W{c['word_idx']} crop={c['crop_size']} gt~='{c['gt_word_pos_approx']}' | "
            f"ORIG='{c['orig_m1_trace']['after_nfc']}' (anom={len(c['orig_m1_trace']['anomalies'])}) | "
            f"FINE='{c['fine_m1_trace']['after_nfc']}' (anom={len(c['fine_m1_trace']['anomalies'])})"
        )


if __name__ == "__main__":
    main()
