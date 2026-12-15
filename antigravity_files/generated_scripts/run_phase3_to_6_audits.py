"""
run_phase3_to_6_audits.py - Evidence-driven Reliability, Performance, and Security audit harness
for Tamil Handwritten OCR (saves results to antigravity_files/test_results/).
"""

import io
import json
import os
import resource
import sys
import time
import unicodedata
import zipfile

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from PIL import Image
import docx
from app.main import app, _reset_ocr_engine_state, get_full_page_ocr_engine


def _read_vmhwm_mb():
    try:
        with open("/proc/self/status", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmHWM:") or line.startswith("VmRSS:"):
                    if line.startswith("VmHWM:"):
                        kb = int(line.split()[1])
                        return round(kb / 1024.0, 2)
    except Exception:
        pass
    ru = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(ru / 1024.0, 2)


def _read_vmrss_mb():
    try:
        with open("/proc/self/status", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return round(int(line.split()[1]) / 1024.0, 2)
    except Exception:
        pass
    return None


def main():
    _reset_ocr_engine_state()
    client = app.test_client()

    reliability = {"upload_validation": {}, "exports": {}, "repeated_uploads": [], "security": {}}
    perf = {"rss_before_mb": _read_vmrss_mb(), "hwm_before_mb": _read_vmhwm_mb(), "pages": []}

    # 1. Health & Diagnostics Security Check
    r_h = client.get("/health")
    t0 = time.perf_counter()
    r_ah = client.get("/api/health")
    init_sec = round(time.perf_counter() - t0, 3)
    perf["model_init_sec"] = init_sec
    perf["rss_after_model_mb"] = _read_vmrss_mb()
    perf["hwm_after_model_mb"] = _read_vmhwm_mb()

    # Check diagnostic route with TESTING=False vs True
    prev_testing = app.testing
    app.testing = False
    r_diag_prod = client.get("/api/ocr/test_sample")
    app.testing = prev_testing

    # 2. Upload & Format Validation Matrix
    def _post_doc(content: bytes, filename: str, endpoint: str = "/api/ocr/document"):
        return client.post(
            endpoint,
            data={"image": (io.BytesIO(content), filename)},
            content_type="multipart/form-data",
        )

    buf_png = io.BytesIO()
    Image.new("RGBA", (120, 64), (255, 255, 255, 128)).save(buf_png, format="PNG")
    rgba_bytes = buf_png.getvalue()

    buf_bmp = io.BytesIO()
    Image.new("L", (120, 64), 255).save(buf_bmp, format="BMP")
    bmp_bytes = buf_bmp.getvalue()

    buf_big = io.BytesIO()
    Image.new("L", (12001, 40), 255).save(buf_big, format="PNG")
    oversize_edge_bytes = buf_big.getvalue()

    checks = {
        "health_status": r_h.status_code,
        "api_health_status": r_ah.status_code,
        "api_health_headers": dict(r_ah.headers),
        "diag_route_in_prod_status": r_diag_prod.status_code,
        "empty_upload_status": _post_doc(b"", "empty.png").status_code,
        "no_filename_status": _post_doc(rgba_bytes, "").status_code,
        "traversal_filename_rgba_png": _post_doc(rgba_bytes, "../../evil/name.png").status_code,
        "bad_ext_txt_status": _post_doc(b"hello", "test.txt").status_code,
        "svg_disguised_as_png_status": _post_doc(b"<svg onload=alert(1)></svg>", "xss.png").status_code,
        "corrupt_jpg_status": _post_doc(b"\xff\xd8\xff\xe0CORRUPT", "broken.jpg").status_code,
        "preflight_corrupt_jpg_status": _post_doc(b"\xff\xd8\xff\xe0CORRUPT", "broken.jpg", "/api/ocr/preflight").status_code,
        "oversize_edge_12001px_status": _post_doc(oversize_edge_bytes, "wide.png").status_code,
        "bmp_grayscale_status": _post_doc(bmp_bytes, "gray.bmp").status_code,
        "retired_predict_status": _post_doc(bmp_bytes, "gray.bmp", "/api/predict").status_code,
    }
    reliability["upload_validation"] = checks

    # 3. Real-World 4-Page Sequential OCR + Export Consistency + Memory Audit
    rw_zip = os.path.join(ROOT_DIR, "tests", "fixtures", "real_world_600dpi", "Full_page_sample_test_newest.zip")
    prev_enh_hashes = []
    if os.path.isfile(rw_zip):
        with zipfile.ZipFile(rw_zip, "r") as zf:
            for sid in (1, 2, 3, 4):
                member = f"Full_page_sample_{sid}/Full_page_sample_{sid}.jpg"
                img_bytes = zf.read(member)

                t_pre0 = time.perf_counter()
                r_pre = client.post(
                    "/api/ocr/preflight",
                    data={"image": (io.BytesIO(img_bytes), f"Full_page_sample_{sid}.jpg")},
                    content_type="multipart/form-data",
                )
                dt_pre = round(time.perf_counter() - t_pre0, 3)

                t_ocr0 = time.perf_counter()
                r_doc = client.post(
                    "/api/ocr/document",
                    data={"image": (io.BytesIO(img_bytes), f"Full_page_sample_{sid}.jpg")},
                    content_type="multipart/form-data",
                )
                dt_ocr = round(time.perf_counter() - t_ocr0, 3)
                doc_json = r_doc.get_json()
                enh_text = doc_json["enhanced_text"]
                enh_sha = doc_json["enhanced_text_sha256"]
                prev_enh_hashes.append(enh_sha)

                # Test TXT, DOCX, PDF exports using current text (+ user edit suffix test on sample 1)
                test_text = enh_text + ("\n\nகூடுதல் திருத்தம்" if sid == 1 else "")
                t_txt0 = time.perf_counter()
                r_txt = client.post("/api/export/txt", json={"text": test_text})
                dt_txt = round(time.perf_counter() - t_txt0, 3)

                t_docx0 = time.perf_counter()
                r_docx = client.post("/api/export/docx", json={"text": test_text})
                dt_docx = round(time.perf_counter() - t_docx0, 3)

                t_pdf0 = time.perf_counter()
                r_pdf = client.post("/api/export/pdf", json={"text": test_text})
                dt_pdf = round(time.perf_counter() - t_pdf0, 3)

                txt_decoded = r_txt.data.decode("utf-8")
                d_doc = docx.Document(io.BytesIO(r_docx.data))
                docx_paras = [p.text for p in d_doc.paragraphs if p.text.strip()]
                pdf_header_ok = r_pdf.data.startswith(b"%PDF-")

                perf["pages"].append({
                    "sample_id": sid,
                    "input_bytes": len(img_bytes),
                    "image_optimization": doc_json.get("image_optimization"),
                    "preflight_status": r_pre.status_code,
                    "preflight_sec": dt_pre,
                    "ocr_status": r_doc.status_code,
                    "ocr_sec": dt_ocr,
                    "total_lines": doc_json.get("total_lines"),
                    "total_words": doc_json.get("total_words"),
                    "txt_sec": dt_txt,
                    "docx_sec": dt_docx,
                    "pdf_sec": dt_pdf,
                    "rss_mb": _read_vmrss_mb(),
                    "hwm_mb": _read_vmhwm_mb(),
                })
                reliability["repeated_uploads"].append({
                    "sample_id": sid,
                    "request_id": doc_json.get("request_id"),
                    "image_sha256": doc_json.get("image_sha256"),
                    "enhanced_text_sha256": enh_sha,
                    "txt_status": r_txt.status_code,
                    "txt_matches_edited_nfc": (txt_decoded == unicodedata.normalize("NFC", test_text)),
                    "docx_status": r_docx.status_code,
                    "docx_nonempty": len(docx_paras) > 2,
                    "docx_edit_reflected": ("கூடுதல் திருத்தம்" in "\n".join(docx_paras)) if sid == 1 else True,
                    "pdf_status": r_pdf.status_code,
                    "pdf_valid_header": pdf_header_ok,
                    "pdf_bytes": len(r_pdf.data),
                    "anomalies_count": len(doc_json.get("anomalies", [])),
                })

    reliability["distinct_4_outputs"] = len(set(prev_enh_hashes)) == 4
    reliability["exports"]["empty_txt_status"] = client.post("/api/export/txt", json={"text": "   "}).status_code
    reliability["exports"]["invalid_json_txt_status"] = client.post("/api/export/txt", json=[]).status_code
    reliability["exports"]["overlimit_txt_status"] = client.post("/api/export/txt", json={"text": "அ" * 500001}).status_code

    # Security header checks
    idx_resp = client.get("/")
    reliability["security"] = {
        "index_status": idx_resp.status_code,
        "index_headers": dict(idx_resp.headers),
        "has_x_content_type_options": "X-Content-Type-Options" in idx_resp.headers,
        "has_x_frame_options": "X-Frame-Options" in idx_resp.headers,
        "has_referrer_policy": "Referrer-Policy" in idx_resp.headers,
        "has_cache_control_no_store": "no-store" in idx_resp.headers.get("Cache-Control", ""),
        "debug_enabled": bool(app.debug),
    }

    res_dir = os.path.join(ROOT_DIR, "antigravity_files", "test_results")
    os.makedirs(res_dir, exist_ok=True)
    with open(os.path.join(res_dir, "reliability_results.json"), "w", encoding="utf-8") as f:
        json.dump(reliability, f, ensure_ascii=False, indent=2)
    with open(os.path.join(res_dir, "performance_results.json"), "w", encoding="utf-8") as f:
        json.dump(perf, f, ensure_ascii=False, indent=2)

    # Also write security summary json
    sec_summary = {
        "upload_security": {k: checks[k] for k in (
            "empty_upload_status", "no_filename_status", "traversal_filename_rgba_png",
            "bad_ext_txt_status", "svg_disguised_as_png_status", "corrupt_jpg_status",
            "oversize_edge_12001px_status", "diag_route_in_prod_status"
        )},
        "response_headers": reliability["security"],
        "export_limits": reliability["exports"],
    }
    with open(os.path.join(res_dir, "security_results.json"), "w", encoding="utf-8") as f:
        json.dump(sec_summary, f, ensure_ascii=False, indent=2)

    print("AUDITS_DONE")
    print(json.dumps({"perf_hwm_mb": perf["hwm_after_model_mb"], "pages": len(perf["pages"]), "distinct_4": reliability["distinct_4_outputs"]}, indent=2))


if __name__ == "__main__":
    main()
