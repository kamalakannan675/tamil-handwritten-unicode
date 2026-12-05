"""
main.py - Flask Web Application for Tamil Handwritten Character Recognition.

Provides:
- GET / : Web user interface (Image upload, interactive canvas, result screen, exports)
- POST /api/predict : Character recognition endpoint (supports file upload & base64 canvas)
- POST /api/export/txt : UTF-8 Tamil text download
- POST /api/export/docx : Microsoft Word (.docx) download
- POST /api/export/pdf : PDF document download with Tamil font support
- GET /api/health : Application & model status
"""

import os
import sys
import io
import re
import base64
from datetime import datetime
import time
import uuid
import threading
import gc
try:
    import ctypes
    _libc = ctypes.CDLL('libc.so.6')
    def release_system_memory():
        gc.collect()
        try:
            _libc.malloc_trim(0)
        except Exception:
            pass
except Exception:
    def release_system_memory():
        gc.collect()


# Concurrency lock for OCR inference to protect memory on constrained instances
_ocr_processing_lock = threading.Lock()
from flask import Flask, render_template, request, jsonify, send_file
from PIL import Image, ImageOps

import torch
# Bound thread allocations for resource-constrained Render free-tier container (override via TORCH_NUM_THREADS)
try:
    _torch_threads = max(1, int(os.environ.get('TORCH_NUM_THREADS', '1')))
except ValueError:
    _torch_threads = 1
torch.set_num_threads(_torch_threads)
try:
    torch.set_num_interop_threads(1)
except Exception:
    pass

# Ensure project root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app.unicode_converter import export_to_txt, export_to_docx, export_to_pdf

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10 MB limit
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp'}
MAX_OCR_IMAGE_DIMENSION = max(800, int(os.environ.get('MAX_OCR_IMAGE_DIMENSION', '2200')))

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def _sanitize_public_error(exc: BaseException) -> str:
    """Return a concise error message without leaking internal filesystem paths."""
    msg = str(exc) or type(exc).__name__
    msg = re.sub(r'(?:[A-Za-z]:)?(?:[/\\][^/\\\s:\'"]+){2,}', '[internal-path]', msg)
    return msg


def _decode_and_prepare_image(image_bytes: bytes, max_dim: int = MAX_OCR_IMAGE_DIMENSION) -> tuple:
    """
    Decode uploaded bytes safely, normalize EXIF orientation, composite alpha onto
    white, and downscale oversized mobile camera images to bound peak RAM on 6 GB devices.
    """
    with Image.open(io.BytesIO(image_bytes)) as raw_img:
        raw_img.load()
        img_format = raw_img.format or 'UNKNOWN'
        transposed = ImageOps.exif_transpose(raw_img)
        if transposed.mode in ('RGBA', 'LA') or (transposed.mode == 'P' and 'transparency' in transposed.info):
            rgba = transposed.convert('RGBA')
            white_bg = Image.new('RGBA', rgba.size, (255, 255, 255, 255))
            pil_img = Image.alpha_composite(white_bg, rgba).convert('RGB')
        elif transposed.mode != 'RGB':
            pil_img = transposed.convert('RGB')
        else:
            pil_img = transposed.copy()

    orig_size = pil_img.size
    if max(pil_img.width, pil_img.height) > max_dim:
        scale = max_dim / float(max(pil_img.width, pil_img.height))
        new_w = max(1, int(round(pil_img.width * scale)))
        new_h = max(1, int(round(pil_img.height * scale)))
        resized = pil_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        pil_img.close()
        pil_img = resized
    return pil_img, img_format, orig_size

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "ok"}), 200

def get_m1_checkpoint_path() -> str:
    """Resolve active Full-Page M1 checkpoint path (override via M1_CHECKPOINT_PATH)."""
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    override = os.environ.get('M1_CHECKPOINT_PATH', '').strip()
    if override:
        return override if os.path.isabs(override) else os.path.abspath(os.path.join(base_dir, override))
    return os.path.join(base_dir, 'checkpoints', 'crnn', 'best_model_finetuned_inference_only.pt')


