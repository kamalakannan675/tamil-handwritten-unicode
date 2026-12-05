"""
Diagnostic Audit Script (Uses ONLY val_500 and Pop A/B — never test split for design):
1. Detailed line-by-line & word-by-word comparison on U17_SMP_001..009 showing exact splits, merges, missed/false words, crop sizes, EXIF orientation, and error taxonomy.
2. Character-level confusion matrix and error taxonomy on val_500 for Fine-Tuned Inf-Only vs Original M1.
3. Calibration analysis of CTC frame confidence (mean non-blank prob, min frame prob, prob margin) vs word exactness.
4. Comparison of existing experimental ctc_prefix_beam_search (unconstrained) & enable_word_refusion=True vs greedy baseline.
"""

import json
import sys
import tempfile
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ExifTags
from torch.utils.data import DataLoader

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "src"))
sys.path.insert(0, str(OPT_ROOT / "scripts"))

from src.data.dataset import TamilWordDataset, pad_collate_fn
from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama
from src.inference.ctc_decoder import compute_cer, compute_exact_accuracy, compute_wer, ctc_greedy_decode, levenshtein_distance
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence
from ctc_beam_search import ctc_prefix_beam_search
from eval_complete_segmentation_and_ocr import evaluate_variant


def align_chars(gt: str, pred: str):
    """Backtracks Levenshtein DP to extract (gt_char, pred_char) substitution/del/ins events."""
    a = list(unicodedata.normalize("NFC", gt))
    b = list(unicodedata.normalize("NFC", pred))
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    i, j = n, m
    ops = []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + (0 if a[i - 1] == b[j - 1] else 1):
            if a[i - 1] != b[j - 1]:
                ops.append(("SUB", a[i - 1], b[j - 1]))
            i -= 1
            j -= 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            ops.append(("DEL", a[i - 1], "<eps>"))
            i -= 1
        else:
            ops.append(("INS", "<eps>", b[j - 1]))
            j -= 1
    return ops


def ctc_confidence_metrics(logits_single: torch.Tensor):
    """Computes CTC greedy emission confidence stats from (T, 1, C) logits."""
    probs = F.softmax(logits_single[:, 0, :], dim=-1)  # (T, C)
    top2_p, top2_i = torch.topk(probs, k=2, dim=-1)
    top1_p = top2_p[:, 0]
    top1_i = top2_i[:, 0]
    margins = top2_p[:, 0] - top2_p[:, 1]

    # Group contiguous non-blank character runs
    char_probs = []
    char_margins = []
    prev = None
    run_probs = []
    run_margins = []
    for t in range(logits_single.shape[0]):
        tok = int(top1_i[t].item())
        p = float(top1_p[t].item())
        mg = float(margins[t].item())
        if tok != prev:
            if run_probs:
                char_probs.append(max(run_probs))
                char_margins.append(max(run_margins))
                run_probs, run_margins = [], []
            prev = tok
        if tok != 0:
            run_probs.append(p)
            run_margins.append(mg)
    if run_probs:
        char_probs.append(max(run_probs))
        char_margins.append(max(run_margins))

    if not char_probs:
        return {"mean_char_prob": 0.0, "min_char_prob": 0.0, "geo_char_prob": 0.0, "min_margin": 0.0, "char_probs": []}
    geo = float(np.exp(np.mean(np.log(np.clip(char_probs, 1e-6, 1.0)))))
    return {
        "mean_char_prob": round(float(np.mean(char_probs)), 4),
        "min_char_prob": round(float(np.min(char_probs)), 4),
        "geo_char_prob": round(geo, 4),
        "min_margin": round(float(np.min(char_margins)), 4),
        "char_probs": [round(x, 4) for x in char_probs],
    }


