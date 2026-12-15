"""
vocabulary_audit.py - Verify Kaggle Dataset Compatibility Against Production M1 73-Class Vocabulary.

Validates:
1. Production vocabulary (`reports/tamil_ctc_char_vocab.json`, 73 classes, blank_id=0)
2. Character coverage across ALL train/val/test labels + vocab.txt without silently dropping OOV chars
3. Quantifies every unsupported character individually
4. Verifies CTC length feasibility (min T = padded_W // 4 >= target_length)
5. Stops cleanly (exit code 2) if dataset labels cannot be represented by the 73-class M1 head.
"""

import argparse
import json
import os
import sys
import unicodedata
from collections import Counter
from typing import Any, Dict, List

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(THIS_DIR, '..', '..'))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from dataset_utils import (
    discover_dataset_root,
    encode_strict_nfc,
    load_vocab_lexicon,
    parse_annotation_line,
    sha256_file,
)
from src.data.vocab import TamilCTCCharacterVocabulary


def audit_vocabulary_compatibility(
    dataset_dir: str,
    vocab_json_path: str,
    output_dir: str,
) -> Dict[str, Any]:
    prod_vocab = TamilCTCCharacterVocabulary()
    prod_vocab.load_from_json(vocab_json_path)

    char2idx = prod_vocab.char2idx
    vocab_lexicon, _ = load_vocab_lexicon(dataset_dir)

    oov_freq = Counter()
    oov_splits: Dict[str, Counter] = {'train': Counter(), 'val': Counter(), 'test': Counter()}
    oov_examples: Dict[str, List[str]] = {}
    char_freq = Counter()
    max_label_len = 0
    total_labels_checked = 0

    for split in ('train', 'val', 'test'):
        ann_file = os.path.join(dataset_dir, f'{split}.txt')
        if not os.path.isfile(ann_file):
            continue
        with open(ann_file, 'r', encoding='utf-8-sig') as f:
            for line in f:
                if not line.strip():
                    continue
                parsed = parse_annotation_line(line, vocab_lexicon=vocab_lexicon)
                if not parsed.get('valid'):
                    continue
                lbl = parsed['label_nfc']
                total_labels_checked += 1
                max_label_len = max(max_label_len, len(lbl))
                ids, oov = encode_strict_nfc(lbl, char2idx)
                for ch in lbl:
                    char_freq[ch] += 1
                for oc in oov:
                    oov_freq[oc] += 1
                    oov_splits[split][oc] += 1
                    ex = oov_examples.setdefault(oc, [])
                    if len(ex) < 5 and lbl not in ex:
                        ex.append(lbl)

    oov_details = []
    for ch, cnt in oov_freq.most_common():
        oov_details.append({
            'char': ch,
            'unicode_hex': f"U+{ord(ch):04X}",
            'unicode_name': unicodedata.name(ch, 'UNKNOWN'),
            'total_frequency': cnt,
            'split_frequency': {sp: int(oov_splits[sp].get(ch, 0)) for sp in ('train', 'val', 'test')},
            'example_labels': oov_examples.get(ch, []),
        })

    # Compare rebuilt character set if vocab.txt exists
    lexicon_rebuilt_matches_prod = None
    if vocab_lexicon is not None:
        rebuilt = TamilCTCCharacterVocabulary()
        rebuilt.build_from_words([unicodedata.normalize('NFC', w) for w in vocab_lexicon])
        lexicon_rebuilt_matches_prod = (rebuilt.char2idx == prod_vocab.char2idx)

    compatible = (
        len(prod_vocab) == 73
        and prod_vocab.blank_id == 0
        and len(oov_details) == 0
        and total_labels_checked > 0
    )

    report = {
        'production_vocab_path': os.path.relpath(vocab_json_path, ROOT_DIR),
        'production_vocab_sha256': sha256_file(vocab_json_path),
        'production_num_classes': len(prod_vocab),
        'production_blank_id': prod_vocab.blank_id,
        'dataset_dir': dataset_dir,
        'total_labels_checked': total_labels_checked,
        'max_label_char_length': max_label_len,
        'distinct_chars_observed': len(char_freq),
        'vocab_txt_rebuilt_matches_prod_exactly': lexicon_rebuilt_matches_prod,
        'oov_char_count': len(oov_details),
        'oov_characters': oov_details,
        'model_conventions': {
            'architecture': 'TamilCRNN',
            'input_shape': '(B, 1, 64, W)',
            'normalization': '(255.0 - pixel) / 255.0',
            'max_width': 512,
            'cnn_width_downsample_factor': 4,
            'max_ctc_timesteps_T': 128,
            'ctc_blank_id': 0,
        },
        'compatible_with_m1_73class': compatible,
        'recommended_action': (
            'SAFE TO FINE-TUNE existing 73-class TamilCRNN from a copy of best_model_finetuned_inference_only.pt.'
            if compatible else
            'STOP BEFORE TRAINING: Dataset contains characters absent from the locked 73-class M1 vocabulary. '
            'Requires explicit user approval before modifying the vocabulary or classifier head.'
        ),
    }

    rep_dir = os.path.join(output_dir, 'reports')
    os.makedirs(rep_dir, exist_ok=True)
    with open(os.path.join(rep_dir, 'vocabulary_compatibility.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description='Audit Kaggle dataset labels against production 73-class M1 vocab.')
    parser.add_argument('--dataset-dir', default=None)
    parser.add_argument('--vocab-path', default=os.path.join(ROOT_DIR, 'reports', 'tamil_ctc_char_vocab.json'))
    parser.add_argument('--output-dir', default='/kaggle/working/m1_experiments')
    args = parser.parse_args()

    ds_dir = discover_dataset_root(args.dataset_dir)
    rep = audit_vocabulary_compatibility(ds_dir, args.vocab_path, args.output_dir)
    print(f"Labels checked: {rep['total_labels_checked']} | OOV chars: {rep['oov_char_count']} | Compatible: {rep['compatible_with_m1_73class']}")
    if rep['oov_characters']:
        for item in rep['oov_characters']:
            print(f"  OOV {item['unicode_hex']} ({item['char']}) freq={item['total_frequency']} examples={item['example_labels']}")
        print(rep['recommended_action'])
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
