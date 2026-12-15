"""
dataset_audit.py - Unbiased Inspection & Leakage Audit for Attached Kaggle Dataset.

Reads actual files on disk from `/kaggle/input/...` (or `--dataset-dir`), checks
splits (`train`, `val`, `test`), annotation formats, image headers/modes/dimensions,
missing files, Unicode normalization consistency, duplicate labels, cross-split
filename collisions, and exact binary image duplicates via SHA-256 without loading
the entire image dataset into RAM.

Outputs:
  - <output_dir>/reports/dataset_audit.json
  - <output_dir>/reports/dataset_audit.md
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
import os
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np
from PIL import Image

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(THIS_DIR, '..', '..'))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from dataset_utils import (
    assert_no_held_out_leakage,
    build_split_path_index,
    discover_dataset_root,
    load_vocab_lexicon,
    parse_annotation_line,
    resolve_image_path_from_index,
)


def _inspect_single_image(rp: str) -> Tuple[str, Optional[str], Optional[str], Optional[int], Optional[int], Optional[str]]:
    """Read file once, compute SHA-256 and verify PIL header/integrity in memory."""
    try:
        with open(rp, 'rb') as f:
            data = f.read()
        fsha = hashlib.sha256(data).hexdigest()
        with Image.open(io.BytesIO(data)) as im:
            mode = im.mode
            w, h = int(im.width), int(im.height)
            im.verify()
        return rp, fsha, mode, w, h, None
    except Exception as exc:
        return rp, None, None, None, None, type(exc).__name__


def audit_split(
    dataset_dir: str,
    split: str,
    vocab_lexicon: Any,
    max_image_verify: int = 0,
    workers: int = 16,
) -> Dict[str, Any]:
    t0 = time.time()
    ann_path = os.path.join(dataset_dir, f'{split}.txt')
    path_index, disk_images = build_split_path_index(dataset_dir, split)
    disk_rel_set = {os.path.relpath(p, dataset_dir) for p in disk_images}
    disk_basenames = [os.path.basename(p) for p in disk_images]

    ext_counts = Counter(os.path.splitext(p)[1].lower() for p in disk_images)
    result: Dict[str, Any] = {
        'split': split,
        'annotation_file': ann_path if os.path.isfile(ann_path) else None,
        'disk_image_count': len(disk_images),
        'disk_extensions': dict(ext_counts),
        'disk_duplicate_basenames': len(disk_basenames) - len(set(disk_basenames)),
    }

    if not os.path.isfile(ann_path):
        result['error'] = f"Missing annotation file: {split}.txt"
        return result

    with open(ann_path, 'r', encoding='utf-8-sig') as f:
        raw_lines = f.read().splitlines()

    non_empty_lines = [l for l in raw_lines if l.strip()]
    format_counts = Counter()
    invalid_annotations: List[Dict[str, Any]] = []
    missing_images: List[str] = []
    empty_labels = 0
    spaces_in_labels = 0
    multi_word_labels = 0
    punctuation_labels = 0
    non_nfc_labels = 0
    non_tamil_ascii_labels = 0

    resolved_paths: List[str] = []
    path_to_label: Dict[str, str] = {}
    label_counter: Counter = Counter()
    sample_lines: List[str] = non_empty_lines[:5]

    for idx, raw_line in enumerate(non_empty_lines, start=1):
        parsed = parse_annotation_line(raw_line, vocab_lexicon=vocab_lexicon)
        if not parsed.get('valid'):
            if len(invalid_annotations) < 20:
                invalid_annotations.append({'line_no': idx, **parsed})
            continue

        format_counts[parsed['format']] += 1
        img_ref = parsed['img_ref']
        assert_no_held_out_leakage(img_ref)
        resolved = resolve_image_path_from_index(path_index, split, img_ref)
        if resolved is None:
            if len(missing_images) < 20:
                missing_images.append(img_ref)
        else:
            resolved_paths.append(resolved)

        raw_lbl = parsed['label_raw']
        nfc_lbl = parsed['label_nfc']
        if resolved is not None:
            path_to_label[resolved] = nfc_lbl
        if not nfc_lbl.strip():
            empty_labels += 1
            continue
        label_counter[nfc_lbl] += 1
        if raw_lbl != nfc_lbl:
            non_nfc_labels += 1
        if ' ' in nfc_lbl:
            spaces_in_labels += 1
            if len(nfc_lbl.split()) > 1:
                multi_word_labels += 1
        if any(ch in '.,?!:;"\'()[]{}' for ch in nfc_lbl):
            punctuation_labels += 1
        if any(('A' <= ch <= 'Z') or ('a' <= ch <= 'z') or ('0' <= ch <= '9') for ch in nfc_lbl):
            non_tamil_ascii_labels += 1

    # Inspect actual image properties (single read + in-memory verify) concurrently
    paths_to_check = resolved_paths if max_image_verify <= 0 else resolved_paths[:max_image_verify]
    modes = Counter()
    widths: List[int] = []
    heights: List[int] = []
    corrupted_images: List[str] = []
    sha_to_paths: Dict[str, List[str]] = defaultdict(list)
    pair_hashes: Set[Tuple[str, str]] = set()

    total_chk = len(paths_to_check)
    print(f"[{split}] Annotated={len(non_empty_lines):,} | Disk={len(disk_images):,} | Verifying {total_chk:,} images (workers={workers})...", flush=True)
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for i, (rp, fsha, mode, w, h, err_name) in enumerate(pool.map(_inspect_single_image, paths_to_check, chunksize=64), start=1):
            if err_name is not None:
                if len(corrupted_images) < 20:
                    corrupted_images.append(f"{os.path.relpath(rp, dataset_dir)} ({err_name})")
            else:
                sha_to_paths[fsha].append(os.path.relpath(rp, dataset_dir))
                if rp in path_to_label:
                    pair_hashes.add((fsha, path_to_label[rp]))
                modes[mode] += 1
                widths.append(w)
                heights.append(h)
            if i % 10000 == 0 or i == total_chk:
                print(f"[{split}] Verified {i:,}/{total_chk:,} images in {time.time() - t0:.1f}s", flush=True)

    in_split_dup_images = sum(len(v) - 1 for v in sha_to_paths.values() if len(v) > 1)
    unreferenced_on_disk = len(disk_rel_set - {os.path.relpath(p, dataset_dir) for p in resolved_paths})

    result.update({
        'annotation_total_lines': len(raw_lines),
        'annotation_non_empty_lines': len(non_empty_lines),
        'detected_line_formats': dict(format_counts),
        'sample_raw_lines': sample_lines,
        'valid_annotations': len(resolved_paths) + len(missing_images),
        'invalid_annotations_count': len(non_empty_lines) - (len(resolved_paths) + len(missing_images)),
        'invalid_annotation_examples': invalid_annotations,
        'resolved_images_count': len(resolved_paths),
        'missing_images_count': len(missing_images),
        'missing_image_examples': missing_images,
        'unreferenced_disk_images': unreferenced_on_disk,
        'unique_labels_count': len(label_counter),
        'duplicate_label_instances': sum(label_counter.values()) - len(label_counter),
        'empty_labels': empty_labels,
        'labels_with_spaces': spaces_in_labels,
        'multi_word_labels': multi_word_labels,
        'labels_with_punctuation': punctuation_labels,
        'non_nfc_labels': non_nfc_labels,
        'labels_with_ascii_alnum': non_tamil_ascii_labels,
        'verified_images_checked': len(paths_to_check),
        'image_color_modes': dict(modes),
        'corrupted_images_count': len(corrupted_images),
        'corrupted_image_examples': corrupted_images,
        'within_split_exact_image_duplicates': in_split_dup_images,
        'width_stats': {
            'min': int(min(widths)) if widths else None,
            'median': float(np.median(widths)) if widths else None,
            'max': int(max(widths)) if widths else None,
        },
        'height_stats': {
            'min': int(min(heights)) if heights else None,
            'median': float(np.median(heights)) if heights else None,
            'max': int(max(heights)) if heights else None,
        },
        '_image_sha_set': set(sha_to_paths.keys()),
        '_pair_sha_set': pair_hashes,
        '_rel_basenames': {os.path.basename(p) for p in resolved_paths},
    })
    return result


def run_dataset_audit(
    dataset_dir: str,
    output_dir: str,
    max_image_verify: int = 0,
    workers: int = 16,
) -> Dict[str, Any]:
    assert_no_held_out_leakage(dataset_dir)
    vocab_lexicon, vocab_fmt = load_vocab_lexicon(dataset_dir)

    splits_data = {}
    for split in ('train', 'val', 'test'):
        splits_data[split] = audit_split(
            dataset_dir,
            split,
            vocab_lexicon,
            max_image_verify=max_image_verify,
            workers=workers,
        )

    # Cross-split leakage checks
    def _overlap(a: Set[Any], b: Set[Any]) -> int:
        return len(a & b)

    tr, va, te = splits_data['train'], splits_data['val'], splits_data['test']
    cross_split = {
        'image_sha256_overlap': {
            'train_vs_val': _overlap(tr.get('_image_sha_set', set()), va.get('_image_sha_set', set())),
            'train_vs_test': _overlap(tr.get('_image_sha_set', set()), te.get('_image_sha_set', set())),
            'val_vs_test': _overlap(va.get('_image_sha_set', set()), te.get('_image_sha_set', set())),
        },
        'image_label_pair_overlap': {
            'train_vs_val': _overlap(tr.get('_pair_sha_set', set()), va.get('_pair_sha_set', set())),
            'train_vs_test': _overlap(tr.get('_pair_sha_set', set()), te.get('_pair_sha_set', set())),
            'val_vs_test': _overlap(va.get('_pair_sha_set', set()), te.get('_pair_sha_set', set())),
        },
        'basename_collisions': {
            'train_vs_val': _overlap(tr.get('_rel_basenames', set()), va.get('_rel_basenames', set())),
            'train_vs_test': _overlap(tr.get('_rel_basenames', set()), te.get('_rel_basenames', set())),
            'val_vs_test': _overlap(va.get('_rel_basenames', set()), te.get('_rel_basenames', set())),
        },
    }

    # Strip internal sets before JSON serialization
    for s in splits_data.values():
        s.pop('_image_sha_set', None)
        s.pop('_pair_sha_set', None)
        s.pop('_rel_basenames', None)

    vocab_summary = {
        'vocab_txt_present': vocab_lexicon is not None,
        'vocab_txt_format': vocab_fmt,
        'vocab_txt_entry_count': len(vocab_lexicon) if vocab_lexicon is not None else 0,
        'vocab_granularity': (
            'word_lexicon' if (vocab_lexicon and max(len(x) for x in vocab_lexicon) > 1) else 'character_or_unknown'
        ) if vocab_lexicon is not None else 'not_present',
        'vocab_contains_blank_token': bool(vocab_lexicon and any('<blank>' in x or '<BLANK>' in x for x in vocab_lexicon)),
        'vocab_contains_space': bool(vocab_lexicon and any(' ' in x for x in vocab_lexicon)),
    }

    audit = {
        'dataset_dir': dataset_dir,
        'vocab_txt_summary': vocab_summary,
        'splits': splits_data,
        'cross_split_leakage_checks': cross_split,
    }

    rep_dir = os.path.join(output_dir, 'reports')
    os.makedirs(rep_dir, exist_ok=True)
    with open(os.path.join(rep_dir, 'dataset_audit.json'), 'w', encoding='utf-8') as f:
        json.dump(audit, f, ensure_ascii=False, indent=2)

    md = [
        "# Kaggle Dataset Audit Report",
        "",
        f"- **Dataset Root:** `{dataset_dir}`",
        f"- **vocab.txt Present:** `{vocab_summary['vocab_txt_present']}` "
        f"(entries=`{vocab_summary['vocab_txt_entry_count']}`, granularity=`{vocab_summary['vocab_granularity']}`)",
        "",
        "## Split Statistics",
        "",
        "| Split | Disk Images | Valid Annotations | Missing Images | Invalid Lines | Corrupted Images | Modes | Width (min/med/max) | Height (min/med/max) |",
        "|---|---:|---:|---:|---:|---:|---|---|---|",
    ]
    for sp in ('train', 'val', 'test'):
        sd = splits_data[sp]
        ws = sd.get('width_stats', {})
        hs = sd.get('height_stats', {})
        md.append(
            f"| `{sp}` | {sd.get('disk_image_count', 0)} | {sd.get('resolved_images_count', 0)} | "
            f"{sd.get('missing_images_count', 0)} | {sd.get('invalid_annotations_count', 0)} | "
            f"{sd.get('corrupted_images_count', 0)} | `{sd.get('image_color_modes', {})}` | "
            f"{ws.get('min')}/{ws.get('median')}/{ws.get('max')} | "
            f"{hs.get('min')}/{hs.get('median')}/{hs.get('max')} |"
        )

    md.extend([
        "",
        "## Label Quality & Cross-Split Integrity",
        "",
        "| Split | Line Formats | Unique Labels | Non-NFC | Multi-Word | With Spaces | Punctuation | Within-Split Image Dupes |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ])
    for sp in ('train', 'val', 'test'):
        sd = splits_data[sp]
        md.append(
            f"| `{sp}` | `{sd.get('detected_line_formats', {})}` | {sd.get('unique_labels_count', 0)} | "
            f"{sd.get('non_nfc_labels', 0)} | {sd.get('multi_word_labels', 0)} | "
            f"{sd.get('labels_with_spaces', 0)} | {sd.get('labels_with_punctuation', 0)} | "
            f"{sd.get('within_split_exact_image_duplicates', 0)} |"
        )
    md.extend([
        "",
        "### Cross-Split Overlap Counts",
        f"- **Exact Image SHA-256 Overlap:** `{cross_split['image_sha256_overlap']}`",
        f"- **Identical `(image_sha256, label)` Overlap:** `{cross_split['image_label_pair_overlap']}`",
        f"- **Basename Collisions:** `{cross_split['basename_collisions']}`",
        "",
    ])
    with open(os.path.join(rep_dir, 'dataset_audit.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(md))

    return audit


def main() -> int:
    parser = argparse.ArgumentParser(description='Audit attached Kaggle Tamil dataset format & integrity.')
    parser.add_argument('--dataset-dir', default=None, help='Explicit dataset folder (otherwise searches /kaggle/input)')
    parser.add_argument('--output-dir', default='/kaggle/working/m1_experiments', help='Output workspace directory')
    parser.add_argument('--max-image-verify', type=int, default=0, help='Cap verified images per split (0 = all)')
    parser.add_argument('--workers', type=int, default=16, help='Concurrent I/O workers for FUSE/disk image inspection')
    args = parser.parse_args()

    ds_dir = discover_dataset_root(args.dataset_dir)
    audit = run_dataset_audit(ds_dir, args.output_dir, max_image_verify=args.max_image_verify, workers=args.workers)
    print(f"Dataset audit written cleanly to {os.path.join(args.output_dir, 'reports')}")
    print(json.dumps({s: audit['splits'][s]['resolved_images_count'] for s in ('train', 'val', 'test')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