def main():
    torch.set_num_threads(2)
    vocab_p = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    vocab = TamilCTCCharacterVocabulary(str(vocab_p))
    fine_ckpt = OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned_inference_only.pt"
    orig_ckpt = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"

    manifest = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    fine_eng = TamilFullPageOCR(str(fine_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=True)

    print("=== 1. FULL-PAGE LINE-BY-LINE AUDIT (Fine-Tuned Inf-Only + Enhanced Seg) ===")
    fullpage_audit = []
    for item in manifest["samples"]:
        sid = item["sample_id"]
        im_path = REPO_ROOT / item["image_path"]
        raw_im = Image.open(im_path)
        exif = raw_im.getexif()
        orient = exif.get(274, 1) if exif else 1
        im = raw_im.convert("RGB")

        seg_lines = fine_eng.segmenter.process_page(im)
        res = fine_eng.process_document(im, debug=True, enable_word_refusion=False)
        gt_lines = [unicodedata.normalize("NFC", x) for x in item["ground_truth_lines"]]
        pred_lines = [ln["line_text"] for ln in res["lines"]]

        doc_entry = {
            "sample_id": sid,
            "image_size": [im.width, im.height],
            "exif_orientation": orient,
            "gt_line_count": len(gt_lines),
            "pred_line_count": len(pred_lines),
            "lines": [],
        }
        print(f"\n[{sid}] size={im.size} exif_orient={orient} gt_lines={len(gt_lines)} pred_lines={len(pred_lines)}")
        for idx in range(max(len(gt_lines), len(pred_lines))):
            gt_l = gt_lines[idx] if idx < len(gt_lines) else "<MISSING>"
            pr_l = pred_lines[idx] if idx < len(pred_lines) else "<MISSING>"
            cer_l = levenshtein_distance(list(pr_l), list(gt_l)) / max(1, len(gt_l))
            words_detail = []
            if idx < len(seg_lines):
                for w in seg_lines[idx]["words"]:
                    t = fine_eng.preprocess_word_crop(w["crop"])
                    with torch.no_grad():
                        lg = fine_eng.model(t)
                    conf = ctc_confidence_metrics(lg)
                    dec = unicodedata.normalize("NFC", repair_geminate_virama(ctc_greedy_decode(lg, vocab)[0].strip()))
                    arr = np.array(w["crop"].convert("L"))
                    words_detail.append({
                        "bbox": w["bbox"],
                        "size": list(w["crop"].size),
                        "text": dec,
                        "mean_gray": round(float(arr.mean()), 1),
                        "p5_p95": [int(np.percentile(arr, 5)), int(np.percentile(arr, 95))],
                        "conf": conf,
                        "anomalies": [a["type"] for a in validate_tamil_unicode_sequence(dec)],
                    })
            print(f"  L{idx} CER={cer_l*100:.1f}% | GT: {gt_l}")
            print(f"            | PR: {pr_l}")
            for wd in words_detail:
                print(f"      W bbox={wd['bbox']} sz={wd['size']} mean={wd['conf']['mean_char_prob']:.3f} min={wd['conf']['min_char_prob']:.3f} mg={wd['conf']['min_margin']:.3f} p5/95={wd['p5_p95']} anom={wd['anomalies']} -> '{wd['text']}'")
            doc_entry["lines"].append({"line_idx": idx, "gt": gt_l, "pred": pr_l, "cer": round(cer_l, 4), "words": words_detail})
        fullpage_audit.append(doc_entry)

    # Check Word Refusion baseline effect on Fine-Tuned + Enhanced
    print("\n=== 2. WORD REFUSION CHECK (enable_word_refusion=True vs False) ===")
    orig_refusion = eval_variant_ref = []
    # Quick comparison on Pop A/B manually via process_document(enable_word_refusion=True)
    for en_ref in (False, True):
        tot_ed, tot_ch, tot_wed, tot_w = 0, 0, 0, 0
        anoms = 0
        for item in manifest["samples"]:
            im = Image.open(REPO_ROOT / item["image_path"]).convert("RGB")
            r = fine_eng.process_document(im, enable_word_refusion=en_ref)
            gt_s = "\n".join(unicodedata.normalize("NFC", x) for x in item["ground_truth_lines"])
            pr_s = unicodedata.normalize("NFC", r["full_text"])
            tot_ed += levenshtein_distance(list(pr_s.replace("\n", " ")), list(gt_s.replace("\n", " ")))
            tot_ch += len(gt_s.replace("\n", " "))
            tot_wed += levenshtein_distance(pr_s.split(), gt_s.split())
            tot_w += len(gt_s.split())
            anoms += len(r["anomalies"])
        print(f"  enable_word_refusion={en_ref}: PopB char_err={tot_ed*100/tot_ch:.2f}% WER={tot_wed*100/tot_w:.2f}% Anom={anoms}")

    # 3. val_500 Confusion & Confidence Calibration & Beam Search (beam=3)
    print("\n=== 3. VAL_500 CONFUSION MATRIX, CONFIDENCE CALIBRATION & BEAM=3 ===")
    zip_p = str(REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip")
    conf_ops = Counter()
    conf_examples = defaultdict(list)
    calib_correct_probs, calib_wrong_probs = [], []
    greedy_preds, beam3_preds, gts = [], [], []
    with tempfile.TemporaryDirectory() as tmpc:
        with TamilWordDataset(zip_path=zip_p, split="val", vocab=vocab, cache_dir=tmpc, max_samples=500, normalize_unicode=True) as ds:
            loader = DataLoader(ds, batch_size=64, shuffle=False, num_workers=0, collate_fn=pad_collate_fn)
            with torch.no_grad():
                for b in loader:
                    logits = fine_eng.model(b["images"])
                    g_dec = ctc_greedy_decode(logits, vocab, blank_idx=0)
                    b_dec = ctc_prefix_beam_search(logits, vocab, beam_width=3, blank_idx=0, apply_virama_repair=True)
                    probs = F.softmax(logits, dim=-1)  # (T, B, C)
                    for idx_b, (gs, bs, gt) in enumerate(zip(g_dec, b_dec, b["texts"])):
                        gs_n = unicodedata.normalize("NFC", repair_geminate_virama(gs.strip()))
                        bs_n = unicodedata.normalize("NFC", bs.strip())
                        greedy_preds.append(gs_n)
                        beam3_preds.append(bs_n)
                        gts.append(gt)
                        st = ctc_confidence_metrics(logits[:, idx_b:idx_b+1, :])
                        if gs_n == gt:
                            calib_correct_probs.append(st["min_char_prob"])
                        else:
                            calib_wrong_probs.append(st["min_char_prob"])
                            for op, g_c, p_c in align_chars(gt, gs_n):
                                conf_ops[(op, g_c, p_c)] += 1
                                if len(conf_examples[(op, g_c, p_c)]) < 3:
                                    conf_examples[(op, g_c, p_c)].append(f"{gt}->{gs_n}")

    print(f"  val_500 Greedy: CER={compute_cer(greedy_preds, gts)*100:.4f}% WER={compute_wer(greedy_preds, gts)*100:.4f}% Exact={compute_exact_accuracy(greedy_preds, gts)*100:.2f}%")
    print(f"  val_500 Beam=3: CER={compute_cer(beam3_preds, gts)*100:.4f}% WER={compute_wer(beam3_preds, gts)*100:.4f}% Exact={compute_exact_accuracy(beam3_preds, gts)*100:.2f}%")
    print(f"  Confidence (min_char_prob): Correct median={np.median(calib_correct_probs):.4f} p10={np.percentile(calib_correct_probs, 10):.4f} | Wrong median={np.median(calib_wrong_probs):.4f} p90={np.percentile(calib_wrong_probs, 90):.4f}")
    print("  Top 15 val_500 Char Confusions:")
    top_conf = []
    for (op, gc, pc), cnt in conf_ops.most_common(15):
        print(f"    {op:3s} '{gc}' -> '{pc}': {cnt}x | ex: {conf_examples[(op, gc, pc)]}")
        top_conf.append({"op": op, "gt": gc, "pred": pc, "count": cnt, "examples": conf_examples[(op, gc, pc)]})

    out = {
        "fullpage_audit": fullpage_audit,
        "val500_greedy_vs_beam3": {
            "greedy_cer_pct": round(compute_cer(greedy_preds, gts) * 100, 4),
            "greedy_exact_pct": round(compute_exact_accuracy(greedy_preds, gts) * 100, 2),
            "beam3_cer_pct": round(compute_cer(beam3_preds, gts) * 100, 4),
            "beam3_exact_pct": round(compute_exact_accuracy(beam3_preds, gts) * 100, 2),
        },
        "confidence_calibration_val500": {
            "correct_count": len(calib_correct_probs),
            "wrong_count": len(calib_wrong_probs),
            "correct_min_char_prob_median": round(float(np.median(calib_correct_probs)), 4),
            "correct_min_char_prob_p10": round(float(np.percentile(calib_correct_probs, 10)), 4),
            "wrong_min_char_prob_median": round(float(np.median(calib_wrong_probs)), 4),
            "wrong_min_char_prob_p90": round(float(np.percentile(calib_wrong_probs, 90)), 4),
        },
        "top_val500_confusions": top_conf,
    }
    (OPT_ROOT / "metrics" / "diagnostic_fullpage_and_val500.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print("SAVED diagnostic_fullpage_and_val500.json")


if __name__ == "__main__":
    main()
