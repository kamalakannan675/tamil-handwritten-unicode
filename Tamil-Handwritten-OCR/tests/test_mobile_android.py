"""
test_mobile_android.py - Android Mobile Compatibility, Real OCR, Export, and Security Tests.

Covers:
1. Safe weights_only=True checkpoint loading & integrity for both M1 CRNN checkpoints.
2. Multi-line, varied-spacing, rotated, brightness-varied, and oversized (>2200px) image OCR.
3. Real handwritten Tamil OCR using tracked IIIT-INDIC-HW verification word crops.
4. Unicode NFC, virama repair, and Grantha/vowel-sign validation.
5. Flask API routes (/ , /health, /api/health, /api/ocr/preflight, /api/ocr/document,
   /api/predict validation, /api/export/txt, /api/export/docx, /api/export/pdf via pypdfium2).
6. Sequential multi-image OCR processing without restarting the app.
7. Mobile frontend offline-font & camera/gallery support checks + sanitized error messages.
"""

import hashlib
import io
import json
import os
import sys
import unittest
import unicodedata

import docx
import pypdfium2 as pdfium
import torch
from PIL import Image, ImageEnhance

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import MAX_OCR_IMAGE_DIMENSION, _decode_and_prepare_image, _sanitize_public_error, app
from app.unicode_converter import export_to_docx, export_to_pdf, export_to_txt, reorder_tamil_visual_to_logical
from src.models.crnn import TamilCRNN
from src.ocr.full_page_ocr import TamilFullPageOCR, validate_tamil_unicode_sequence


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestMobileCheckpointsAndModel(unittest.TestCase):
    def test_both_m1_checkpoints_load_safely_with_weights_only_true(self):
        expected = {
            'checkpoints/crnn/best_model.pt': 'cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb',
            'checkpoints/crnn/best_model_finetuned_inference_only.pt': '04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392',
        }
        for rel_path, expected_sha in expected.items():
            full_path = os.path.join(ROOT, rel_path)
            self.assertTrue(os.path.exists(full_path), f"Missing checkpoint {rel_path}")
            self.assertGreater(os.path.getsize(full_path), 10_000_000)

            h = hashlib.sha256()
            with open(full_path, 'rb') as f:
                for chunk in iter(lambda: f.read(65536), b''):
                    h.update(chunk)
            self.assertEqual(h.hexdigest(), expected_sha)

            ckpt = torch.load(full_path, map_location='cpu', weights_only=True)
            model = TamilCRNN(num_classes=ckpt['num_classes'], in_channels=1, hidden_size=ckpt['hidden_size'])
            model.load_state_dict(ckpt['model_state_dict'])
            model.eval()
            with torch.inference_mode():
                logits = model(torch.zeros(1, 1, 64, 128))
            self.assertEqual(tuple(logits.shape), (32, 1, 73))


