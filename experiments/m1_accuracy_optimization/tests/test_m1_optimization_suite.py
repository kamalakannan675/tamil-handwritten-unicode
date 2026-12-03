"""Unit tests for M1 optimization tooling (beam search, benchmark manifest, dry-run config)."""

import hashlib
import json
import sys
import unittest
from pathlib import Path

import torch

REPO_ROOT = Path(__file__).resolve().parents[3]
EXP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(EXP_ROOT / "src"))

from src.data.vocab import TamilCTCCharacterVocabulary
from src.inference.ctc_decoder import ctc_greedy_decode
from ctc_beam_search import ctc_prefix_beam_search


class TestM1OptimizationSuite(unittest.TestCase):
    def test_beam_search_matches_sharp_logits(self):
        vocab = TamilCTCCharacterVocabulary(str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"))
        T, B, C = 8, 1, len(vocab)
        logits = torch.full((T, B, C), -10.0)
        # Emit token id 15 ('க') twice separated by blank (0)
        seq = [15, 15, 0, 15, 0, 0, 0, 0]
        for t, tok in enumerate(seq):
            logits[t, 0, tok] = 10.0

        greedy = ctc_greedy_decode(logits, vocab, blank_idx=0)
        beam3 = ctc_prefix_beam_search(logits, vocab, beam_width=3, apply_virama_repair=False)
        beam5 = ctc_prefix_beam_search(logits, vocab, beam_width=5, apply_virama_repair=False)
        self.assertEqual(greedy, ["கக"])
        self.assertEqual(beam3, ["கக"])
        self.assertEqual(beam5, ["கக"])

    def test_benchmark_manifest_hashes(self):
        manifest = json.loads((EXP_ROOT / "full_page_benchmark" / "benchmark_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["samples"]), 6)
        for s in manifest["samples"]:
            img_p = REPO_ROOT / s["image_path"]
            self.assertTrue(img_p.exists(), f"Missing benchmark image: {img_p}")
            sha = hashlib.sha256(img_p.read_bytes()).hexdigest().upper()
            self.assertEqual(sha, s["sha256"])
            self.assertGreater(len(s["ground_truth_lines"]), 0)

    def test_production_m1_checkpoint_immutable(self):
        ckpt_p = REPO_ROOT / "checkpoints" / "crnn" / "best_model.pt"
        sha = hashlib.sha256(ckpt_p.read_bytes()).hexdigest().upper()
        self.assertEqual(sha, "CB7147047C86CDB256A927B9DAC76B8DAD91AD12751B2F76A4366DD3877C8EEB")


if __name__ == "__main__":
    unittest.main()
