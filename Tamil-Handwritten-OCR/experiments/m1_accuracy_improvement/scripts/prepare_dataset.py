"""
prepare_dataset.py - Verified Dataset Discovery, Audit, and Manifest Builder.

Inspects all locally accessible verified handwritten Tamil samples without
fabricating labels or leaking the 4 held-out real-world evaluation pages into
training/validation splits.
"""

import hashlib
import json
import os
import sys
import unicodedata
import zipfile
from typing import Any, Dict, List
from PIL import Image

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.data.vocab import TamilCTCCharacterVocabulary

EXP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def analyze_text_coverage(text: str, vocab: TamilCTCCharacterVocabulary) -> Dict[str, Any]:
    nfc = unicodedata.normalize('NFC', text)
    chars = [ch for ch in nfc if not ch.isspace()]
    in_vocab = sorted({ch for ch in chars if ch in vocab.char2idx})
    oov = sorted({ch for ch in chars if ch not in vocab.char2idx})
    punct_chars = sorted({ch for ch in chars if ch in set('.,?!:;"\'()-“”‘’…')})
    words = [w for w in nfc.split() if w]
    return {
        'char_count': len(chars),
        'word_count': len(words),
        'unique_chars_in_vocab': len(in_vocab),
        'oov_chars': oov,
        'punctuation_chars': punct_chars,
    }


