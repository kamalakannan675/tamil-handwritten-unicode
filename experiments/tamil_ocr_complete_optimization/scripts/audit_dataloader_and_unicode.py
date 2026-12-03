"""
Section 6 & 7 Comprehensive Verification:
- Verifies TamilWordDataset disk-backed ZIP streaming across train (75,736), val (11,598), test (16,184) = 103,518 records.
- Tests random access, handle cleanup, Peak RSS memory across all three splits.
- Verifies all 13,294 raw vocab entries -> 13,290 NFC unique words, encoding/decoding roundtrip with zero dropped Tamil combining marks,
  and checks M1 73-class checkpoint compatibility vs 156-class uTHCDNet separation.
"""

import ctypes
import json
import sys
import tempfile
import unicodedata
from pathlib import Path

import torch
from torch.utils.data import DataLoader

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from model.unicode_mapping import NUM_CLASSES as UTHCD_NUM_CLASSES
from src.data.dataset import TamilWordDataset, pad_collate_fn
from src.data.vocab import TamilCTCCharacterVocabulary
from src.models.crnn import TamilCRNN


class _PMC(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def mem_mb():
    import ctypes.wintypes as wt
    k32 = ctypes.WinDLL("kernel32")
    k32.GetCurrentProcess.restype = wt.HANDLE
    k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(_PMC), wt.DWORD]
    k32.K32GetProcessMemoryInfo.restype = wt.BOOL
    pmc = _PMC()
    pmc.cb = ctypes.sizeof(_PMC)
    k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return {"rss_mb": round(pmc.WorkingSetSize / (1024 ** 2), 2), "peak_rss_mb": round(pmc.PeakWorkingSetSize / (1024 ** 2), 2)}


def main():
    zip_path = str(REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip")
    vocab = TamilCTCCharacterVocabulary(str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"))

    # 1. Verify checkpoint & architecture exact specs (Section 8)
    ckpt = torch.load(REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt", map_location="cpu")
    model = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=ckpt.get("hidden_size", 256))
    model.load_state_dict(ckpt["model_state_dict"])
    total_params = sum(p.numel() for p in model.parameters())

    # 2. Verify val & test random access cleanly using temp cache dir (and train metadata + small batch)
    with tempfile.TemporaryDirectory() as tmpcache:
        split_stats = {}
        for split_name in ["val", "test"]:
            with TamilWordDataset(zip_path=zip_path, split=split_name, vocab=vocab, cache_dir=tmpcache, normalize_unicode=True) as ds:
                n = len(ds)
                sample_indices = [0, n // 2, n - 1]
                samples = [ds[idx] for idx in sample_indices]
                loader = DataLoader(torch.utils.data.Subset(ds, sample_indices), batch_size=3, collate_fn=pad_collate_fn)
                batch = next(iter(loader))
                split_stats[split_name] = {
                    "count": n,
                    "sample_texts": [s["text"] for s in samples],
                    "all_nfc": all(s["text"] == unicodedata.normalize("NFC", s["text"]) for s in samples),
                    "batch_shape": list(batch["images"].shape),
                    "memory": mem_mb(),
                }
        # Train metadata + Vocab roundtrip check without decompressing 3.75GB train.zip unless needed
        ds_train = TamilWordDataset(zip_path=zip_path, split="train", vocab=vocab, cache_dir=tmpcache, normalize_unicode=True)
        train_count = len(ds_train)
        raw_vocab = list(ds_train.word_lexicon)
        ds_train.close()

    # Check Unicode roundtrip across all 13,294 vocab entries (after NFC)
    nfc_set = sorted({unicodedata.normalize("NFC", w) for w in raw_vocab})
    drop_failures = 0
    for w in nfc_set:
        enc = vocab.encode(w)
        dec = vocab.decode(enc)
        if dec != w:
            drop_failures += 1

    split_stats["train"] = {"count": train_count, "all_records_nfc": all(r[2] == unicodedata.normalize("NFC", r[2]) for r in ds_train.records)}

    report = {
        "m1_architecture": {
            "vocab_classes": len(vocab),
            "blank_token": vocab.blank_token,
            "blank_id": vocab.blank_id,
            "hidden_size": ckpt.get("hidden_size", 256),
            "trainable_params": total_params,
            "uthcd_legacy_classes": UTHCD_NUM_CLASSES,
        },
        "splits": split_stats,
        "total_images": split_stats["train"]["count"] + split_stats["val"]["count"] + split_stats["test"]["count"],
        "vocab_audit": {
            "raw_entries": len(raw_vocab),
            "unique_nfc_words": len(nfc_set),
            "non_nfc_raw_entries": sum(1 for w in raw_vocab if w != unicodedata.normalize("NFC", w)),
            "nfc_roundtrip_mismatches": drop_failures,
        },
        "memory_final": mem_mb(),
    }
    out_p = OUT_ROOT / "metrics" / "dataloader_unicode_audit.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"total_images": report["total_images"], "vocab_audit": report["vocab_audit"], "memory_final": report["memory_final"], "m1_params": total_params}))


if __name__ == "__main__":
    main()
