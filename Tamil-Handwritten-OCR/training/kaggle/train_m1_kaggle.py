"""
train_m1_kaggle.py - Safe, Reproducible Kaggle GPU Training & Fine-Tuning Pipeline for M1 TamilCRNN.

Features:
- Discovers dataset from /kaggle/input/ without hardcoded assumptions.
- Enforces vocabulary compatibility gate (never silently discards OOV characters).
- Prevents held-out test/real-world leakage (trains on train split, validates strictly on val split).
- Starts from a COPY of production M1 checkpoint (never overwrites production checkpoints).
- Configurable batch size, epochs, LR, weight decay, gradient clipping, AMP mixed precision,
  early stopping, and periodic resumable recovery checkpoints under /kaggle/working/m1_experiments/.
"""

import argparse
import csv
import json
import os
import platform
import random
import sys
import time
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset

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
    encode_strict_nfc,
    load_vocab_lexicon,
    parse_annotation_line,
    resolve_image_path_from_index,
    sha256_file,
)
from vocabulary_audit import audit_vocabulary_compatibility
from src.data.vocab import TamilCTCCharacterVocabulary
from src.models.crnn import TamilCRNN
from src.inference.ctc_decoder import compute_cer, compute_wer, compute_exact_accuracy


def ctc_greedy_decode_tb(logits_tbc: torch.Tensor, vocab: TamilCTCCharacterVocabulary, blank_idx: int = 0) -> List[str]:
    """Safe greedy CTC decoder explicitly expecting (T, B, C), avoiding T == B axis ambiguity."""
    preds_bt = torch.argmax(logits_tbc.transpose(0, 1), dim=-1).cpu().numpy()
    out: List[str] = []
    for seq in preds_bt:
        collapsed: List[int] = []
        prev = None
        for tok in seq:
            t_int = int(tok)
            if t_int != prev:
                if t_int != blank_idx:
                    collapsed.append(t_int)
                prev = t_int
        out.append(unicodedata.normalize('NFC', vocab.decode(collapsed)))
    return out


class TamilKaggleWordDataset(Dataset):
    """Memory-efficient lazy-loading Dataset reading directly from uncompressed Kaggle folders."""

    def __init__(
        self,
        dataset_dir: str,
        split: str,
        vocab: TamilCTCCharacterVocabulary,
        target_height: int = 64,
        max_width: int = 512,
        max_samples: Optional[int] = None,
    ):
        assert split in ('train', 'val', 'test')
        assert_no_held_out_leakage(dataset_dir)
        self.dataset_dir = dataset_dir
        self.split = split
        self.vocab = vocab
        self.target_height = target_height
        self.max_width = max_width

        lexicon, _ = load_vocab_lexicon(dataset_dir)
        ann_file = os.path.join(dataset_dir, f'{split}.txt')
        if not os.path.isfile(ann_file):
            raise FileNotFoundError(f"Missing annotation file: {ann_file}")

        path_index, _ = build_split_path_index(dataset_dir, split)

        self.records: List[Tuple[str, str, List[int]]] = []
        self.skipped_invalid = 0
        self.skipped_missing_img = 0
        self.oov_errors = 0

        with open(ann_file, 'r', encoding='utf-8-sig') as f:
            for line in f:
                if not line.strip():
                    continue
                parsed = parse_annotation_line(line, vocab_lexicon=lexicon)
                if not parsed.get('valid'):
                    self.skipped_invalid += 1
                    continue
                img_path = resolve_image_path_from_index(path_index, split, parsed['img_ref'])
                if img_path is None:
                    self.skipped_missing_img += 1
                    continue
                ids, oov = encode_strict_nfc(parsed['label_nfc'], vocab.char2idx)
                if oov:
                    self.oov_errors += 1
                    raise ValueError(
                        f"Unsupported OOV characters {oov} in {split} label {parsed['label_nfc']!r}. "
                        "Run vocabulary_audit.py first; refusing to silently discard characters."
                    )
                if not ids:
                    self.skipped_invalid += 1
                    continue
                self.records.append((img_path, parsed['label_nfc'], ids))
                if max_samples and len(self.records) >= max_samples:
                    break

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        img_path, label_text, target_ids = self.records[idx]
        with Image.open(img_path) as im:
            gray = im.convert('L')
            orig_w, orig_h = gray.size
            new_w = max(16, min(self.max_width, int(round(orig_w * self.target_height / max(1, orig_h)))))
            resized = gray.resize((new_w, self.target_height), Image.Resampling.BILINEAR)
            img_np = (255.0 - np.array(resized, dtype=np.float32)) / 255.0
        return {
            'image': torch.from_numpy(img_np).unsqueeze(0),
            'text': label_text,
            'target': torch.tensor(target_ids, dtype=torch.long),
            'target_length': len(target_ids),
            'width': new_w,
            'img_path': img_path,
        }