@app.route('/api/health', methods=['GET'])
def health():
    try:
        ocr_engine = get_full_page_ocr_engine()
        ckpt_path = get_m1_checkpoint_path()
        vocab_path = os.path.join(os.path.dirname(__file__), '..', 'reports', 'tamil_ctc_char_vocab.json')
        
        ckpt_exists = os.path.exists(ckpt_path)
        ckpt_size = os.path.getsize(ckpt_path) if ckpt_exists else 0
        vocab_exists = os.path.exists(vocab_path)
        vocab_classes = len(ocr_engine.vocab) if (ocr_engine is not None and hasattr(ocr_engine, 'vocab')) else 0
        
        return jsonify({
            'status': 'healthy' if ocr_engine is not None else 'unhealthy',
            'ocr_engine_loaded': ocr_engine is not None,
            'model_architecture': 'TamilCRNN',
            'vocab_classes': vocab_classes,
            'checkpoint_name': os.path.basename(ckpt_path),
            'checkpoint_exists': ckpt_exists,
            'checkpoint_size_bytes': ckpt_size,
            'vocab_exists': vocab_exists,
            'enhanced_segmentation': bool(getattr(ocr_engine, 'enhanced_segmentation', False)),
            'enhanced_preprocessing': bool(getattr(ocr_engine, 'enhanced_preprocessing', False)),
            'load_error': _ocr_load_error,
            'timestamp': datetime.now().isoformat()
        }), 200
    except Exception as e:
        app.logger.error(f"/api/health error: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': _sanitize_public_error(e),
            'timestamp': datetime.now().isoformat()
        }), 500


def _extract_image_bytes(
    empty_msg: str = 'No document image selected',
    unsupported_msg: str = 'Unsupported file format',
):
    """Parse uploaded image bytes from multipart/form-data or JSON base64 payload."""
    if 'image' in request.files:
        file = request.files['image']
        if not file.filename:
            return None, (jsonify({'success': False, 'error': empty_msg}), 400)
        if not allowed_file(file.filename):
            return None, (jsonify({'success': False, 'error': unsupported_msg}), 400)
        image_bytes = file.read()
    elif request.is_json:
        data = request.get_json(silent=True)
        if not data or 'image' not in data:
            return None, (jsonify({'success': False, 'error': 'Missing image in request'}), 400)
        b64_data = data['image']
        if not isinstance(b64_data, str):
            return None, (jsonify({'success': False, 'error': 'Invalid image payload format'}), 400)
        if ',' in b64_data:
            b64_data = b64_data.split(',', 1)[1]
        try:
            image_bytes = base64.b64decode(b64_data, validate=False)
        except Exception as e:
            return None, (jsonify({'success': False, 'error': f'Invalid base64 encoding: {_sanitize_public_error(e)}'}), 400)
    else:
        return None, (jsonify({'success': False, 'error': 'Request must be multipart/form-data or application/json'}), 400)

    if not image_bytes:
        return None, (jsonify({'success': False, 'error': 'Empty image payload received'}), 400)
    return image_bytes, None


