"""
test_hardening_and_ux_fixes.py - Regression tests for Phase 7 fixes.

Covers:
1. XML-invalid ASCII control character stripping in DOCX/TXT/PDF exports.
2. Control-character-only export payloads rejected cleanly with HTTP 400.
3. Literal '$' signs preserved in PDF export (parse_math=False, no mathtext glyph corruption).
4. Baseline HTTP security headers (X-Content-Type-Options, X-Frame-Options, Referrer-Policy).
5. Accessibility & UX guards (aria-label on #tamil-editor, min-width: 0 on .panel, clearPreviewState, isExporting).
"""

import io
import os
import sys
import unittest
import warnings

import docx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from unittest.mock import patch

from app.main import app
from app.unicode_converter import (
    _pdf_style_flags_compat,
    export_to_docx,
    export_to_pdf,
    export_to_txt,
    reorder_tamil_visual_to_logical,
    sanitize_export_text,
)


class TestHardeningAndUXFixes(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_sanitize_export_text_preserves_tamil_and_newlines(self):
        raw = "தமிழ்\x00 கதை\x07\nஇரண்டாம்\tவரி\x1f"
        cleaned = sanitize_export_text(raw)
        self.assertEqual(cleaned, "தமிழ் கதை\nஇரண்டாம்\tவரி")

    def test_docx_export_handles_control_characters_safely(self):
        resp = self.client.post("/api/export/docx", json={"text": "தமிழ்\x00கதை\x0bவரி"})
        self.assertEqual(resp.status_code, 200)
        doc = docx.Document(io.BytesIO(resp.data))
        joined = "\n".join(p.text for p in doc.paragraphs)
        self.assertIn("தமிழ்கதைவரி", joined)

    def test_control_char_only_export_rejected_400(self):
        resp = self.client.post("/api/export/docx", json={"text": "\x00\x07\x1f"})
        self.assertEqual(resp.status_code, 400)

    def test_txt_export_handles_control_characters(self):
        buf = export_to_txt("தமிழ்\x00நூல்\r\nபக்கம்")
        self.assertEqual(buf.getvalue().decode("utf-8"), "தமிழ்நூல்\nபக்கம்")

    def test_pdf_export_preserves_literal_dollars_without_mathtext_fallback(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            buf = export_to_pdf("விலை $100 மற்றும் $200 அல்லது $\\test", title="Budget $50")
            raw = buf.getvalue()
        self.assertTrue(raw.startswith(b"%PDF-"))
        # Matplotlib math parser warns about missing 'rm' glyph when math mode triggers on Tamil text
        rm_warnings = [str(w.message) for w in caught if "Font 'rm'" in str(w.message)]
        self.assertEqual(rm_warnings, [], f"Unexpected mathtext fallback warnings: {rm_warnings}")

    def test_pdf_export_style_flags_high_order_bits_compatibility(self):
        import matplotlib.backends.backend_pdf as bpdf
        import matplotlib.ft2font as ft2font
        import pypdfium2 as pdfium

        StyleFlags = ft2font.StyleFlags

        # 1. Reproduce original Matplotlib 3.10.0 enum failure outside the compat scope
        with self.assertRaises(ValueError):
            StyleFlags(589824)

        # 2. Verify high-order bits (>= bit 16) are masked cleanly while italic/bold bits survive
        with _pdf_style_flags_compat():
            self.assertEqual(StyleFlags(589824), StyleFlags.NORMAL)
            sf_italic = StyleFlags(589824 | StyleFlags.ITALIC.value)
            self.assertEqual(sf_italic, StyleFlags.ITALIC)
            self.assertIn(StyleFlags.ITALIC, sf_italic)
            sf_bold = StyleFlags(589824 | StyleFlags.BOLD.value)
            self.assertEqual(sf_bold, StyleFlags.BOLD)
            self.assertIn(StyleFlags.BOLD, sf_bold)
            sf_both = StyleFlags(589824 | StyleFlags.ITALIC.value | StyleFlags.BOLD.value)
            self.assertEqual(sf_both, StyleFlags.ITALIC | StyleFlags.BOLD)
            for invalid_val in (4, 8, 589824 | 4):
                with self.assertRaises(ValueError):
                    StyleFlags(invalid_val)

        # 3. Verify no global monkey-patch persists after exiting the compat guard
        with self.assertRaises(ValueError):
            StyleFlags(589824)

        # 4. Simulate Matplotlib 3.10.0 unmasked FT2Font.style_flags during full PDF export
        orig_get_font = bpdf.get_font

        class _UnmaskedStyleFontProxy:
            def __init__(self, inner):
                self._inner = inner

            def __getattr__(self, name):
                return getattr(self._inner, name)

            @property
            def style_flags(self):
                return StyleFlags(589824 | self._inner.style_flags.value)

        def _simulated_mpl310_get_font(*args, **kwargs):
            return _UnmaskedStyleFontProxy(orig_get_font(*args, **kwargs))

        # Confirm the simulated 3.10.0 font fails without the compatibility guard
        unmasked_proxy = _simulated_mpl310_get_font(
            os.path.join(ROOT, "app", "static", "fonts", "NotoSansTamil-Regular.ttf")
        )
        with self.assertRaises(ValueError):
            _ = unmasked_proxy.style_flags

        sample_text = "தமிழ் வாழ்க\nஸ்ரீ ராம ஜெயம்\nஅம்மா அப்பா தம்பி"
        with patch.object(bpdf, "get_font", side_effect=_simulated_mpl310_get_font):
            pdf_bytes = export_to_pdf(sample_text, title="StyleFlags Compat Test").getvalue()

        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertIn(b"/FontFile2", pdf_bytes)
        self.assertIn(b"/ToUnicode", pdf_bytes)

        pdoc = pdfium.PdfDocument(pdf_bytes)
        self.assertEqual(len(pdoc), 1)
        raw_extracted = pdoc[0].get_textpage().get_text_bounded()
        candidates = (raw_extracted, reorder_tamil_visual_to_logical(raw_extracted))
        expected_phrases = ("தமிழ் வாழ்க", "ஸ்ரீ ராம ஜெயம்")
        self.assertTrue(
            any(all(phrase in cand for phrase in expected_phrases) for cand in candidates),
            f"Expected {expected_phrases} in consistent extracted PDF text (raw={raw_extracted!r})",
        )
        rendered = pdoc[0].render(scale=1.2).to_pil().convert("L")
        lo, hi = rendered.getextrema()
        self.assertLess(lo, hi)

        # Ensure malformed/missing/cross-contaminated strings fail the dual-order check
        for bad_text in (
            "தமிழ் வாழ்க\nஸ்ரீ ராம ஜயெம்",
            "தமிழ் வாழ்க\nவரிசை நான்கு காடு",
            "தமிழ் வாழ்க",
        ):
            bad_cands = (bad_text, reorder_tamil_visual_to_logical(bad_text))
            self.assertFalse(any(all(p in c for p in expected_phrases) for c in bad_cands))

        # 5. Still clean outside export_to_pdf after simulated run
        with self.assertRaises(ValueError):
            StyleFlags(589824)

    def test_pdf_style_flags_compat_nesting_exception_and_thread_isolation(self):
        import concurrent.futures
        import threading
        import matplotlib.backends.backend_pdf as bpdf
        import matplotlib.ft2font as ft2font
        import app.unicode_converter as uc

        StyleFlags = ft2font.StyleFlags

        # 1. Nested calls + exception unwinding restores StyleFlags cleanly
        with self.assertRaises(RuntimeError):
            with _pdf_style_flags_compat():
                self.assertEqual(StyleFlags(589824), StyleFlags.NORMAL)
                with _pdf_style_flags_compat():
                    self.assertEqual(StyleFlags(589824 | StyleFlags.ITALIC.value), StyleFlags.ITALIC)
                    raise RuntimeError("simulated inner failure")

        self.assertEqual(uc._style_flags_compat_depth, 0)
        self.assertNotIn("_missing_", StyleFlags.__dict__)
        with self.assertRaises(ValueError):
            StyleFlags(589824)

        # 2. Unrelated concurrent thread does NOT observe compat override while active in caller thread
        barrier = threading.Barrier(2, timeout=5.0)
        unrelated_result = []

        def _unrelated_worker():
            barrier.wait()
            try:
                StyleFlags(589824)
                unrelated_result.append("NO_ERROR")
            except ValueError:
                unrelated_result.append("VALUE_ERROR")
            barrier.wait()

        t = threading.Thread(target=_unrelated_worker)
        t.start()
        try:
            with _pdf_style_flags_compat():
                barrier.wait()
                caller_flag = StyleFlags(589824 | StyleFlags.BOLD.value)
                barrier.wait()
                self.assertEqual(caller_flag, StyleFlags.BOLD)
        finally:
            t.join(timeout=5.0)

        self.assertEqual(unrelated_result, ["VALUE_ERROR"])
        self.assertEqual(uc._style_flags_compat_depth, 0)

        # 3. Concurrent PDF exports + font property resolution under simulated 3.10.0 StyleFlags
        orig_get_font = bpdf.get_font

        class _UnmaskedProxy:
            def __init__(self, inner):
                self._inner = inner

            def __getattr__(self, name):
                return getattr(self._inner, name)

            @property
            def style_flags(self):
                return StyleFlags(589824 | self._inner.style_flags.value)

        def _sim_get_font(*args, **kwargs):
            return _UnmaskedProxy(orig_get_font(*args, **kwargs))

        def _worker(idx):
            prop = uc._get_tamil_font_properties()
            self.assertIsNotNone(prop)
            buf = export_to_pdf(f"வரி {idx}: தமிழ் எழுத்து", title=f"Thread {idx}")
            raw = buf.getvalue()
            self.assertTrue(raw.startswith(b"%PDF-"))
            self.assertIn(b"/FontFile2", raw)
            return len(raw)

        with patch.object(bpdf, "get_font", side_effect=_sim_get_font):
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
                sizes = list(ex.map(_worker, range(4)))
        self.assertTrue(all(s > 1000 for s in sizes))
        self.assertEqual(uc._style_flags_compat_depth, 0)
        with self.assertRaises(ValueError):
            StyleFlags(589824)

    def test_security_headers_present(self):
        for route in ("/", "/health", "/api/health"):
            res = self.client.get(route)
            self.assertEqual(res.headers.get("X-Content-Type-Options"), "nosniff")
            self.assertEqual(res.headers.get("X-Frame-Options"), "SAMEORIGIN")
            self.assertEqual(res.headers.get("Referrer-Policy"), "same-origin")
        idx = self.client.get("/")
        self.assertIn("no-store", idx.headers.get("Cache-Control", ""))

    def test_frontend_accessibility_and_ux_guards(self):
        html = self.client.get("/").data.decode("utf-8")
        self.assertIn('id="tamil-editor"', html)
        self.assertIn('aria-label="Recognized Tamil Unicode text editor"', html)

        with open(os.path.join(ROOT, "app", "static", "css", "style.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertIn("min-width: 0;", css)

        with open(os.path.join(ROOT, "app", "static", "js", "app.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn("clearPreviewState", js)
        self.assertIn("isExporting", js)
        self.assertIn("replaceUploadBtn.textContent = 'Replace Image'", js)


if __name__ == "__main__":
    unittest.main()
