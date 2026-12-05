"""Streaming and low-RAM dataset quality audit for datasets/raw/tamil_word_dataset.zip."""

import hashlib
import json
import os
import sys
import time
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from src.data.vocab import TamilCTCCharacterVocabulary


def audit_zip_and_extracted() -> dict:
    t0 = time.time()
    zip_path = REPO_ROOT / "datasets" / "raw" / "tamil_word_dataset.zip"
    vocab_json_path = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
    ext_dir = REPO_ROOT / "isolated_files" / "datasets" / "extracted"
    scr_test_dir = REPO_ROOT / "isolated_files" / "datasets" / "scratch_m1_held_out_evaluation"

    vocab = TamilCTCCharacterVocabulary()
    vocab.load_from_json(str(vocab_json_path))
    allowed_chars = set(vocab.char2idx.keys()) - {vocab.blank_token}

    report = {
        "audit_date": "2026-12-02",
        "dataset_zip_path": str(zip_path.relative_to(REPO_ROOT)),
        "dataset_zip_size_bytes": zip_path.stat().st_size,
        "ctc_vocab_tokens": len(vocab),
        "splits": {},
        "vocab_stats": {},
        "overlap_analysis": {},
        "integrity_checks": {},
    }

    with zipfile.ZipFile(zip_path, "r") as mz:
        report["zip_entries"] = [
            {
                "filename": info.filename,
                "compress_type": info.compress_type,
                "compress_size": info.compress_size,
                "file_size": info.file_size,
                "crc": hex(info.CRC),
            }
            for info in mz.infolist()
        ]

        vocab_lines = mz.read("vocab.txt").decode("utf-8").splitlines()
        raw_vocab = [line.rstrip("\r\n") for line in vocab_lines]
        nfc_vocab = [unicodedata.normalize("NFC", w) for w in raw_vocab]

        non_nfc_vocab_count = sum(1 for r, n in zip(raw_vocab, nfc_vocab) if r != n)
        empty_vocab_count = sum(1 for w in raw_vocab if not w.strip())
        dup_norm_vocab = len(nfc_vocab) - len(set(nfc_vocab))

        unsupported_chars = Counter()
        for w in nfc_vocab:
            for ch in w:
                if ch not in allowed_chars:
                    unsupported_chars[ch] += 1

        report["vocab_stats"] = {
            "total_lines": len(raw_vocab),
            "unique_raw_words": len(set(raw_vocab)),
            "unique_nfc_words": len(set(nfc_vocab)),
            "duplicate_nfc_labels": dup_norm_vocab,
            "non_nfc_entries": non_nfc_vocab_count,
            "empty_entries": empty_vocab_count,
            "unsupported_chars_vs_73_vocab": dict(unsupported_chars),
        }

        split_word_sets = {}
        split_img_hashes = {}

        split_disk_roots = {
            "train": ext_dir / "train",
            "val": ext_dir / "val",
            "test": scr_test_dir / "test",
        }

        for split in ("train", "val", "test"):
            lines = mz.read(f"{split}.txt").decode("utf-8").splitlines()
            records = []
            missing_labels = 0
            bad_vocab_ids = 0
            empty_label_refs = 0
            for ln in lines:
                if not ln.strip():
                    continue
                parts = ln.split(",")
                if len(parts) < 2:
                    missing_labels += 1
                    continue
                rel_path = parts[0].strip()
                vid = int(parts[1].strip())
                if vid < 0 or vid >= len(nfc_vocab):
                    bad_vocab_ids += 1
                    continue
                word = nfc_vocab[vid]
                if not word.strip():
                    empty_label_refs += 1
                records.append((rel_path, vid, word))

            split_word_sets[split] = set(r[2] for r in records)

            # Verify disk files (and verify PIL headers/sizes on val+test; existence+size on train)
            disk_root = split_disk_roots[split]
            missing_imgs = 0
            zero_byte_imgs = 0
            corrupt_imgs = 0
            widths, heights = [], []
            hash_counts = Counter()
            dup_image_hashes = 0

            verify_pil = split in ("val", "test")
            for idx, (rel_path, vid, word) in enumerate(records):
                base = os.path.basename(rel_path)
                # Handle train/train/X.jpg vs val/val/X.jpg vs test/X.jpg
                candidates = [
                    disk_root / base,
                    disk_root / split / base,
                ]
                fpath = next((c for c in candidates if c.exists()), None)
                if fpath is None:
                    missing_imgs += 1
                    continue
                sz = fpath.stat().st_size
                if sz <= 0:
                    zero_byte_imgs += 1
                    continue
                if verify_pil:
                    try:
                        data = fpath.read_bytes()
                        h = hashlib.sha256(data).hexdigest()
                        if h in hash_counts:
                            dup_image_hashes += 1
                        hash_counts[h] += 1
                        with Image.open(fpath) as im:
                            w, ht = im.size
                            if w <= 0 or ht <= 0:
                                corrupt_imgs += 1
                            else:
                                widths.append(w)
                                heights.append(ht)
                    except Exception:
                        corrupt_imgs += 1

            # Also check a 2,000-image stratified PIL verification on train so we don't stall HDD
            train_pil_checked = 0
            train_pil_corrupt = 0
            if not verify_pil and len(records) > 0:
                step = max(1, len(records) // 2000)
                for idx in range(0, len(records), step):
                    base = os.path.basename(records[idx][0])
                    candidates = [disk_root / base, disk_root / split / base]
                    fpath = next((c for c in candidates if c.exists()), None)
                    if fpath and fpath.stat().st_size > 0:
                        train_pil_checked += 1
                        try:
                            with Image.open(fpath) as im:
                                w, ht = im.size
                                if w <= 0 or ht <= 0:
                                    train_pil_corrupt += 1
                                else:
                                    widths.append(w)
                                    heights.append(ht)
                        except Exception:
                            train_pil_corrupt += 1

            if verify_pil:
                split_img_hashes[split] = set(hash_counts.keys())

            split_info = {
                "record_count": len(records),
                "unique_words": len(split_word_sets[split]),
                "missing_label_rows": missing_labels,
                "invalid_vocab_ids": bad_vocab_ids,
                "empty_label_refs": empty_label_refs,
                "disk_verification_source": str(disk_root.relative_to(REPO_ROOT)),
                "missing_images_on_disk": missing_imgs,
                "zero_byte_images": zero_byte_imgs,
                "pil_checked_count": len(records) if verify_pil else train_pil_checked,
                "corrupted_images": corrupt_imgs if verify_pil else train_pil_corrupt,
                "duplicate_images_within_split_sha256": dup_image_hashes if verify_pil else "not_hashed_full_train",
            }
            if widths:
                widths_sorted = sorted(widths)
                heights_sorted = sorted(heights)
                split_info["dimensions"] = {
                    "min_width": widths_sorted[0],
                    "median_width": widths_sorted[len(widths_sorted) // 2],
                    "max_width": widths_sorted[-1],
                    "min_height": heights_sorted[0],
                    "median_height": heights_sorted[len(heights_sorted) // 2],
                    "max_height": heights_sorted[-1],
                }
            report["splits"][split] = split_info

        report["overlap_analysis"] = {
            "train_val_word_overlap": len(split_word_sets["train"] & split_word_sets["val"]),
            "val_oov_words_unseen_in_train": len(split_word_sets["val"] - split_word_sets["train"]),
            "train_test_word_overlap": len(split_word_sets["train"] & split_word_sets["test"]),
            "test_oov_words_unseen_in_train": len(split_word_sets["test"] - split_word_sets["train"]),
            "val_test_image_sha256_overlap": len(split_img_hashes.get("val", set()) & split_img_hashes.get("test", set())),
            "writer_leakage_status": "No writer ID metadata column present in train.txt/val.txt/test.txt or vocab.txt; writer leakage cannot be verified from archive manifests.",
        }

    report["memory_loading_finding"] = {
        "src_data_dataset_issue": "src/data/dataset.py::_get_zip_handles() calls self._main_zip.read(nested_name) into io.BytesIO; train.zip is 3,752,623,584 bytes uncompressed (compress_type=8), which exceeds 3.83 GB local host RAM unless extracted_dir is used.",
        "elapsed_seconds": round(time.time() - t0, 2),
    }

    out_path = REPO_ROOT / "experiments" / "m1_accuracy_optimization" / "metrics" / "dataset_audit_report.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Dataset audit saved to {out_path} in {report['memory_loading_finding']['elapsed_seconds']}s")


if __name__ == "__main__":
    audit_zip_and_extracted()