def kaggle_pad_collate_fn(batch: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Pad batch images cleanly to multiple of 4 and ensure T >= max(target_length)."""
    bs = len(batch)
    max_target = max(item['target_length'] for item in batch)
    raw_max_w = max(item['width'] for item in batch)
    min_req_w = max_target * 4
    max_w = max(raw_max_w, min_req_w)
    if max_w % 4 != 0:
        max_w = ((max_w // 4) + 1) * 4

    h = batch[0]['image'].shape[1]
    padded = torch.zeros(bs, 1, h, max_w, dtype=torch.float32)
    targets: List[int] = []
    target_lengths: List[int] = []
    texts: List[str] = []
    img_paths: List[str] = []

    for i, item in enumerate(batch):
        w = item['width']
        padded[i, :, :, :w] = item['image']
        targets.extend(item['target'].tolist())
        target_lengths.append(item['target_length'])
        texts.append(item['text'])
        img_paths.append(item['img_path'])

    input_lengths = torch.full((bs,), fill_value=max_w // 4, dtype=torch.long)
    return {
        'images': padded,
        'targets': torch.tensor(targets, dtype=torch.long),
        'target_lengths': torch.tensor(target_lengths, dtype=torch.long),
        'input_lengths': input_lengths,
        'texts': texts,
        'img_paths': img_paths,
    }


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def evaluate_val(
    model: nn.Module,
    val_loader: DataLoader,
    criterion: nn.Module,
    vocab: TamilCTCCharacterVocabulary,
    device: torch.device,
) -> Dict[str, float]:
    model.eval()
    total_loss = 0.0
    n_batches = 0
    preds: List[str] = []
    targets_txt: List[str] = []

    with torch.inference_mode():
        for batch in val_loader:
            images = batch['images'].to(device)
            targets = batch['targets'].to(device)
            t_lens = batch['target_lengths'].to(device)
            i_lens = batch['input_lengths'].to(device)

            logits = model(images)
            log_probs = logits.log_softmax(2)
            loss = criterion(log_probs, targets, i_lens, t_lens)
            if torch.isfinite(loss):
                total_loss += float(loss.item())
                n_batches += 1

            preds.extend(ctc_greedy_decode_tb(logits, vocab, blank_idx=0))
            targets_txt.extend(batch['texts'])

    return {
        'val_loss': total_loss / max(1, n_batches),
        'val_cer': compute_cer(preds, targets_txt),
        'val_wer': compute_wer(preds, targets_txt),
        'val_acc': compute_exact_accuracy(preds, targets_txt),
        'num_samples': len(targets_txt),
    }


def run_training(args: argparse.Namespace) -> int:
    set_seed(args.seed)
    dataset_dir = discover_dataset_root(args.dataset_dir)
    assert_no_held_out_leakage(dataset_dir)

    out_dir = os.path.abspath(args.output_dir)
    ckpt_out_dir = os.path.join(out_dir, 'checkpoints')
    rep_out_dir = os.path.join(out_dir, 'reports')
    cfg_out_dir = os.path.join(out_dir, 'config')
    for d in (ckpt_out_dir, rep_out_dir, cfg_out_dir):
        os.makedirs(d, exist_ok=True)

    # Guard against overwriting production checkpoints
    init_ckpt_abs = os.path.abspath(args.init_checkpoint)
    if ckpt_out_dir == os.path.dirname(init_ckpt_abs):
        raise ValueError("Refusing to write experimental checkpoints into the same folder as init_checkpoint.")

    # 1. Verify strict vocabulary compatibility first
    vocab_rep = audit_vocabulary_compatibility(dataset_dir, args.vocab_path, out_dir)
    if not vocab_rep['compatible_with_m1_73class']:
        raise RuntimeError(vocab_rep['recommended_action'])

    vocab = TamilCTCCharacterVocabulary()
    vocab.load_from_json(args.vocab_path)

    # 2. Load Datasets (train and val ONLY — never touch test for training/model selection)
    train_ds = TamilKaggleWordDataset(dataset_dir, 'train', vocab, max_samples=args.max_train_samples)
    val_ds = TamilKaggleWordDataset(dataset_dir, 'val', vocab, max_samples=args.max_val_samples)
    if len(train_ds) == 0 or len(val_ds) == 0:
        raise RuntimeError(f"Empty split detected: train={len(train_ds)}, val={len(val_ds)}")

    device = torch.device('cuda' if (torch.cuda.is_available() and not args.force_cpu) else 'cpu')
    pin_mem = (device.type == 'cuda')

    train_loader = DataLoader(
        train_ds,
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=args.num_workers,
        collate_fn=kaggle_pad_collate_fn,
        pin_memory=pin_mem,
    )
    val_loader = DataLoader(
        val_ds,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=args.num_workers,
        collate_fn=kaggle_pad_collate_fn,
        pin_memory=pin_mem,
    )

    # 3. Initialize model from a COPY of existing checkpoint
    init_state = torch.load(init_ckpt_abs, map_location=device, weights_only=True)
    hidden_size = int(init_state.get('hidden_size', 256))
    model = TamilCRNN(num_classes=len(vocab), in_channels=1, hidden_size=hidden_size).to(device)
    model.load_state_dict(init_state['model_state_dict'])

    criterion = nn.CTCLoss(blank=0, zero_infinity=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.5, patience=2)
    use_amp = bool(args.amp and device.type == 'cuda')
    scaler = torch.amp.GradScaler('cuda', enabled=use_amp)

    cfg_record = {
        'dataset_dir': dataset_dir,
        'output_dir': out_dir,
        'init_checkpoint': args.init_checkpoint,
        'init_checkpoint_sha256': sha256_file(init_ckpt_abs),
        'vocab_path': args.vocab_path,
        'vocab_sha256': sha256_file(args.vocab_path),
        'num_classes': len(vocab),
        'hidden_size': hidden_size,
        'epochs': args.epochs,
        'batch_size': args.batch_size,
        'optimizer': 'AdamW',
        'lr': args.lr,
        'weight_decay': args.weight_decay,
        'grad_clip': args.grad_clip,
        'patience': args.patience,
        'amp_enabled': use_amp,
        'seed': args.seed,
        'num_workers': args.num_workers,
        'train_samples': len(train_ds),
        'val_samples': len(val_ds),
        'software_versions': {
            'python': sys.version.split()[0],
            'platform': platform.platform(),
            'torch': torch.__version__,
            'cuda': torch.version.cuda,
            'device': str(device),
            'gpu_name': torch.cuda.get_device_name(0) if device.type == 'cuda' else None,
        },
    }
    with open(os.path.join(cfg_out_dir, 'training_config.json'), 'w', encoding='utf-8') as f:
        json.dump(cfg_record, f, ensure_ascii=False, indent=2)

    latest_path = os.path.join(ckpt_out_dir, 'latest_checkpoint.pt')
    best_path = os.path.join(ckpt_out_dir, 'best_model.pt')
    csv_path = os.path.join(rep_out_dir, 'training_history.csv')
    log_txt_path = os.path.join(rep_out_dir, 'training_log.txt')

    start_epoch = 1
    best_val_cer = float('inf')
    patience_ctr = 0
    history: List[Dict[str, Any]] = []

    if args.resume and os.path.isfile(latest_path):
        # Recovery checkpoints include optimizer/scheduler tensors saved by this script
        resumed = torch.load(latest_path, map_location=device, weights_only=False)
        model.load_state_dict(resumed['model_state_dict'])
        optimizer.load_state_dict(resumed['optimizer_state_dict'])
        scheduler.load_state_dict(resumed['scheduler_state_dict'])
        if use_amp and resumed.get('scaler_state_dict') is not None:
            scaler.load_state_dict(resumed['scaler_state_dict'])
        start_epoch = int(resumed['epoch']) + 1
        best_val_cer = float(resumed.get('best_val_cer', float('inf')))
        patience_ctr = int(resumed.get('patience_ctr', 0))
        history = list(resumed.get('history', []))

    def _log(msg: str) -> None:
        print(msg, flush=True)
        with open(log_txt_path, 'a', encoding='utf-8') as lf:
            lf.write(msg + '\n')

    param_count = sum(p.numel() for p in model.parameters())
    _log(f"=== M1 Kaggle Training Ready | Device={device} | Params={param_count:,} | Train={len(train_ds):,} | Val={len(val_ds):,} ===")

    early_stopped = False
    for epoch in range(start_epoch, args.epochs + 1):
        ep_t0 = time.time()
        model.train()
        running_loss = 0.0
        steps = 0

        for batch in train_loader:
            images = batch['images'].to(device)
            targets = batch['targets'].to(device)
            t_lens = batch['target_lengths'].to(device)
            i_lens = batch['input_lengths'].to(device)

            optimizer.zero_grad(set_to_none=True)
            if use_amp:
                with torch.amp.autocast('cuda'):
                    logits = model(images)
                    loss = criterion(logits.log_softmax(2), targets, i_lens, t_lens)
                if not torch.isfinite(loss):
                    continue
                scaler.scale(loss).backward()
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=args.grad_clip)
                scaler.step(optimizer)
                scaler.update()
            else:
                logits = model(images)
                loss = criterion(logits.log_softmax(2), targets, i_lens, t_lens)
                if not torch.isfinite(loss):
                    continue
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=args.grad_clip)
                optimizer.step()

            running_loss += float(loss.item())
            steps += 1

        train_loss = running_loss / max(1, steps)
        val_metrics = evaluate_val(model, val_loader, criterion, vocab, device)
        ep_sec = round(time.time() - ep_t0, 2)
        cur_lr = float(optimizer.param_groups[0]['lr'])
        scheduler.step(val_metrics['val_cer'])

        row = {
            'epoch': epoch,
            'train_loss': round(train_loss, 6),
            'val_loss': round(val_metrics['val_loss'], 6),
            'val_cer': round(val_metrics['val_cer'], 6),
            'val_wer': round(val_metrics['val_wer'], 6),
            'val_acc': round(val_metrics['val_acc'], 6),
            'lr': cur_lr,
            'duration_sec': ep_sec,
        }
        history.append(row)

        if val_metrics['val_cer'] < best_val_cer:
            best_val_cer = val_metrics['val_cer']
            patience_ctr = 0
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'num_classes': len(vocab),
                'hidden_size': hidden_size,
                'vocab_size': len(vocab),
                'val_metrics': row,
                'init_checkpoint_sha256': cfg_record['init_checkpoint_sha256'],
                'vocab_sha256': cfg_record['vocab_sha256'],
            }, best_path)
            marker = ' [NEW BEST]'
        else:
            patience_ctr += 1
            marker = f' [patience {patience_ctr}/{args.patience}]'

        torch.save({
            'epoch': epoch,
            'model_state_dict': model.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'scheduler_state_dict': scheduler.state_dict(),
            'scaler_state_dict': scaler.state_dict() if use_amp else None,
            'best_val_cer': best_val_cer,
            'patience_ctr': patience_ctr,
            'history': history,
        }, latest_path)

        with open(csv_path, 'w', newline='', encoding='utf-8') as cf:
            writer = csv.DictWriter(cf, fieldnames=list(row.keys()))
            writer.writeheader()
            writer.writerows(history)

        _log(
            f"Epoch {epoch:02d}/{args.epochs:02d} ({ep_sec:.1f}s) | LR={cur_lr:.2e} | "
            f"TrainLoss={row['train_loss']:.4f} | ValLoss={row['val_loss']:.4f} | "
            f"ValCER={row['val_cer']*100:.2f}% | ValWER={row['val_wer']*100:.2f}%{marker}"
        )

        if patience_ctr >= args.patience:
            early_stopped = True
            _log(f"Early stopping triggered at epoch {epoch}.")
            break

    summary = {
        'completed': True,
        'early_stopped': early_stopped,
        'epochs_executed': len(history),
        'best_val_cer': best_val_cer,
        'best_checkpoint': best_path,
        'best_checkpoint_sha256': sha256_file(best_path) if os.path.isfile(best_path) else None,
        'latest_checkpoint': latest_path,
        'history_csv': csv_path,
    }
    with open(os.path.join(rep_out_dir, 'training_summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Train/fine-tune M1 TamilCRNN safely on Kaggle GPU.')
    parser.add_argument('--dataset-dir', default=None)
    parser.add_argument('--output-dir', default='/kaggle/working/m1_experiments')
    parser.add_argument(
        '--init-checkpoint',
        default=os.path.join(ROOT_DIR, 'checkpoints', 'crnn', 'best_model_finetuned_inference_only.pt'),
    )
    parser.add_argument('--vocab-path', default=os.path.join(ROOT_DIR, 'reports', 'tamil_ctc_char_vocab.json'))
    parser.add_argument('--epochs', type=int, default=30)
    parser.add_argument('--batch-size', type=int, default=32)
    parser.add_argument('--lr', type=float, default=1e-4)
    parser.add_argument('--weight-decay', type=float, default=1e-4)
    parser.add_argument('--grad-clip', type=float, default=5.0)
    parser.add_argument('--patience', type=int, default=5)
    parser.add_argument('--num-workers', type=int, default=2)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--amp', action='store_true')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--force-cpu', action='store_true')
    parser.add_argument('--max-train-samples', type=int, default=None)
    parser.add_argument('--max-val-samples', type=int, default=None)
    return parser.parse_args()


if __name__ == '__main__':
    raise SystemExit(run_training(parse_args()))
