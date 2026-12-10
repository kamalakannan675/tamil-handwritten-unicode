"""
evaluate_m1_kaggle.py - Evaluate Production Baseline vs. Experimental Checkpoint
Across Kaggle Validation/Test Splits and Held-Out 4 Real-World 600 DPI Pages.

Outputs:
  - <output_dir>/reports/evaluation_report.json
  - <output_dir>/reports/training_curves.png (if training_history.csv exists)
"""

import argparse
import csv
import json
import os
import sys
import zipfile
from typing import Any, Dict, List, Optional

import torch
import torch.nn as nn
from torch.utils.data import DataLoader

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(THIS_DIR, '..', '..'))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app.main import _decode_and_prepare_image_with_meta
from dataset_utils import discover_dataset_root, sha256_file
from src.data.vocab import TamilCTCCharacterVocabulary
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence
from tests.evaluate_real_world_ocr import evaluate_sample_pair
from train_m1_kaggle import TamilKaggleWordDataset, evaluate_val, kaggle_pad_collate_fn


def evaluate_real_world_pages(
    ckpt_path: str,
    vocab_path: str,
    rw_zip_path: str,
    gt_dir: str,
    device_str: str = 'auto',
) -> Dict[str, Any]:
    if not os.path.isfile(rw_zip_path) or not os.path.isdir(gt_dir):
        return {'status': 'not_available', 'reason': f'Missing real-world benchmark files ({rw_zip_path})'}

    engine = TamilFullPageOCR(
        checkpoint_path=ckpt_path,
        vocab_path=vocab_path,
        device=device_str,
        enhanced_segmentation=True,
        enhanced_preprocessing=True,
    )

    pages: List[Dict[str, Any]] = []
    tot_orig_ce = tot_orig_we = tot_enh_ce = tot_enh_we = tot_cn = tot_wn = 0

    with zipfile.ZipFile(rw_zip_path) as zf:
        for sid in (1, 2, 3, 4):
            jpg_member = f"Full_page_sample_{sid}/Full_page_sample_{sid}.jpg"
            gt_file = os.path.join(gt_dir, f"gt_sample_{sid}.txt")
            if jpg_member not in zf.namelist() or not os.path.isfile(gt_file):
                continue
            with open(gt_file, encoding='utf-8') as f:
                gt_text = f.read()

            pil_img, _, _, opt_meta = _decode_and_prepare_image_with_meta(zf.read(jpg_member))
            try:
                doc_res = engine.process_document(pil_img)
            finally:
                pil_img.close()

            orig_text = doc_res.get('original_text', doc_res.get('full_text', ''))
            enh_text = doc_res.get('enhanced_text', orig_text)
            m_orig = evaluate_sample_pair(f"Sample {sid}", gt_text, orig_text)
            m_enh = evaluate_sample_pair(f"Sample {sid}", gt_text, enh_text)
            anomalies = validate_tamil_unicode_sequence(enh_text)

            tot_orig_ce += m_orig['normalized']['char_edits']
            tot_orig_we += m_orig['normalized']['word_edits']
            tot_enh_ce += m_enh['normalized']['char_edits']
            tot_enh_we += m_enh['normalized']['word_edits']
            tot_cn += m_enh['normalized']['ref_chars']
            tot_wn += m_enh['normalized']['ref_words']

            pages.append({
                'sample_id': sid,
                'total_lines': doc_res.get('total_lines', 0),
                'total_words': doc_res.get('total_words', 0),
                'original_cer': m_orig['normalized']['cer'],
                'original_wer': m_orig['normalized']['wer'],
                'enhanced_cer': m_enh['normalized']['cer'],
                'enhanced_wer': m_enh['normalized']['wer'],
                'punct_insensitive_cer': m_enh['punctuation_insensitive']['cer'],
                'punct_insensitive_wer': m_enh['punctuation_insensitive']['wer'],
                'unicode_anomalies_count': len(anomalies),
            })

    return {
        'status': 'evaluated' if pages else 'not_available',
        'overall': {
            'original_cer': round(tot_orig_ce / max(1, tot_cn), 6),
            'original_wer': round(tot_orig_we / max(1, tot_wn), 6),
            'enhanced_cer': round(tot_enh_ce / max(1, tot_cn), 6),
            'enhanced_wer': round(tot_enh_we / max(1, tot_wn), 6),
        },
        'pages': pages,
    }


