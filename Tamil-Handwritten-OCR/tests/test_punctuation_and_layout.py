"""
test_punctuation_and_layout.py - Regression tests for two-stage Tamil punctuation,
full-page line/word/paragraph segmentation, and DOCX/PDF formatting/rendering.
"""

import io
import os
import sys
import unittest
import unicodedata
import zipfile

import docx
import numpy as np
import pypdfium2 as pdfium

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app.main import _decode_and_prepare_image_with_meta
from app.unicode_converter import (
    export_to_docx,
    export_to_pdf,
    export_to_txt,
    reorder_tamil_visual_to_logical,
)
from src.ocr.full_page_ocr import TamilFullPageOCR
from src.ocr.page_segmentation import PageSegmenter, segment_lines, segment_words_in_line
from src.ocr.punctuation import analyze_word_crop_punctuation, restore_tamil_punctuation
from PIL import Image


class TestStageAHandwrittenPunctuation(unittest.TestCase):
    def test_colon_detection_and_stem_trimming(self):
        # Word stem [10..70], clean gap, stacked colon dots at x=78..83
        mask = np.zeros((70, 92), dtype=np.uint8)
        mask[15:58, 10:70] = 1
        mask[22:28, 78:83] = 1
        mask[42:48, 78:83] = 1
        info = analyze_word_crop_punctuation(mask, line_h=70)
        self.assertEqual(info['trailing_punct'], ':')
        self.assertLess(info['stem_x2'], 78)
        self.assertEqual(info['detected_marks'][0]['type'], 'COLON')

    def test_ellipsis_detection_and_stem_trimming(self):
        mask = np.zeros((70, 115), dtype=np.uint8)
        mask[15:58, 10:72] = 1
        for x in (80, 92, 104):
            mask[46:51, x:x + 5] = 1
        info = analyze_word_crop_punctuation(mask, line_h=70)
        self.assertEqual(info['trailing_punct'], '...')
        self.assertLess(info['stem_x2'], 80)

    def test_period_and_comma_vs_pulli_safety(self):
        # Trailing baseline dot -> FULL_STOP
        dot_mask = np.zeros((70, 90), dtype=np.uint8)
        dot_mask[15:58, 8:68] = 1
        dot_mask[48:53, 76:81] = 1
        dot_info = analyze_word_crop_punctuation(dot_mask, line_h=70)
        self.assertEqual(dot_info['trailing_punct'], '.')

        # Trailing baseline tall comma -> COMMA
        comma_mask = np.zeros((70, 90), dtype=np.uint8)
        comma_mask[15:58, 8:68] = 1
        comma_mask[44:60, 76:81] = 1  # h=16 >= 1.45*w (w=5)
        comma_info = analyze_word_crop_punctuation(comma_mask, line_h=70)
        self.assertEqual(comma_info['trailing_punct'], ',')

        # Negative control: Tamil pulli above consonant at right edge must NOT trigger '.' or '"'
        pulli_mask = np.zeros((70, 80), dtype=np.uint8)
        pulli_mask[24:60, 10:72] = 1
        pulli_mask[10:15, 64:69] = 1  # pulli directly above rightmost consonant columns
        pulli_info = analyze_word_crop_punctuation(pulli_mask, line_h=70)
        self.assertEqual(pulli_info['trailing_punct'], '')
        self.assertEqual(pulli_info['leading_punct'], '')

    def test_leading_quote_and_standalone_hyphen(self):
        # Leading paired quote marks followed by word stem
        q_mask = np.zeros((80, 110), dtype=np.uint8)
        q_mask[12:24, 6:10] = 1
        q_mask[12:24, 15:19] = 1
        q_mask[24:68, 30:102] = 1
        q_info = analyze_word_crop_punctuation(q_mask, line_h=80)
        self.assertEqual(q_info['leading_punct'], '"')
        self.assertGreater(q_info['stem_x1'], 18)

        # Standalone hyphen '-'
        dash_mask = np.zeros((50, 22), dtype=np.uint8)
        dash_mask[21:25, 4:18] = 1
        dash_info = analyze_word_crop_punctuation(dash_mask, line_h=50)
        self.assertEqual(dash_info['standalone_punct'], '-')

    def test_ellipsis_with_initial_dot_overlapping_stem_and_preserves_glyph(self):
        # Stem consonant extends to x=268; Dot 1 (263..268) overlaps stem bbox overhang,
        # while trailing Dots 2..5 (273..305) form a clean isolated ellipsis cluster.
        mask = np.zeros((78, 311), dtype=np.uint8)
        mask[32:64, 20:268] = 1
        mask[51:57, 263:268] = 1  # Dot 1 overlapping x2=268
        for x1, x2 in ((273, 278), (280, 284), (288, 293), (301, 305)):
            mask[54:60, x1:x2] = 1
        info = analyze_word_crop_punctuation(mask, line_h=60)
        self.assertEqual(info['trailing_punct'], '...')
        self.assertEqual(info['detected_marks'][0]['type'], 'ELLIPSIS')
        # Must trim only the isolated ellipsis dots without slicing into the consonant at x=268
        self.assertGreaterEqual(info['stem_x2'], 268)
        self.assertLess(info['stem_x2'], 273)

    def test_colon_detection_with_tall_padded_crop_and_interior_sliver(self):
        # Mimics Sample 4 Line 1: line_h=72, padded h=98, main stem 80..152 + detached thin
        # interior stem sliver 137..141, followed by stacked colon dots at 164..170.
        mask = np.zeros((98, 177), dtype=np.uint8)
        mask[28:82, 7:72] = 1
        mask[40:76, 80:152] = 1
        mask[55:72, 137:141] = 1  # sliver inside 0.35*h window
        mask[53:63, 164:169] = 1
        mask[64:73, 164:170] = 1
        info = analyze_word_crop_punctuation(mask, line_h=72)
        self.assertEqual(info['trailing_punct'], ':')
        self.assertEqual(info['detected_marks'][0]['type'], 'COLON')
        self.assertGreaterEqual(info['stem_x2'], 152)
        self.assertLess(info['stem_x2'], 164)

    def test_tiny_noise_speck_rejected_vs_genuine_period(self):
        # Negative control: tiny 3x2 (area=5) edge noise speck must NOT become a period
        noise_mask = np.zeros((105, 251), dtype=np.uint8)
        noise_mask[34:70, 20:242] = 1
        noise_mask[67:69, 248:251] = 1
        noise_mask[67, 250] = 0  # 3x2 bbox with area=5
        noise_info = analyze_word_crop_punctuation(noise_mask, line_h=88)
        self.assertEqual(noise_info['trailing_punct'], '')

        # Positive control: genuine compact 3x3 (area=6) baseline period must remain detected
        dot_mask = np.zeros((105, 251), dtype=np.uint8)
        dot_mask[34:70, 20:230] = 1
        dot_mask[66:69, 244:247] = 1
        dot_mask[66, 244] = 0
        dot_mask[66, 246] = 0
        dot_mask[68, 246] = 0  # 3x3 bbox with area=6
        dot_info = analyze_word_crop_punctuation(dot_mask, line_h=88)
        self.assertEqual(dot_info['trailing_punct'], '.')
        self.assertEqual(dot_info['detected_marks'][0]['type'], 'FULL_STOP')

    def test_active_ink_trailing_period_recovered_on_bottom_padded_crop(self):
        """Padded lower whitespace must not hide a valid baseline terminal period (S1 L8 pattern)."""
        mask = np.zeros((110, 339), dtype=np.uint8)
        mask[3:80, 184:319] = 1
        mask[53:56, 327:331] = 1  # y1=53 inside active span 3..80 even though 53/110 < 0.52
        info = analyze_word_crop_punctuation(mask, line_h=93)
        self.assertEqual(info['trailing_punct'], '.')
        self.assertLess(info['stem_x2'], 327)

    def test_elongated_low_height_or_inline_stroke_not_comma_when_above_threshold(self):
        """Wide elongated terminal flourishes and low-aspect strokes are not blindly tagged as commas."""
        mask = np.zeros((90, 200), dtype=np.uint8)
        mask[20:70, 10:150] = 1
        mask[50:62, 160:172] = 1  # 12x12 stroke (h == w, not h >= 1.45*w)
        info = analyze_word_crop_punctuation(mask, line_h=75)
        self.assertNotEqual(info['trailing_punct'], ',')

    def test_line_initial_standalone_hyphen_attachment_and_no_duplicate(self):
        """Line-initial standalone '-' within 0.45*line_h attaches cleanly without duplicating '-'."""
        from unittest.mock import patch
        ocr = TamilFullPageOCR(vocab_path="reports/tamil_ctc_char_vocab.json", device="cpu")
        img = Image.new("RGB", (400, 100), color=(255, 255, 255))
        fake_lines = [{
            'line_idx': 0,
            'bbox': [10, 20, 360, 46],
            'starts_paragraph': True,
            'paragraph_idx': 0,
            'words': [
                {'word_idx': 0, 'bbox': [10, 15, 23, 62], 'unpadded_span': [15, 28], 'crop': Image.new("RGB", (23, 62), 255), 'binary_mask': np.zeros((62, 23), dtype=np.uint8)},
                {'word_idx': 1, 'bbox': [43, 15, 200, 62], 'unpadded_span': [48, 238], 'crop': Image.new("RGB", (200, 62), 255), 'binary_mask': np.ones((62, 200), dtype=np.uint8)},
            ],
        }]
        # Set standalone hyphen ink bar in word 0
        fake_lines[0]['words'][0]['binary_mask'][25:29, 8:19] = 1
        with patch.object(ocr.segmenter, 'process_page', return_value=fake_lines), \
             patch.object(ocr, 'recognize_word_crop_detailed', return_value={
                 'raw_ctc_text': 'கமலகண்ணன்',
                 'repaired_text': 'கமலகண்ணன்',
                 'text': 'கமலகண்ணன்',
                 'repair_applied': False,
                 'virama_guard_applied': False,
                 'confidence': {'min_char_prob': 0.9, 'mean_char_prob': 0.95, 'min_margin': 0.9, 'uncertain': False, 'char_confidences': []},
                 'uncertain': False,
                 'anomalies': [],
             }):
            res = ocr.process_document(img, enable_word_refusion=False)
        self.assertEqual(res['lines'][0]['line_text'], '-கமலகண்ணன்')
        self.assertNotIn('--', res['lines'][0]['line_text'])


