"""
export_checkpoint.py - Package Clean Inference-Only Experimental M1 Bundle for Review.

Strips optimizer/scaler training state into an inference-only `.pt` file, copies the
locked 73-class vocabulary, writes model/training config & software version metadata,
generates SHA256SUMS.txt, and provides LOAD_INSTRUCTIONS.md.
Never copies automatically into production `checkpoints/crnn/`.
"""

import argparse
import json
import os
import platform
import shutil
import sys
import torch

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(THIS_DIR, '..', '..'))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from dataset_utils import sha256_file
from src.data.vocab import TamilCTCCharacterVocabulary
from src.models.crnn import TamilCRNN


def export_bundle(
    checkpoint_path: str,
    vocab_path: str,
    output_dir: str,
    training_config_path: str = None,
) -> str:
    if not os.path.isfile(checkpoint_path):
        raise FileNotFoundError(f"Experimental checkpoint not found: {checkpoint_path}")

    prod_ckpt_dir = os.path.abspath(os.path.join(ROOT_DIR, 'checkpoints', 'crnn'))
    export_dir = os.path.abspath(os.path.join(output_dir, 'export'))
    if os.path.abspath(export_dir).startswith(prod_ckpt_dir):
        raise ValueError("Export target must NEVER reside inside production checkpoints/crnn/!")
    os.makedirs(export_dir, exist_ok=True)

    # Load safely and validate instantiation against locked 73-class vocab
    vocab = TamilCTCCharacterVocabulary()
    vocab.load_from_json(vocab_path)
    state = torch.load(checkpoint_path, map_location='cpu', weights_only=True)
    hidden_size = int(state.get('hidden_size', 256))
    num_classes = int(state.get('num_classes', len(vocab)))
    assert num_classes == len(vocab) == 73, f"Unexpected num_classes={num_classes}"

    model = TamilCRNN(num_classes=num_classes, in_channels=1, hidden_size=hidden_size)
    model.load_state_dict(state['model_state_dict'])
    model.eval()
    with torch.inference_mode():
        dummy_out = model(torch.zeros(1, 1, 64, 128))
        assert dummy_out.shape == (32, 1, 73), f"Unexpected output shape {dummy_out.shape}"

    vocab_dst = os.path.join(export_dir, 'tamil_ctc_char_vocab.json')
    shutil.copy2(vocab_path, vocab_dst)
    vocab_hash = sha256_file(vocab_dst)

    inf_ckpt_path = os.path.join(export_dir, 'm1_candidate_inference_only.pt')
    torch.save({
        'model_state_dict': state['model_state_dict'],
        'num_classes': num_classes,
        'hidden_size': hidden_size,
        'vocab_size': len(vocab),
        'epoch': state.get('epoch'),
        'val_metrics': state.get('val_metrics'),
        'vocab_sha256': vocab_hash,
        'source_checkpoint_sha256': sha256_file(checkpoint_path),
    }, inf_ckpt_path)

    model_cfg = {
        'architecture': 'TamilCRNN',
        'in_channels': 1,
        'input_height': 64,
        'max_width': 512,
        'hidden_size': hidden_size,
        'num_classes': num_classes,
        'blank_id': 0,
        'vocab_sha256': vocab_hash,
    }
    with open(os.path.join(export_dir, 'model_config.json'), 'w', encoding='utf-8') as f:
        json.dump(model_cfg, f, indent=2)

    if training_config_path and os.path.isfile(training_config_path):
        shutil.copy2(training_config_path, os.path.join(export_dir, 'training_config.json'))

    sw_info = {
        'python': sys.version.split()[0],
        'platform': platform.platform(),
        'torch': torch.__version__,
    }
    with open(os.path.join(export_dir, 'software_versions.json'), 'w', encoding='utf-8') as f:
        json.dump(sw_info, f, indent=2)

    instructions = [
        "# Loading & Safe Testing Instructions for Experimental M1 Bundle",
        "",
        "Do NOT overwrite `checkpoints/crnn/best_model_finetuned_inference_only.pt` directly until",
        "the candidate beats production across validation, Kaggle test, and all 4 held-out real-world pages.",
        "",
        "## Test Temporarily via Environment Override:",
        "```bash",
        "export M1_CHECKPOINT_PATH=/path/to/export/m1_candidate_inference_only.pt",
        "bash android_server.sh restart",
        "```",
        "",
        "## Verify Weights Safely:",
        "```python",
        "import torch",
        "from src.models.crnn import TamilCRNN",
        "ckpt = torch.load('m1_candidate_inference_only.pt', map_location='cpu', weights_only=True)",
        "model = TamilCRNN(num_classes=ckpt['num_classes'], in_channels=1, hidden_size=ckpt['hidden_size'])",
        "model.load_state_dict(ckpt['model_state_dict'])",
        "```",
    ]
    with open(os.path.join(export_dir, 'LOAD_INSTRUCTIONS.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(instructions) + '\n')

    # Write SHA256SUMS.txt
    sums = []
    for fname in sorted(os.listdir(export_dir)):
        fp = os.path.join(export_dir, fname)
        if os.path.isfile(fp) and fname != 'SHA256SUMS.txt':
            sums.append(f"{sha256_file(fp)}  {fname}")
    with open(os.path.join(export_dir, 'SHA256SUMS.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(sums) + '\n')

    print(f"Export bundle ready at: {export_dir}")
    return export_dir


def main() -> int:
    parser = argparse.ArgumentParser(description='Export clean inference-only M1 experimental bundle.')
    parser.add_argument('--checkpoint', default='/kaggle/working/m1_experiments/checkpoints/best_model.pt')
    parser.add_argument('--vocab-path', default=os.path.join(ROOT_DIR, 'reports', 'tamil_ctc_char_vocab.json'))
    parser.add_argument('--output-dir', default='/kaggle/working/m1_experiments')
    parser.add_argument('--training-config', default='/kaggle/working/m1_experiments/config/training_config.json')
    args = parser.parse_args()

    export_bundle(args.checkpoint, args.vocab_path, args.output_dir, args.training_config)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
