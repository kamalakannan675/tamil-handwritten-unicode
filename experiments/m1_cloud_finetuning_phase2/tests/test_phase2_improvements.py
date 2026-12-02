"""Phase 2 Unit Tests: Enhanced Segmentation Opt-In, DataLoader Cleanup & NFC Consistency."""

import io
import os
import sys
import unittest
import unicodedata
import zipfile
from unittest.mock import patch

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from src.data.dataset import TamilWordDataset
from src.ocr.full_page_ocr import is_enhanced_segmentation_enabled
from src.ocr.page_segmentation import (
    PageSegmenter,
    filter_spurious_line_bounds,
    filter_thick_horizontal_rules,
    segment_words_in_line,
)


class TestPhase2EnhancedSegmentation(unittest.TestCase):
    def test_feature_flag_defaults_false_and_respects_env(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(is_enhanced_segmentation_enabled())
            self.assertTrue(is_enhanced_segmentation_enabled(True))
        with patch.dict(os.environ, {"ENABLE_ENHANCED_SEGMENTATION": "true"}):
            self.assertTrue(is_enhanced_segmentation_enabled())
        with patch.dict(os.environ, {"ENABLE_ENHANCED_SEGMENTATION": "0"}):
            self.assertFalse(is_enhanced_segmentation_enabled())

    def test_thick_horizontal_rule_filter_removes_3px_rule_only(self):
        binary = np.zeros((120, 400), dtype=np.uint8)
        # 3px continuous horizontal ruling bar across 75% of width
        binary[15:18, 20:320] = 1
        # Real handwriting stroke block lower down
        binary[50:90, 40:120] = 1
        cleaned = filter_thick_horizontal_rules(binary, min_run_ratio=0.45, max_thickness=5)
        self.assertEqual(int(np.sum(cleaned[15:18, 20:320])), 0)
        self.assertEqual(int(np.sum(cleaned[50:90, 40:120])), int(np.sum(binary[50:90, 40:120])))

    def test_spurious_line_filter_drops_edge_hairline_preserves_short_text(self):
        binary = np.zeros((400, 600), dtype=np.uint8)
        # Regular lines (~80px tall)
        binary[80:160, 50:400] = 1
        binary[180:260, 50:400] = 1
        # Genuine short text line in interior (not spanning half page)
        binary[275:289, 100:180] = 1
        # Extreme bottom border hairline spanning > 50% width cleanly sparse
        binary[393, 20:520:4] = 1
        binary[391, 20] = 1

        bounds = [(80, 160), (180, 260), (275, 289), (390, 398)]
        kept = filter_spurious_line_bounds(binary, bounds)
        self.assertIn((275, 289), kept)
        self.assertNotIn((390, 398), kept)

    def test_tall_line_adaptive_gap_merges_wide_headline_letters(self):
        # 160px tall headline handwriting with a 42px intra-word gap (< 0.30*160=48px)
        line_bin = np.zeros((160, 500), dtype=np.uint8)
        line_bin[20:140, 20:120] = 1
        line_bin[20:140, 162:320] = 1
        boxes_base = segment_words_in_line(line_bin, line_h=160, gap_ratio=0.18, adaptive_tall_boost=False)
        boxes_enh = segment_words_in_line(line_bin, line_h=160, gap_ratio=0.25, adaptive_tall_boost=True)
        self.assertEqual(len(boxes_base), 2)
        self.assertEqual(len(boxes_enh), 1)


class TestPhase2DatasetNFCAndHandles(unittest.TestCase):
    def test_dataset_normalizes_non_nfc_labels_and_closes_cleanly(self):
        import tempfile
        decomposed = "கே\u0bbeடை"  # non-NFC two-part Tamil vowel (U+0BC7 + U+0BBE)
        with tempfile.TemporaryDirectory() as tmpdir:
            zip_path = os.path.join(tmpdir, "sample_word_ds.zip")
            with zipfile.ZipFile(zip_path, "w") as ozf:
                ozf.writestr("vocab.txt", (decomposed + "\n").encode("utf-8"))
                ozf.writestr("train.txt", b"train/w1.png,0\n")
                nested_buf = io.BytesIO()
                with zipfile.ZipFile(nested_buf, "w") as nzf:
                    img = Image.new("L", (40, 20), color=255)
                    img_bytes = io.BytesIO()
                    img.save(img_bytes, format="PNG")
                    nzf.writestr("w1.png", img_bytes.getvalue())
                ozf.writestr("train.zip", nested_buf.getvalue())

            # Test NFC helper + context manager cleanup
            ds = TamilWordDataset(
                zip_path=zip_path,
                split="train",
                target_height=32,
                max_width=64,
                normalize_unicode=True,
                cache_dir=os.path.join(tmpdir, "cache"),
            )
            self.assertEqual(ds.word_lexicon[0], decomposed)
            self.assertEqual(len(ds), 1)
            item = ds[0]
            self.assertEqual(item["image"].shape[1], 32)
            self.assertEqual(item["text"], unicodedata.normalize("NFC", decomposed))
            ds.close()
            self.assertIsNone(ds._main_zip)


if __name__ == "__main__":
    unittest.main()
