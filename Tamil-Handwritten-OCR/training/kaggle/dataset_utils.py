"""
dataset_utils.py - Shared Dataset Discovery, Format Detection, and Strict Vocab Helpers
for Kaggle GPU Training.

Supports:
- Auto-detecting uncompressed `/kaggle/input/.../tamil_word_dataset/` directories
  (with `train/`, `val/`, `test/`, `train.txt`, `val.txt`, `test.txt`, `vocab.txt`)
  as well as nested ZIP archives if provided explicitly.
- Auto-detecting annotation line formats (comma-separated vocab index, tab/comma
  inline text label) without assuming a single undocumented format.
- Guarding against held-out real-world 600 DPI page leakage into train/val splits.
"""

import hashlib
import os
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_KAGGLE_INPUT_ROOT = '/kaggle/input'
HELD_OUT_MARKERS = (
    'real_world_600dpi',
    'Full_page_sample_',
    'gt_sample_',
)
ANNOTATION_EXTS = {'.jpg', '.jpeg', '.png', '.bmp'}


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def discover_dataset_root(explicit_dir: Optional[str] = None, search_root: str = DEFAULT_KAGGLE_INPUT_ROOT) -> str:
    """
    Locate the Kaggle dataset directory containing train.txt/val.txt/test.txt or split folders.
    Checks explicit_dir first, then walks search_root dynamically (never assumes hardcoded slug).
    """
    if explicit_dir:
        if os.path.isdir(explicit_dir):
            return os.path.abspath(explicit_dir)
        raise FileNotFoundError(f"Specified dataset directory does not exist: {explicit_dir}")

    if not os.path.isdir(search_root):
        raise FileNotFoundError(
            f"Kaggle input root '{search_root}' not found. Pass --dataset-dir explicitly when running outside Kaggle."
        )

    candidates: List[Tuple[int, str]] = []
    skip_dirs = {'train', 'val', 'test', '__pycache__', '.git', '.ipynb_checkpoints'}
    for root, dirs, files in os.walk(search_root):
        fset = set(files)
        dset = set(dirs)
        score = 0
        for txt in ('train.txt', 'val.txt', 'test.txt', 'vocab.txt'):
            if txt in fset:
                score += 2
        for split in ('train', 'val', 'test'):
            if split in dset:
                score += 1
        if score >= 3:
            candidates.append((score, root))
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in skip_dirs]

    if not candidates:
        raise FileNotFoundError(
            f"No Tamil dataset directory containing split folders/annotations found under '{search_root}'."
        )
    candidates.sort(key=lambda item: (-item[0], len(item[1])))
    return os.path.abspath(candidates[0][1])


def assert_no_held_out_leakage(path_str: str) -> None:
    """Prevent accidental use of held-out 600 DPI evaluation pages in training/validation."""
    norm = path_str.replace('\\', '/')
    for marker in HELD_OUT_MARKERS:
        if marker in norm:
            raise ValueError(
                f"Leakage guard aborted: '{path_str}' references held-out evaluation asset '{marker}'."
            )


def load_vocab_lexicon(dataset_dir: str) -> Tuple[Optional[List[str]], Optional[str]]:
    """Load vocab.txt if present, returning (lines, format_summary)."""
    vocab_txt = os.path.join(dataset_dir, 'vocab.txt')
    if not os.path.isfile(vocab_txt):
        return None, None
    with open(vocab_txt, 'r', encoding='utf-8-sig') as f:
        lines = [line.rstrip('\r\n') for line in f]
    # Remove trailing empty EOF line only if trailing blank artifact
    while lines and lines[-1] == '':
        lines.pop()
    return lines, 'line_delimited_utf8'


def build_split_path_index(dataset_dir: str, split: str) -> Tuple[Dict[str, str], List[str]]:
    """
    Build an O(1) lookup table for all image files under dataset_dir/<split> in one walk.
    Maps relative variants ('split/file.jpg', 'file.jpg', 'split/split/file.jpg') -> abs path.
    """
    split_dir = os.path.join(dataset_dir, split)
    if not os.path.isdir(split_dir):
        return {}, []
    lookup: Dict[str, str] = {}
    disk_images: List[str] = []
    for root, _, files in os.walk(split_dir):
        for fn in files:
            ext = os.path.splitext(fn)[1].lower()
            if ext not in ANNOTATION_EXTS:
                continue
            full_path = os.path.join(root, fn)
            disk_images.append(full_path)
            rel_ds = os.path.relpath(full_path, dataset_dir).replace('\\', '/')
            rel_sp = os.path.relpath(full_path, split_dir).replace('\\', '/')
            lookup[rel_ds] = full_path
            lookup.setdefault(f"{split}/{rel_sp}", full_path)
            lookup.setdefault(rel_sp, full_path)
            lookup.setdefault(fn, full_path)
    disk_images.sort()
    return lookup, disk_images


