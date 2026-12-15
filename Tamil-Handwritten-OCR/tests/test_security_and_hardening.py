"""
test_security_and_hardening.py - Security, concurrency, validation, and runtime hardening tests.

Covers:
1. Pre-decompression pixel-count, raw dimension, and DecompressionBombWarning blocking (HTTP 413).
2. Disguised non-PNG/JPEG/BMP media bytes (e.g., WEBP/GIF named .png) rejected with HTTP 415.
3. Strict base64 validation and valid data-URI decoding via JSON upload.
4. Thread-safe concurrent M1 engine lazy initialization (exactly one constructor call).
5. Readiness /api/health HTTP 503 + retry cooldown vs liveness /health HTTP 200, and recovery.
6. /api/ocr/document HTTP 503 on unavailable engine and sanitized HTTP 500 without internal paths.
7. Diagnostic /api/ocr/test_sample gated (404 DIAGNOSTIC_DISABLED) when debug/testing/flag are off.
8. Strict /api/export/{txt,docx,pdf} payload type, empty, and size validation (400 / 413).
9. Resilient env var parsing (_parse_int_env, _parse_float_env, _resolve_bool_env) & gunicorn port parsing.
10. Retired format_prediction_result() stub without model.* imports, long/special Tamil exports,
    and edge-case extreme aspect/blank/grayscale images through M1 OCR & downscaling.
"""

import base64
import importlib.util
import io
import json
import os
import struct
import sys
import threading
import unittest
import warnings
import zlib
from unittest.mock import patch

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import app.main as main_mod
from app.main import (
    MAX_EXPORT_TEXT_CHARS,
    MAX_OCR_IMAGE_DIMENSION,
    MAX_OCR_JPEG_RAW_PIXELS,
    _PayloadTooLargeError,
    _UnsupportedMediaError,
    _decode_and_prepare_image,
    _decode_and_prepare_image_with_meta,
    _parse_float_env,
    _parse_int_env,
    _reset_ocr_engine_state,
    _resolve_bool_env,
    app,
    get_full_page_ocr_engine,
)
from app.unicode_converter import export_to_docx, export_to_pdf, export_to_txt, format_prediction_result