@app.route('/api/predict', methods=['POST'])
def predict():
    pil_img = None
    try:
        image_bytes, err_resp = _extract_image_bytes(
            empty_msg='No image selected for upload',
            unsupported_msg=f"Unsupported file extension. Allowed extensions: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
        if err_resp is not None:
            return err_resp

        # Validate that bytes represent a valid decodable image
        try:
            with Image.open(io.BytesIO(image_bytes)) as verify_img:
                verify_img.verify()
            pil_img = Image.open(io.BytesIO(image_bytes))
            pil_img.load()
        except Exception as e:
            return jsonify({'success': False, 'error': f'Corrupted or unreadable image file: {_sanitize_public_error(e)}'}), 400

        return jsonify({
            'success': False,
            'error': (
                'Legacy uTHCDNet 156-class character classification is unavailable '
                'because the legacy model has been removed from this M1-only distribution. '
                'Use POST /api/ocr/document for active M1 full-page OCR.'
            ),
            'error_code': 'LEGACY_MODEL_REMOVED',
        }), 503

    except Exception as e:
        app.logger.error(f"Inference error: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': f'Internal inference error: {_sanitize_public_error(e)}'}), 500
    finally:
        if pil_img is not None:
            pil_img.close()
        release_system_memory()

# Global cached instance of Full-Page OCR Engine
_full_page_ocr_engine = None
_ocr_load_error = None

def get_full_page_ocr_engine():
    global _full_page_ocr_engine, _ocr_load_error
    if _full_page_ocr_engine is None:
        try:
            from src.ocr.full_page_ocr import (
                TamilFullPageOCR,
                is_enhanced_preprocessing_enabled,
                is_enhanced_segmentation_enabled,
            )
            ckpt_path = get_m1_checkpoint_path()
            vocab_path = os.path.join(os.path.dirname(__file__), '..', 'reports', 'tamil_ctc_char_vocab.json')
            
            if not os.path.exists(ckpt_path):
                raise FileNotFoundError(f"Checkpoint '{os.path.basename(ckpt_path)}' not found.")
            if os.path.getsize(ckpt_path) < 1000:
                raise ValueError(f"Checkpoint '{os.path.basename(ckpt_path)}' is an un-downloaded Git LFS pointer ({os.path.getsize(ckpt_path)} bytes).")
            if not os.path.exists(vocab_path):
                raise FileNotFoundError(f"Vocabulary '{os.path.basename(vocab_path)}' not found.")

            enh_seg = is_enhanced_segmentation_enabled() if 'ENABLE_ENHANCED_SEGMENTATION' in os.environ else True
            enh_prep = is_enhanced_preprocessing_enabled() if 'ENABLE_ENHANCED_PREPROCESSING' in os.environ else True
                
            _full_page_ocr_engine = TamilFullPageOCR(
                checkpoint_path=os.path.abspath(ckpt_path),
                vocab_path=os.path.abspath(vocab_path),
                device='cpu',
                enhanced_segmentation=enh_seg,
                enhanced_preprocessing=enh_prep,
            )
            _ocr_load_error = None
        except Exception as e:
            app.logger.error(f"Failed to initialize FullPageOCR: {e}", exc_info=True)
            _ocr_load_error = _sanitize_public_error(e)
            _full_page_ocr_engine = None
    return _full_page_ocr_engine

@app.route('/api/ocr/test_sample', methods=['GET'])
def test_sample():
    """Diagnostic route to test Full-Page OCR latency and functionality."""
    try:
        engine = get_full_page_ocr_engine()
        if engine is None:
            return jsonify({'success': False, 'error': f'Engine not loaded: {_ocr_load_error}'}), 200
            
        t0 = time.time()
        test_im = Image.new('RGB', (200, 64), color=(255, 255, 255))
        with _ocr_processing_lock:
            res = engine.process_document(test_im)
        test_im.close()
        res['elapsed_sec'] = time.time() - t0
        res['success'] = True
        return jsonify(res), 200
    except BaseException as e:
        app.logger.error(f"test_sample error: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': _sanitize_public_error(e),
        }), 200

@app.route('/api/ocr/preflight', methods=['POST'])
def ocr_preflight():
    """
    Lightweight Image Quality Pre-Flight Endpoint.
    Estimates median line height and checks for low-resolution handwriting
    without running full CRNN neural inference.
    """
    req_id = uuid.uuid4().hex[:8]
    t0 = time.time()
    stage = 'init'
    pil_img = None
    app.logger.info(f"[{req_id}] Start /api/ocr/preflight POST")
    try:
        stage = 'engine_lookup'
        engine = get_full_page_ocr_engine()
        if engine is not None:
            segmenter = engine.segmenter
        else:
            from src.ocr.page_segmentation import PageSegmenter
            segmenter = PageSegmenter()

        stage = 'request_parsing'
        image_bytes, err_resp = _extract_image_bytes()
        if err_resp is not None:
            return err_resp

        stage = 'image_decode'
        pil_img, img_format, orig_size = _decode_and_prepare_image(image_bytes)
        app.logger.info(f"[{req_id}] Image decoded: format={img_format}, orig_size={orig_size}, prepared_size={pil_img.size}, bytes={len(image_bytes)}")

        stage = 'quality_assessment'
        t_assess = time.time()
        with _ocr_processing_lock:
            assessment = segmenter.assess_image_quality(pil_img)
        dt_assess = time.time() - t_assess
        assessment['success'] = True

        dt_total = time.time() - t0
        app.logger.info(f"[{req_id}] Preflight completed: duration={dt_total:.2f}s (assess={dt_assess:.2f}s), lines={assessment.get('line_count')}, status={assessment.get('quality_status')}")
        return jsonify(assessment), 200

    except BaseException as e:
        dt_total = time.time() - t0
        app.logger.error(f"[{req_id}] Preflight error at stage '{stage}' in {dt_total:.2f}s: {type(e).__name__}: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': f'Preflight analysis error: {_sanitize_public_error(e)}',
            'can_proceed': True
        }), 200
    finally:
        if pil_img is not None:
            pil_img.close()
        release_system_memory()