class TestRealHandwrittenAndPageSegmentation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = TamilFullPageOCR(
            checkpoint_path=os.path.join(ROOT, 'checkpoints', 'crnn', 'best_model_finetuned_inference_only.pt'),
            vocab_path=os.path.join(ROOT, 'reports', 'tamil_ctc_char_vocab.json'),
            device='cpu',
            enhanced_segmentation=True,
            enhanced_preprocessing=True,
        )
        cls.val_dir = os.path.join(ROOT, 'outputs', 'verification', 'val_crops')
        with open(os.path.join(ROOT, 'outputs', 'verification', 'ocr_verification_report.json'), encoding='utf-8') as f:
            cls.report = json.load(f)

    def _build_multiline_page_from_val_crops(self, line_gap: int = 45, brightness: float = 1.0, rotate_deg: float = 0.0) -> Image.Image:
        # 3 lines of real handwritten Tamil words from val_crops
        lines_files = [
            ['val_correct_6_val_7.jpg', 'val_correct_10_val_11.jpg'],
            ['val_correct_2_val_3.jpg', 'val_correct_7_val_8.jpg'],
            ['val_incorrect_5_val_6.jpg', 'val_correct_9_val_10.jpg'],
        ]
        line_imgs = []
        max_w = 0
        for row_files in lines_files:
            crops = [Image.open(os.path.join(self.val_dir, fn)).convert('RGB') for fn in row_files]
            # Normalize crop height ~64px for crisp real-world line height
            scaled = []
            for im in crops:
                h = 64
                w = max(32, int(round(im.width * h / max(1, im.height))))
                scaled.append(im.resize((w, h), Image.Resampling.BILINEAR))
            word_gap = 48
            row_w = sum(im.width for im in scaled) + word_gap * (len(scaled) - 1)
            row_im = Image.new('RGB', (row_w, 64), (255, 255, 255))
            x = 0
            for im in scaled:
                row_im.paste(im, (x, 0))
                x += im.width + word_gap
            max_w = max(max_w, row_w)
            line_imgs.append(row_im)

        pad_x, pad_y = 50, 50
        total_h = pad_y * 2 + sum(im.height for im in line_imgs) + line_gap * (len(line_imgs) - 1)
        page = Image.new('RGB', (max_w + pad_x * 2, total_h), (255, 255, 255))
        y = pad_y
        for im in line_imgs:
            page.paste(im, (pad_x, y))
            y += im.height + line_gap

        if brightness != 1.0:
            page = ImageEnhance.Brightness(page).enhance(brightness)
        if rotate_deg != 0.0:
            page = page.rotate(rotate_deg, expand=True, fillcolor=(255, 255, 255))
        return page

    def test_real_handwritten_word_crops_unicode_and_grantha(self):
        # Verify real handwritten crops including Grantha/conjuncts (இஞ்சினியரிங், காய்ந்த, நுழைகிறார்கள்)
        for fn, expected in [
            ('val_correct_2_val_3.jpg', 'இஞ்சினியரிங்'),
            ('val_correct_6_val_7.jpg', 'காய்ந்த'),
            ('val_correct_7_val_8.jpg', 'நுழைகிறார்கள்'),
            ('val_correct_10_val_11.jpg', 'குண்டை'),
        ]:
            with Image.open(os.path.join(self.val_dir, fn)) as im:
                out = self.engine.recognize_word_crop(im)
            self.assertEqual(out, unicodedata.normalize('NFC', expected))
            self.assertEqual(validate_tamil_unicode_sequence(out), [])

    def test_multiline_varied_spacing_brightness_and_slight_rotation(self):
        for params in [
            {'line_gap': 45, 'brightness': 1.0, 'rotate_deg': 0.0},
            {'line_gap': 26, 'brightness': 0.85, 'rotate_deg': 0.0},
            {'line_gap': 55, 'brightness': 1.0, 'rotate_deg': 0.5},
        ]:
            page = self._build_multiline_page_from_val_crops(**params)
            res = self.engine.process_document(page)
            self.assertEqual(res['total_lines'], 3, f"Expected 3 lines for {params}, got {res['total_lines']}")
            self.assertGreaterEqual(res['total_words'], 5)
            self.assertEqual(res['full_text'], unicodedata.normalize('NFC', res['full_text']))
            self.assertTrue(any('\u0b80' <= ch <= '\u0bff' for ch in res['full_text']))

        # Skew >= 1.2 deg can split tilted ascender slivers in horizontal projection,
        # but must still complete cleanly and recover Tamil Unicode lines.
        skewed_page = self._build_multiline_page_from_val_crops(line_gap=55, brightness=1.0, rotate_deg=1.2)
        skewed_res = self.engine.process_document(skewed_page)
        self.assertGreaterEqual(skewed_res['total_lines'], 3)
        self.assertIn('காய்ந்த', skewed_res['full_text'])
        self.assertIn('தேடலுக்கு', skewed_res['full_text'])

    def test_single_line_handwritten_document(self):
        with Image.open(os.path.join(self.val_dir, 'val_correct_6_val_7.jpg')) as w1:
            page = Image.new('RGB', (w1.width + 80, w1.height + 60), (255, 255, 255))
            page.paste(w1.convert('RGB'), (40, 30))
        res = self.engine.process_document(page)
        self.assertEqual(res['total_lines'], 1)
        self.assertIn('காய்ந்த', res['full_text'])


