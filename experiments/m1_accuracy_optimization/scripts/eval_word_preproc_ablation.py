"""Compare preprocessing variants (Baseline vs Bicubic vs Bicubic+Gentle1-99) on val n=500 word crops."""

import json, sys, time, unicodedata
from pathlib import Path
from PIL import Image
import numpy as np
import torch

REPO_ROOT = Path(__file__).resolve().parents[3]
EXP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(EXP_ROOT / "scripts"))

from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama
from src.inference.ctc_decoder import compute_cer, compute_exact_accuracy, compute_wer, ctc_greedy_decode
from src.models.crnn import TamilCRNN
from eval_full_page_benchmark import get_process_memory_mb, preprocess_variant


def run_split_preproc(split: str, ext_dir: Path, max_samples: int = 500):
    torch.set_num_threads(1)
    vocab_path = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    ckpt_path = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"
    vocab = TamilCTCCharacterVocabulary(str(vocab_path))
    ckpt = torch.load(ckpt_path, map_location="cpu")
    model = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=ckpt.get("hidden_size", 256))
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    vocab_words = (ext_dir / "vocab.txt").read_text(encoding="utf-8").splitlines()
    lines = (ext_dir / f"{split}.txt").read_text(encoding="utf-8").splitlines()[:max_samples]
    samples = []
    for ln in lines:
        rel, vid = ln.split(",")
        base = Path(rel.strip()).name
        p = ext_dir / split / base
        if not p.exists():
            p = ext_dir / split / split / base
        samples.append((p, unicodedata.normalize("NFC", vocab_words[int(vid.strip())])))

    variants = [
        ("word_loader_bilinear_none", "none", "bilinear"),
        ("candidate_d_bilinear", "candidate_d", "bilinear"),
        ("candidate_d_bicubic", "candidate_d", "bicubic"),
        ("gentle_1_99_bicubic", "gentle_1_99", "bicubic"),
    ]
    results = {}
    for v_name, stretch, resamp in variants:
        preds, gts = [], []
        t0 = time.perf_counter()
        with torch.no_grad():
            for img_p, gt in samples:
                im = Image.open(img_p)
                t = preprocess_variant(im, stretch_mode=stretch, resample_mode=resamp, pad_x_white=0)
                logits = model(t)
                dec = ctc_greedy_decode(logits, vocab, blank_idx=0)[0]
                preds.append(unicodedata.normalize("NFC", repair_geminate_virama(dec.strip())))
                gts.append(gt)
        dt = time.perf_counter() - t0
        cur_rss, peak_rss = get_process_memory_mb()
        results[v_name] = {
            "num_samples": len(gts),
            "cer": compute_cer(preds, gts),
            "wer": compute_wer(preds, gts),
            "exact_match_accuracy": compute_exact_accuracy(preds, gts),
            "elapsed_sec": round(dt, 2),
            "peak_rss_mb": round(peak_rss, 2),
        }
        r = results[v_name]
        print(f"[{split}:{v_name}] CER={r['cer']*100:.4f}%, WER={r['wer']*100:.4f}%, Exact={r['exact_match_accuracy']*100:.2f}%, Time={r['elapsed_sec']}s")
    return results


if __name__ == "__main__":
    out = {
        "val_500": run_split_preproc("val", REPO_ROOT / "isolated_files" / "datasets" / "extracted", 500),
        "test_500": run_split_preproc("test", REPO_ROOT / "isolated_files" / "datasets" / "scratch_m1_held_out_evaluation", 500),
    }
    out_p = EXP_ROOT / "metrics" / "word_preproc_ablation_500.json"
    out_p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Saved word preprocessing ablations to {out_p}")
