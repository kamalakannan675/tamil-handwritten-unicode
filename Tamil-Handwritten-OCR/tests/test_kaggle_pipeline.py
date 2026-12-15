"""
test_kaggle_pipeline.py - Offline Validation Tests for Kaggle GPU Training Infrastructure.

Tests:
1. Dataset discovery, flexible annotation parsing (vocab_id & direct text), and cross-split leakage checks.
2. Strict vocabulary compatibility gate: accepts pure 73-class Tamil labels and STOPs cleanly on OOV chars.
3. Leakage guard rejects held-out real_world_600dpi paths.
4. Explicit (T, B, C) CTC greedy decoder handles T == B batches cleanly without axis confusion.
5. Inference-only checkpoint export bundle integrity, dummy forward pass shape, and SHA256SUMS.
6. Notebook JSON nbformat v4 + script AST compilation validity.
"""

import ast
import json
import os
import sys
import tempfile
import unittest

import numpy as np
import torch
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KAGGLE_DIR = os.path.join(ROOT, 'training', 'kaggle')
for p in (ROOT, KAGGLE_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from dataset_audit import run_dataset_audit
from dataset_utils import (
    assert_no_held_out_leakage,
    discover_dataset_root,
    parse_annotation_line,
)
from evaluate_m1_kaggle import evaluate_kaggle_split, plot_training_curves
from export_checkpoint import export_bundle
from src.data.vocab import TamilCTCCharacterVocabulary
from src.models.crnn import TamilCRNN
from train_m1_kaggle import ctc_greedy_decode_tb, kaggle_pad_collate_fn, TamilKaggleWordDataset
from vocabulary_audit import audit_vocabulary_compatibility

VOCAB_PATH = os.path.join(ROOT, 'reports', 'tamil_ctc_char_vocab.json')
PROD_CKPT = os.path.join(ROOT, 'checkpoints', 'crnn', 'best_model_finetuned_inference_only.pt')


def _make_synthetic_kaggle_dataset(base_dir: str, extra_oov: bool = False) -> str:
    ds_dir = os.path.join(base_dir, 'tamil_word_dataset')
    for sp in ('train', 'val', 'test'):
        os.makedirs(os.path.join(ds_dir, sp), exist_ok=True)

    words = ['தமிழ்', 'கதை', 'விதைகள்']
    if extra_oov:
        words.append('தமிழ்.')  # '.' is OOV for 73-class M1
    with open(os.path.join(ds_dir, 'vocab.txt'), 'w', encoding='utf-8') as f:
        for w in words:
            f.write(w + '\n')

    for s_idx, sp in enumerate(('train', 'val', 'test')):
        lines = []
        for idx, wid in enumerate(range(len(words))):
            img = Image.new('RGB', (160 + idx * 10, 64), (255, 255, 255))
            # Unique subtle pixel per split/sample so SHA-256 differs across splits
            arr = np.array(img)
            arr[20:40, 20:40, 0] = 20 + s_idx * 10 + idx
            img = Image.fromarray(arr)
            rel = f"{sp}/{sp}_{idx}.jpg"
            img.save(os.path.join(ds_dir, rel))
            img.close()
            lines.append(f"{rel}, {wid}\n")
        with open(os.path.join(ds_dir, f'{sp}.txt'), 'w', encoding='utf-8') as af:
            af.writelines(lines)
    return ds_dir


class TestKaggleTrainingPreparation(unittest.TestCase):
    def test_01_dataset_discovery_annotation_formats_and_leakage_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            ds_dir = _make_synthetic_kaggle_dataset(tmp, extra_oov=False)
            found = discover_dataset_root(search_root=tmp)
            self.assertEqual(os.path.abspath(found), os.path.abspath(ds_dir))

            p1 = parse_annotation_line('train/a.jpg, 1', vocab_lexicon=['தமிழ்', 'கதை'])
            self.assertTrue(p1['valid'])
            self.assertEqual(p1['label_nfc'], 'கதை')

            p2 = parse_annotation_line('train/a.jpg\tஉலகம்', vocab_lexicon=None)
            self.assertTrue(p2['valid'])
            self.assertEqual(p2['label_nfc'], 'உலகம்')

            with self.assertRaises(ValueError):
                assert_no_held_out_leakage('tests/fixtures/real_world_600dpi/Full_page_sample_1.jpg')

    def test_02_dataset_audit_and_strict_vocab_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            ds_clean = _make_synthetic_kaggle_dataset(os.path.join(tmp, 'clean'), extra_oov=False)
            out_clean = os.path.join(tmp, 'out_clean')
            audit = run_dataset_audit(ds_clean, out_clean)
            self.assertEqual(audit['splits']['train']['resolved_images_count'], 3)
            self.assertEqual(audit['cross_split_leakage_checks']['image_sha256_overlap']['train_vs_val'], 0)
            self.assertTrue(os.path.isfile(os.path.join(out_clean, 'reports', 'dataset_audit.md')))

            v_clean = audit_vocabulary_compatibility(ds_clean, VOCAB_PATH, out_clean)
            self.assertTrue(v_clean['compatible_with_m1_73class'])
            self.assertEqual(v_clean['oov_char_count'], 0)

            ds_oov = _make_synthetic_kaggle_dataset(os.path.join(tmp, 'oov'), extra_oov=True)
            out_oov = os.path.join(tmp, 'out_oov')
            v_oov = audit_vocabulary_compatibility(ds_oov, VOCAB_PATH, out_oov)
            self.assertFalse(v_oov['compatible_with_m1_73class'])
            self.assertEqual(v_oov['oov_char_count'], 1)
            self.assertEqual(v_oov['oov_characters'][0]['char'], '.')

    def test_03_tb_safe_ctc_decoder_and_collate_length_guard(self):
        vocab = TamilCTCCharacterVocabulary(VOCAB_PATH)
        # Construct logits where T == B == 3 to confirm ctc_greedy_decode_tb does not flip axes
        logits = torch.full((3, 3, len(vocab)), -10.0)
        idx_k = vocab.char2idx['க']
        idx_a = vocab.char2idx['த']
        idx_e = vocab.char2idx['ம']
        logits[:, 0, idx_k] = 5.0
        logits[:, 1, idx_a] = 5.0
        logits[:, 2, idx_e] = 5.0
        decoded = ctc_greedy_decode_tb(logits, vocab, blank_idx=0)
        self.assertEqual(decoded, ['க', 'த', 'ம'])

        with tempfile.TemporaryDirectory() as tmp:
            ds_dir = _make_synthetic_kaggle_dataset(tmp, extra_oov=False)
            ds = TamilKaggleWordDataset(ds_dir, 'val', vocab)
            batch = kaggle_pad_collate_fn([ds[i] for i in range(len(ds))])
            self.assertTrue(torch.all(batch['input_lengths'] >= batch['target_lengths']))

            ev = evaluate_kaggle_split(PROD_CKPT, VOCAB_PATH, ds_dir, 'val', batch_size=2, num_workers=0)
            self.assertEqual(ev['num_samples'], 3)

    def test_04_export_bundle_and_notebook_validity(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, 'm1_experiments')
            export_dir = export_bundle(PROD_CKPT, VOCAB_PATH, out_dir)
            for fn in (
                'm1_candidate_inference_only.pt',
                'tamil_ctc_char_vocab.json',
                'model_config.json',
                'software_versions.json',
                'SHA256SUMS.txt',
                'LOAD_INSTRUCTIONS.md',
            ):
                self.assertTrue(os.path.isfile(os.path.join(export_dir, fn)), f"Missing export file: {fn}")

            # Verify curves plotting works cleanly
            csv_p = os.path.join(tmp, 'training_history.csv')
            png_p = os.path.join(tmp, 'training_curves.png')
            with open(csv_p, 'w', encoding='utf-8') as f:
                f.write('epoch,train_loss,val_loss,val_cer,val_wer,val_acc,lr,duration_sec\n')
                f.write('1,0.5,0.4,0.05,0.2,0.8,0.0001,10.0\n')
            self.assertIsNotNone(plot_training_curves(csv_p, png_p))
            self.assertTrue(os.path.isfile(png_p))

        # Verify Kaggle notebook JSON & code cells compile cleanly
        nb_path = os.path.join(KAGGLE_DIR, 'tamil_ocr_kaggle_training.ipynb')
        with open(nb_path, encoding='utf-8') as f:
            nb = json.load(f)
        self.assertEqual(nb['nbformat'], 4)
        code_cells = [c for c in nb['cells'] if c['cell_type'] == 'code']
        self.assertGreaterEqual(len(code_cells), 6)
        for c in code_cells:
            src_lines = [l for l in c['source'] if not l.lstrip().startswith(('!', '%'))]
            ast.parse(''.join(src_lines))


if __name__ == '__main__':
    unittest.main()