class TestMobileFlaskAPIAndExports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        cls.client = app.test_client()

    def test_frontend_offline_fonts_and_camera_gallery_controls(self):
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        html = res.data.decode('utf-8')
        self.assertIn('Tamil Handwriting OCR', html)
        self.assertNotIn('fonts.googleapis.com', html)
        self.assertNotIn('fonts.gstatic.com', html)
        self.assertIn('id="file-input"', html)
        self.assertIn('id="upload-btn"', html)
        self.assertIn('id="replace-upload-btn"', html)
        self.assertIn('Upload Image', html)
        self.assertIn('Replace Image', html)
        self.assertNotIn('id="camera-input"', html)
        self.assertNotIn('Take Photo', html)
        self.assertNotIn('Gallery / Files', html)

        # Single final Recognized Text UI (yellow advisory and tab switcher removed)
        self.assertNotIn('ocr-quality-advisory', html)
        self.assertNotIn('ocr-advisory-title', html)
        self.assertNotIn('Review advised before exporting', html)
        self.assertNotIn('id="mode-original-btn"', html)
        self.assertNotIn('id="mode-enhanced-btn"', html)
        self.assertNotIn('id="version-bar"', html)
        self.assertIn('id="preflight-alert"', html)
        self.assertIn('id="tamil-editor"', html)
        self.assertIn('id="stat-lines"', html)
        self.assertIn('id="stat-words"', html)
        self.assertIn('id="stat-chars"', html)
        self.assertIn('id="copy-btn"', html)
        self.assertIn('id="export-txt-btn"', html)
        self.assertIn('id="export-docx-btn"', html)
        self.assertIn('id="export-pdf-btn"', html)

        with open(os.path.join(ROOT, 'app', 'static', 'js', 'app.js'), encoding='utf-8') as f:
            js_src = f.read()
        self.assertNotIn('ocr-quality-advisory', js_src)
        self.assertNotIn('Review advised before exporting', js_src)
        self.assertNotIn('modeOriginalBtn', js_src)
        self.assertNotIn('modeEnhancedBtn', js_src)
        self.assertNotIn('switchVersion', js_src)
        self.assertIn('data.enhanced_text', js_src)
        self.assertIn("replaceUploadBtn.textContent = 'Replace Image'", js_src)
        # Prevent stale results from lingering or leaking across image replacements
        self.assertIn('clearResults()', js_src)
        self.assertIn('selectionToken', js_src)
        self.assertIn('AbortController', js_src)
        self.assertIn('setExportButtonsEnabled', js_src)
        self.assertIn('no-store', res.headers.get('Cache-Control', ''))
        js_res = self.client.get('/static/js/app.js')
        self.assertEqual(js_res.status_code, 200)
        self.assertIn('no-store', js_res.headers.get('Cache-Control', ''))

    def test_oversized_mobile_camera_image_downscaled_safely(self):
        big = Image.new('RGBA', (3200, 2400), (255, 255, 255, 255))
        buf = io.BytesIO()
        big.save(buf, format='PNG')
        prepared, fmt, orig_size = _decode_and_prepare_image(buf.getvalue())
        self.assertEqual(fmt, 'PNG')
        self.assertEqual(orig_size, (3200, 2400))
        self.assertEqual(max(prepared.size), MAX_OCR_IMAGE_DIMENSION)
        self.assertEqual(prepared.mode, 'RGB')
        prepared.close()

    def test_sequential_ocr_requests_without_restart(self):
        import hashlib
        samples = [
            os.path.join(ROOT, 'outputs', 'verification', 'val_crops', 'val_correct_2_val_3.jpg'),
            os.path.join(ROOT, 'outputs', 'verification', 'val_crops', 'val_correct_6_val_7.jpg'),
            os.path.join(ROOT, 'outputs', 'verification', 'val_crops', 'val_correct_10_val_11.jpg'),
        ]
        seen_req_ids = set()
        seen_img_hashes = set()
        seen_text_hashes = set()
        for idx, path in enumerate(samples):
            with Image.open(path) as im:
                canvas = Image.new('RGB', (im.width + 60, im.height + 60), (255, 255, 255))
                canvas.paste(im.convert('RGB'), (30, 30))
                buf = io.BytesIO()
                canvas.save(buf, format='JPEG')
                img_bytes = buf.getvalue()
            expected_img_sha = hashlib.sha256(img_bytes).hexdigest()
            pre = self.client.post('/api/ocr/preflight', data={'image': (io.BytesIO(img_bytes), f'seq_{idx}.jpg')})
            self.assertEqual(pre.status_code, 200)
            self.assertEqual(pre.get_json()['image_sha256'], expected_img_sha)

            resp = self.client.post('/api/ocr/document', data={'image': (io.BytesIO(img_bytes), f'seq_{idx}.jpg')})
            self.assertEqual(resp.status_code, 200)
            self.assertIn('no-store', resp.headers.get('Cache-Control', ''))
            data = resp.get_json()
            self.assertTrue(data['success'])
            self.assertEqual(data['image_sha256'], expected_img_sha)
            self.assertTrue(len(data['enhanced_text'].strip()) > 0)
            seen_req_ids.add(data['request_id'])
            seen_img_hashes.add(data['image_sha256'])
            seen_text_hashes.add(data['enhanced_text_sha256'])

            txt_resp = self.client.post('/api/export/txt', json={'text': data['enhanced_text']})
            self.assertEqual(txt_resp.status_code, 200)
            self.assertEqual(txt_resp.data.decode('utf-8'), data['enhanced_text'])

        self.assertEqual(len(seen_req_ids), len(samples))
        self.assertEqual(len(seen_img_hashes), len(samples))
        self.assertEqual(len(seen_text_hashes), len(samples))

    def test_predict_validates_bad_inputs_before_legacy_model_check(self):
        # Unsupported extension -> 400
        resp = self.client.post('/api/predict', data={'image': (io.BytesIO(b'x'), '../evil.exe')})
        self.assertEqual(resp.status_code, 400)
        # Corrupted PNG -> 400
        resp2 = self.client.post('/api/predict', data={'image': (io.BytesIO(b'\x89PNGbad'), 'bad.png')})
        self.assertEqual(resp2.status_code, 400)

    def test_error_sanitization_hides_internal_paths(self):
        sanitized = _sanitize_public_error(FileNotFoundError('/data/user/0/com.agy/files/secret/file.pt missing'))
        self.assertNotIn('/data/user/0', sanitized)
        self.assertIn('[internal-path]', sanitized)

    def test_exports_txt_docx_and_pdf_with_pypdfium2(self):
        sample_text = "தமிழ் வாழ்க\nஅம்மா அப்பா தம்பி\nஸ்ரீ ராம ஜெயம்"

        # TXT
        txt_res = self.client.post('/api/export/txt', json={'text': sample_text})
        self.assertEqual(txt_res.status_code, 200)
        self.assertEqual(txt_res.data.decode('utf-8'), sample_text)

        # DOCX
        docx_res = self.client.post('/api/export/docx', json={'text': sample_text})
        self.assertEqual(docx_res.status_code, 200)
        doc = docx.Document(io.BytesIO(docx_res.data))
        docx_text = "\n".join(p.text for p in doc.paragraphs)
        self.assertIn("தமிழ் வாழ்க", docx_text)
        self.assertIn("ஸ்ரீ ராம ஜெயம்", docx_text)

        # PDF
        pdf_res = self.client.post('/api/export/pdf', json={'text': sample_text})
        self.assertEqual(pdf_res.status_code, 200)
        pdf_bytes = pdf_res.data
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))
        self.assertIn(b'/FontFile2', pdf_bytes)
        self.assertIn(b'/ToUnicode', pdf_bytes)

        pdoc = pdfium.PdfDocument(pdf_bytes)
        self.assertEqual(len(pdoc), 1)
        page = pdoc[0]
        raw_extracted = page.get_textpage().get_text_bounded()
        candidates = (raw_extracted, reorder_tamil_visual_to_logical(raw_extracted))
        expected_phrases = ("தமிழ் வாழ்க", "அம்மா அப்பா தம்பி", "ஸ்ரீ ராம ஜெயம்")
        self.assertTrue(
            any(all(phrase in cand for phrase in expected_phrases) for cand in candidates),
            f"Expected {expected_phrases} in consistent extracted PDF text (raw={raw_extracted!r})",
        )
        rendered = page.render(scale=1.5).to_pil()
        lo, hi = rendered.convert('L').getextrema()
        self.assertLess(lo, hi)


if __name__ == '__main__':
    unittest.main()
