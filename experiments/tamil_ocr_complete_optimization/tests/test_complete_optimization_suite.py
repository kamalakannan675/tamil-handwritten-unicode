"""Complete Optimization Integration & API Validation Tests (Sections 9, 12, 13, 14)."""

import base64
import concurrent.futures
import io
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import docx
import numpy as np
import pdfplumber
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from app.main import app
from src.ocr.page_segmentation import PageSegmenter, reattach_adjacent_ascender_bands


class TestCompleteSegmentationImprovements(unittest.TestCase):
    def test_reattach_adjacent_ascender_merges_1px_sliver_only(self):
        binary = np.zeros((300, 500), dtype=np.uint8)
        # Line 0: tall major line
        binary[30:110, 40:420] = 1
        # Sliver directly 1px above Line 1 (sparse upper ascender dots)
        binary[130:142, 50:120:6] = 1
        # Line 1: tall major line at y=143..223 (1px gap)
        binary[143:223, 40:420] = 1
        # Genuine compact line separated by 5px gap below Line 1 (e.g., numeral line)
        binary[228:240, 60:180:4] = 1

        bounds = [(30, 110), (130, 142), (143, 223), (228, 240)]
        merged = reattach_adjacent_ascender_bands(binary, bounds, max_gap_px=2)
        self.assertEqual(merged, [(30, 110), (130, 223), (228, 240)])

    def test_enhanced_page_segmenter_eliminates_false_lines_on_pop_a(self):
        seg = PageSegmenter(enhanced_segmentation=True)
        expected_lines = {
            "sample_1/sample_1.jpg": 3,
            "sample_2/sample_2.jpg": 3,
            "sample_3/sample_3.jpg": 5,
            "sample_5/sample_5.jpg": 3,
            "sample_6/sample_6.jpg": 4,
        }
        base_dir = REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change"
        for rel, exp_count in expected_lines.items():
            img = Image.open(base_dir / rel).convert("RGB")
            lines = seg.process_page(img)
            self.assertEqual(len(lines), exp_count, f"{rel} expected {exp_count} lines, got {len(lines)}")

    def test_kaggle_finetuned_candidate_loads_and_recognizes(self):
        cand_ckpt = Path(__file__).resolve().parents[1] / "checkpoints" / "finetuned_candidate" / "best_model_finetuned.pt"
        if not cand_ckpt.exists():
            self.skipTest("Kaggle fine-tuned checkpoint not downloaded locally (ignored binary).")
        from src.ocr.full_page_ocr import TamilFullPageOCR
        ocr = TamilFullPageOCR(
            checkpoint_path=str(cand_ckpt),
            vocab_path=str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"),
            device="cpu",
            enhanced_segmentation=True,
        )
        self.assertEqual(ocr.num_classes, 73)
        smp2 = REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change" / "sample_2" / "sample_2.jpg"
        res = ocr.process_document(Image.open(smp2).convert("RGB"), enable_word_refusion=False)
        self.assertEqual(res.get("total_lines"), 3)
        self.assertIn("திருபுவனம்" if False else "திருக்குறள்", res.get("full_text", ""))