def evaluate_kaggle_split(
    ckpt_path: str,
    vocab_path: str,
    dataset_dir: str,
    split: str,
    batch_size: int = 32,
    num_workers: int = 2,
    max_samples: Optional[int] = None,
) -> Dict[str, Any]:
    vocab = TamilCTCCharacterVocabulary()
    vocab.load_from_json(vocab_path)
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    state = torch.load(ckpt_path, map_location=device, weights_only=True)
    hidden_size = int(state.get('hidden_size', 256))

    from src.models.crnn import TamilCRNN
    model = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=hidden_size).to(device)
    model.load_state_dict(state['model_state_dict'])
    ds = TamilKaggleWordDataset(dataset_dir, split, vocab, max_samples=max_samples)
    loader = DataLoader(ds, batch_size=batch_size, shuffle=False, num_workers=num_workers, collate_fn=kaggle_pad_collate_fn)
    criterion = nn.CTCLoss(blank=0, zero_infinity=True)
    res = evaluate_val(model, loader, criterion, vocab, device)
    return {
        'split': split,
        'loss': round(res['val_loss'], 6),
        'cer': round(res['val_cer'], 6),
        'wer': round(res['val_wer'], 6),
        'exact_acc': round(res['val_acc'], 6),
        'num_samples': res['num_samples'],
    }


def plot_training_curves(csv_path: str, out_png: str) -> Optional[str]:
    if not os.path.isfile(csv_path):
        return None
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    epochs, tr_loss, va_loss, va_cer = [], [], [], []
    with open(csv_path, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            epochs.append(int(row['epoch']))
            tr_loss.append(float(row['train_loss']))
            va_loss.append(float(row['val_loss']))
            va_cer.append(float(row['val_cer']) * 100.0)

    if not epochs:
        return None
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
    ax1.plot(epochs, tr_loss, label='Train Loss')
    ax1.plot(epochs, va_loss, label='Val Loss')
    ax1.set_title('CTC Loss vs Epoch')
    ax1.set_xlabel('Epoch')
    ax1.legend()
    ax2.plot(epochs, va_cer, label='Val CER (%)', color='tab:orange')
    ax2.set_title('Validation CER (%) vs Epoch')
    ax2.set_xlabel('Epoch')
    ax2.legend()
    fig.tight_layout()
    fig.savefig(out_png, dpi=140)
    plt.close(fig)
    return out_png


def main() -> int:
    parser = argparse.ArgumentParser(description='Compare Production M1 vs Experimental M1 on Kaggle & Real-World data.')
    parser.add_argument('--dataset-dir', default=None)
    parser.add_argument('--output-dir', default='/kaggle/working/m1_experiments')
    parser.add_argument('--baseline-ckpt', default=os.path.join(ROOT_DIR, 'checkpoints', 'crnn', 'best_model_finetuned_inference_only.pt'))
    parser.add_argument('--candidate-ckpt', default=None)
    parser.add_argument('--vocab-path', default=os.path.join(ROOT_DIR, 'reports', 'tamil_ctc_char_vocab.json'))
    parser.add_argument('--rw-zip', default=os.path.join(ROOT_DIR, 'tests', 'fixtures', 'real_world_600dpi', 'Full_page_sample_test_newest.zip'))
    parser.add_argument('--gt-dir', default=os.path.join(ROOT_DIR, 'tests', 'fixtures', 'real_world_600dpi', 'ground_truth'))
    parser.add_argument('--batch-size', type=int, default=32)
    parser.add_argument('--num-workers', type=int, default=2)
    parser.add_argument('--max-samples', type=int, default=None)
    args = parser.parse_args()

    rep_dir = os.path.join(args.output_dir, 'reports')
    os.makedirs(rep_dir, exist_ok=True)
    ds_dir = discover_dataset_root(args.dataset_dir) if args.dataset_dir or os.path.isdir('/kaggle/input') else None
    cand_ckpt = args.candidate_ckpt or os.path.join(args.output_dir, 'checkpoints', 'best_model.pt')

    report: Dict[str, Any] = {'vocab_sha256': sha256_file(args.vocab_path), 'models': {}}
    targets = [('baseline_production', args.baseline_ckpt)]
    if os.path.isfile(cand_ckpt):
        targets.append(('experimental_candidate', cand_ckpt))

    for label, ckpt in targets:
        entry: Dict[str, Any] = {
            'checkpoint_path': ckpt,
            'checkpoint_sha256': sha256_file(ckpt),
            'real_world_4_pages': evaluate_real_world_pages(ckpt, args.vocab_path, args.rw_zip, args.gt_dir),
        }
        if ds_dir:
            entry['kaggle_val'] = evaluate_kaggle_split(ckpt, args.vocab_path, ds_dir, 'val', args.batch_size, args.num_workers, args.max_samples)
            entry['kaggle_test'] = evaluate_kaggle_split(ckpt, args.vocab_path, ds_dir, 'test', args.batch_size, args.num_workers, args.max_samples)
        report['models'][label] = entry

    plot_path = plot_training_curves(
        os.path.join(rep_dir, 'training_history.csv'),
        os.path.join(rep_dir, 'training_curves.png'),
    )
    if plot_path:
        report['training_curves_png'] = plot_path

    out_json = os.path.join(rep_dir, 'evaluation_report.json')
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"Saved evaluation report to {out_json}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
