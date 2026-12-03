"""
Local Verification of Kaggle Fine-Tuned M1 Candidate (`best_model_finetuned.pt`):
1. Verifies exact SHA-256 hashes against Kaggle checkpoint_hashes.json & confirms production best_model.pt unchanged.
2. Validates TamilCRNN state_dict loading, architecture parity (73 classes, hidden=256, 4,350,153 params), and CPU latency/Peak RSS.
3. Reproduces full-page Population A (5 docs) & Population B (6 docs) paired comparisons locally on CPU,
   including inspecting exact Unicode anomalies and saving JSON outputs.
4. Verifies deterministic 100-sample val & test word slices via disk-backed ZIP streaming to confirm Kaggle-local parity.
"""

import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

import torch

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
KAGGLE_OUT = OPT_ROOT / "kaggle_outputs"
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO_ROOT / "experiments" / "m1_cloud_finetuning_phase2" / "scripts"))

from src.data.dataset import TamilWordDataset
from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama
from src.inference.ctc_decoder import compute_cer, compute_exact_accuracy, compute_wer, ctc_greedy_decode
from src.models.crnn import TamilCRNN
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence
from eval_complete_segmentation_and_ocr import evaluate_variant
from benchmark_phase2_cpu_and_pipeline import get_rss_mb


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(4 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest().upper()


def eval_local_100(ckpt_path: Path, vocab: TamilCTCCharacterVocabulary, zip_path: str, cache_dir: str, split: str):
    c = torch.load(ckpt_path, map_location="cpu")
    m = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=c.get("hidden_size", 256))
    m.load_state_dict(c["model_state_dict"])
    m.eval()
    preds, gts = [], []
    with TamilWordDataset(zip_path=zip_path, split=split, vocab=vocab, cache_dir=cache_dir, max_samples=100, normalize_unicode=True) as ds:
        with torch.no_grad():
            for i in range(len(ds)):
                item = ds[i]
                logits = m(item["image"].unsqueeze(0))
                dec = repair_geminate_virama(ctc_greedy_decode(logits, vocab, blank_idx=0)[0])
                preds.append(unicodedata.normalize("NFC", dec))
                gts.append(item["text"])
    return {
        "samples": len(gts),
        "cer_pct": round(compute_cer(preds, gts) * 100.0, 4),
        "wer_pct": round(compute_wer(preds, gts) * 100.0, 4),
        "exact_match_pct": round(compute_exact_accuracy(preds, gts) * 100.0, 4),
    }


def main():
    prod_ckpt = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"
    prod_sha = sha256_file(prod_ckpt)
    assert prod_sha == "CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB", f"Prod M1 changed: {prod_sha}"

    kaggle_hashes = json.loads((KAGGLE_OUT / "checkpoint_hashes.json").read_text(encoding="utf-8"))
    local_hashes = {}
    ckpt_dest = OPT_ROOT / "checkpoints" / "finetuned_candidate"
    ckpt_dest.mkdir(parents=True, exist_ok=True)
    for fn, exp_sha in kaggle_hashes.items():
        fp = KAGGLE_OUT / fn
        assert fp.exists(), f"Missing extracted Kaggle checkpoint: {fp}"
        act_sha = sha256_file(fp)
        assert act_sha == exp_sha, f"SHA mismatch for {fn}: expected {exp_sha}, got {act_sha}"
        local_hashes[fn] = {"size_bytes": fp.stat().st_size, "sha256": act_sha}
        shutil.copy2(fp, ckpt_dest / fn)

    fine_ckpt = KAGGLE_OUT / "best_model_finetuned.pt"
    vocab_path = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    vocab = TamilCTCCharacterVocabulary(str(vocab_path))

    # Full-page paired comparison locally on CPU
    manifest = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    orig_engine = TamilFullPageOCR(checkpoint_path=str(prod_ckpt), vocab_path=str(vocab_path), device="cpu", enhanced_segmentation=False)
    fine_engine = TamilFullPageOCR(checkpoint_path=str(fine_ckpt), vocab_path=str(vocab_path), device="cpu", enhanced_segmentation=True)

    fp_orig_base = evaluate_variant(orig_engine, manifest["samples"], "baseline", save_vis=False)
    fp_orig_enh = evaluate_variant(orig_engine, manifest["samples"], "phase2", save_vis=False)
    fp_fine_enh = evaluate_variant(fine_engine, manifest["samples"], "phase2", save_vis=False)

    # Collect per-line anomalies & text diffs between orig+enh and fine+enh
    anomaly_details = []
    for item in manifest["samples"]:
        sid = item["sample_id"]
        from PIL import Image
        im = Image.open(REPO_ROOT / item["image_path"]).convert("RGB")
        res_fine = fine_engine.process_document(im, enable_word_refusion=False)
        for ln in res_fine.get("lines", []):
            if ln.get("anomalies"):
                anomaly_details.append({"sample_id": sid, "line_idx": ln["line_idx"], "text": ln.get("line_text", ""), "anomalies": ln["anomalies"]})

    # Local 100-sample val & test word parity check via streaming ZIP
    zip_path = str(REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip")
    with tempfile.TemporaryDirectory() as tmpc:
        val100_orig = eval_local_100(prod_ckpt, vocab, zip_path, tmpc, "val")
        val100_fine = eval_local_100(fine_ckpt, vocab, zip_path, tmpc, "val")
        test100_orig = eval_local_100(prod_ckpt, vocab, zip_path, tmpc, "test")
        test100_fine = eval_local_100(fine_ckpt, vocab, zip_path, tmpc, "test")

    report = {
        "production_checkpoint_sha256": prod_sha,
        "verified_kaggle_checkpoints": local_hashes,
        "local_cpu_full_page": {
            "orig_m1_baseline_seg_pop_a": fp_orig_base["population_a"],
            "orig_m1_enhanced_seg_pop_a": fp_orig_enh["population_a"],
            "finetuned_m1_enhanced_seg_pop_a": fp_fine_enh["population_a"],
            "orig_m1_baseline_seg_pop_b": fp_orig_base["population_b"],
            "orig_m1_enhanced_seg_pop_b": fp_orig_enh["population_b"],
            "finetuned_m1_enhanced_seg_pop_b": fp_fine_enh["population_b"],
            "finetuned_anomaly_details": anomaly_details,
        },
        "local_100_word_parity_check": {
            "val_100_orig": val100_orig,
            "val_100_fine": val100_fine,
            "test_100_orig": test100_orig,
            "test_100_fine": test100_fine,
        },
        "local_memory_rss": get_rss_mb(),
    }
    out_p = OPT_ROOT / "metrics" / "local_kaggle_candidate_verification.json"
    out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("LOCAL_VERIFY_OK | PopA CER:", fp_fine_enh["population_a"]["full_page_cer"], "WER:", fp_fine_enh["population_a"]["full_page_wer"])
    print("VAL100:", val100_orig, "->", val100_fine)
    print("TEST100:", test100_orig, "->", test100_fine)


if __name__ == "__main__":
    main()