class TestStageBRestorationAndOriginalPreservation(unittest.TestCase):
    def test_restoration_preserves_existing_and_never_duplicates(self):
        original = (
            "சிறிய கதை\n\n"
            "ஒரு கிராமத்தில் ஒரு விவசாயி வாழ்ந்தான். அவன்\n"
            "அந்த நிலத்தில் உழைத்து விதைகள் விதைப்பான்\n\n"
            "இந்தக் கதை கூறுவது \"உழைப்பும் பொறுமையும் வெற்றி தரும்\"\n\n"
            "நீ எப்போது வந்தாயா\n\n"
            "- கமலகண்ணன்"
        )
        res = restore_tamil_punctuation(original)
        self.assertEqual(res['original_text'], original)
        enh = res['enhanced_text']
        # Existing period preserved without '..'
        self.assertIn('வாழ்ந்தான்.', enh)
        self.assertNotIn('..', enh)
        # Missing finite verb sentence-end period restored cleanly
        self.assertIn('விதைப்பான்.', enh)
        # Comma restored before quote introducer
        self.assertIn('கூறுவது, "உழைப்பும்', enh)
        # Question mark restored on Tamil interrogative
        self.assertIn('வந்தாயா?', enh)
        # Short heading and signature remain untouched
        self.assertTrue(enh.startswith('சிறிய கதை\n\n'))
        self.assertTrue(enh.endswith('- கமலகண்ணன்'))


