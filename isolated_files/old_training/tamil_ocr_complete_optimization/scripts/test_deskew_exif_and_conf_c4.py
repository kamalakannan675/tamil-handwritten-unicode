"""
Tests Page Deskew + col_thresh=0 on Pop A & Pop B with C4_gated_otsu_soft_lanczos,
plus prints calibrated confidence & full word-by-word comparison of C4 vs Baseline on Pop A/B.
Uses ONLY Pop A/B and val_500 (test split untouched).
"""

import json
import sys
import tempfile
import unicodedata
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageOps
from scipy.ndimage import rotate

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(OPT_ROOT / "scripts"))

from src.data.dataset import TamilWordDataset
from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama
from src.inference.ctc_decoder import ctc_greedy_decode, levenshtein_distance
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence
from src.ocr.page_segmentation import PageSegmenter, binarize_image, otsu_threshold


def preproc_c4(pil_crop: Image.Image) -> torch.Tensor:
    gray = pil_crop.convert("L")
    arr = np.array(gray, dtype=np.float32)
    is_clean_white = float(np.percentile(arr, 75)) >= 242.0 and float(np.percentile(arr, 95)) >= 250.0
    if not is_clean_white:
        ink_d = float(np.mean(arr < 128.0))
        lo, hi = np.percentile(arr, (2, 98) if ink_d < 0.05 else (5, 95))
        if (hi - lo) > 15:
            arr = np.clip((arr - lo) / (hi - lo) * 255.0, 0, 255)
        t = otsu_threshold(arr.astype(np.uint8))
        bg_cut = min(235.0, max(float(t) + 25.0, 175.0))
        out = np.where(arr >= bg_cut, 255.0, np.clip(arr / bg_cut * 235.0, 0, 255))
        gray = Image.fromarray(out.astype(np.uint8))
        resample = Image.Resampling.LANCZOS
    else:
        resample = Image.Resampling.BILINEAR
    ow, oh = gray.size
    nw = max(16, min(512, int(round(ow * 64 / max(1, oh)))))
    if nw % 4 != 0:
        nw = ((nw // 4) + 1) * 4
    resized = gray.resize((nw, 64), resample)
    t_arr = (255.0 - np.array(resized, dtype=np.float32)) / 255.0
    return torch.from_numpy(t_arr).unsqueeze(0).unsqueeze(0)


def deskew_pil(im: Image.Image) -> tuple:
    im = ImageOps.exif_transpose(im).convert("RGB")
    small_w = min(600, im.width)
    small_h = max(60, int(round(im.height * small_w / max(1, im.width))))
    small = im.convert("L").resize((small_w, small_h), Image.Resampling.BILINEAR)
    b = binarize_image(small)
    best_a, best_var = 0.0, float(np.var(np.sum(b, axis=1)))
    for ang in (-3.0, -2.0, -1.5, -1.0, -0.5, 0.5, 1.0, 1.5, 2.0, 3.0):
        rb = rotate(b, ang, reshape=False, order=0, mode="constant", cval=0)
        v = float(np.var(np.sum(rb, axis=1)))
        if v > best_var * 1.02:
            best_var = v
            best_a = ang
    if best_a != 0.0:
        im = im.rotate(best_a, resample=Image.Resampling.BICUBIC, fillcolor=(255, 255, 255))
    return im, best_a


def word_conf(logits: torch.Tensor) -> dict:
    probs = F.softmax(logits[:, 0, :], dim=-1)
    top2_p, top2_i = torch.topk(probs, k=2, dim=-1)
    char_probs = []
    prev, run = None, []
    for t in range(logits.shape[0]):
        tok = int(top2_i[t, 0].item())
        p = float(top2_p[t, 0].item())
        if tok != prev:
            if run:
                char_probs.append(max(run))
                run = []
            prev = tok
        if tok != 0:
            run.append(p)
    if run:
        char_probs.append(max(run))
    if not char_probs:
        return {"mean_prob": 0.0, "min_prob": 0.0}
    return {"mean_prob": round(float(np.mean(char_probs)), 4), "min_prob": round(float(np.min(char_probs)), 4)}


def main():
    torch.set_num_threads(2)
    vocab_p = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    vocab = TamilCTCCharacterVocabulary(str(vocab_p))
    fine_ckpt = OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned_inference_only.pt"
    eng = TamilFullPageOCR(str(fine_ckpt), str(vocab_p), device="cpu", enhanced_segmentation=True)
    manifest_data = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    manifest = manifest_data["samples"]
    pop_a_ids = set(manifest_data["populations"]["population_a_complete"]["sample_ids"])

    for use_deskew in (False, True):
        a_ed = a_ch = a_wed = a_w = a_exl = a_anom = 0
        b_ed = b_ch = b_wed = b_w = b_exl = b_anom = 0
        print(f"\n=== deskew={use_deskew} + Enhanced Seg + C4 ===")
        for item in manifest:
            sid = item["sample_id"]
            im = Image.open(REPO_ROOT / item["image_path"])
            if use_deskew:
                im, ang = deskew_pil(im)
            else:
                im = ImageOps.exif_transpose(im).convert("RGB")
                ang = 0.0
            lines = eng.segmenter.process_page(im)
            gt_lines = [unicodedata.normalize("NFC", x) for x in item["ground_truth_lines"]]
            pred_lines = []
            for ln in lines:
                ws = []
                for w in ln["words"]:
                    ten = preproc_c4(w["crop"])
                    with torch.no_grad():
                        lg = eng.model(ten)
                    dec = repair_geminate_virama(ctc_greedy_decode(lg, vocab)[0].strip())
                    if dec:
                        ws.append(dec)
                pred_lines.append(TamilFullPageOCR.assemble_line_words(ws))
            gt_f, pr_f = "\n".join(gt_lines), "\n".join(pred_lines)
            ed = levenshtein_distance(list(pr_f.replace("\n", " ")), list(gt_f.replace("\n", " ")))
            ch = len(gt_f.replace("\n", " "))
            wed = levenshtein_distance(pr_f.split(), gt_f.split())
            nw = len(gt_f.split())
            exl = sum(1 for g, p in zip(gt_lines, pred_lines) if g == p)
            anom = sum(len(validate_tamil_unicode_sequence(l)) for l in pred_lines)
            b_ed += ed; b_ch += ch; b_wed += wed; b_w += nw; b_exl += exl; b_anom += anom
            if sid in pop_a_ids:
                a_ed += ed; a_ch += ch; a_wed += wed; a_w += nw; a_exl += exl; a_anom += anom
            print(f"  {sid} (ang={ang:+.1f} deg) lines={len(lines)}/{len(gt_lines)} ed={ed}/{ch} exl={exl}/{len(gt_lines)} anom={anom}")
        print(f"  SUMMARY deskew={use_deskew}: PopA CER={a_ed*100/a_ch:.2f}% WER={a_wed*100/a_w:.2f}% ExL={a_exl}/18 Anom={a_anom} | PopB CER={b_ed*100/b_ch:.2f}% WER={b_wed*100/b_w:.2f}% ExL={b_exl}/21 Anom={b_anom}")


if __name__ == "__main__":
    main()
