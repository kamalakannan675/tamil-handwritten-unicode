"""
test_word_refusion.py - Unit and Integration Tests for Experimental Word Re-Fusion Prototype.
"""

import os
import sys
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import unittest
from PIL import Image, ImageDraw

from src.ocr.full_page_ocr import (
    TamilFullPageOCR,
    INDEPENDENT_SHORT_WORDS,
    is_word_refusion_enabled
)

class TestWordRefusionPrototype(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vocab_path = "reports/tamil_ctc_char_vocab.json"
        if not os.path.exists(cls.vocab_path):
            raise unittest.SkipTest(f"Vocab file {cls.vocab_path} missing.")
        cls.ocr = TamilFullPageOCR(vocab_path=cls.vocab_path, device="cpu")

    def test_feature_flag_resolution(self):
        """Verify is_word_refusion_enabled follows strict opt-in rules and defaults to False."""
        # Explicit arguments take precedence
        self.assertTrue(is_word_refusion_enabled(True))
        self.assertFalse(is_word_refusion_enabled(False))

        # When explicit argument is None, consult environment variable
        with patch.dict(os.environ, {}, clear=True):
            # Missing env var -> default False
            self.assertFalse(is_word_refusion_enabled())
            self.assertFalse(is_word_refusion_enabled(None))

        with patch.dict(os.environ, {'ENABLE_WORD_REFUSION': ''}):
            self.assertFalse(is_word_refusion_enabled())

        with patch.dict(os.environ, {'ENABLE_WORD_REFUSION': '   '}):
            self.assertFalse(is_word_refusion_enabled())

        with patch.dict(os.environ, {'ENABLE_WORD_REFUSION': 'false'}):
            self.assertFalse(is_word_refusion_enabled())

        with patch.dict(os.environ, {'ENABLE_WORD_REFUSION': '0'}):
            self.assertFalse(is_word_refusion_enabled())

        with patch.dict(os.environ, {'ENABLE_WORD_REFUSION': 'disabled'}):
            self.assertFalse(is_word_refusion_enabled())

        with patch.dict(os.environ, {'ENABLE_WORD_REFUSION': 'random_string'}):
            self.assertFalse(is_word_refusion_enabled())

        # Valid truthy values
        for truthy in ['true', 'True', 'TRUE', '1', 'yes', 'Yes', 'YES']:
            with patch.dict(os.environ, {'ENABLE_WORD_REFUSION': truthy}):
                self.assertTrue(is_word_refusion_enabled())

    def test_independent_short_words_safeguard(self):
        """Verify legitimate independent words (e.g. 'நீ', 'தான்') are protected from fusion."""
        self.assertIn('நீ', INDEPENDENT_SHORT_WORDS)
        self.assertIn('தான்', INDEPENDENT_SHORT_WORDS)
        self.assertIn('தீ', INDEPENDENT_SHORT_WORDS)
        self.assertIn('வா', INDEPENDENT_SHORT_WORDS)
        self.assertIn('போ', INDEPENDENT_SHORT_WORDS)
        # Bare consonants must NOT be in the independent words whitelist
        self.assertNotIn('ப', INDEPENDENT_SHORT_WORDS)
        self.assertNotIn('க', INDEPENDENT_SHORT_WORDS)
        self.assertNotIn('த', INDEPENDENT_SHORT_WORDS)

    def test_refuse_adjacent_word_segments_safeguard_logic(self):
        """Verify refuse_adjacent_word_segments skips pairs where both are independent words."""
        page_img = Image.new('RGB', (300, 100), color=(255, 255, 255))
        line_bbox = [0, 0, 300, 50]
        # Two words: 'நீ' at [10, 10, 30, 40], 'தான்' at [45, 10, 60, 40]. Gap = 5px.
        base_words = [
            {'word_idx': 0, 'bbox': [10, 10, 30, 40], 'text': 'நீ', 'crop': page_img.crop((10, 10, 40, 50))},
            {'word_idx': 1, 'bbox': [45, 10, 60, 40], 'text': 'தான்', 'crop': page_img.crop((45, 10, 105, 50))}
        ]
        new_words, fusion_events = self.ocr.refuse_adjacent_word_segments(page_img, line_bbox, base_words)
        # Both words must remain independent
        self.assertEqual(len(new_words), 2)
        self.assertEqual(new_words[0]['text'], 'நீ')
        self.assertEqual(new_words[1]['text'], 'தான்')
        self.assertEqual(len(fusion_events), 0)

    def test_refusion_large_gap_not_evaluated(self):
        """Verify adjacent words separated by normal gaps (> 0.15 * line_h) are never evaluated."""
        page_img = Image.new('RGB', (400, 100), color=(255, 255, 255))
        line_bbox = [0, 0, 400, 50]
        # Gap = 80 - 40 = 40px (0.80 * line_h)
        base_words = [
            {'word_idx': 0, 'bbox': [10, 10, 30, 40], 'text': 'உலகம்', 'crop': page_img.crop((10, 10, 40, 50))},
            {'word_idx': 1, 'bbox': [80, 10, 60, 40], 'text': 'என்பது', 'crop': page_img.crop((80, 10, 140, 50))}
        ]
        new_words, fusion_events = self.ocr.refuse_adjacent_word_segments(page_img, line_bbox, base_words)
        self.assertEqual(len(new_words), 2)
        self.assertEqual(len(fusion_events), 0)

    def test_refusion_defensive_exception_handling(self):
        """Verify exceptions during union crop inference fallback safely to baseline words."""
        page_img = Image.new('RGB', (300, 100), color=(255, 255, 255))
        line_bbox = [0, 0, 300, 50]
        # Two words that would trigger fusion: 'ப' (bare consonant) and 'யணம்'
        base_words = [
            {'word_idx': 0, 'bbox': [10, 10, 20, 40], 'text': 'ப', 'crop': page_img.crop((10, 10, 30, 50))},
            {'word_idx': 1, 'bbox': [33, 10, 60, 40], 'text': 'யணம்', 'crop': page_img.crop((33, 10, 93, 50))}
        ]

        with patch.object(self.ocr, 'recognize_word_crop', side_effect=RuntimeError("Simulated CUDA/Memory Error")):
            new_words, fusion_events = self.ocr.refuse_adjacent_word_segments(page_img, line_bbox, base_words)

        # Baseline words must be preserved despite exception
        self.assertEqual(len(new_words), 2)
        self.assertEqual(new_words[0]['text'], 'ப')
        self.assertEqual(new_words[1]['text'], 'யணம்')
        # Fusion event recorded with exception details
        self.assertEqual(len(fusion_events), 1)
        self.assertFalse(fusion_events[0]['accepted'])
        self.assertIn("Exception during union crop inference: RuntimeError", fusion_events[0]['reason'])

    def test_refusion_flag_disabled_preserves_baseline(self):
        """Verify enable_word_refusion=False bypasses re-fusion entirely."""
        test_img = Image.new('L', (400, 200), color=240)
        draw = ImageDraw.Draw(test_img)
        draw.rectangle([30, 20, 100, 50], fill=20)
        draw.rectangle([140, 20, 220, 50], fill=20)

        res_baseline = self.ocr.process_document(test_img, enable_word_refusion=False)
        self.assertIn('full_text', res_baseline)
        self.assertIn('lines', res_baseline)
        for line in res_baseline['lines']:
            self.assertNotIn('fusion_events', line)

    def test_process_document_default_disabled(self):
        """Verify process_document defaults to disabled when no flag and no env var provided."""
        test_img = Image.new('L', (400, 200), color=240)
        draw = ImageDraw.Draw(test_img)
        draw.rectangle([30, 20, 100, 50], fill=20)
        draw.rectangle([140, 20, 220, 50], fill=20)

        with patch.dict(os.environ, {}, clear=True):
            res_default = self.ocr.process_document(test_img)
            for line in res_default['lines']:
                self.assertNotIn('fusion_events', line)

    def test_incident_image_refusion_evaluation(self):
        """Verify re-fusion corrects 'ப யணம்' to 'பயணம்' and 'நீ ரடை' to 'நீரேடை' on the incident image."""
        incident_path = r"C:\Users\VS\.gemini\antigravity\brain\7bbb0c6e-6666-4556-9311-dd1d71efba7c\.user_uploaded\media_1792847294856_3135e84c.jpg"
        if not os.path.exists(incident_path):
            self.skipTest(f"Incident image not found: {incident_path}")

        res = self.ocr.process_document(incident_path, enable_word_refusion=True)
        full_text = res['full_text']
        lines = full_text.split('\n')

        # Line 0 should contain 'நீரேடை' instead of 'நீ ரடை'
        self.assertIn('நீரேடை', lines[0])
        self.assertNotIn('நீ ரடை', lines[0])

        # Line 4 should contain 'பயணம்' instead of 'ப யணம்'
        self.assertIn('பயணம்', lines[4])
        self.assertNotIn('ப யணம்', lines[4])

        # Line 3 should preserve 'தான்' without fusing into 'ந்தான்'
        self.assertIn('தான்', lines[3])

    def test_d4c_unpadded_gap_non_startswith_and_punctuation_preserved(self):
        """Verify D4c uses unpadded spans, allows non-startswith recovery (வ+ழைப்பாளி. -> உழைப்பாளி.), and preserves outer punct."""
        page_img = Image.new('RGB', (400, 120), color=(255, 255, 255))
        line_bbox = [0, 10, 400, 80]  # max_u_px = min(34, max(24, 24)) = 24
        base_words = [
            {
                'word_idx': 0,
                'bbox': [12, 10, 46, 80],         # padded right edge = 58
                'unpadded_span': [20, 50],
                'text': '"வ',
                'confidence': 0.90,
            },
            {
                'word_idx': 1,
                'bbox': [63, 10, 156, 80],        # padded gap = 5, unpadded gap = 71-50 = 21 <= 24
                'unpadded_span': [71, 211],
                'text': 'ழைப்பாளி.',
                'confidence': 0.99,
            },
        ]
        mock_det = {
            'text': 'உழைப்பாளி',
            'confidence': {'min_char_prob': 0.99, 'mean_char_prob': 0.995},
            'uncertain': False,
            'anomalies': [],
        }
        with patch.object(self.ocr, 'recognize_word_crop_detailed', return_value=mock_det):
            new_words, events = self.ocr.refuse_adjacent_word_segments(page_img, line_bbox, base_words)

        self.assertEqual(len(new_words), 1)
        self.assertEqual(new_words[0]['text'], '"உழைப்பாளி.')
        self.assertTrue(events[0]['accepted'])
        self.assertEqual(events[0]['gap_px'], 21)

    def test_d4c_right_side_low_confidence_and_empty_suffix_recovery(self):
        """Verify right-side narrow/low-confidence and empty non-punctuation suffix pairs trigger cleanly."""
        page_img = Image.new('RGB', (500, 120), color=(255, 255, 255))
        line_bbox = [0, 10, 500, 80]

        # Case 1: Left word wide high-conf, right word narrow & low-confidence (< 0.65)
        low_conf_pair = [
            {'word_idx': 0, 'bbox': [12, 10, 140, 80], 'unpadded_span': [20, 144], 'text': 'பசுமை', 'confidence': 0.99},
            {'word_idx': 1, 'bbox': [156, 10, 76, 80], 'unpadded_span': [164, 224], 'text': 'யாக', 'confidence': 0.45},
        ]
        det1 = {'text': 'பசுமையாக', 'confidence': {'min_char_prob': 0.98, 'mean_char_prob': 0.99}, 'uncertain': False, 'anomalies': []}
        with patch.object(self.ocr, 'recognize_word_crop_detailed', return_value=det1):
            nw1, ev1 = self.ocr.refuse_adjacent_word_segments(page_img, line_bbox, low_conf_pair)
        self.assertEqual([w['text'] for w in nw1], ['பசுமையாக'])
        self.assertTrue(ev1[0]['accepted'])

        # Case 2: Split suffix dropped by CTC as '' (not standalone_punct) recovered at high confidence
        empty_suffix_pair = [
            {'word_idx': 0, 'bbox': [12, 10, 260, 80], 'unpadded_span': [20, 264], 'text': 'தந்ததில்லை', 'confidence': 0.99},
            {'word_idx': 1, 'bbox': [279, 10, 72, 80], 'unpadded_span': [287, 343], 'text': '', 'confidence': 0.0},
        ]
        det2 = {'text': 'தந்ததில்லையே', 'confidence': {'min_char_prob': 0.99, 'mean_char_prob': 0.995}, 'uncertain': False, 'anomalies': []}
        with patch.object(self.ocr, 'recognize_word_crop_detailed', return_value=det2):
            nw2, ev2 = self.ocr.refuse_adjacent_word_segments(page_img, line_bbox, empty_suffix_pair)
        self.assertEqual([w['text'] for w in nw2], ['தந்ததில்லையே'])
        self.assertTrue(ev2[0]['accepted'])

    def test_d4c_prevents_false_merges_and_standalone_punct_fusion(self):
        """Verify D4c rejects false merges (full confident words, standalone punct, unpadded > limit)."""
        page_img = Image.new('RGB', (600, 120), color=(255, 255, 255))
        line_bbox = [0, 10, 600, 80]  # max_u_px = 24, 0.43 * 80 = 34.4

        # Standalone '-' must never enter refusion
        hyphen_pair = [
            {'word_idx': 0, 'bbox': [12, 10, 24, 80], 'unpadded_span': [20, 28], 'text': '-', 'standalone_punct': '-', 'confidence': 1.0},
            {'word_idx': 1, 'bbox': [40, 10, 200, 80], 'unpadded_span': [48, 232], 'text': 'கமலகண்ணன்', 'confidence': 0.90},
        ]
        nw_h, ev_h = self.ocr.refuse_adjacent_word_segments(page_img, line_bbox, hyphen_pair)
        self.assertEqual(len(nw_h), 2)
        self.assertEqual(len(ev_h), 0)

        # Virama-ending full word + full confident word at 29px (> 24 max_u_px, gap>24) must NOT merge
        virama_pair = [
            {'word_idx': 0, 'bbox': [12, 10, 180, 80], 'unpadded_span': [20, 184], 'text': 'சொல்லத்', 'confidence': 0.60},
            {'word_idx': 1, 'bbox': [205, 10, 180, 80], 'unpadded_span': [213, 377], 'text': 'தோனுதே', 'confidence': 0.90},
        ]
        nw_v, ev_v = self.ocr.refuse_adjacent_word_segments(page_img, line_bbox, virama_pair)
        self.assertEqual(len(nw_v), 2)
        self.assertEqual(len(ev_v), 0)

        # High-confidence short word + wide word must not trigger false merge
        short_wide = [
            {'word_idx': 0, 'bbox': [12, 10, 70, 80], 'unpadded_span': [20, 74], 'text': 'நீ', 'confidence': 0.99},
            {'word_idx': 1, 'bbox': [90, 10, 160, 80], 'unpadded_span': [98, 242], 'text': 'பிம்பம்', 'confidence': 0.96},
        ]
        nw_sw, ev_sw = self.ocr.refuse_adjacent_word_segments(page_img, line_bbox, short_wide)
        self.assertEqual(len(nw_sw), 2)
        self.assertEqual(len(ev_sw), 0)

    def test_short_word_safety_audit_sizu_migu_naan_idhu(self):
        """Verify audited short words (சிறு, மிகு, நான், இது) are handled safely at realistic gaps and confidences without being added blindly to INDEPENDENT_SHORT_WORDS."""
        page_img = Image.new('RGB', (500, 120), color=(255, 255, 255))
        line_bbox = [0, 10, 500, 80]
        # Normal multi-glyph independent words (>= 0.45*line_h width, high confidence >= 0.90)
        # separated by realistic 26-38px gaps are never falsely fused with neighbor words
        for w_left, w_right, gap in [
            ('நான்', 'உன்னை', 30),
            ('இது', 'நல்லது', 28),
            ('சிறு', 'துளி', 26),
            ('மிகு', 'பலம்', 28),
        ]:
            base_words = [
                {'word_idx': 0, 'bbox': [12, 10, 110, 80], 'unpadded_span': [20, 114], 'text': w_left, 'confidence': 0.97},
                {'word_idx': 1, 'bbox': [114 + gap - 8, 10, 120, 80], 'unpadded_span': [114 + gap, 226 + gap], 'text': w_right, 'confidence': 0.96},
            ]
            nw, ev = self.ocr.refuse_adjacent_word_segments(page_img, line_bbox, base_words)
            self.assertEqual([w['text'] for w in nw], [w_left, w_right])
            self.assertEqual(len(ev), 0)


if __name__ == '__main__':
    unittest.main()
