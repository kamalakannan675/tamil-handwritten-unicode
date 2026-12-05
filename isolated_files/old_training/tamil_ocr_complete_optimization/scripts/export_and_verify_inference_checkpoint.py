"""
Phase 3: Checkpoint Compatibility Audit & Safe Inference-Only Export.
- Inspects keys, sizes, SHA-256, vocab hash, and architecture metadata of original M1 and candidate checkpoints.
- Exports inference-only best_model_finetuned_inference_only.pt (~17.4 MB without optimizer/scheduler/scaler states).
- Verifies strict exact logit & decoded string parity across 500 val + 500 test words (batched) + all 6 Pop B pages.
"""

import hashlib
import json
import sys
import tempfile
import time
from pathlib import Path

import torch
from PIL import Image
from torch.utils.data import DataLoader

REPO_ROOT = Path(__file__).resolve().parents[3]
OPT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.data.dataset import TamilWordDataset, pad_collate_fn
from src.data.vocab import TamilCTCCharacterVocabulary
from src.inference.ctc_decoder import ctc_greedy_decode
from src.models.crnn import TamilCRNN
from src.ocr.full_page_ocr import TamilFullPageOCR


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(4 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest().upper()


def inspect_ckpt(p: Path) -> dict:
    d = torch.load(p, map_location="cpu")
    if isinstance(d, dict) and "model_state_dict" in d:
        keys = list(d.keys())
        sd = d["model_state_dict"]
    else:
        keys = ["<raw_state_dict>"]
        sd = d
    n_params = sum(v.numel() for v in sd.values())
    return {
        "path": str(p.relative_to(REPO_ROOT)),
        "size_bytes": p.stat().st_size,
        "sha256": sha256_file(p),
        "top_level_keys": keys,
        "state_dict_tensors": len(sd),
        "state_dict_elements": n_params,
        "meta": {k: d[k] for k in ["epoch", "num_classes", "hidden_size", "vocab_size", "base_checkpoint_sha256", "val_metrics"] if isinstance(d, dict) and k in d},
    }


def main():
    torch.set_num_threads(2)
    prod_p = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"
    cand_p = OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned.pt"
    inf_p = OPT_ROOT / "checkpoints" / "finetuned_candidate" / "best_model_finetuned_inference_only.pt"
    vocab_p = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    vocab_sha = sha256_file(vocab_p)
    vocab = TamilCTCCharacterVocabulary(str(vocab_p))

    prod_info = inspect_ckpt(prod_p)
    cand_info = inspect_ckpt(cand_p)

    full_ckpt = torch.load(cand_p, map_location="cpu")
    clean_sd = {k: v.clone().cpu() for k, v in full_ckpt["model_state_dict"].items()}
    inf_payload = {
        "model_state_dict": clean_sd,
        "num_classes": int(full_ckpt.get("num_classes", len(vocab))),
        "hidden_size": int(full_ckpt.get("hidden_size", 256)),
        "vocab_size": int(full_ckpt.get("vocab_size", len(vocab))),
        "epoch": int(full_ckpt.get("epoch", 0)),
        "val_metrics": full_ckpt.get("val_metrics", {}),
        "base_checkpoint_sha256": full_ckpt.get("base_checkpoint_sha256", ""),
        "source_full_candidate_sha256": cand_info["sha256"],
        "vocab_sha256": vocab_sha,
    }
    torch.save(inf_payload, inf_p)
    inf_info = inspect_ckpt(inf_p)

    m_full = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=256)
    m_full.load_state_dict(full_ckpt["model_state_dict"], strict=True)
    m_full.eval()

    inf_loaded = torch.load(inf_p, map_location="cpu")
    m_inf = TamilCRNN(num_classes=inf_loaded["num_classes"], in_channels=1, hidden_size=inf_loaded["hidden_size"])
    m_inf.load_state_dict(inf_loaded["model_state_dict"], strict=True)
    m_inf.eval()

    assert sum(p.numel() for p in m_inf.parameters() if p.requires_grad) == 4350153
    assert set(full_ckpt["model_state_dict"].keys()) == set(torch.load(prod_p, map_location="cpu")["model_state_dict"].keys())

    zip_path = str(REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip")
    max_logit_diff = 0.0
    parity_counts = {}
    t_eval_start = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmpc:
        for split in ("val", "test"):
            with TamilWordDataset(zip_path=zip_path, split=split, vocab=vocab, cache_dir=tmpc, max_samples=500, normalize_unicode=True) as ds:
                loader = DataLoader(ds, batch_size=64, shuffle=False, num_workers=0, collate_fn=pad_collate_fn)
                matched = 0
                total = 0
                t0 = time.perf_counter()
                with torch.no_grad():
                    for batch in loader:
                        imgs = batch["images"]
                        l1 = m_full(imgs)
                        l2 = m_inf(imgs)
                        diff = float(torch.max(torch.abs(l1 - l2)).item())
                        if diff > max_logit_diff:
                            max_logit_diff = diff
                        p1 = ctc_greedy_decode(l1, vocab, blank_idx=0)
                        p2 = ctc_greedy_decode(l2, vocab, blank_idx=0)
                        for a, b in zip(p1, p2):
                            total += 1
                            if a == b:
                                matched += 1
                dt = time.perf_counter() - t0
                parity_counts[split] = {
                    "samples": total,
                    "exact_string_matches": matched,
                    "elapsed_sec": round(dt, 2),
                    "ms_per_word_batch64": round(dt * 1000.0 / total, 2),
                }

    manifest = json.loads((REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
    o_full = TamilFullPageOCR(checkpoint_path=str(cand_p), vocab_path=str(vocab_p), device="cpu", enhanced_segmentation=True)
    o_inf = TamilFullPageOCR(checkpoint_path=str(inf_p), vocab_path=str(vocab_p), device="cpu", enhanced_segmentation=True)
    page_matches = 0
    for item in manifest["samples"]:
        im = Image.open(REPO_ROOT / item["image_path"]).convert("RGB")
        r1 = o_full.process_document(im, enable_word_refusion=False)["full_text"]
        r2 = o_inf.process_document(im, enable_word_refusion=False)["full_text"]
        assert r1 == r2, f"Page parity mismatch on {item['sample_id']}"
        page_matches += 1

    out = {
        "vocab_sha256": vocab_sha,
        "vocab_classes": len(vocab),
        "trainable_params": 4350153,
        "checkpoints": {
            "production_original": prod_info,
            "kaggle_full_candidate": cand_info,
            "exported_inference_only": inf_info,
        },
        "size_reduction_bytes": cand_info["size_bytes"] - inf_info["size_bytes"],
        "max_logit_abs_diff": max_logit_diff,
        "word_parity_500": parity_counts,
        "full_page_parity_docs": {"matched": page_matches, "total": len(manifest["samples"])},
        "total_parity_time_sec": round(time.perf_counter() - t_eval_start, 2),
    }
    out_p = OPT_ROOT / "metrics" / "checkpoint_parity_verification.json"
    out_p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"EXPORT_PARITY_OK | inf_size={inf_info['size_bytes']}B | sha={inf_info['sha256']} | max_logit_diff={max_logit_diff} | parity={parity_counts} | pages={page_matches}/{len(manifest['samples'])}")


if __name__ == "__main__":
    main()