class TestSegmentationAndExportFidelity(unittest.TestCase):
    def test_distant_edge_noise_not_merged_across_whitespace(self):
        line_h = 60
        line_bin = np.zeros((line_h, 1500), dtype=np.uint8)
        # Genuine word at left
        line_bin[10:50, 40:260] = 1
        # Tiny 10px edge speck 1100px away at x=1470..1480
        line_bin[48:51, 1470:1480] = 1
        boxes = segment_words_in_line(line_bin, line_h=line_h, space_gap=15)
        self.assertEqual(len(boxes), 1)
        self.assertLess(boxes[0][1], 300)

    def test_tightly_spaced_full_page_lines_split_cleanly(self):
        # Simulate 2200px tall page where two dark text lines have a 24px touching-valley overlap
        page_bin = np.zeros((2200, 1556), dtype=np.uint8)
        page_bin[350:415, 80:1450] = 1
        page_bin[415:438, 200:220] = 1  # thin descender overlap in valley (20px < 58% of peak)
        page_bin[438:500, 80:1450] = 1
        lines = segment_lines(page_bin, min_line_height=12)
        self.assertEqual(len(lines), 2, f"Expected 2 split lines, got {lines}")

    def test_docx_and_pdf_preserve_paragraphs_lines_and_unicode(self):
        sample_doc = (
            "சிறிய கதை\n\n"
            "ஒரு கிராமத்தில் ஒரு விவசாயி   வாழ்ந்தான்.\n"
            "அவன் மிகவும் உழைப்பாளி.\n\n"
            "பாடல்: உனக்கே நிழலானேன்...\n"
            "ஆனால் ஏனோ உன்னிடம் ஒப்படைக்கிறேன்."
        )
        txt_out = export_to_txt(sample_doc).getvalue().decode('utf-8')
        self.assertEqual(txt_out, unicodedata.normalize('NFC', sample_doc))

        docx_buf = export_to_docx(sample_doc)
        doc = docx.Document(docx_buf)
        sec = doc.sections[0]
        self.assertAlmostEqual(sec.page_width.inches, 210.0 / 25.4, places=2)
        self.assertAlmostEqual(sec.page_height.inches, 297.0 / 25.4, places=2)
        non_empty_paras = [p.text for p in doc.paragraphs if p.text.strip()]
        # Heading + subtitle + 5 logical lines (no blank spacer paragraphs injected)
        self.assertEqual(len(non_empty_paras), 7)
        joined = "\n".join(non_empty_paras)
        self.assertIn("ஒரு கிராமத்தில் ஒரு விவசாயி வாழ்ந்தான்.", joined)
        self.assertIn("பாடல்: உனக்கே நிழலானேன்...", joined)

        # Verify A4 PDF dimensions, multi-page rendering, ToUnicode extraction, and rendered page pixels
        long_doc = (sample_doc + "\n\n") * 8
        pdf_bytes = export_to_pdf(long_doc).getvalue()
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))
        pdoc = pdfium.PdfDocument(pdf_bytes)
        self.assertGreaterEqual(len(pdoc), 2)
        pw_pt, ph_pt = pdoc[0].get_size()
        self.assertAlmostEqual(pw_pt / 72.0, 210.0 / 25.4, places=2)
        self.assertAlmostEqual(ph_pt / 72.0, 297.0 / 25.4, places=2)
        raw_p1 = pdoc[0].get_textpage().get_text_bounded()
        p1_candidates = (raw_p1, reorder_tamil_visual_to_logical(raw_p1))
        expected_p1_phrases = ("வாழ்ந்தான்.", "பாடல்:")
        self.assertTrue(
            any(all(phrase in cand for phrase in expected_p1_phrases) for cand in p1_candidates),
            f"Expected {expected_p1_phrases} in consistent extracted PDF text (raw={raw_p1!r})",
        )
        rendered_p1 = pdoc[0].render(scale=1.2).to_pil().convert('L')
        lo, hi = rendered_p1.getextrema()
        self.assertLess(lo, hi)

    def test_touching_line_overhang_sliver_filtered(self):
        # Line 1 descender protrudes 10px into top edge of Line 2 on far right
        img = np.full((220, 500), 255, dtype=np.uint8)
        # Line 1 (y=20..90) with low descender extending down to y=110 at x=420..460
        img[25:85, 40:180] = 20
        img[25:85, 220:380] = 20
        img[25:110, 420:460] = 20
        # Gap valley around y=92..100 across most of page; Line 2 core at y=102..170 on left
        img[105:165, 40:200] = 20
        img[105:165, 240:370] = 20
        pil = Image.fromarray(img).convert('RGB')
        seg = PageSegmenter(min_line_height=12, filter_boundaries=False, enhanced_segmentation=True)
        lines = seg.process_page(pil)
        self.assertEqual(len(lines), 2)
        # Line 2 should have only its two genuine words (x<400), not the overhanging tail at x=420..460
        line2_right_edges = [w['bbox'][0] + w['bbox'][2] for w in lines[1]['words']]
        self.assertTrue(all(rx < 410 for rx in line2_right_edges), f"Overhang leaked into line 2: {line2_right_edges}")


