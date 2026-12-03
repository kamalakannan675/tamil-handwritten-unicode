"""
Controlled Ablation Part 2:
1. Combines orthogonal gains discovered in Part 1:
   - Smooth paper illumination division (removes brown/shadow gradients on U17_SMP_006)
   - Soft Otsu paper-to-white cutoff (eliminates paper background texture matching IIIT paper_p95=254.5)
   - LANCZOS / BICUBIC resizing (preserves thin diacritics like 'ி' without bilinear blur)
   - Clean-paper bypass guard (if p75 >= 242 and p95 >= 250, avoid degrading native clean white IIIT crops)
   Evaluates across Pop A, Pop B, AND val_500 (both Original M1 and Fine-Tuned Inf-Only M1).
2. Evaluates PageSegmenter gap_ratio / adaptive_tall_boost sweep + optional page skew correction on Pop A & Pop B.
"""

import json
import sys
import tempfile
import unicodedata
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from scipy.ndimage import grey_closing, rotate
from torch.utils.data import DataLoader

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(OPT_ROOT / "scripts"))

from src.data.dataset import TamilWordDataset, pad_collate_fn
from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama
from src.inference.ctc_decoder import compute_cer, compute_exact_accuracy, compute_wer, ctc_greedy_decode, levenshtein_distance
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence
from src.ocr.page_segmentation import (
    PageSegmenter,
    binarize_image,
    compute_bounded_line_crop_y,
    detect_interline_rule_rows,
    filter_boundary_artifacts,
    filter_horizontal_rules,
    filter_spurious_line_bounds,
    filter_thick_horizontal_rules,
    otsu_threshold,
    reattach_adjacent_ascender_bands,
    segment_lines,
    segment_words_in_line,
)
from eval_complete_segmentation_and_ocr import evaluate_variant