class TestCompleteWebsiteAndAPIEndpoints(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()
        self.sample_dir = REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change"

    def test_frontend_html_and_js_contract_parity(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        html = res.data.decode("utf-8")
        for elem_id in [
            "dropzone", "file-input", "recognize-doc-btn", "preflight-alert",
            "tamil-editor", "copy-btn", "export-txt-btn", "export-docx-btn", "export-pdf-btn",
        ]:
            self.assertIn(f'id="{elem_id}"', html)
        js_text = (REPO_ROOT / "app" / "static" / "js" / "app.js").read_text(encoding="utf-8")
        for endpoint in ["/api/ocr/preflight", "/api/ocr/document", "/api/export/txt", "/api/export/docx", "/api/export/pdf"]:
            self.assertIn(endpoint, js_text)

    def test_health_and_diagnostic_routes(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        h_res = self.client.get("/api/health")
        self.assertEqual(h_res.status_code, 200)
        h_json = h_res.get_json()
        self.assertEqual(h_json.get("status"), "healthy")
        self.assertTrue(h_json.get("ocr_engine_loaded"))
        self.assertEqual(h_json.get("num_classes"), 156)

        ts_res = self.client.get("/api/ocr/test_sample")
        self.assertEqual(ts_res.status_code, 200)
        self.assertTrue(ts_res.get_json().get("success"))

    def test_predict_and_document_base64_and_error_journeys(self):
        # 1. Invalid / empty / unsupported payloads
        self.assertEqual(self.client.post("/api/predict", data={}).status_code, 400)
        self.assertEqual(self.client.post("/api/ocr/document", data={"image": (io.BytesIO(b"x"), "bad.gif")}).status_code, 400)
        self.assertEqual(self.client.post("/api/ocr/document", data={"image": (io.BytesIO(b""), "empty.png")}).status_code, 400)
        self.assertEqual(self.client.post("/api/ocr/preflight", data={"image": (io.BytesIO(b"corrupt"), "bad.jpg")}).status_code, 200)

        # 2. Blank synthetic image handled gracefully
        blank = Image.new("RGB", (300, 120), color=(255, 255, 255))
        buf = io.BytesIO()
        blank.save(buf, format="PNG")
        b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

        pred_res = self.client.post("/api/predict", json={"image": b64})
        self.assertEqual(pred_res.status_code, 200)
        self.assertTrue(pred_res.get_json().get("success"))

        doc_res = self.client.post("/api/ocr/document", json={"image": b64})
        self.assertEqual(doc_res.status_code, 200)
        self.assertTrue(doc_res.get_json().get("success"))

        # 3. Export routes roundtrip cleanly on Tamil Unicode
        tamil_txt = "அகர முதல எழுத்தெல்லாம் ஆதி\nபகவன் முதற்றே உலகு"
        t_res = self.client.post("/api/export/txt", json={"text": tamil_txt})
        self.assertEqual(t_res.status_code, 200)
        self.assertEqual(t_res.data.decode("utf-8"), tamil_txt)

        d_res = self.client.post("/api/export/docx", json={"text": tamil_txt})
        self.assertEqual(d_res.status_code, 200)
        doc = docx.Document(io.BytesIO(d_res.data))
        self.assertIn("அகர", "\n".join(p.text for p in doc.paragraphs))

        p_res = self.client.post("/api/export/pdf", json={"text": tamil_txt})
        self.assertEqual(p_res.status_code, 200)
        with pdfplumber.open(io.BytesIO(p_res.data)) as pdf:
            self.assertTrue(len(pdf.pages[0].extract_text()) > 0)

    def test_large_image_handled_within_limit(self):
        img_path = self.sample_dir / "sample_5" / "sample_5.jpg"
        with open(img_path, "rb") as f:
            raw = f.read()
        res = self.client.post("/api/ocr/preflight", data={"image": (io.BytesIO(raw), "sample_5.jpg")})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data.get("can_proceed"))
        self.assertGreaterEqual(data.get("line_count", 0), 3)
        # Verify >10 MB payload rejected cleanly by Flask MAX_CONTENT_LENGTH
        oversized = io.BytesIO(b"\x00" * (10 * 1024 * 1024 + 64))
        ov_res = self.client.post("/api/ocr/document", data={"image": (oversized, "huge.jpg")})
        self.assertEqual(ov_res.status_code, 200)
        ov_json = ov_res.get_json()
        self.assertFalse(ov_json.get("success"))
        self.assertIn("413", ov_json.get("error", ""))
        ov_pred = self.client.post("/api/predict", data={"image": (io.BytesIO(b"\x00" * (10 * 1024 * 1024 + 64)), "huge.jpg")})
        self.assertEqual(ov_pred.status_code, 500)
        self.assertIn("413", ov_pred.get_json().get("error", ""))


if __name__ == "__main__":
    unittest.main()
