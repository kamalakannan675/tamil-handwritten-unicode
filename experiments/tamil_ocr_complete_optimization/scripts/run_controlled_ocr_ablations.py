"""
Controlled Preprocessing, Segmentation & Decoding Ablation Suite (Pop A, Pop B & val_500 ONLY — test split untouched):
Tests physical hypotheses one factor at a time against the exact Fine-Tuned Inf-Only + Enhanced Seg baseline:
  1. IIIT-INDIC-HW val crop geometry audit (how tight are training crops vs PageSegmenter crops?)
  2. Preprocessing ablations (raw, Cand D, soft bg flatten / illumination normalization, vertical tight crop, resampling filter, soft paper cleanup)
  3. Segmentation ablations (gap_ratio sweep, skew correction, tight vertical line/word crop)
  4. Beam width / confidence-guided crop rescaling on low-confidence & anomalous tokens.
"""

import json
import sys
import tempfile
import unicodedata
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageFilter
from scipy.ndimage import uniform_filter, grey_closing
from torch.utils.data import DataLoader

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(OPT_ROOT / "scripts"))

from src.data.dataset import TamilWordDataset, pad_collate_fn
from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama
from src.inference.ctc_decoder import compute_cer, compute_exact_accuracy, compute_wer, ctc_greedy_decode, levenshtein_distance
from src.models.crnn import TamilCRNN
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence
from src.ocr.page_segmentation import PageSegmenter, otsu_threshold