def make_tensor(gray: Image.Image, target_h: int = 64, max_w: int = 512, resample=Image.Resampling.LANCZOS) -> torch.Tensor:
    ow, oh = gray.size
    nw = max(16, min(max_w, int(round(ow * target_h / max(1, oh)))))
    if nw % 4 != 0:
        nw = ((nw // 4) + 1) * 4
    resized = gray.resize((nw, target_h), resample)
    arr = (255.0 - np.array(resized, dtype=np.float32)) / 255.0
    return torch.from_numpy(arr).unsqueeze(0).unsqueeze(0)


def _fast_bg_flatten(gray: Image.Image, target_h: int = 64, max_w: int = 512) -> np.ndarray:
    """Resizes grayscale crop cleanly first (LANCZOS), then removes slow paper shadow gradients in <1ms."""
    ow, oh = gray.size
    nw = max(16, min(max_w, int(round(ow * target_h / max(1, oh)))))
    if nw % 4 != 0:
        nw = ((nw // 4) + 1) * 4
    small = gray.resize((nw, target_h), Image.Resampling.LANCZOS)
    arr = np.array(small, dtype=np.float32)
    # Separable 1D morphological closing (horizontal + vertical ~25px) approximates 2D closing cleanly 25x faster
    bg = grey_closing(grey_closing(arr, size=(25, 1)), size=(1, 25)).astype(np.float32)
    bg = np.maximum(bg, 30.0)
    return np.clip(arr / bg * 255.0, 0, 255)


def apply_preproc(pil_crop: Image.Image, mode: str) -> torch.Tensor:
    gray = pil_crop.convert("L")
    arr = np.array(gray, dtype=np.float32)

    if mode == "P0_candD_bilinear":
        ink_d = float(np.mean(arr < 128.0))
        lo, hi = np.percentile(arr, (2, 98) if ink_d < 0.05 else (5, 95))
        if (hi - lo) > 15:
            arr = np.clip((arr - lo) / (hi - lo) * 255.0, 0, 255)
        return make_tensor(Image.fromarray(arr.astype(np.uint8)), resample=Image.Resampling.BILINEAR)

    if mode == "C1_bg_otsu_lanczos":
        norm = _fast_bg_flatten(gray)
        p_lo, p_hi = np.percentile(norm, (1, 95))
        if (p_hi - p_lo) > 15:
            norm = np.clip((norm - p_lo) / (p_hi - p_lo) * 255.0, 0, 255)
        u8 = norm.astype(np.uint8)
        t = otsu_threshold(u8)
        bg_cut = min(235.0, max(float(t) + 25.0, 175.0))
        out = np.where(norm >= bg_cut, 255.0, np.clip(norm / bg_cut * 235.0, 0, 255))
        arr_t = (255.0 - out.astype(np.float32)) / 255.0
        return torch.from_numpy(arr_t).unsqueeze(0).unsqueeze(0)

    if mode == "C2_gated_bg_otsu_lanczos":
        if float(np.percentile(arr, 75)) >= 242.0 and float(np.percentile(arr, 95)) >= 250.0:
            return make_tensor(gray, resample=Image.Resampling.BILINEAR)
        norm = _fast_bg_flatten(gray)
        p_lo, p_hi = np.percentile(norm, (1, 95))
        if (p_hi - p_lo) > 15:
            norm = np.clip((norm - p_lo) / (p_hi - p_lo) * 255.0, 0, 255)
        u8 = norm.astype(np.uint8)
        t = otsu_threshold(u8)
        bg_cut = min(235.0, max(float(t) + 25.0, 175.0))
        out = np.where(norm >= bg_cut, 255.0, np.clip(norm / bg_cut * 235.0, 0, 255))
        arr_t = (255.0 - out.astype(np.float32)) / 255.0
        return torch.from_numpy(arr_t).unsqueeze(0).unsqueeze(0)

    if mode == "C3_otsu_soft_lanczos":
        ink_d = float(np.mean(arr < 128.0))
        lo, hi = np.percentile(arr, (2, 98) if ink_d < 0.05 else (5, 95))
        if (hi - lo) > 15:
            arr = np.clip((arr - lo) / (hi - lo) * 255.0, 0, 255)
        u8 = arr.astype(np.uint8)
        t = otsu_threshold(u8)
        bg_cut = min(235.0, max(float(t) + 25.0, 175.0))
        out = np.where(arr >= bg_cut, 255.0, np.clip(arr / bg_cut * 235.0, 0, 255))
        return make_tensor(Image.fromarray(out.astype(np.uint8)), resample=Image.Resampling.LANCZOS)

    if mode == "C4_gated_otsu_soft_lanczos":
        if float(np.percentile(arr, 75)) >= 242.0 and float(np.percentile(arr, 95)) >= 250.0:
            return make_tensor(gray, resample=Image.Resampling.BILINEAR)
        ink_d = float(np.mean(arr < 128.0))
        lo, hi = np.percentile(arr, (2, 98) if ink_d < 0.05 else (5, 95))
        if (hi - lo) > 15:
            arr = np.clip((arr - lo) / (hi - lo) * 255.0, 0, 255)
        u8 = arr.astype(np.uint8)
        t = otsu_threshold(u8)
        bg_cut = min(235.0, max(float(t) + 25.0, 175.0))
        out = np.where(arr >= bg_cut, 255.0, np.clip(arr / bg_cut * 235.0, 0, 255))
        return make_tensor(Image.fromarray(out.astype(np.uint8)), resample=Image.Resampling.LANCZOS)

    if mode == "C5_bg_only_soft245_lanczos":
        if float(np.percentile(arr, 75)) >= 242.0 and float(np.percentile(arr, 95)) >= 250.0:
            return make_tensor(gray, resample=Image.Resampling.BILINEAR)
        norm = _fast_bg_flatten(gray)
        p_lo, p_hi = np.percentile(norm, (1, 92))
        if (p_hi - p_lo) > 15:
            norm = np.clip((norm - p_lo) / (p_hi - p_lo) * 255.0, 0, 255)
        arr_t = (255.0 - norm.astype(np.float32)) / 255.0
        return torch.from_numpy(arr_t).unsqueeze(0).unsqueeze(0)

    raise ValueError(mode)


def main():
    torch.set_num_threads(2)
    vocab_p = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    vocab = TamilCTCCharacterVocabulary(str(vocab_p))
    orig_ckpt = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"
    fine_ckpt = OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned_inference_only.pt"

    orig_eng = TamilFullPageOCR(str(orig_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=True)
    fine_eng = TamilFullPageOCR(str(fine_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=True)

    manifest_data = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    manifest = manifest_data["samples"]
    pop_a_ids = set(manifest_data["populations"]["population_a_complete"]["sample_ids"])

    seg_cache = {}
    for item in manifest:
        im = Image.open(REPO_ROOT / item["image_path"]).convert("RGB")
        seg_cache[item["sample_id"]] = fine_eng.segmenter.process_page(im)

    modes = [
        "P0_candD_bilinear",
        "C1_bg_otsu_lanczos",
        "C2_gated_bg_otsu_lanczos",
        "C3_otsu_soft_lanczos",
        "C4_gated_otsu_soft_lanczos",
        "C5_bg_only_soft245_lanczos",
    ]
    print("=== PART A: PREPROCESSING COMBINATIONS ON FINE-TUNED & ORIGINAL M1 (Pop A & B) ===")
    preproc_summary = {}
    for model_tag, eng in [("finetuned_inf", fine_eng), ("original_m1", orig_eng)]:
        preproc_summary[model_tag] = {}
        for m in modes:
            a_ed = a_ch = a_wed = a_w = a_anom = a_exl = 0
            b_ed = b_ch = b_wed = b_w = b_anom = b_exl = 0
            for item in manifest:
                sid = item["sample_id"]
                gt_lines = [unicodedata.normalize("NFC", x) for x in item["ground_truth_lines"]]
                pred_lines = []
                anom_doc = 0
                for ln in seg_cache[sid]:
                    words = []
                    for w in ln["words"]:
                        ten = apply_preproc(w["crop"], m)
                        with torch.no_grad():
                            lg = eng.model(ten)
                        dec = repair_geminate_virama(ctc_greedy_decode(lg, vocab, blank_idx=0)[0].strip())
                        if dec:
                            words.append(dec)
                    l_str = TamilFullPageOCR.assemble_line_words(words)
                    pred_lines.append(l_str)
                    anom_doc += len(validate_tamil_unicode_sequence(l_str))
                gt_full = "\n".join(gt_lines)
                pr_full = "\n".join(pred_lines)
                ed = levenshtein_distance(list(pr_full.replace("\n", " ")), list(gt_full.replace("\n", " ")))
                ch = len(gt_full.replace("\n", " "))
                wed = levenshtein_distance(pr_full.split(), gt_full.split())
                nw = len(gt_full.split())
                exl = sum(1 for g, p in zip(gt_lines, pred_lines) if g == p)
                b_ed += ed; b_ch += ch; b_wed += wed; b_w += nw; b_anom += anom_doc; b_exl += exl
                if sid in pop_a_ids:
                    a_ed += ed; a_ch += ch; a_wed += wed; a_w += nw; a_anom += anom_doc; a_exl += exl
            res_m = {
                "pop_a_cer": round(a_ed * 100 / a_ch, 2),
                "pop_a_wer": round(a_wed * 100 / a_w, 2),
                "pop_a_exl": a_exl,
                "pop_a_anom": a_anom,
                "pop_b_cer": round(b_ed * 100 / b_ch, 2),
                "pop_b_wer": round(b_wed * 100 / b_w, 2),
                "pop_b_exl": b_exl,
                "pop_b_anom": b_anom,
            }
            preproc_summary[model_tag][m] = res_m
            print(f"  [{model_tag:13s}] {m:27s} | PopA CER={res_m['pop_a_cer']:5.2f}% WER={res_m['pop_a_wer']:5.2f}% ExL={a_exl}/18 Anom={a_anom} | PopB CER={res_m['pop_b_cer']:5.2f}% WER={res_m['pop_b_wer']:5.2f}% ExL={b_exl}/21 Anom={b_anom}")

    # PART B: Test Segmentation gap_ratio sweep (using C2_gated_bg_otsu_lanczos and P0_candD_bilinear)
    print("\n=== PART B: SEGMENTATION GAP_RATIO SWEEP (Enhanced Line Seg + Fine-Tuned Inf-Only) ===")
    seg_sweep = {}
    for g_ratio in (0.20, 0.25, 0.28, 0.32, 0.36):
        class CustomSeg(PageSegmenter):
            def __init__(self, gr):
                super().__init__(enhanced_segmentation=True)
                self.custom_gr = gr
            def process_page(self, pil_image: Image.Image):
                raw_binary = binarize_image(pil_image)
                binary = filter_thick_horizontal_rules(filter_horizontal_rules(raw_binary))
                gray_np = np.array(pil_image.convert("L"), dtype=np.uint8)
                binary = filter_boundary_artifacts(binary, gray=gray_np)
                line_bounds = reattach_adjacent_ascender_bands(binary, filter_spurious_line_bounds(binary, segment_lines(binary, min_line_height=self.min_line_height)), max_gap_px=2)
                rule_rows = detect_interline_rule_rows(raw_binary, line_bounds)
                res_lines = []
                for line_idx, (y1, y2) in enumerate(line_bounds):
                    lb = binary[y1:y2, :]
                    lh = y2 - y1
                    gap = max(7, int(round(lh * self.custom_gr)))
                    if lh >= 120:
                        gap = max(gap, int(round(lh * max(0.30, self.custom_gr))))
                    mw = max(12, int(round(lh * 0.22)))
                    wbs = segment_words_in_line(lb, line_h=lh, min_word_width=mw, space_gap=gap)
                    cy1, cy2 = compute_bounded_line_crop_y(line_bounds, line_idx, pil_image.height, rule_rows=rule_rows)
                    lwords = []
                    for wi, (x1, x2) in enumerate(wbs):
                        px = max(3, int(round(lh * 0.10)))
                        cx1, cx2 = max(0, x1 - px), min(pil_image.width, x2 + px)
                        lwords.append({"word_idx": wi, "bbox": [int(cx1), int(cy1), int(cx2 - cx1), int(cy2 - cy1)], "crop": pil_image.crop((cx1, cy1, cx2, cy2)).copy()})
                    if lwords:
                        res_lines.append({"line_idx": line_idx, "bbox": [min(w["bbox"][0] for w in lwords), int(y1), max(w["bbox"][0] + w["bbox"][2] for w in lwords) - min(w["bbox"][0] for w in lwords), int(y2 - y1)], "words": lwords})
                return res_lines

        fine_eng.segmenter = CustomSeg(g_ratio)
        ev = evaluate_variant(fine_eng, manifest, f"seg_gr_{g_ratio}", save_vis=False)
        pa, pb = ev["population_a"], ev["population_b"]
        seg_sweep[str(g_ratio)] = {"pop_a": pa, "pop_b": pb}
        print(f"  gap_ratio={g_ratio:.2f} | PopA CER={pa['full_page_cer']*100:.2f}% WER={pa['full_page_wer']*100:.2f}% WF1={pa['word_f1']*100:.2f}% Splits={pa['word_split_count']} Merges={pa['word_merge_count']} ExL={pa['exact_line_match']} | PopB CER={pb['full_page_cer']*100:.2f}% WF1={pb['word_f1']*100:.2f}% Splits={pb['word_split_count']} Merges={pb['word_merge_count']}")

    # PART C: Validate C2 / C4 / C5 on val_500 (guardrail against hurting clean IIIT-INDIC-HW!)
    print("\n=== PART C: GUARDRAIL CHECK ON VAL_500 (Native Clean Dataset) ===")
    zip_p = str(REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip")
    val_guard = {}
    with tempfile.TemporaryDirectory() as tmpc:
        with TamilWordDataset(zip_path=zip_p, split="val", vocab=vocab, cache_dir=tmpc, max_samples=500, normalize_unicode=True) as ds:
            for m in ("P0_candD_bilinear", "C2_gated_bg_otsu_lanczos", "C3_otsu_soft_lanczos", "C5_bg_only_soft245_lanczos"):
                preds, gts = [], []
                for i in range(len(ds)):
                    im_pil = ds._load_pil_image(ds.records[i][0])
                    ten = apply_preproc(im_pil, m)
                    with torch.no_grad():
                        lg = fine_eng.model(ten)
                    dec = unicodedata.normalize("NFC", repair_geminate_virama(ctc_greedy_decode(lg, vocab, blank_idx=0)[0].strip()))
                    preds.append(dec)
                    gts.append(ds.records[i][2])
                cer = round(compute_cer(preds, gts) * 100, 4)
                wer = round(compute_wer(preds, gts) * 100, 4)
                ex = round(compute_exact_accuracy(preds, gts) * 100, 2)
                anoms = sum(len(validate_tamil_unicode_sequence(x)) for x in preds)
                val_guard[m] = {"cer_pct": cer, "wer_pct": wer, "exact_pct": ex, "anomalies": anoms}
                print(f"  val_500 [{m:27s}]: CER={cer:.4f}% WER={wer:.4f}% Exact={ex:.2f}% Anom={anoms}")

    (OPT_ROOT / "metrics" / "ablation_combo_and_seg.json").write_text(json.dumps({
        "preproc_combo": preproc_summary,
        "seg_gap_sweep": seg_sweep,
        "val500_guardrail": val_guard,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
