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

from app.main import app
from app.unicode_converter import export_to_docx, export_to_pdf, export_to_txt, sanitize_export_text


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
