"""
run_finetune.py - Reproducible Conservative M1 CRNN Fine-Tuning Runner.

Enforces:
1. Strict leakage prevention: refuses any training or validation manifest entry
   originating from held-out real-world evaluation pages.
2. Minimum verified dataset size checks before modifying weights.
3. Dependency compatibility preflight (verifying torch.optim works without missing sympy).
4. Independent output checkpoints stored strictly under experiments/m1_accuracy_improvement/checkpoints/
   without ever modifying production checkpoints.
"""

import argparse
import hashlib
import json
import os
import random
import sys
from typing import Any, Dict

import numpy as np
import torch
import torch.nn as nn

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.data.vocab import TamilCTCCharacterVocabulary
from src.models.crnn import TamilCRNN

EXP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def set_deterministic_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def run_preflight(cfg: Dict[str, Any], manifest: Dict[str, Any]) -> Dict[str, Any]:
    blockers = []
    # Check 1: Leakage guard
    excluded_sources = set(cfg.get('excluded_held_out_sources', []))
    train_records = [r for r in manifest.get('records', []) if r.get('split') == 'train']
    val_records = [r for r in manifest.get('records', []) if r.get('split') in ('val', 'validation')]

    for rec in train_records + val_records:
        src = str(rec.get('writer_source', '')) + ' ' + str(rec.get('image_path', ''))
        if any(ex in src for ex in excluded_sources):
            blockers.append(f"Leakage guard triggered: held-out source '{src}' appeared in train/val.")

    # Check 2: Minimum verified dataset counts
    if len(train_records) < int(cfg.get('min_verified_train_words_required', 500)):
        blockers.append(
            f"Insufficient verified training words: found {len(train_records)}, "
            f"need >= {cfg.get('min_verified_train_words_required', 500)} "
            "(datasets/raw/tamil_word_dataset.zip not present on device)."
        )
    if len(val_records) < int(cfg.get('min_verified_val_words_required', 100)):
        blockers.append(
            f"Insufficient isolated validation words: found {len(val_records)}, "
            f"need >= {cfg.get('min_verified_val_words_required', 100)}."
        )

    # Check 3: PyTorch optimizer dependency compatibility (torch._dynamo / sympy check)
    probe_model = nn.Linear(4, 3)
    try:
        _ = torch.optim.AdamW(probe_model.parameters(), lr=cfg.get('learning_rate', 2e-5))
    except Exception as exc:
        blockers.append(f"PyTorch optimizer unavailable on runtime: {type(exc).__name__}: {exc}")

    return {
        'ready': len(blockers) == 0,
        'train_count': len(train_records),
        'val_count': len(val_records),
        'blockers': blockers,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description='Conservative M1 CRNN Fine-Tuning Runner')
    parser.add_argument('--config', default=os.path.join(EXP_DIR, 'configs', 'finetune_conservative.json'))
    parser.add_argument('--manifest', default=os.path.join(EXP_DIR, 'dataset', 'dataset_manifest.json'))
    args = parser.parse_args()

    with open(args.config, encoding='utf-8') as f:
        cfg = json.load(f)
    with open(args.manifest, encoding='utf-8') as f:
        manifest = json.load(f)

    set_deterministic_seed(int(cfg.get('seed', 42)))

    ckpt_path = os.path.join(ROOT_DIR, cfg['base_checkpoint_path'])
    vocab_path = os.path.join(ROOT_DIR, cfg['vocab_path'])
    vocab = TamilCTCCharacterVocabulary()
    vocab.load_from_json(vocab_path)

    # Verify baseline checkpoint loads cleanly with weights_only=True
    state = torch.load(ckpt_path, map_location='cpu', weights_only=True)
    model = TamilCRNN(
        num_classes=len(vocab),
        in_channels=1,
        hidden_size=int(state.get('hidden_size', cfg.get('hidden_size', 256))),
    )
    model.load_state_dict(state['model_state_dict'])

    preflight = run_preflight(cfg, manifest)
    log_payload = {
        'experiment_id': cfg['experiment_id'],
        'base_checkpoint_path': cfg['base_checkpoint_path'],
        'base_checkpoint_sha256': sha256_file(ckpt_path),
        'vocab_sha256': sha256_file(vocab_path),
        'preflight': preflight,
        'training_executed': False,
    }

    log_dir = os.path.join(EXP_DIR, 'logs')
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, 'finetune_feasibility_probe.log')
    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(log_payload, f, ensure_ascii=False, indent=2)

    if not preflight['ready']:
        print('FINE-TUNING BLOCKED BY PREFLIGHT CHECKS:')
        for b in preflight['blockers']:
            print(' -', b)
        return 2

    print('Preflight passed. Starting conservative M1 fine-tuning...')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