@app.route('/api/ocr/document', methods=['POST'])
def ocr_document():
    """
    Full-Page Handwritten Tamil Document OCR Endpoint.
    Accepts: Multipart image file upload or base64 JSON payload.
    Returns: Complete formatted Tamil Unicode text, line and word bounding boxes, and statistics.
    """
    req_id = uuid.uuid4().hex[:8]
    t0 = time.time()
    stage = 'init'
    pil_img = None
    app.logger.info(f"[{req_id}] Start /api/ocr/document POST")
    try:
        stage = 'engine_lookup'
        engine = get_full_page_ocr_engine()
        if engine is None:
            return jsonify({'success': False, 'error': f'Full-Page OCR engine could not be initialized: {_ocr_load_error}'}), 200

        stage = 'request_parsing'
        image_bytes, err_resp = _extract_image_bytes()
        if err_resp is not None:
            return err_resp

        stage = 'image_decode'
        pil_img, img_format, orig_size = _decode_and_prepare_image(image_bytes)
        app.logger.info(f"[{req_id}] Image decoded: format={img_format}, orig_size={orig_size}, prepared_size={pil_img.size}, bytes={len(image_bytes)}")

        stage = 'ocr_processing'
        t_ocr = time.time()
        with _ocr_processing_lock:
            result = engine.process_document(pil_img)
        dt_ocr = time.time() - t_ocr
        result['success'] = True

        dt_total = time.time() - t0
        app.logger.info(f"[{req_id}] Document OCR completed: duration={dt_total:.2f}s (inference={dt_ocr:.2f}s), lines={result.get('total_lines')}, words={result.get('total_words')}")
        return jsonify(result), 200

    except BaseException as e:
        dt_total = time.time() - t0
        app.logger.error(f"[{req_id}] Document OCR error at stage '{stage}' in {dt_total:.2f}s: {type(e).__name__}: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': f'Document OCR processing error: {_sanitize_public_error(e)}',
        }), 200
    finally:
        if pil_img is not None:
            pil_img.close()
        release_system_memory()

@app.route('/api/export/txt', methods=['POST'])
def export_txt():
    data = request.get_json(silent=True) or request.form
    text = data.get('text', '')
    if not text:
        return jsonify({'error': 'No text provided for export'}), 400

    buf = export_to_txt(text)
    return send_file(
        buf,
        as_attachment=True,
        download_name='tamil_recognized_text.txt',
        mimetype='text/plain; charset=utf-8'
    )

@app.route('/api/export/docx', methods=['POST'])
def export_docx_route():
    data = request.get_json(silent=True) or request.form
    text = data.get('text', '')
    if not text:
        return jsonify({'error': 'No text provided for export'}), 400

    buf = export_to_docx(text)
    return send_file(
        buf,
        as_attachment=True,
        download_name='tamil_recognized_text.docx',
        mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    )

@app.route('/api/export/pdf', methods=['POST'])
def export_pdf_route():
    data = request.get_json(silent=True) or request.form
    text = data.get('text', '')
    if not text:
        return jsonify({'error': 'No text provided for export'}), 400

    buf = export_to_pdf(text)
    return send_file(
        buf,
        as_attachment=True,
        download_name='tamil_recognized_text.pdf',
        mimetype='application/pdf'
    )

@app.errorhandler(400)
def handle_bad_request(e):
    return jsonify({'success': False, 'error': f'Bad Request: {_sanitize_public_error(e)}'}), 400

@app.errorhandler(404)
def handle_not_found(e):
    return jsonify({'success': False, 'error': 'Endpoint not found'}), 404

@app.errorhandler(413)
def handle_too_large(e):
    return jsonify({'success': False, 'error': 'Uploaded file exceeds maximum limit of 10 MB.'}), 413

@app.errorhandler(500)
@app.errorhandler(Exception)
def handle_server_error(e):
    app.logger.error(f"Unhandled server error: {e}", exc_info=True)
    return jsonify({'success': False, 'error': f'Server error: {_sanitize_public_error(e)}'}), 500

if __name__ == '__main__':
    host = os.environ.get('HOST', '127.0.0.1')
    port = int(os.environ.get('PORT', 8000))
    app.run(host=host, port=port, debug=False)