def make_tensor_from_pil(gray: Image.Image, target_h: int = 64, max_w: int = 512, resample=Image.Resampling.BILINEAR) -> torch.Tensor:
    ow, oh = gray.size
    nw = max(16, min(max_w, int(round(ow * target_h / max(1, oh)))))
    if nw % 4 != 0:
        nw = ((nw // 4) + 1) * 4
    resized = gray.resize((nw, target_h), resample)
    arr = (255.0 - np.array(resized, dtype=np.float32)) / 255.0
    return torch.from_numpy(arr).unsqueeze(0).unsqueeze(0)


def preprocess_variant(pil_crop: Image.Image, mode: str) -> torch.Tensor:
    gray = pil_crop.convert("L")
    arr = np.array(gray, dtype=np.float32)

    if mode == "P0_candD_baseline":
        ink_d = float(np.mean(arr < 128.0))
        lo, hi = np.percentile(arr, (2, 98) if ink_d < 0.05 else (5, 95))
        if (hi - lo) > 15:
            arr = np.clip((arr - lo) / (hi - lo) * 255.0, 0, 255)
        return make_tensor_from_pil(Image.fromarray(arr.astype(np.uint8)))

    if mode == "P1_raw_dataset_match":
        return make_tensor_from_pil(gray)

    if mode == "P2_bg_flatten_stretch":
        # Morphological closing estimates local paper illumination cleanly, removing shadows
        k = max(15, min(51, (min(arr.shape) // 2) | 1))
        bg = grey_closing(arr, size=(k, k)).astype(np.float32)
        bg = np.maximum(bg, 30.0)
        norm = np.clip(arr / bg * 255.0, 0, 255)
        # Clean bright paper near 255 while stretching remaining ink smoothly
        p_lo, p_hi = np.percentile(norm, (1, 92))
        if (p_hi - p_lo) > 15:
            norm = np.clip((norm - p_lo) / (p_hi - p_lo) * 255.0, 0, 255)
        return make_tensor_from_pil(Image.fromarray(norm.astype(np.uint8)))

    if mode == "P3_candD_plus_v_tight":
        ink_d = float(np.mean(arr < 128.0))
        lo, hi = np.percentile(arr, (2, 98) if ink_d < 0.05 else (5, 95))
        if (hi - lo) > 15:
            arr = np.clip((arr - lo) / (hi - lo) * 255.0, 0, 255)
        u8 = arr.astype(np.uint8)
        t = otsu_threshold(u8)
        row_fg = np.any(u8 <= t, axis=1)
        if np.any(row_fg):
            ys = np.where(row_fg)[0]
            y1, y2 = int(ys[0]), int(ys[-1])
            ink_h = y2 - y1 + 1
            if ink_h >= 8 and ink_h < 0.72 * arr.shape[0]:
                pad = max(3, int(round(ink_h * 0.12)))
                y1 = max(0, y1 - pad)
                y2 = min(arr.shape[0] - 1, y2 + pad)
                u8 = u8[y1:y2 + 1, :]
        return make_tensor_from_pil(Image.fromarray(u8))

    if mode == "P4_bg_flatten_v_tight":
        k = max(15, min(51, (min(arr.shape) // 2) | 1))
        bg = grey_closing(arr, size=(k, k)).astype(np.float32)
        bg = np.maximum(bg, 30.0)
        norm = np.clip(arr / bg * 255.0, 0, 255)
        p_lo, p_hi = np.percentile(norm, (1, 90))
        if (p_hi - p_lo) > 15:
            norm = np.clip((norm - p_lo) / (p_hi - p_lo) * 255.0, 0, 255)
        u8 = norm.astype(np.uint8)
        t = otsu_threshold(u8)
        row_fg = np.any(u8 <= t, axis=1)
        if np.any(row_fg):
            ys = np.where(row_fg)[0]
            y1, y2 = int(ys[0]), int(ys[-1])
            ink_h = y2 - y1 + 1
            if ink_h >= 8 and ink_h < 0.72 * u8.shape[0]:
                pad = max(3, int(round(ink_h * 0.12)))
                y1 = max(0, y1 - pad)
                y2 = min(u8.shape[0] - 1, y2 + pad)
                u8 = u8[y1:y2 + 1, :]
        return make_tensor_from_pil(Image.fromarray(u8))

    if mode == "P5_candD_lanczos":
        ink_d = float(np.mean(arr < 128.0))
        lo, hi = np.percentile(arr, (2, 98) if ink_d < 0.05 else (5, 95))
        if (hi - lo) > 15:
            arr = np.clip((arr - lo) / (hi - lo) * 255.0, 0, 255)
        return make_tensor_from_pil(Image.fromarray(arr.astype(np.uint8)), resample=Image.Resampling.LANCZOS)

    if mode == "P6_paper_white_otsu_soft":
        # Push pixels clearly brighter than (otsu + 0.35*(p90-otsu)) toward clean white 255
        ink_d = float(np.mean(arr < 128.0))
        lo, hi = np.percentile(arr, (2, 98) if ink_d < 0.05 else (5, 95))
        if (hi - lo) > 15:
            arr = np.clip((arr - lo) / (hi - lo) * 255.0, 0, 255)
        u8 = arr.astype(np.uint8)
        t = otsu_threshold(u8)
        bg_cut = min(235.0, max(float(t) + 25.0, 175.0))
        arr = np.where(arr >= bg_cut, 255.0, np.clip(arr / bg_cut * 235.0, 0, 255))
        return make_tensor_from_pil(Image.fromarray(arr.astype(np.uint8)))

    if mode == "P7_bg_div_mild":
        # Soft illumination division only (no aggressive paper cutoff), p2..p98 stretch
        k = max(21, min(65, (min(arr.shape) // 2) | 1))
        bg = grey_closing(arr, size=(k, k)).astype(np.float32)
        bg = np.maximum(bg, 40.0)
        norm = np.clip(arr / bg * 245.0, 0, 255)
        p_lo, p_hi = np.percentile(norm, (2, 96))
        if (p_hi - p_lo) > 15:
            norm = np.clip((norm - p_lo) / (p_hi - p_lo) * 255.0, 0, 255)
        return make_tensor_from_pil(Image.fromarray(norm.astype(np.uint8)))

    raise ValueError(mode)


def eval_fullpage_with_preproc(model, vocab, seg_cache: dict, manifest: list, pop_a_ids: set, mode: str):
    a_ed, a_ch, a_wed, a_w, a_anom, a_exl = 0, 0, 0, 0, 0, 0
    b_ed, b_ch, b_wed, b_w, b_anom, b_exl = 0, 0, 0, 0, 0, 0
    for item in manifest:
        sid = item["sample_id"]
        seg_lines = seg_cache[sid]
        gt_lines = [unicodedata.normalize("NFC", x) for x in item["ground_truth_lines"]]
        pred_lines = []
        anom_doc = 0
        for ln in seg_lines:
            words = []
            for w in ln["words"]:
                ten = preprocess_variant(w["crop"], mode)
                with torch.no_grad():
                    lg = model(ten)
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
    return {
        "pop_a_cer_pct": round(a_ed * 100 / a_ch, 2),
        "pop_a_wer_pct": round(a_wed * 100 / a_w, 2),
        "pop_a_exact_lines": a_exl,
        "pop_a_anoms": a_anom,
        "pop_b_cer_pct": round(b_ed * 100 / b_ch, 2),
        "pop_b_wer_pct": round(b_wed * 100 / b_w, 2),
        "pop_b_exact_lines": b_exl,
        "pop_b_anoms": b_anom,
    }


def main():
    torch.set_num_threads(2)
    vocab_p = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    vocab = TamilCTCCharacterVocabulary(str(vocab_p))
    fine_ckpt = OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned_inference_only.pt"
    engine = TamilFullPageOCR(str(fine_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=True)

    manifest_data = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    manifest = manifest_data["samples"]
    pop_a_ids = set(manifest_data["populations"]["population_a_complete"]["sample_ids"])

    # 1. Inspect 50 val images tight ink height fraction
    zip_p = str(REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip")
    ink_fracs = []
    bg_p95s = []
    with tempfile.TemporaryDirectory() as tmpc:
        with TamilWordDataset(zip_path=zip_p, split="val", vocab=vocab, cache_dir=tmpc, max_samples=50, normalize_unicode=True) as ds:
            for i in range(len(ds)):
                im = ds._load_pil_image(ds.records[i][0])
                arr = np.array(im, dtype=np.uint8)
                t = otsu_threshold(arr)
                ys = np.where(np.any(arr <= t, axis=1))[0]
                if len(ys) > 0:
                    ink_fracs.append((int(ys[-1] - ys[0] + 1)) / max(1, arr.shape[0]))
                bg_p95s.append(float(np.percentile(arr, 95)))
    print(f"=== IIIT-INDIC-HW val(50) Geometry: vertical_ink_fill median={np.median(ink_fracs):.3f} [p10={np.percentile(ink_fracs,10):.3f}, p90={np.percentile(ink_fracs,90):.3f}], paper_p95 median={np.median(bg_p95s):.1f} ===")

    # Cache segmentation once across modes
    seg_cache = {}
    for item in manifest:
        im = Image.open(REPO_ROOT / item["image_path"]).convert("RGB")
        seg_cache[item["sample_id"]] = engine.segmenter.process_page(im)

    modes = [
        "P0_candD_baseline",
        "P1_raw_dataset_match",
        "P2_bg_flatten_stretch",
        "P3_candD_plus_v_tight",
        "P4_bg_flatten_v_tight",
        "P5_candD_lanczos",
        "P6_paper_white_otsu_soft",
        "P7_bg_div_mild",
    ]
    print("\n=== PREPROCESSING ABLATION ON POP A & POP B (Identical Segmentation) ===")
    ablation_results = {}
    for m in modes:
        r = eval_fullpage_with_preproc(engine.model, vocab, seg_cache, manifest, pop_a_ids, m)
        ablation_results[m] = r
        print(f"  {m:26s} | PopA CER={r['pop_a_cer_pct']:5.2f}% WER={r['pop_a_wer_pct']:5.2f}% ExL={r['pop_a_exact_lines']}/18 Anom={r['pop_a_anoms']} | PopB CER={r['pop_b_cer_pct']:5.2f}% WER={r['pop_b_wer_pct']:5.2f}% ExL={r['pop_b_exact_lines']}/21 Anom={r['pop_b_anoms']}")

    (OPT_ROOT / "metrics" / "ablation_preprocessing.json").write_text(json.dumps({
        "iiit_val50_geometry": {
            "median_vertical_ink_fill": round(float(np.median(ink_fracs)), 4),
            "median_paper_p95": round(float(np.median(bg_p95s)), 1),
        },
        "preproc_ablations": ablation_results,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
