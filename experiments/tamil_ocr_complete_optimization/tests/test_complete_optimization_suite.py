"""Complete Optimization Integration & API Validation Tests (Sections 9, 12, 13, 14)."""

import base64
import concurrent.futures
import hashlib
import io
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import docx
import numpy as np
import pdfplumber
import torch
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

import app.main as main_mod
from app.main import app
from src.data.vocab import TamilCTCCharacterVocabulary, repair_geminate_virama
from src.inference.ctc_decoder import ctc_greedy_decode, compute_ctc_word_confidence
from src.ocr.full_page_ocr import (
    TamilFullPageOCR,
    is_enhanced_preprocessing_enabled,
    validate_tamil_unicode_sequence,
)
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


class TestPhase7VerificationAndParity(unittest.TestCase):
    def test_inference_only_checkpoint_loads_and_matches_full_checkpoint(self):
        ckpt_dir = Path(__file__).resolve().parents[1] / "checkpoints" / "finetuned_candidate"
        inf_ckpt = ckpt_dir / "best_model_finetuned_inference_only.pt"
        full_ckpt = ckpt_dir / "best_model_finetuned.pt"
        if not inf_ckpt.exists() or not full_ckpt.exists():
            self.skipTest("Fine-tuned candidate checkpoints not present locally.")

        vocab_path = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"
        payload = torch.load(inf_ckpt, map_location="cpu")
        self.assertIsInstance(payload, dict)
        self.assertIn("model_state_dict", payload)
        for forbidden in ("optimizer_state_dict", "scheduler_state_dict", "scaler_state_dict", "grad_scaler"):
            self.assertNotIn(forbidden, payload)
        self.assertEqual(payload.get("num_classes"), 73)
        expected_vocab_sha = hashlib.sha256(vocab_path.read_bytes()).hexdigest().upper()
        self.assertEqual(str(payload.get("vocab_sha256", "")).upper(), expected_vocab_sha)

        ocr_full = TamilFullPageOCR(
            checkpoint_path=str(full_ckpt),
            vocab_path=str(vocab_path),
            device="cpu",
            enhanced_segmentation=True,
        )
        ocr_inf = TamilFullPageOCR(
            checkpoint_path=str(inf_ckpt),
            vocab_path=str(vocab_path),
            device="cpu",
            enhanced_segmentation=True,
        )

        probe = torch.zeros((1, 1, 64, 128), dtype=torch.float32)
        probe[:, :, 20:44, 16:112] = 0.75
        with torch.no_grad():
            diff = float(torch.max(torch.abs(ocr_full.model(probe) - ocr_inf.model(probe))).item())
        self.assertEqual(diff, 0.0)

        smp2 = REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change" / "sample_2" / "sample_2.jpg"
        im = Image.open(smp2).convert("RGB")
        self.assertEqual(
            ocr_full.process_document(im, enable_word_refusion=False).get("full_text"),
            ocr_inf.process_document(im, enable_word_refusion=False).get("full_text"),
        )

    def test_unicode_validator_invalid_legitimate_and_mixed_sequences(self):
        invalid_cases = [
            "\u0bbf\u0b95",      # LEADING_COMBINING_MARK (vowel sign I at word start)
            "\u0bcd\u0b95",      # LEADING_COMBINING_MARK (virama at word start)
            "\u0b85\u0bbf\u0bb2\u0bcd",  # INVALID_VOWEL_COMBINATION (அி)
            "\u0b8e\u0bc6\u0bb2\u0bcd",  # INVALID_VOWEL_COMBINATION (எெ)
            "\u0b95\u0bcd\u0bcd",        # CONSECUTIVE_VIRAMA
            "\u0baa\u0bca\u0bbf\u0bb3",  # MULTIPLE_VOWEL_SIGNS (பொி)
            "\u0b89\u0bb2\u0bbe\u0bc1",  # MULTIPLE_VOWEL_SIGNS (உலாு)
        ]
        for bad in invalid_cases:
            snapshot = str(bad)
            anoms = validate_tamil_unicode_sequence(bad)
            self.assertGreater(len(anoms), 0, f"Expected anomaly for {bad!r}")
            self.assertEqual(bad, snapshot)

        valid_cases = [
            "",
            "திருக்குறள்",
            "எழுத்தெல்லாம்",
            "பொருளிலார்க்கு",
            "ஸ்ரீ",
            "க்ஷ",
            "இரவிக்னேஷ்வரன்",
            "௮ ௭",
            "தமிழ் OCR-2026, Test!",
        ]
        for ok in valid_cases:
            self.assertEqual(validate_tamil_unicode_sequence(ok), [], f"False positive anomaly on {ok!r}")

    def test_repair_geminate_virama_and_ctc_blank_collapse(self):
        self.assertEqual(repair_geminate_virama("திரு்குறள்"), "திருக்குறள்")
        self.assertEqual(repair_geminate_virama("அகர"), "அகர")
        # Never strip or alter unrepairable vowel anomalies
        self.assertEqual(repair_geminate_virama("\u0b85\u0bbf\u0bb2\u0bcd"), "\u0b85\u0bbf\u0bb2\u0bcd")

        vocab = TamilCTCCharacterVocabulary(str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"))
        idx_k = vocab.char2idx["க"]
        idx_m = vocab.char2idx["ம"]

        blank_logits = torch.full((6, 1, len(vocab)), -10.0)
        blank_logits[:, 0, 0] = 10.0
        self.assertEqual(ctc_greedy_decode(blank_logits, vocab, blank_idx=0), [""])

        seq_logits = torch.full((7, 1, len(vocab)), -10.0)
        for t, tok in enumerate([idx_k, idx_k, 0, idx_k, idx_m, idx_m, 0]):
            seq_logits[t, 0, tok] = 10.0
        self.assertEqual(ctc_greedy_decode(seq_logits, vocab, blank_idx=0), ["ககம"])

    def test_segmentation_edge_cases_and_missing_checkpoint_fallback(self):
        self.assertFalse(PageSegmenter().enhanced_segmentation)
        seg = PageSegmenter(enhanced_segmentation=True)

        blank = Image.new("RGB", (240, 80), color=(255, 255, 255))
        self.assertEqual(seg.process_page(blank), [])

        # Short single-word stroke + multi-word synthetic row with 1px isolated noise
        canvas = np.full((120, 600), 255, dtype=np.uint8)
        canvas[40:72, 30:110] = 0
        canvas[40:72, 260:360] = 0
        canvas[40:72, 480:560] = 0
        canvas[10, 200] = 0
        lines = seg.process_page(Image.fromarray(canvas, mode="L").convert("RGB"))
        self.assertEqual(len(lines), 1)
        self.assertGreaterEqual(len(lines[0]["words"]), 2)

        client = app.test_client()
        prev_engine = main_mod._full_page_ocr_engine
        prev_err = main_mod._ocr_load_error
        try:
            main_mod._full_page_ocr_engine = None
            with patch("app.main.os.path.exists", return_value=False):
                buf = io.BytesIO()
                blank.save(buf, format="PNG")
                buf.seek(0)
                res = client.post("/api/ocr/document", data={"image": (buf, "blank.png")})
                self.assertEqual(res.status_code, 200)
                body = res.get_json()
                self.assertFalse(body.get("success"))
                self.assertIn("could not be initialized", body.get("error", ""))
        finally:
            main_mod._full_page_ocr_engine = prev_engine
            main_mod._ocr_load_error = prev_err

    def test_enhanced_preprocessing_flag_and_shadowed_doc_recovery(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(is_enhanced_preprocessing_enabled())
            self.assertTrue(is_enhanced_preprocessing_enabled(True))
        with patch.dict(os.environ, {"ENABLE_ENHANCED_PREPROCESSING": "true"}):
            self.assertTrue(is_enhanced_preprocessing_enabled())
        with patch.dict(os.environ, {"ENABLE_ENHANCED_PREPROCESSING": "0"}):
            self.assertFalse(is_enhanced_preprocessing_enabled())

        ckpt_dir = Path(__file__).resolve().parents[1] / "checkpoints" / "finetuned_candidate"
        inf_ckpt = ckpt_dir / "best_model_finetuned_inference_only.pt"
        if not inf_ckpt.exists():
            self.skipTest("Fine-tuned inference-only checkpoint not present locally.")
        vocab_path = REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"

        # Clean-white fast path preserves native white-paper dataset scaling (raw gray -> BILINEAR)
        eng_base = TamilFullPageOCR(str(inf_ckpt), str(vocab_path), device="cpu", enhanced_segmentation=True, enhanced_preprocessing=False)
        eng_enh = TamilFullPageOCR(str(inf_ckpt), str(vocab_path), device="cpu", enhanced_segmentation=True, enhanced_preprocessing=True)
        self.assertFalse(eng_base.enhanced_preprocessing)
        self.assertTrue(eng_enh.enhanced_preprocessing)
        white_crop = Image.new("L", (96, 48), color=255)
        for y in range(12, 36):
            for x in range(20, 76):
                if (x + y) % 7 == 0:
                    white_crop.putpixel((x, y), 30)
        expected_w = max(16, int(round(96 * 64 / 48)))
        raw_resized = white_crop.resize((expected_w, 64), Image.Resampling.BILINEAR)
        expected_raw = torch.from_numpy((255.0 - np.array(raw_resized, dtype=np.float32)) / 255.0).unsqueeze(0).unsqueeze(0)
        self.assertEqual(float(torch.max(torch.abs(eng_enh.preprocess_word_crop(white_crop) - expected_raw)).item()), 0.0)

        # Out-of-domain shadowed photo U17_SMP_006 & thumbnail U17_SMP_009 recovery check
        smp6 = REPO_ROOT / "outputs" / "verification" / "sample_testing_after_pdf_change" / "sample_6" / "sample_6.jpg"
        res6 = eng_enh.process_document(Image.open(smp6).convert("RGB"), enable_word_refusion=False)
        self.assertLessEqual(len(res6["anomalies"]), 1)

        smp9 = REPO_ROOT / "outputs" / "verification" / "hand-written.png"
        res9 = eng_enh.process_document(Image.open(smp9).convert("RGB"), enable_word_refusion=False)
        self.assertEqual(res9["anomalies"], [])
        self.assertIn("திருக்குறள்", res9["full_text"])

    def test_exif_orientation_confidence_ui_and_no_traceback_leak(self):
        # 1. Word confidence heuristic separation
        vocab = TamilCTCCharacterVocabulary(str(REPO_ROOT / "reports" / "tamil_ctc_char_vocab.json"))
        sharp = torch.full((6, 1, len(vocab)), -12.0)
        sharp[1, 0, vocab.char2idx["க"]] = 10.0
        sharp[0, 0, 0] = 10.0
        sharp[2:, 0, 0] = 10.0
        conf_sharp = compute_ctc_word_confidence(sharp, blank_idx=0)
        self.assertGreater(conf_sharp["min_char_prob"], 0.99)
        self.assertFalse(conf_sharp["uncertain"])

        ambig = torch.zeros((4, 1, len(vocab)), dtype=torch.float32)
        ambig[1, 0, vocab.char2idx["க"]] = 0.6
        ambig[1, 0, vocab.char2idx["ச"]] = 0.4
        conf_ambig = compute_ctc_word_confidence(ambig, blank_idx=0)
        self.assertLess(conf_ambig["min_char_prob"], 0.85)
        self.assertTrue(conf_ambig["uncertain"])

        # 2. EXIF Orientation=6 rotation normalization in process_document & /api/ocr/document
        landscape = np.full((80, 220, 3), 255, dtype=np.uint8)
        landscape[30:50, 20:190] = 0
        rotated_90_ccw = Image.fromarray(landscape).rotate(90, expand=True)
        exif = rotated_90_ccw.getexif()
        exif[274] = 6  # EXIF Orientation 6 -> 90 deg CW needed to restore landscape
        jpg_buf = io.BytesIO()
        rotated_90_ccw.save(jpg_buf, format="JPEG", exif=exif.tobytes())
        jpg_buf.seek(0)

        client = app.test_client()
        doc_res = client.post("/api/ocr/document", data={"image": (jpg_buf, "exif_rot.jpg")})
        self.assertEqual(doc_res.status_code, 200)
        doc_json = doc_res.get_json()
        self.assertTrue(doc_json.get("success"))
        self.assertEqual(doc_json.get("image_size"), [220, 80])
        self.assertIn("uncertain_words_count", doc_json)
        self.assertIn("mean_word_confidence", doc_json)
        self.assertIn("enhanced_preprocessing", doc_json)

        # 3. Verify error JSON omits stack traceback and frontend wires advisory UI
        with patch.object(main_mod._full_page_ocr_engine, "process_document", side_effect=RuntimeError("boom_test")):
            tiny = io.BytesIO()
            Image.new("RGB", (40, 40), color=(255, 255, 255)).save(tiny, format="PNG")
            tiny.seek(0)
            err_res = client.post("/api/ocr/document", data={"image": (tiny, "err.png")})
            self.assertEqual(err_res.status_code, 200)
            err_json = err_res.get_json()
            self.assertFalse(err_json.get("success"))
            self.assertNotIn("traceback", err_json)

        html = client.get("/").data.decode("utf-8")
        self.assertIn('id="ocr-quality-advisory"', html)
        js_text = (REPO_ROOT / "app" / "static" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("ocr-quality-advisory", js_text)


if __name__ == "__main__":
    unittest.main()