class TestRealWorldEvaluationMetrics(unittest.TestCase):
    def test_cer_wer_determinism_and_missing_handling(self):
        import tempfile
        from tests.evaluate_real_world_ocr import (
            compute_cer,
            compute_wer,
            evaluate_real_world_ocr,
            evaluate_sample_pair,
        )

        # Exact math verification
        self.assertEqual(compute_cer('abcd', 'abxd')['cer'], 0.25)
        self.assertEqual(compute_wer('one two three', 'one four three')['wer'], round(1 / 3, 6))
        self.assertIsNone(compute_cer('', 'abc')['cer'])
        self.assertEqual(compute_cer('', 'abc')['status'], 'empty_reference')

        # NFC normalization parity (precomposed vs decomposed Tamil vowel sign)
        pair_a = evaluate_sample_pair('S1', 'கதை.', 'கதை.')
        self.assertEqual(pair_a['normalized']['cer'], 0.0)
        self.assertEqual(pair_a['normalized']['wer'], 0.0)

        # Missing GT / results reporting
        with tempfile.TemporaryDirectory() as tmp_gt, tempfile.TemporaryDirectory() as tmp_res:
            with open(os.path.join(tmp_gt, 'gt_sample_1.txt'), 'w', encoding='utf-8') as f:
                f.write('விதைகள்')
            with open(os.path.join(tmp_res, 'Full_page_sample_1.txt'), 'w', encoding='utf-8') as f:
                f.write('விதைகள்')
            rep1 = evaluate_real_world_ocr(gt_dir=tmp_gt, results_dir=tmp_res, output_dir=None, sample_ids=[1, 2])
            rep2 = evaluate_real_world_ocr(gt_dir=tmp_gt, results_dir=tmp_res, output_dir=None, sample_ids=[1, 2])
            self.assertEqual(rep1['samples'][0]['normalized']['cer'], 0.0)
            self.assertEqual(rep1['samples'][1]['status'], 'missing_ground_truth')
            self.assertEqual(rep1['overall']['evaluated_count'], 1)
            self.assertEqual(rep1['samples'], rep2['samples'])


if __name__ == '__main__':
    unittest.main()