def resolve_image_path_from_index(
    lookup: Dict[str, str],
    split: str,
    raw_img_ref: str,
) -> Optional[str]:
    """O(1) path resolution against build_split_path_index without per-image stat calls."""
    cleaned = raw_img_ref.strip().replace('\\', '/').lstrip('./')
    if cleaned in lookup:
        return lookup[cleaned]
    sp_pref = f"{split}/{cleaned}"
    if sp_pref in lookup:
        return lookup[sp_pref]
    base = os.path.basename(cleaned)
    return lookup.get(base)


def resolve_image_path(dataset_dir: str, split: str, raw_img_ref: str) -> Optional[str]:
    """
    Resolve an annotation image reference cleanly across observed directory structures:
    e.g. 'train/1.jpg', 'train/train/1.jpg', or '1.jpg' inside dataset_dir/split/.
    """
    cleaned = raw_img_ref.strip().replace('\\', '/').lstrip('./')
    basename = os.path.basename(cleaned)
    candidates = [
        os.path.join(dataset_dir, cleaned),
        os.path.join(dataset_dir, split, cleaned),
        os.path.join(dataset_dir, split, basename),
        os.path.join(dataset_dir, split, split, basename),
    ]
    for cand in candidates:
        if os.path.isfile(cand):
            return cand
    return None


def parse_annotation_line(
    raw_line: str,
    vocab_lexicon: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Inspect and parse one annotation line without guessing format blindly.
    Supports:
      1) '<img_path>, <vocab_id>' (when vocab_lexicon is present and RHS is integer)
      2) '<img_path>\\t<text_label>' or '<img_path>, <text_label>' or '<img_path> <text_label>'
    """
    line = raw_line.strip()
    if not line:
        return {'valid': False, 'reason': 'empty_line', 'raw': raw_line}

    delimiter = None
    if '\t' in line:
        delimiter = 'tab'
        parts = line.split('\t', 1)
    elif ',' in line:
        delimiter = 'comma'
        parts = line.rsplit(',', 1)
    else:
        parts = line.split(None, 1)
        delimiter = 'whitespace' if len(parts) == 2 else 'none'

    if len(parts) != 2:
        return {'valid': False, 'reason': 'missing_delimiter_or_label', 'delimiter': delimiter, 'raw': line}

    img_ref = parts[0].strip()
    rhs = parts[1].strip()
    if not img_ref or not rhs:
        return {'valid': False, 'reason': 'empty_path_or_label', 'delimiter': delimiter, 'raw': line}

    # Check if RHS is an integer index into vocab.txt
    try:
        idx = int(rhs)
        if vocab_lexicon is not None:
            if 0 <= idx < len(vocab_lexicon):
                label_raw = vocab_lexicon[idx]
                return {
                    'valid': True,
                    'format': f'{delimiter}_vocab_id',
                    'img_ref': img_ref,
                    'vocab_id': idx,
                    'label_raw': label_raw,
                    'label_nfc': unicodedata.normalize('NFC', label_raw),
                }
            return {
                'valid': False,
                'reason': f'vocab_id_out_of_range:{idx}',
                'format': f'{delimiter}_vocab_id',
                'img_ref': img_ref,
                'vocab_id': idx,
            }
    except ValueError:
        pass

    # Fallback: direct text label in annotation file
    return {
        'valid': True,
        'format': f'{delimiter}_direct_text',
        'img_ref': img_ref,
        'vocab_id': None,
        'label_raw': rhs,
        'label_nfc': unicodedata.normalize('NFC', rhs),
    }


def list_split_images_on_disk(dataset_dir: str, split: str) -> List[str]:
    """List actual image files inside dataset_dir/<split> (including nested <split>/<split>/)."""
    split_dir = os.path.join(dataset_dir, split)
    if not os.path.isdir(split_dir):
        return []
    found: List[str] = []
    for root, _, files in os.walk(split_dir):
        for fn in files:
            ext = os.path.splitext(fn)[1].lower()
            if ext in ANNOTATION_EXTS:
                found.append(os.path.join(root, fn))
    found.sort()
    return found


def encode_strict_nfc(text: str, char2idx: Dict[str, int]) -> Tuple[List[int], List[str]]:
    """
    Encode NFC-normalized Tamil string strictly without silently dropping unsupported characters.
    Returns (encoded_ids, oov_chars).
    """
    nfc = unicodedata.normalize('NFC', text)
    ids: List[int] = []
    oov: List[str] = []
    for ch in nfc:
        if ch in char2idx:
            ids.append(char2idx[ch])
        else:
            oov.append(ch)
    return ids, oov