def _load_gunicorn_conf():
    spec = importlib.util.spec_from_file_location('gunicorn_conf', os.path.join(ROOT, 'gunicorn.conf.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _build_synthetic_png_ihdr_only(width: int, height: int) -> bytes:
    """Create a tiny PNG header with huge declared IHDR dimensions without allocating pixel RAM."""
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr_data = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    ihdr_crc = zlib.crc32(b'IHDR' + ihdr_data) & 0xFFFFFFFF
    ihdr_chunk = struct.pack('>I', len(ihdr_data)) + b'IHDR' + ihdr_data + struct.pack('>I', ihdr_crc)
    iend_crc = zlib.crc32(b'IEND') & 0xFFFFFFFF
    iend_chunk = struct.pack('>I', 0) + b'IEND' + struct.pack('>I', iend_crc)
    return sig + ihdr_chunk + iend_chunk


class TestInputAndMediaHardening(unittest.TestCase):
    def setUp(self):
        app.testing = True
        self.client = app.test_client()

    def tearDown(self):
        _reset_ocr_engine_state()

    def test_pixel_budget_and_dimension_bomb_blocked_pre_decompression(self):
        # 6000x6000 = 36,000,000 pixels > 25,000,000 MAX_OCR_IMAGE_PIXELS
        bomb_bytes = _build_synthetic_png_ihdr_only(6000, 6000)
        with self.assertRaises(_PayloadTooLargeError):
            _decode_and_prepare_image(bomb_bytes)

        # Excessive single edge > MAX_OCR_RAW_DIMENSION (12000)
        tall_bytes = _build_synthetic_png_ihdr_only(10, 15000)
        with self.assertRaises(_PayloadTooLargeError):
            _decode_and_prepare_image(tall_bytes)

        # /api/ocr/document -> 413
        doc_resp = self.client.post(
            '/api/ocr/document',
            data={'image': (io.BytesIO(bomb_bytes), 'bomb.png')},
            content_type='multipart/form-data',
        )
        self.assertEqual(doc_resp.status_code, 413)
        self.assertFalse(doc_resp.get_json()['success'])

        # /api/ocr/preflight -> 413 with can_proceed=False
        pre_resp = self.client.post(
            '/api/ocr/preflight',
            data={'image': (io.BytesIO(bomb_bytes), 'bomb.png')},
            content_type='multipart/form-data',
        )
        self.assertEqual(pre_resp.status_code, 413)
        self.assertFalse(pre_resp.get_json()['can_proceed'])

    def test_decompression_bomb_warning_converted_to_payload_too_large(self):
        small = Image.new('RGB', (32, 32), (255, 255, 255))
        buf = io.BytesIO()
        small.save(buf, format='PNG')
        with patch.object(Image.Image, 'load', side_effect=Image.DecompressionBombWarning('bomb')):
            with warnings.catch_warnings():
                with self.assertRaises(_PayloadTooLargeError):
                    _decode_and_prepare_image(buf.getvalue())

    def test_disguised_unsupported_media_rejected_with_415(self):
        # Save GIF bytes disguised with a .png extension -> magic/format is GIF -> 415
        gif_img = Image.new('RGB', (32, 32), (255, 255, 255))
        gif_buf = io.BytesIO()
        gif_img.save(gif_buf, format='GIF')
        gif_bytes = gif_buf.getvalue()

        with self.assertRaises(_UnsupportedMediaError):
            _decode_and_prepare_image(gif_bytes)

        for route in ['/api/ocr/document', '/api/ocr/preflight', '/api/predict']:
            resp = self.client.post(
                route,
                data={'image': (io.BytesIO(gif_bytes), 'disguised.png')},
                content_type='multipart/form-data',
            )
            self.assertEqual(resp.status_code, 415, f"Expected 415 for disguised GIF on {route}")

    def test_strict_base64_and_valid_data_uri_handling(self):
        # Invalid base64 characters / padding -> 400
        for bad_b64 in ['!!!not_base64!!!', 'abcde', 'data:not-valid-header']:
            resp = self.client.post('/api/ocr/preflight', json={'image': bad_b64})
            self.assertEqual(resp.status_code, 400)

        # Unsupported SVG data URI MIME -> 415
        svg_resp = self.client.post('/api/ocr/preflight', json={'image': 'data:image/svg+xml;base64,PHN2Zz4='})
        self.assertEqual(svg_resp.status_code, 415)

        # Oversized raw base64 rejected BEFORE b64decode
        oversized_b64 = 'A' * 20_000_000
        with patch('app.main.base64.b64decode', side_effect=AssertionError('should not decode oversized string')):
            resp = self.client.post('/api/ocr/preflight', json={'image': oversized_b64})
            self.assertEqual(resp.status_code, 413)

        # Valid PNG data URI accepted cleanly
        img = Image.new('RGB', (200, 120), (255, 255, 255))
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        b64_uri = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')
        ok_resp = self.client.post('/api/ocr/preflight', json={'image': b64_uri})
        self.assertEqual(ok_resp.status_code, 200)
        self.assertTrue(ok_resp.get_json()['success'])


class TestConcurrencyHealthAndDiagnosticRoutes(unittest.TestCase):
    def setUp(self):
        app.testing = True
        self.client = app.test_client()
        _reset_ocr_engine_state()

    def tearDown(self):
        app.testing = True
        _reset_ocr_engine_state()

    def test_concurrent_lazy_init_constructs_engine_once(self):
        init_count = 0
        count_lock = threading.Lock()
        barrier = threading.Barrier(4)
        fake_engine = unittest.mock.MagicMock(vocab={0: '<blank>'}, enhanced_segmentation=True, enhanced_preprocessing=True)

        def fake_ctor(**kwargs):
            nonlocal init_count
            with count_lock:
                init_count += 1
            return fake_engine

        results = []
        with patch('src.ocr.full_page_ocr.TamilFullPageOCR', side_effect=fake_ctor):
            def worker():
                barrier.wait()
                results.append(get_full_page_ocr_engine())

            threads = [threading.Thread(target=worker) for _ in range(4)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

        self.assertEqual(init_count, 1)
        self.assertEqual(len(results), 4)
        self.assertTrue(all(r is fake_engine for r in results))

    def test_api_health_503_cooldown_and_liveness_200(self):
        live = self.client.get('/health')
        self.assertEqual(live.status_code, 200)
        self.assertEqual(live.get_json(), {'status': 'ok'})

        ctor_calls = 0

        def fail_ctor(**kwargs):
            nonlocal ctor_calls
            ctor_calls += 1
            raise RuntimeError('Simulated load failure in /data/user/0/secret/model.pt')

        with patch('src.ocr.full_page_ocr.TamilFullPageOCR', side_effect=fail_ctor):
            r1 = self.client.get('/api/health')
            r2 = self.client.get('/api/health')

        self.assertEqual(r1.status_code, 503)
        self.assertEqual(r1.get_json()['status'], 'unhealthy')
        self.assertNotIn('/data/user/0', r1.get_json()['load_error'])
        self.assertEqual(r2.status_code, 503)
        # Cooldown prevents immediate constructor thrashing on repeated /api/health probes
        self.assertEqual(ctor_calls, 1)

        # /api/ocr/document should return 503 with sanitized message when engine fails to initialize
        img = Image.new('RGB', (120, 80), (255, 255, 255))
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        with patch('src.ocr.full_page_ocr.TamilFullPageOCR', side_effect=fail_ctor):
            doc_fail = self.client.post(
                '/api/ocr/document',
                data={'image': (io.BytesIO(buf.getvalue()), 'page.png')},
                content_type='multipart/form-data',
            )
        self.assertEqual(doc_fail.status_code, 503)
        self.assertNotIn('/data/user/0', doc_fail.get_json()['error'])

    def test_document_unexpected_error_returns_sanitized_500(self):
        fake_engine = unittest.mock.MagicMock()
        fake_engine.process_document.side_effect = RuntimeError('Boom at /secret/internal/path/module.py')
        with patch.object(main_mod, 'get_full_page_ocr_engine', return_value=fake_engine):
            img = Image.new('RGB', (100, 100), (255, 255, 255))
            buf = io.BytesIO()
            img.save(buf, format='PNG')
            buf.seek(0)
            resp = self.client.post(
                '/api/ocr/document',
                data={'image': (buf, 'page.png')},
                content_type='multipart/form-data',
            )
        self.assertEqual(resp.status_code, 500)
        body = resp.get_json()
        self.assertFalse(body['success'])
        self.assertNotIn('/secret/internal', body['error'])

    def test_diagnostic_test_sample_gated_when_disabled(self):
        prev_testing = app.testing
        prev_debug = app.debug
        try:
            app.testing = False
            app.debug = False
            with patch.dict(os.environ, {'ENABLE_DIAGNOSTIC_ROUTES': '0'}, clear=False):
                disabled_resp = self.client.get('/api/ocr/test_sample')
            self.assertEqual(disabled_resp.status_code, 404)
            self.assertEqual(disabled_resp.get_json()['error_code'], 'DIAGNOSTIC_DISABLED')

            # Enabled via env flag works
            fake_engine = unittest.mock.MagicMock()
            fake_engine.process_document.return_value = {
                'full_text': 'தமிழ்',
                'num_lines': 1,
                'num_words': 1,
                'ocr_warnings': [],
                'anomalies_detected': [],
            }
            with patch.dict(os.environ, {'ENABLE_DIAGNOSTIC_ROUTES': '1'}, clear=False):
                with patch.object(main_mod, 'get_full_page_ocr_engine', return_value=fake_engine):
                    enabled_resp = self.client.get('/api/ocr/test_sample')
            self.assertEqual(enabled_resp.status_code, 200)
            self.assertTrue(enabled_resp.get_json()['success'])
        finally:
            app.testing = prev_testing
            app.debug = prev_debug


class TestExportEnvAndEdgeCases(unittest.TestCase):
    def setUp(self):
        app.testing = True
        self.client = app.test_client()

    def test_export_payload_validation_and_long_tamil_text(self):
        for endpoint in ['/api/export/txt', '/api/export/docx', '/api/export/pdf']:
            # Non-dict JSON list -> 400
            r_list = self.client.post(endpoint, json=['not', 'a', 'dict'])
            self.assertEqual(r_list.status_code, 400)

            # Non-string text -> 400
            r_int = self.client.post(endpoint, json={'text': 12345})
            self.assertEqual(r_int.status_code, 400)

            # Whitespace only -> 400
            r_ws = self.client.post(endpoint, json={'text': '   \n\t  '})
            self.assertEqual(r_ws.status_code, 400)

            # Oversized text > MAX_EXPORT_TEXT_CHARS -> 413
            r_big = self.client.post(endpoint, json={'text': 'அ' * (MAX_EXPORT_TEXT_CHARS + 1)})
            self.assertEqual(r_big.status_code, 413)

        # Long multi-paragraph special Tamil glyphs (ஸ்ரீ, க்ஷ, empty lines)
        long_tamil = (
            "ஸ்ரீ ராம ஜெயம் க்ஷேமம் தமிழ் மொழி\n\n"
            + ("அம்மா அப்பா தமிழ் எழுத்துக்கள் 12345\n" * 60)
        )
        txt_bytes = export_to_txt(long_tamil).getvalue()
        self.assertIn('ஸ்ரீ ராம ஜெயம்'.encode('utf-8'), txt_bytes)

        docx_bytes = export_to_docx(long_tamil).getvalue()
        self.assertGreater(len(docx_bytes), 1000)

        pdf_bytes = export_to_pdf(long_tamil).getvalue()
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))

    def test_retired_format_prediction_result_stub(self):
        with self.assertRaises(RuntimeError) as ctx:
            format_prediction_result(0, 0.99)
        self.assertIn('retired', str(ctx.exception).lower())

    def test_resilient_env_parsers_and_gunicorn_port(self):
        with patch.dict(
            os.environ,
            {'_T_INT': 'not-int', '_T_INT_CLAMP': '999999', '_T_FLT': 'bad', '_T_BOOL': 'maybe', 'PORT': 'badport'},
            clear=False,
        ):
            self.assertEqual(_parse_int_env('_T_INT', 42, 1, 100), 42)
            self.assertEqual(_parse_int_env('_T_INT_CLAMP', 42, 1, 100), 100)
            self.assertEqual(_parse_float_env('_T_FLT', 2.5, 0.0, 10.0), 2.5)
            self.assertTrue(_resolve_bool_env('_T_BOOL', True))
            gconf = _load_gunicorn_conf()
            self.assertEqual(gconf.bind, '0.0.0.0:10000')

    def test_extreme_aspect_and_blank_grayscale_images_through_ocr(self):
        # Blank 320x120 grayscale PNG should return 200 with 0 lines cleanly
        blank_gray = Image.new('L', (320, 120), 255)
        buf = io.BytesIO()
        blank_gray.save(buf, format='PNG')
        buf.seek(0)
        resp = self.client.post('/api/ocr/document', data={'image': (buf, 'blank_gray.png')})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.get_json()['success'])

        # Extremely wide 3600x40 image -> downscaled safely with MAX_OCR_IMAGE_DIMENSION & OCR succeeds
        wide_img = Image.new('L', (3600, 40), 255)
        wbuf = io.BytesIO()
        wide_img.save(wbuf, format='PNG')
        wbuf.seek(0)
        resp_wide = self.client.post('/api/ocr/document', data={'image': (wbuf, 'wide.png')})
        self.assertEqual(resp_wide.status_code, 200)
        self.assertTrue(resp_wide.get_json()['success'])