def main() -> int:
    cfg_path = os.path.join(EXP_DIR, 'configs', 'dataset_config.json')
    with open(cfg_path, encoding='utf-8') as f:
        cfg = json.load(f)

    vocab_path = os.path.join(ROOT_DIR, cfg['vocab_path'])
    vocab = TamilCTCCharacterVocabulary()
    vocab.load_from_json(vocab_path)

    full_zip = os.path.join(ROOT_DIR, cfg['full_training_zip_expected'])
    full_zip_available = os.path.isfile(full_zip)

    records: List[Dict[str, Any]] = []
    # 1. Inspect locally available labeled IIIT-INDIC-HW validation word crops
    val_report_path = os.path.join(ROOT_DIR, cfg['local_val_crops_report'])
    val_crops_dir = os.path.join(ROOT_DIR, cfg['local_val_crops_dir'])
    if os.path.isfile(val_report_path):
        with open(val_report_path, encoding='utf-8') as f:
            val_rep = json.load(f)
        for item in val_rep.get('validation_representative_samples', []):
            fname = item['file']
            fpath = os.path.join(val_crops_dir, fname)
            exists = os.path.isfile(fpath)
            dims = None
            fsha = None
            if exists:
                fsha = sha256_file(fpath)
                with Image.open(fpath) as im:
                    dims = list(im.size)
            gt = unicodedata.normalize('NFC', item['ground_truth'])
            cov = analyze_text_coverage(gt, vocab)
            records.append({
                'sample_id': f"iiit_val_rep_{item['sample_idx']}",
                'image_path': os.path.relpath(fpath, ROOT_DIR),
                'image_exists': exists,
                'image_sha256': fsha,
                'image_size': dims,
                'annotation_path': cfg['local_val_crops_report'],
                'writer_source': 'iiit_indic_hw_val_split',
                'transcription': gt,
                'char_count': cov['char_count'],
                'word_count': cov['word_count'],
                'in_vocab_unique_chars': cov['unique_chars_in_vocab'],
                'oov_chars': cov['oov_chars'],
                'punctuation_chars': cov['punctuation_chars'],
                'verification_status': 'verified_from_iiit_val_manifest',
                'split': 'validation_reference_only',
            })

    # 2. Inspect 4 held-out real-world 600 DPI evaluation pages (NEVER train/val)
    rw_zip = os.path.join(ROOT_DIR, cfg['held_out_real_world_zip'])
    gt_dir = os.path.join(ROOT_DIR, cfg['held_out_ground_truth_dir'])
    zf_names = set()
    if os.path.isfile(rw_zip):
        with zipfile.ZipFile(rw_zip) as zf:
            zf_names = set(zf.namelist())
            for sid in (1, 2, 3, 4):
                jpg_member = f"Full_page_sample_{sid}/Full_page_sample_{sid}.jpg"
                gt_file = os.path.join(gt_dir, f"gt_sample_{sid}.txt")
                gt_exists = os.path.isfile(gt_file)
                gt_text = ''
                if gt_exists:
                    with open(gt_file, encoding='utf-8') as gf:
                        gt_text = gf.read()
                cov = analyze_text_coverage(gt_text, vocab)
                jpg_sha = hashlib.sha256(zf.read(jpg_member)).hexdigest() if jpg_member in zf_names else None
                records.append({
                    'sample_id': f"real_world_600dpi_page_{sid}",
                    'image_path': f"{cfg['held_out_real_world_zip']}:{jpg_member}",
                    'image_exists': jpg_member in zf_names,
                    'image_sha256': jpg_sha,
                    'image_size': [4960, 7014] if jpg_member in zf_names else None,
                    'annotation_path': os.path.relpath(gt_file, ROOT_DIR),
                    'writer_source': f'held_out_600dpi_page_{sid}',
                    'transcription_omitted_for_privacy': True,
                    'char_count': cov['char_count'],
                    'word_count': cov['word_count'],
                    'in_vocab_unique_chars': cov['unique_chars_in_vocab'],
                    'oov_chars': cov['oov_chars'],
                    'punctuation_chars': cov['punctuation_chars'],
                    'verification_status': 'manually_transcribed_ground_truth',
                    'split': 'held_out_test',
                })

    val_ref_records = [r for r in records if r['split'] == 'validation_reference_only']
    held_out_records = [r for r in records if r['split'] == 'held_out_test']
    train_records = [r for r in records if r['split'] == 'train']

    all_oov = sorted({c for r in records for c in r['oov_chars']})
    manifest = {
        'experiment': cfg['experiment_name'],
        'vocab_path': cfg['vocab_path'],
        'vocab_sha256': sha256_file(vocab_path),
        'vocab_num_classes': len(vocab),
        'full_training_archive_path': cfg['full_training_zip_expected'],
        'full_training_archive_present': full_zip_available,
        'summary': {
            'train_samples': len(train_records),
            'validation_samples': len(val_ref_records),
            'held_out_test_pages': len(held_out_records),
            'held_out_test_words': sum(r['word_count'] for r in held_out_records),
            'held_out_test_chars_nonspace': sum(r['char_count'] for r in held_out_records),
            'oov_characters_across_local_data': all_oov,
            'fine_tuning_data_sufficient': False,
        },
        'records': records,
    }

    out_dir = os.path.join(EXP_DIR, 'dataset')
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, 'dataset_manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    report_lines = [
        "# Dataset Preparation & Verification Report — M1 Accuracy Improvement",
        "",
        "## 1. Local Dataset Availability Audit",
        f"- **Vocabulary:** `{cfg['vocab_path']}` (`{len(vocab)}` CTC classes; SHA-256 `{manifest['vocab_sha256']}`)",
        f"- **Primary Training Archive (`{cfg['full_training_zip_expected']}`):** "
        f"`{'AVAILABLE' if full_zip_available else 'NOT PRESENT ON DEVICE'}` "
        "(103,518 word archive excluded from 6 GB RAM Android runtime workspace).",
        f"- **Local Verified Word Crops (`validation_reference_only`):** `{len(val_ref_records)}` labeled word images "
        f"(`{sum(r['char_count'] for r in val_ref_records)}` non-space characters) from `{cfg['local_val_crops_dir']}`.",
        f"- **Held-Out Real-World Evaluation Set (`held_out_test`):** `{len(held_out_records)}` full-page 600 DPI scans "
        f"(`{sum(r['word_count'] for r in held_out_records)}` words, `{sum(r['char_count'] for r in held_out_records)}` non-space chars). "
        "Strictly excluded from training/validation.",
        "",
        "## 2. 73-Class Vocabulary & Punctuation Coverage Findings",
        "- The M1 vocabulary contains index `0` (`<blank>`), hyphen `-` (`U+002D`), and `71` Tamil characters/numerals (`73` classes total).",
        f"- **Out-of-Vocabulary (OOV) symbols found in ground truth:** `{', '.join(all_oov) if all_oov else 'None'}`",
        "- Punctuation marks `.`, `,`, `\"`, `”`, `:` cannot be predicted directly by the locked 73-class CRNN linear head (`fc: 512 -> 73`); they depend on Stage-A geometric recognition (`src/ocr/punctuation.py`) and Stage-B contextual restoration.",
        "",
        "## 3. Split Summary & Leak Prevention",
        "| Split | Samples | Words | Non-Space Chars | Source | Allowed in Fine-Tuning? |",
        "|---|---:|---:|---:|---|---|",
        f"| `train` | {len(train_records)} | 0 | 0 | Missing (`tamil_word_dataset.zip` absent) | Yes (when supplied) |",
        f"| `validation_reference_only` | {len(val_ref_records)} | {sum(r['word_count'] for r in val_ref_records)} | {sum(r['char_count'] for r in val_ref_records)} | `outputs/verification/val_crops/` | Val reference only (too small for fine-tuning) |",
        f"| `held_out_test` | {len(held_out_records)} | {sum(r['word_count'] for r in held_out_records)} | {sum(r['char_count'] for r in held_out_records)} | `Full_page_sample_test_newest.zip` + `gt_sample_1..4.txt` | **NO (strictly held out)** |",
        "",
        "## 4. Sufficiency Verdict & Required Additional Samples",
        "- **Verdict:** **INSUFFICIENT LOCAL TRAINING DATA FOR SAFE FINE-TUNING.**",
        "- Fine-tuning a ~17.4 MB `TamilCRNN` (`hidden_size=256`) requires either:",
        "  1. Restoring `datasets/raw/tamil_word_dataset.zip` (75,736 train / 11,598 val words) for replay/regularized domain adaptation, OR",
        "  2. Curating at least **1,500–3,000+ newly transcribed handwritten word crops** (plus **>=300 unseen-writer validation words** and **>=300 unseen-writer test words**) across multiple writers, pen thicknesses, fast/slanted writing styles, pulli-heavy words, and common confused prefixes (`அ/வ`, `ம/வ`, `எ/வ`, `உ/வ`, `கொ/சொ/தொ`, long vowel `ே`/`ோ`).",
        "- Neither the `10` validation crops nor the `4` held-out pages may be repurposed as training data.",
        "",
    ]
    with open(os.path.join(out_dir, 'dataset_preparation_report.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(report_lines))
    print(f"Wrote manifest & report ({len(records)} total indexed records).")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
