"""
Focused Part 3 Refinement (Pop A, Pop B & val_500):
1. Compares C2 (gated fast-bg + otsu_soft + LANCZOS), C4 (gated candD + otsu_soft + LANCZOS),
   and C6 (gated mild 50% bg-blend + otsu_soft + LANCZOS) on val_500 + Pop A + Pop B,
   printing per-sample CER and remaining anomalies/splits so we pick the strongest clean winner.
2. Tests lightweight projection-variance page deskew (-4..+4 deg) & col_thresh=0 in PageSegmenter.
"""

import json
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from scipy.ndimage import grey_closing, rotate

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(OPT_ROOT / "scripts"))

from src.data.dataset import TamilWordDataset
from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama
from src.inference.ctc_decoder import compute_cer, compute_exact_accuracy, compute_wer, ctc_greedy_decode, levenshtein_distance
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence
from src.ocr.page_segmentation import PageSegmenter, binarize_image, otsu_threshold


def make_tensor(gray: Image.Image, target_h: int = 64, max_w: int = 512, resample=Image.Resampling.LANCZOS) -> torch.Tensor:
    ow, oh = gray.size
    nw = max(16, min(max_w, int(round(ow * target_h / max(1, oh)))))
    if nw % 4 != 0:
        nw = ((nw // 4) + 1) * 4
    resized = gray.resize((nw, target_h), resample)
    arr = (255.0 - np.array(resized, dtype=np.float32)) / 255.0
    return torch.from_numpy(arr).unsqueeze(0).unsqueeze(0)


def preproc_mode(pil_crop: Image.Image, mode: str) -> torch.Tensor:
    gray = pil_crop.convert("L")
    arr = np.array(gray, dtype=np.float32)

    # Clean white paper fast-path matching native IIIT-INDIC-HW (paper_p95~254.5)
    if float(np.percentile(arr, 75)) >= 242.0 and float(np.percentile(arr, 95)) >= 250.0:
        return make_tensor(gray, resample=Image.Resampling.BILINEAR)

    if mode == "C4_gated_otsu_soft_lanczos":
        ink_d = float(np.mean(arr < 128.0))
        lo, hi = np.percentile(arr, (2, 98) if ink_d < 0.05 else (5, 95))
        if (hi - lo) > 15:
            arr = np.clip((arr - lo) / (hi - lo) * 255.0, 0, 255)
        t = otsu_threshold(arr.astype(np.uint8))
        bg_cut = min(235.0, max(float(t) + 25.0, 175.0))
        out = np.where(arr >= bg_cut, 255.0, np.clip(arr / bg_cut * 235.0, 0, 255))
        return make_tensor(Image.fromarray(out.astype(np.uint8)), resample=Image.Resampling.LANCZOS)

    # Fast LANCZOS resize then separable closing
    ow, oh = gray.size
    nw = max(16, min(512, int(round(ow * 64 / max(1, oh)))))
    if nw % 4 != 0:
        nw = ((nw // 4) + 1) * 4
    s_arr = np.array(gray.resize((nw, 64), Image.Resampling.LANCZOS), dtype=np.float32)
    bg = np.maximum(grey_closing(grey_closing(s_arr, size=(25, 1)), size=(1, 25)).astype(np.float32), 30.0)
    flat = np.clip(s_arr / bg * 255.0, 0, 255)

    if mode == "C6_blend50_bg_otsu_lanczos":
        # 50% illumination flattened + 50% percentile-stretched original -> suppresses bg shadows without amplifying paper noise
        ink_d = float(np.mean(s_arr < 128.0))
        lo0, hi0 = np.percentile(s_arr, (2, 98) if ink_d < 0.05 else (5, 95))
        orig_st = np.clip((s_arr - lo0) / (hi0 - lo0) * 255.0, 0, 255) if (hi0 - lo0) > 15 else s_arr
        p_lo, p_hi = np.percentile(flat, (1, 95))
        flat_st = np.clip((flat - p_lo) / (p_hi - p_lo) * 255.0, 0, 255) if (p_hi - p_lo) > 15 else flat
        blend = 0.5 * orig_st + 0.5 * flat_st
        t = otsu_threshold(blend.astype(np.uint8))
        bg_cut = min(235.0, max(float(t) + 25.0, 175.0))
        out = np.where(blend >= bg_cut, 255.0, np.clip(blend / bg_cut * 235.0, 0, 255))
        t_arr = (255.0 - out.astype(np.float32)) / 255.0
        return torch.from_numpy(t_arr).unsqueeze(0).unsqueeze(0)

    if mode == "C2_gated_bg_otsu_lanczos":
        p_lo, p_hi = np.percentile(flat, (1, 95))
        if (p_hi - p_lo) > 15:
            flat = np.clip((flat - p_lo) / (p_hi - p_lo) * 255.0, 0, 255)
        t = otsu_threshold(flat.astype(np.uint8))
        bg_cut = min(235.0, max(float(t) + 25.0, 175.0))
        out = np.where(flat >= bg_cut, 255.0, np.clip(flat / bg_cut * 235.0, 0, 255))
        t_arr = (255.0 - out.astype(np.float32)) / 255.0
        return torch.from_numpy(t_arr).unsqueeze(0).unsqueeze(0)

    raise ValueError(mode)


def estimate_skew_deg(pil_img: Image.Image) -> float:
    small = pil_img.convert("L").resize((min(600, pil_img.width), max(60, int(pil_img.height * min(600, pil_img.width) / max(1, pil_img.width)))), Image.Resampling.BILINEAR)
    b = binarize_image(small)
    best_a, best_var = 0.0, float(np.var(np.sum(b, axis=1)))
    for ang in (-3.0, -2.0, -1.5, -1.0, -0.5, 0.5, 1.0, 1.5, 2.0, 3.0):
        rb = rotate(b, ang, reshape=False, order=0, mode="constant", cval=0)
        v = float(np.var(np.sum(rb, axis=1)))
        if v > best_var * 1.02:  # require >=2% clear sharpness gain over 0 deg
            best_var = v
            best_a = ang
    return best_a


def main():
    torch.set_num_threads(2)
    vocab_p = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    vocab = TamilCTCCharacterVocabulary(str(vocab_p))
    fine_ckpt = OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned_inference_only.pt"
    eng = TamilFullPageOCR(str(fine_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=True)

    manifest_data = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    manifest = manifest_data["samples"]
    pop_a_ids = set(manifest_data["populations"]["population_a_complete"]["sample_ids"])

    # Check skew angles & val_500 for C4 & C6
    print("=== SKEW ESTIMATES ON POP B ===", flush=True)
    for item in manifest:
        im = Image.open(REPO_ROOT / item["image_path"]).convert("RGB")
        print(f"  {item['sample_id']}: est_skew={estimate_skew_deg(im):+.1f} deg", flush=True)

    seg_cache = {item["sample_id"]: eng.segmenter.process_page(Image.open(REPO_ROOT / item["image_path"]).convert("RGB")) for item in manifest}

    print("\n=== PER-PREPROC COMPARISON ON POP A & POP B ===", flush=True)
    for mode in ("C4_gated_otsu_soft_lanczos", "C6_blend50_bg_otsu_lanczos", "C2_gated_bg_otsu_lanczos"):
        t0 = time.perf_counter()
        a_ed = a_ch = a_wed = a_w = a_anom = a_exl = 0
        b_ed = b_ch = b_wed = b_w = b_anom = b_exl = 0
        anom_words = []
        for item in manifest:
            sid = item["sample_id"]
            gt_lines = [unicodedata.normalize("NFC", x) for x in item["ground_truth_lines"]]
            pred_lines = []
            for ln in seg_cache[sid]:
                ws = []
                for w in ln["words"]:
                    ten = preproc_mode(w["crop"], mode)
                    with torch.no_grad():
                        lg = eng.model(ten)
                    dec = repair_geminate_virama(ctc_greedy_decode(lg, vocab)[0].strip())
                    if dec:
                        ws.append(dec)
                l_str = TamilFullPageOCR.assemble_line_words(ws)
                pred_lines.append(l_str)
                an = validate_tamil_unicode_sequence(l_str)
                if an:
                    anom_words.append((sid, l_str, [x["type"] for x in an]))
            gt_f, pr_f = "\n".join(gt_lines), "\n".join(pred_lines)
            ed = levenshtein_distance(list(pr_f.replace("\n", " ")), list(gt_f.replace("\n", " ")))
            ch = len(gt_f.replace("\n", " "))
            wed = levenshtein_distance(pr_f.split(), gt_f.split())
            nw = len(gt_f.split())
            exl = sum(1 for g, p in zip(gt_lines, pred_lines) if g == p)
            b_ed += ed; b_ch += ch; b_wed += wed; b_w += nw; b_exl += exl
            b_anom += sum(len(validate_tamil_unicode_sequence(l)) for l in pred_lines)
            if sid in pop_a_ids:
                a_ed += ed; a_ch += ch; a_wed += wed; a_w += nw; a_exl += exl
                a_anom += sum(len(validate_tamil_unicode_sequence(l)) for l in pred_lines)
        dt = time.perf_counter() - t0
        print(f"  {mode:28s} | {dt:.2f}s | PopA CER={a_ed*100/a_ch:5.2f}% WER={a_wed*100/a_w:5.2f}% ExL={a_exl}/18 Anom={a_anom} | PopB CER={b_ed*100/b_ch:5.2f}% WER={b_wed*100/b_w:5.2f}% ExL={b_exl}/21 Anom={b_anom}", flush=True)
        for sid, l_s, at in anom_words:
            print(f"      ANOM [{sid}]: {at} -> {l_s}", flush=True)

    # Check C4 & C6 on val_500
    print("\n=== VAL_500 CHECK FOR C4 & C6 ===", flush=True)
    zip_p = str(REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip")
    with tempfile.TemporaryDirectory() as tmpc:
        with TamilWordDataset(zip_path=zip_p, split="val", vocab=vocab, cache_dir=tmpc, max_samples=500, normalize_unicode=True) as ds:
            for mode in ("C4_gated_otsu_soft_lanczos", "C6_blend50_bg_otsu_lanczos"):
                preds, gts = [], []
                for i in range(len(ds)):
                    ten = preproc_mode(ds._load_pil_image(ds.records[i][0]), mode)
                    with torch.no_grad():
                        lg = eng.model(ten)
                    dec = unicodedata.normalize("NFC", repair_geminate_virama(ctc_greedy_decode(lg, vocab)[0].strip()))
                    preds.append(dec)
                    gts.append(ds.records[i][2])
                print(f"  val_500 [{mode:28s}]: CER={compute_cer(preds, gts)*100:.4f}% WER={compute_wer(preds, gts)*100:.4f}% Exact={compute_exact_accuracy(preds, gts)*100:.2f}% Anom={sum(len(validate_tamil_unicode_sequence(x)) for x in preds)}", flush=True)


if __name__ == "__main__":
    main()