class TestHighRes600DpiAndUploadSecurity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        crop_path = os.path.join(ROOT, 'outputs', 'verification', 'val_crops', 'val_correct_6_val_7.jpg')
        page = Image.new('RGB', (4960, 7014), (250, 249, 245))
        if os.path.exists(crop_path):
            with Image.open(crop_path) as crop_im:
                crop_rgb = crop_im.convert('RGB')
                tw = max(120, int(round(crop_rgb.width * 240 / max(1, crop_rgb.height))))
                scaled = crop_rgb.resize((tw, 240), Image.Resampling.LANCZOS)
                page.paste(scaled, (600, 900))
                scaled.close()
                crop_rgb.close()
        buf = io.BytesIO()
        page.save(buf, format='JPEG', quality=85, dpi=(600, 600))
        page.close()
        cls.scan_600dpi_bytes = buf.getvalue()

    def setUp(self):
        app.testing = True
        self.client = app.test_client()

    def tearDown(self):
        _reset_ocr_engine_state()

    def test_600dpi_34mp_jpeg_draft_downsampled_and_ocr_e2e(self):
        self.assertLess(len(self.scan_600dpi_bytes), 10 * 1024 * 1024)
        pil_img, fmt, orig_size, meta = _decode_and_prepare_image_with_meta(self.scan_600dpi_bytes)
        try:
            self.assertEqual(fmt, 'JPEG')
            self.assertEqual(orig_size, (4960, 7014))
            self.assertEqual(meta['original_pixels'], 34_789_440)
            self.assertGreaterEqual(meta['jpeg_draft_divisor'], 2)
            self.assertLessEqual(meta['decoded_pixels'], 25_000_000)
            self.assertEqual(pil_img.size, (1556, 2200))
            self.assertEqual(pil_img.mode, 'RGB')
            self.assertTrue(meta['optimized'])
            orig_ratio = orig_size[0] / float(orig_size[1])
            prep_ratio = pil_img.width / float(pil_img.height)
            self.assertAlmostEqual(orig_ratio, prep_ratio, places=2)
        finally:
            pil_img.close()

        # End-to-end /api/ocr/preflight -> 200 with image_optimization
        pre_resp = self.client.post(
            '/api/ocr/preflight',
            data={'image': (io.BytesIO(self.scan_600dpi_bytes), 'scan_600dpi.jpg')},
            content_type='multipart/form-data',
        )
        self.assertEqual(pre_resp.status_code, 200)
        pre_json = pre_resp.get_json()
        self.assertTrue(pre_json['success'])
        self.assertTrue(pre_json['image_optimization']['optimized'])
        self.assertEqual(pre_json['image_optimization']['prepared_size'], [1556, 2200])

        # End-to-end /api/ocr/document -> 200 with Tamil OCR text
        doc_resp = self.client.post(
            '/api/ocr/document',
            data={'image': (io.BytesIO(self.scan_600dpi_bytes), 'scan_600dpi.jpg')},
            content_type='multipart/form-data',
        )
        self.assertEqual(doc_resp.status_code, 200)
        doc_json = doc_resp.get_json()
        self.assertTrue(doc_json['success'])
        self.assertEqual(doc_json['image_optimization']['original_size'], [4960, 7014])
        self.assertEqual(doc_json['image_optimization']['prepared_size'], [1556, 2200])
        self.assertGreaterEqual(doc_json['total_lines'], 1)
        self.assertTrue(len(doc_json['full_text'].strip()) > 0)

    def test_exif_orientation_preserved_on_normal_and_600dpi_jpeg(self):
        # 7014x4960 stored landscape with EXIF Orientation=6 (rotate 90 CW -> portrait 1556x2200)
        raw_page = Image.new('RGB', (7014, 4960), (255, 255, 255))
        exif = Image.Exif()
        exif[274] = 6
        buf = io.BytesIO()
        raw_page.save(buf, format='JPEG', quality=75, exif=exif.tobytes())
        raw_page.close()

        prepared, fmt, _, meta = _decode_and_prepare_image_with_meta(buf.getvalue())
        try:
            self.assertEqual(fmt, 'JPEG')
            self.assertGreaterEqual(meta['jpeg_draft_divisor'], 2)
            # After EXIF transpose, height must be 2200 and width 1556 (portrait)
            self.assertEqual(prepared.size, (1556, 2200))
        finally:
            prepared.close()

    def test_extreme_jpeg_bomb_header_and_byte_limit_blocked_with_413(self):
        # Synthesize a tiny valid SOF0 JPEG header claiming 11000 x 11000 = 121 MP (> 100 MP cap)
        tiny_jpg = io.BytesIO()
        Image.new('RGB', (16, 16), (255, 255, 255)).save(tiny_jpg, format='JPEG')
        raw = bytearray(tiny_jpg.getvalue())
        sof0_idx = raw.find(b'\xff\xc0')
        self.assertGreater(sof0_idx, 0)
        raw[sof0_idx + 5:sof0_idx + 9] = struct.pack('>HH', 11000, 11000)
        with self.assertRaises(_PayloadTooLargeError):
            _decode_and_prepare_image(bytes(raw))

        # Byte upload exceeding MAX_CONTENT_LENGTH (10 MB) -> 413
        too_many_bytes = b'\x89PNG\r\n\x1a\n' + (b'\x00' * (10 * 1024 * 1024 + 64))
        resp = self.client.post(
            '/api/ocr/document',
            data={'image': (io.BytesIO(too_many_bytes), 'huge.png')},
            content_type='multipart/form-data',
        )
        self.assertEqual(resp.status_code, 413)

    def test_invalid_headers_and_unmodified_normal_image_metadata(self):
        # Truncated JPEG header -> 400 on /api/ocr/document
        bad_jpg = b'\xff\xd8\xff\xe0\x00\x10JFIF_CORRUPT'
        bad_resp = self.client.post(
            '/api/ocr/document',
            data={'image': (io.BytesIO(bad_jpg), 'broken.jpg')},
            content_type='multipart/form-data',
        )
        self.assertEqual(bad_resp.status_code, 400)

        # Normal small BMP should report optimized=False (never falsely claims optimization)
        bmp_buf = io.BytesIO()
        Image.new('RGB', (300, 180), (255, 255, 255)).save(bmp_buf, format='BMP')
        prep, fmt, orig_size, meta = _decode_and_prepare_image_with_meta(bmp_buf.getvalue())
        try:
            self.assertEqual(fmt, 'BMP')
            self.assertEqual(orig_size, (300, 180))
            self.assertFalse(meta['optimized'])
            self.assertEqual(meta['jpeg_draft_divisor'], 1)
        finally:
            prep.close()

    def test_concurrent_preflight_uploads_safe(self):
        statuses = []
        lock = threading.Lock()
        barrier = threading.Barrier(4)

        def worker():
            client = app.test_client()
            barrier.wait()
            resp = client.post(
                '/api/ocr/preflight',
                data={'image': (io.BytesIO(self.scan_600dpi_bytes), 'concurrent_600dpi.jpg')},
                content_type='multipart/form-data',
            )
            with lock:
                statuses.append((resp.status_code, bool(resp.get_json().get('success'))))

        threads = [threading.Thread(target=worker) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(statuses), 4)
        self.assertTrue(all(code == 200 and ok for code, ok in statuses), statuses)


if __name__ == '__main__':
    unittest.main()
