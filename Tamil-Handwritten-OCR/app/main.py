"""
main.py - Flask Web Application for M1 Tamil Handwritten Full-Page OCR.

Provides:
- GET / : Web user interface (Image upload/camera, pre-flight advisory, editable Unicode output, exports)
- GET /health : Lightweight Flask liveness probe (200 {"status": "ok"})
- GET /api/health : M1 OCR readiness check (200 healthy / 503 unavailable)
- POST /api/ocr/preflight : Non-blocking line-height & quality pre-flight check (PageSegmenter)
- POST /api/ocr/document : Full-page handwritten Tamil OCR using TamilCRNN M1
- GET /api/ocr/test_sample : Diagnostic synthetic page check (enabled only in debug/test or ENABLE_DIAGNOSTIC_ROUTES=1)
- POST /api/export/txt : UTF-8 Tamil plain text download
- POST /api/export/docx : Microsoft Word (.docx) download with Tamil typography
- POST /api/export/pdf : Paginated vector PDF download with bundled NotoSansTamil-Regular.ttf
- POST /api/predict : Retired legacy uTHCDNet endpoint (validates malformed input 400; returns 503 LEGACY_MODEL_REMOVED)
"""

import os
import sys
import io
import re
import time
import uuid
import hashlib
import logging
import base64
import binascii
import gc
import threading
import warnings
from datetime import datetime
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


# Concurrency locks for OCR inference and thread-safe lazy model initialization
_ocr_processing_lock = threading.Lock()
_ocr_init_lock = threading.Lock()
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.exceptions import HTTPException
from PIL import Image, ImageOps

import torch


def _parse_int_env(name: str, default: int, min_val: int, max_val: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        val = int(raw.strip())
    except ValueError:
        print(f"[app.main] WARNING: Invalid integer env {name}={raw!r}; using default {default}.", file=sys.stderr, flush=True)
        return default
    if val < min_val or val > max_val:
        clamped = max(min_val, min(max_val, val))
        print(f"[app.main] WARNING: Out-of-range env {name}={val}; clamped to {clamped}.", file=sys.stderr, flush=True)
        return clamped
    return val


def _parse_float_env(name: str, default: float, min_val: float, max_val: float) -> float:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        val = float(raw.strip())
    except ValueError:
        print(f"[app.main] WARNING: Invalid float env {name}={raw!r}; using default {default}.", file=sys.stderr, flush=True)
        return default
    if val < min_val or val > max_val:
        clamped = max(min_val, min(max_val, val))
        print(f"[app.main] WARNING: Out-of-range env {name}={val}; clamped to {clamped}.", file=sys.stderr, flush=True)
        return clamped
    return val


def _resolve_bool_env(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    val = raw.strip().lower()
    if val in {'1', 'true', 'yes', 'on'}:
        return True
    if val in {'0', 'false', 'no', 'off'}:
        return False
    print(f"[app.main] WARNING: Invalid boolean env {name}={raw!r}; using default {default}.", file=sys.stderr, flush=True)
    return default


# Bound thread allocations for resource-constrained Render / Android containers (override via TORCH_NUM_THREADS)
_torch_threads = _parse_int_env('TORCH_NUM_THREADS', 1, 1, 16)
torch.set_num_threads(_torch_threads)
try:
    torch.set_num_interop_threads(1)
except Exception:
    pass

# Ensure project root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app.unicode_converter import export_to_txt, export_to_docx, export_to_pdf, sanitize_export_text

app = Flask(__name__)
app.logger.setLevel(logging.INFO)
if not app.logger.handlers:
    _stream_handler = logging.StreamHandler(sys.stderr)
    _stream_handler.setLevel(logging.INFO)
    app.logger.addHandler(_stream_handler)
app.logger.propagate = False

_max_upload_mb = _parse_int_env('MAX_CONTENT_LENGTH_MB', 10, 1, 50)
app.config['MAX_CONTENT_LENGTH'] = _max_upload_mb * 1024 * 1024
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
_secret_key = os.environ.get('SECRET_KEY') or os.environ.get('FLASK_SECRET_KEY')
if _secret_key:
    app.secret_key = _secret_key


@app.after_request
def _apply_no_store_cache_headers(response):
    """Apply baseline security headers and prevent mobile WebViews from caching dynamic endpoints."""
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('X-Frame-Options', 'SAMEORIGIN')
    response.headers.setdefault('Referrer-Policy', 'same-origin')
    path = request.path or ''
    if path == '/' or path.startswith('/api/') or path.startswith('/static/js/'):
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
    return response

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp'}
ALLOWED_IMAGE_FORMATS = {'PNG', 'JPEG', 'BMP'}
MAX_OCR_IMAGE_DIMENSION = _parse_int_env('MAX_OCR_IMAGE_DIMENSION', 2200, 800, 8000)
MAX_OCR_IMAGE_PIXELS = _parse_int_env('MAX_OCR_IMAGE_PIXELS', 25_000_000, 1_000_000, 89_478_485)
MAX_OCR_JPEG_RAW_PIXELS = _parse_int_env('MAX_OCR_JPEG_RAW_PIXELS', 100_000_000, MAX_OCR_IMAGE_PIXELS, 200_000_000)
MAX_OCR_RAW_DIMENSION = _parse_int_env('MAX_OCR_RAW_DIMENSION', 12000, 1000, 30000)
MAX_EXPORT_TEXT_CHARS = _parse_int_env('MAX_EXPORT_TEXT_CHARS', 500_000, 1000, 5_000_000)
OCR_INIT_RETRY_COOLDOWN_SEC = _parse_float_env('OCR_INIT_RETRY_COOLDOWN_SEC', 5.0, 0.0, 300.0)
Image.MAX_IMAGE_PIXELS = max(MAX_OCR_IMAGE_PIXELS, MAX_OCR_JPEG_RAW_PIXELS // 2)

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


class _PayloadTooLargeError(ValueError):
    """Raised when uploaded/decoded payload exceeds memory or pixel limits."""


class _UnsupportedMediaError(ValueError):
    """Raised when decoded media format is not an allowed raster image."""


class _BadImageError(ValueError):
    """Raised when image bytes are corrupt or structurally invalid."""


def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def _sanitize_public_error(exc: BaseException) -> str:
    """Return a concise error message without leaking internal filesystem paths."""
    msg = str(exc) or type(exc).__name__
    msg = re.sub(r'(?:[A-Za-z]:)?(?:[/\\][^/\\\s:\'"]+){2,}', '[internal-path]', msg)
    return msg


def _is_diagnostic_routes_enabled() -> bool:
    return bool(app.debug or app.testing or _resolve_bool_env('ENABLE_DIAGNOSTIC_ROUTES', False))


def _compute_jpeg_draft_divisor(
    orig_w: int,
    orig_h: int,
    max_dim: int,
    max_pixels: int,
):
    """
    Pick the largest libjpeg DCT power-of-two divisor (1, 2, 4, 8) that keeps
    decoded pixels <= max_pixels while preserving edge >= min(max_dim, orig_edge)
    whenever possible. Returns None if even 1/8 exceeds max_pixels.
    """
    safe_divisors = [
        d for d in (1, 2, 4, 8)
        if ((orig_w + d - 1) // d) * ((orig_h + d - 1) // d) <= max_pixels
    ]
    if not safe_divisors:
        return None
    desired_min_edge = min(max_dim, max(orig_w, orig_h))
    eligible_ge = [
        d for d in safe_divisors
        if max((orig_w + d - 1) // d, (orig_h + d - 1) // d) >= desired_min_edge
    ]
    return max(eligible_ge) if eligible_ge else min(safe_divisors)


def _decode_and_prepare_image_with_meta(
    image_bytes: bytes,
    max_dim: int = MAX_OCR_IMAGE_DIMENSION,
) -> tuple:
    """
    Validate header format/dimensions BEFORE full pixel decompression, use
    decoder-level libjpeg Image.draft() downscaling for legitimate high-res JPEGs
    (such as 600 DPI scans) within strict memory caps, normalize EXIF orientation,
    composite alpha onto white, and resize cleanly with LANCZOS.

    Returns:
        (pil_img, img_format, orig_size, optimization_meta)
    """
    max_bytes = app.config.get('MAX_CONTENT_LENGTH', 10 * 1024 * 1024)
    if len(image_bytes) > max_bytes:
        raise _PayloadTooLargeError(f"Uploaded image exceeds maximum limit of {max_bytes // (1024 * 1024)} MB.")

    draft_divisor = 1
    decoded_size = None
    try:
        with io.BytesIO(image_bytes) as img_buf:
            # Inspect header safely without warning abort on high-res scans eligible for JPEG draft(),
            # while DecompressionBombError remains enabled for extreme bomb headers.
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', Image.DecompressionBombWarning)
                raw_img = Image.open(img_buf)

            with raw_img:
                img_format = (raw_img.format or 'UNKNOWN').upper()
                if img_format not in ALLOWED_IMAGE_FORMATS:
                    raise _UnsupportedMediaError(
                        f"Unsupported image content format '{img_format}'. Allowed formats: PNG, JPEG, BMP."
                    )
                orig_w, orig_h = raw_img.size
                if orig_w <= 0 or orig_h <= 0:
                    raise _BadImageError("Image has invalid zero or negative dimensions.")
                if max(orig_w, orig_h) > MAX_OCR_RAW_DIMENSION:
                    raise _PayloadTooLargeError(
                        f"Image edge ({max(orig_w, orig_h)} px) exceeds maximum allowed limit "
                        f"({MAX_OCR_RAW_DIMENSION} px)."
                    )

                orig_pixels = orig_w * orig_h
                if img_format == 'JPEG':
                    if orig_pixels > MAX_OCR_JPEG_RAW_PIXELS:
                        raise _PayloadTooLargeError(
                            f"JPEG dimensions ({orig_w}x{orig_h}, {orig_pixels} pixels) exceed maximum raw "
                            f"limit ({MAX_OCR_JPEG_RAW_PIXELS} pixels)."
                        )
                    if orig_pixels > MAX_OCR_IMAGE_PIXELS or max(orig_w, orig_h) > max_dim:
                        chosen_d = _compute_jpeg_draft_divisor(orig_w, orig_h, max_dim, MAX_OCR_IMAGE_PIXELS)
                        if chosen_d is None:
                            raise _PayloadTooLargeError(
                                f"JPEG dimensions ({orig_w}x{orig_h}) exceed decoded pixel budget "
                                f"({MAX_OCR_IMAGE_PIXELS} pixels) even at maximum decoder downsampling."
                            )
                        if chosen_d > 1:
                            draft_mode = 'L' if raw_img.mode == 'L' else 'RGB'
                            raw_img.draft(draft_mode, (max(1, orig_w // chosen_d), max(1, orig_h // chosen_d)))
                            draft_divisor = chosen_d
                else:
                    # PNG and BMP do not support decoder-level DCT downsampling; enforce strict pixel limit pre-load.
                    if orig_pixels > MAX_OCR_IMAGE_PIXELS:
                        raise _PayloadTooLargeError(
                            f"{img_format} dimensions ({orig_w}x{orig_h}, {orig_pixels} pixels) exceed maximum "
                            f"decoded pixel budget ({MAX_OCR_IMAGE_PIXELS} pixels)."
                        )

                dec_w, dec_h = raw_img.size
                decoded_size = (dec_w, dec_h)
                if (dec_w * dec_h) > MAX_OCR_IMAGE_PIXELS or max(dec_w, dec_h) > MAX_OCR_RAW_DIMENSION:
                    raise _PayloadTooLargeError(
                        f"Decoded image dimensions ({dec_w}x{dec_h}) exceed maximum allowed pixel budget "
                        f"({MAX_OCR_IMAGE_PIXELS} pixels)."
                    )

                with warnings.catch_warnings():
                    warnings.simplefilter('error', Image.DecompressionBombWarning)
                    raw_img.load()

                transposed = ImageOps.exif_transpose(raw_img)
                try:
                    post_w, post_h = transposed.size
                    if (post_w * post_h) > MAX_OCR_IMAGE_PIXELS or max(post_w, post_h) > MAX_OCR_RAW_DIMENSION:
                        raise _PayloadTooLargeError(
                            f"EXIF-oriented dimensions ({post_w}x{post_h}) exceed maximum allowed pixel budget."
                        )
                    if transposed.mode in ('RGBA', 'LA') or (
                        transposed.mode == 'P' and 'transparency' in transposed.info
                    ):
                        rgba = transposed.convert('RGBA')
                        white_bg = Image.new('RGBA', rgba.size, (255, 255, 255, 255))
                        try:
                            composited = Image.alpha_composite(white_bg, rgba)
                            try:
                                pil_img = composited.convert('RGB')
                            finally:
                                composited.close()
                        finally:
                            white_bg.close()
                            rgba.close()
                    elif transposed.mode != 'RGB':
                        pil_img = transposed.convert('RGB')
                    else:
                        pil_img = transposed.copy()
                finally:
                    if transposed is not raw_img:
                        transposed.close()
    except (_PayloadTooLargeError, _UnsupportedMediaError, _BadImageError):
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise _PayloadTooLargeError(f"Image exceeds safe decompression limit: {exc}") from exc
    except Exception as exc:
        raise _BadImageError(f"Corrupted or unreadable image file: {exc}") from exc

    orig_size = (orig_w, orig_h)
    resized_for_ocr = False
    if max(pil_img.width, pil_img.height) > max_dim:
        scale = max_dim / float(max(pil_img.width, pil_img.height))
        new_w = max(1, int(round(pil_img.width * scale)))
        new_h = max(1, int(round(pil_img.height * scale)))
        resized = pil_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        pil_img.close()
        pil_img = resized
        resized_for_ocr = True

    prepared_size = pil_img.size
    opt_meta = {
        'format': img_format,
        'original_size': list(orig_size),
        'decoded_size': list(decoded_size or orig_size),
        'prepared_size': list(prepared_size),
        'original_pixels': int(orig_size[0] * orig_size[1]),
        'decoded_pixels': int((decoded_size or orig_size)[0] * (decoded_size or orig_size)[1]),
        'prepared_pixels': int(prepared_size[0] * prepared_size[1]),
        'jpeg_draft_divisor': int(draft_divisor),
        'resized_for_ocr': bool(resized_for_ocr),
        'optimized': bool(draft_divisor > 1 or resized_for_ocr),
    }
    return pil_img, img_format, orig_size, opt_meta


def _decode_and_prepare_image(image_bytes: bytes, max_dim: int = MAX_OCR_IMAGE_DIMENSION) -> tuple:
    """Backward-compatible wrapper returning (pil_img, img_format, orig_size)."""
    pil_img, img_format, orig_size, _ = _decode_and_prepare_image_with_meta(image_bytes, max_dim=max_dim)
    return pil_img, img_format, orig_size


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/health', methods=['GET'])
def health_check():
    """Lightweight Flask liveness probe (does not load or trigger PyTorch model init)."""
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
    """OCR readiness endpoint: returns HTTP 200 when M1 engine is ready, 503 when unavailable."""
    try:
        ocr_engine = get_full_page_ocr_engine(respect_cooldown=True)
        ckpt_path = get_m1_checkpoint_path()
        vocab_path = os.path.join(os.path.dirname(__file__), '..', 'reports', 'tamil_ctc_char_vocab.json')

        ckpt_exists = os.path.exists(ckpt_path)
        ckpt_size = os.path.getsize(ckpt_path) if ckpt_exists else 0
        vocab_exists = os.path.exists(vocab_path)
        vocab_classes = len(ocr_engine.vocab) if (ocr_engine is not None and hasattr(ocr_engine, 'vocab')) else 0
        is_ready = ocr_engine is not None

        return jsonify({
            'status': 'healthy' if is_ready else 'unhealthy',
            'ocr_engine_loaded': is_ready,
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
        }), (200 if is_ready else 503)
    except Exception as e:
        app.logger.error(f"/api/health error: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'error': _sanitize_public_error(e),
            'timestamp': datetime.now().isoformat()
        }), 500


_DATA_URI_RE = re.compile(r'^data:(image/[a-zA-Z0-9.+-]+);base64,(.*)$', re.DOTALL)


def _extract_image_bytes(
    empty_msg: str = 'No document image selected',
    unsupported_msg: str = 'Unsupported file format',
):
    """Parse uploaded image bytes from multipart/form-data or JSON strict-base64 payload."""
    max_bytes = app.config.get('MAX_CONTENT_LENGTH', 10 * 1024 * 1024)
    if 'image' in request.files:
        file = request.files['image']
        if not file.filename:
            return None, (jsonify({'success': False, 'error': empty_msg}), 400)
        if not allowed_file(file.filename):
            return None, (jsonify({'success': False, 'error': unsupported_msg}), 400)
        image_bytes = file.read(max_bytes + 1)
        if len(image_bytes) > max_bytes:
            return None, (jsonify({'success': False, 'error': 'Uploaded file exceeds maximum size limit.'}), 413)
    elif request.is_json:
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or 'image' not in data:
            return None, (jsonify({'success': False, 'error': 'Missing image in request'}), 400)
        b64_raw = data['image']
        if not isinstance(b64_raw, str):
            return None, (jsonify({'success': False, 'error': 'Invalid image payload format'}), 400)

        b64_data = b64_raw.strip()
        if b64_data.startswith('data:'):
            match = _DATA_URI_RE.match(b64_data)
            if not match:
                return None, (jsonify({'success': False, 'error': 'Invalid base64 data URI format'}), 400)
            mime_type = match.group(1).lower()
            if mime_type not in {'image/png', 'image/jpeg', 'image/jpg', 'image/bmp'}:
                return None, (jsonify({'success': False, 'error': f"Unsupported media type '{mime_type}'"}), 415)
            b64_data = match.group(2)

        b64_compact = re.sub(r'\s+', '', b64_data)
        if not b64_compact:
            return None, (jsonify({'success': False, 'error': 'Empty image payload received'}), 400)
        max_b64_len = ((max_bytes + 2) // 3) * 4 + 4
        if len(b64_compact) > max_b64_len:
            return None, (jsonify({'success': False, 'error': 'Base64 image payload exceeds maximum size limit.'}), 413)
        if len(b64_compact) % 4 != 0:
            return None, (jsonify({'success': False, 'error': 'Invalid base64 padding'}), 400)
        try:
            image_bytes = base64.b64decode(b64_compact, validate=True)
        except (binascii.Error, ValueError) as e:
            return None, (jsonify({'success': False, 'error': f'Invalid base64 encoding: {_sanitize_public_error(e)}'}), 400)
        if len(image_bytes) > max_bytes:
            return None, (jsonify({'success': False, 'error': 'Decoded image exceeds maximum size limit.'}), 413)
    else:
        return None, (jsonify({'success': False, 'error': 'Request must be multipart/form-data or application/json'}), 400)

    if not image_bytes:
        return None, (jsonify({'success': False, 'error': 'Empty image payload received'}), 400)
    return image_bytes, None


@app.route('/api/predict', methods=['POST'])
def predict():
    """Retired legacy uTHCDNet endpoint: validates inputs safely and returns HTTP 503 LEGACY_MODEL_REMOVED."""
    pil_img = None
    try:
        image_bytes, err_resp = _extract_image_bytes(
            empty_msg='No image selected for upload',
            unsupported_msg=f"Unsupported file extension. Allowed extensions: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
        if err_resp is not None:
            return err_resp

        try:
            pil_img, _, _ = _decode_and_prepare_image(image_bytes)
        except _PayloadTooLargeError as e:
            return jsonify({'success': False, 'error': _sanitize_public_error(e)}), 413
        except _UnsupportedMediaError as e:
            return jsonify({'success': False, 'error': _sanitize_public_error(e)}), 415
        except _BadImageError as e:
            return jsonify({'success': False, 'error': _sanitize_public_error(e)}), 400

        return jsonify({
            'success': False,
            'error': (
                'Legacy uTHCDNet 156-class character classification is unavailable '
                'because the legacy model has been removed from this M1-only distribution. '
                'Use POST /api/ocr/document for active M1 full-page OCR.'
            ),
            'error_code': 'LEGACY_MODEL_REMOVED',
        }), 503

    except HTTPException:
        raise
    except Exception as e:
        app.logger.error(f"Retired predict route error: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': f'Internal error: {_sanitize_public_error(e)}'}), 500
    finally:
        if pil_img is not None:
            pil_img.close()
        release_system_memory()


# Global cached instance of Full-Page OCR Engine
_full_page_ocr_engine = None
_ocr_load_error = None
_ocr_last_failure_monotonic = 0.0


def _reset_ocr_engine_state():
    """Test helper to clear cached OCR engine state cleanly."""
    global _full_page_ocr_engine, _ocr_load_error, _ocr_last_failure_monotonic
    with _ocr_init_lock:
        _full_page_ocr_engine = None
        _ocr_load_error = None
        _ocr_last_failure_monotonic = 0.0


def get_full_page_ocr_engine(respect_cooldown: bool = False):
    """Thread-safe lazy singleton initializer for M1 TamilFullPageOCR."""
    global _full_page_ocr_engine, _ocr_load_error, _ocr_last_failure_monotonic
    if _full_page_ocr_engine is not None:
        return _full_page_ocr_engine

    with _ocr_init_lock:
        if _full_page_ocr_engine is not None:
            return _full_page_ocr_engine
        if (
            respect_cooldown
            and _ocr_last_failure_monotonic > 0.0
            and (time.monotonic() - _ocr_last_failure_monotonic) < OCR_INIT_RETRY_COOLDOWN_SEC
        ):
            return None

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
                raise ValueError(
                    f"Checkpoint '{os.path.basename(ckpt_path)}' is an un-downloaded Git LFS pointer ({os.path.getsize(ckpt_path)} bytes)."
                )
            if not os.path.exists(vocab_path):
                raise FileNotFoundError(f"Vocabulary '{os.path.basename(vocab_path)}' not found.")

            enh_seg = is_enhanced_segmentation_enabled() if 'ENABLE_ENHANCED_SEGMENTATION' in os.environ else True
            enh_prep = is_enhanced_preprocessing_enabled() if 'ENABLE_ENHANCED_PREPROCESSING' in os.environ else True
            word_ref = is_word_refusion_enabled() if 'ENABLE_WORD_REFUSION' in os.environ else True

            _full_page_ocr_engine = TamilFullPageOCR(
                checkpoint_path=os.path.abspath(ckpt_path),
                vocab_path=os.path.abspath(vocab_path),
                device='cpu',
                enhanced_segmentation=enh_seg,
                enhanced_preprocessing=enh_prep,
                enable_word_refusion=word_ref,
            )
            _ocr_load_error = None
            _ocr_last_failure_monotonic = 0.0
        except Exception as e:
            app.logger.error(f"Failed to initialize FullPageOCR: {e}", exc_info=True)
            _ocr_load_error = _sanitize_public_error(e)
            _full_page_ocr_engine = None
            _ocr_last_failure_monotonic = time.monotonic()
    return _full_page_ocr_engine


@app.route('/api/ocr/test_sample', methods=['GET'])
def test_sample():
    """Diagnostic route restricted to development/testing or explicit ENABLE_DIAGNOSTIC_ROUTES."""
    if not _is_diagnostic_routes_enabled():
        return jsonify({
            'success': False,
            'error': 'Diagnostic endpoint is disabled in production.',
            'error_code': 'DIAGNOSTIC_DISABLED',
        }), 404

    test_im = None
    try:
        engine = get_full_page_ocr_engine()
        if engine is None:
            return jsonify({
                'success': False,
                'error': f'Engine not loaded: {_ocr_load_error}',
                'error_code': 'OCR_ENGINE_UNAVAILABLE',
            }), 503

        t0 = time.time()
        test_im = Image.new('RGB', (200, 64), color=(255, 255, 255))
        with _ocr_processing_lock:
            res = engine.process_document(test_im)
        res['elapsed_sec'] = time.time() - t0
        res['success'] = True
        return jsonify(res), 200
    except Exception as e:
        app.logger.error(f"test_sample error: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': _sanitize_public_error(e),
        }), 500
    finally:
        if test_im is not None:
            test_im.close()
        release_system_memory()


def _extract_upload_label() -> str:
    """Return a sanitized filename label without filesystem paths for request logs."""
    if 'image' in request.files:
        raw_name = request.files['image'].filename or 'unnamed'
        return os.path.basename(raw_name.replace('\\', '/')) or 'unnamed'
    if request.is_json:
        return 'json_base64'
    return 'unknown'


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
    upload_name = _extract_upload_label()
    app.logger.info(f"[{req_id}] Start /api/ocr/preflight POST file={upload_name}")
    try:
        stage = 'request_parsing'
        image_bytes, err_resp = _extract_image_bytes()
        if err_resp is not None:
            return err_resp
        img_sha256 = hashlib.sha256(image_bytes).hexdigest()

        stage = 'image_decode'
        try:
            pil_img, img_format, orig_size, opt_meta = _decode_and_prepare_image_with_meta(image_bytes)
        except _PayloadTooLargeError as e:
            return jsonify({
                'success': False,
                'error': f'Preflight rejected oversized image: {_sanitize_public_error(e)}',
                'can_proceed': False,
            }), 413
        except _UnsupportedMediaError as e:
            return jsonify({
                'success': False,
                'error': f'Preflight rejected unsupported image format: {_sanitize_public_error(e)}',
                'can_proceed': False,
            }), 415
        except _BadImageError as e:
            app.logger.warning(f"[{req_id}] Preflight unreadable image file={upload_name} img_sha256={img_sha256}: {e}")
            return jsonify({
                'success': False,
                'error': f'Preflight analysis error: {_sanitize_public_error(e)}',
                'can_proceed': True,
            }), 200

        app.logger.info(
            f"[{req_id}] Preflight decoded: file={upload_name}, img_sha256={img_sha256}, format={img_format}, "
            f"orig_size={orig_size}, decoded_size={tuple(opt_meta['decoded_size'])}, "
            f"draft_div=1/{opt_meta['jpeg_draft_divisor']}, prepared_size={pil_img.size}, bytes={len(image_bytes)}"
        )

        stage = 'engine_lookup'
        engine = get_full_page_ocr_engine(respect_cooldown=True)
        if engine is not None:
            segmenter = engine.segmenter
        else:
            from src.ocr.page_segmentation import PageSegmenter
            segmenter = PageSegmenter()

        stage = 'quality_assessment'
        t_assess = time.time()
        with _ocr_processing_lock:
            assessment = segmenter.assess_image_quality(pil_img)
        dt_assess = time.time() - t_assess
        assessment['success'] = True
        assessment['request_id'] = req_id
        assessment['image_sha256'] = img_sha256
        assessment['image_optimization'] = opt_meta

        dt_total = time.time() - t0
        app.logger.info(
            f"[{req_id}] Preflight completed: file={upload_name}, img_sha256={img_sha256}, "
            f"duration={dt_total:.2f}s (assess={dt_assess:.2f}s), "
            f"lines={assessment.get('line_count')}, status={assessment.get('quality_status')}"
        )
        return jsonify(assessment), 200

    except HTTPException:
        raise
    except Exception as e:
        dt_total = time.time() - t0
        app.logger.error(
            f"[{req_id}] Preflight error at stage '{stage}' in {dt_total:.2f}s: {type(e).__name__}: {e}",
            exc_info=True,
        )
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
    Accepts: Multipart image file upload or strict base64 JSON payload.
    Returns: Formatted Tamil Unicode text, line/word bounding boxes, and statistics.
    """
    req_id = uuid.uuid4().hex[:8]
    t0 = time.time()
    stage = 'init'
    pil_img = None
    upload_name = _extract_upload_label()
    app.logger.info(f"[{req_id}] Start /api/ocr/document POST file={upload_name}")
    try:
        stage = 'request_parsing'
        image_bytes, err_resp = _extract_image_bytes()
        if err_resp is not None:
            return err_resp
        img_sha256 = hashlib.sha256(image_bytes).hexdigest()

        stage = 'image_decode'
        try:
            pil_img, img_format, orig_size, opt_meta = _decode_and_prepare_image_with_meta(image_bytes)
        except _PayloadTooLargeError as e:
            return jsonify({'success': False, 'error': _sanitize_public_error(e)}), 413
        except _UnsupportedMediaError as e:
            return jsonify({'success': False, 'error': _sanitize_public_error(e)}), 415
        except _BadImageError as e:
            return jsonify({'success': False, 'error': _sanitize_public_error(e)}), 400

        app.logger.info(
            f"[{req_id}] OCR decoded: file={upload_name}, img_sha256={img_sha256}, format={img_format}, "
            f"orig_size={orig_size}, decoded_size={tuple(opt_meta['decoded_size'])}, "
            f"draft_div=1/{opt_meta['jpeg_draft_divisor']}, prepared_size={pil_img.size}, bytes={len(image_bytes)}"
        )

        stage = 'engine_lookup'
        engine = get_full_page_ocr_engine()
        if engine is None:
            return jsonify({
                'success': False,
                'error': f'Full-Page OCR engine could not be initialized: {_ocr_load_error}',
                'error_code': 'OCR_ENGINE_UNAVAILABLE',
            }), 503

        stage = 'ocr_processing'
        app.logger.info(f"[{req_id}] OCR execution start: file={upload_name}, img_sha256={img_sha256}")
        t_ocr = time.time()
        with _ocr_processing_lock:
            result = engine.process_document(pil_img)
        dt_ocr = time.time() - t_ocr
        orig_text = result.get('original_text', result.get('full_text', '')) or ''
        enh_text = result.get('enhanced_text', orig_text) or ''
        orig_sha256 = hashlib.sha256(orig_text.encode('utf-8')).hexdigest()
        enh_sha256 = hashlib.sha256(enh_text.encode('utf-8')).hexdigest()

        result['success'] = True
        result['request_id'] = req_id
        result['image_sha256'] = img_sha256
        result['original_text_sha256'] = orig_sha256
        result['enhanced_text_sha256'] = enh_sha256
        result['image_optimization'] = opt_meta

        dt_total = time.time() - t0
        app.logger.info(
            f"[{req_id}] OCR execution completed: file={upload_name}, img_sha256={img_sha256}, "
            f"duration={dt_total:.2f}s (inference={dt_ocr:.2f}s), "
            f"lines={result.get('total_lines')}, words={result.get('total_words')}, "
            f"ocr_sha256={orig_sha256}, enhanced_sha256={enh_sha256}"
        )
        return jsonify(result), 200

    except HTTPException:
        raise
    except Exception as e:
        dt_total = time.time() - t0
        app.logger.error(
            f"[{req_id}] Document OCR error at stage '{stage}' in {dt_total:.2f}s: {type(e).__name__}: {e}",
            exc_info=True,
        )
        return jsonify({
            'success': False,
            'error': f'Document OCR processing error: {_sanitize_public_error(e)}',
        }), 500
    finally:
        if pil_img is not None:
            pil_img.close()
        release_system_memory()


def _extract_export_text():
    """Validate export payload (`text` field as non-empty bounded sanitized string)."""
    if request.is_json:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return None, (jsonify({'success': False, 'error': 'Invalid JSON payload; expected object with text field'}), 400)
        text = data.get('text', '')
    else:
        text = request.form.get('text', '')

    if not isinstance(text, str):
        return None, (jsonify({'success': False, 'error': 'Invalid text field; expected string'}), 400)
    if len(text) > MAX_EXPORT_TEXT_CHARS:
        return None, (jsonify({'success': False, 'error': f'Export text exceeds maximum limit of {MAX_EXPORT_TEXT_CHARS} characters'}), 413)
    clean_text = sanitize_export_text(text)
    if not clean_text or not clean_text.strip():
        return None, (jsonify({'success': False, 'error': 'No text provided for export'}), 400)
    return clean_text, None


def _log_export_hashes(req_id: str, fmt: str, text: str, buf: io.BytesIO) -> None:
    text_sha256 = hashlib.sha256(text.encode('utf-8')).hexdigest()
    raw = buf.getvalue()
    out_sha256 = hashlib.sha256(raw).hexdigest()
    app.logger.info(
        f"[{req_id}] Export {fmt}: input_text_sha256={text_sha256}, output_sha256={out_sha256}, bytes={len(raw)}"
    )


@app.route('/api/export/txt', methods=['POST'])
def export_txt():
    req_id = uuid.uuid4().hex[:8]
    text, err_resp = _extract_export_text()
    if err_resp is not None:
        return err_resp

    buf = export_to_txt(text)
    _log_export_hashes(req_id, 'TXT', text, buf)
    return send_file(
        buf,
        as_attachment=True,
        download_name='tamil_recognized_text.txt',
        mimetype='text/plain; charset=utf-8'
    )


@app.route('/api/export/docx', methods=['POST'])
def export_docx_route():
    req_id = uuid.uuid4().hex[:8]
    text, err_resp = _extract_export_text()
    if err_resp is not None:
        return err_resp

    buf = export_to_docx(text)
    _log_export_hashes(req_id, 'DOCX', text, buf)
    return send_file(
        buf,
        as_attachment=True,
        download_name='tamil_recognized_text.docx',
        mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    )


@app.route('/api/export/pdf', methods=['POST'])
def export_pdf_route():
    req_id = uuid.uuid4().hex[:8]
    text, err_resp = _extract_export_text()
    if err_resp is not None:
        return err_resp

    buf = export_to_pdf(text)
    _log_export_hashes(req_id, 'PDF', text, buf)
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


@app.errorhandler(405)
def handle_method_not_allowed(e):
    return jsonify({'success': False, 'error': 'Method not allowed'}), 405


@app.errorhandler(413)
def handle_too_large(e):
    return jsonify({'success': False, 'error': f'Uploaded payload exceeds maximum limit of {_max_upload_mb} MB.'}), 413


@app.errorhandler(415)
def handle_unsupported_media(e):
    return jsonify({'success': False, 'error': f'Unsupported media type: {_sanitize_public_error(e)}'}), 415


@app.errorhandler(500)
@app.errorhandler(Exception)
def handle_server_error(e):
    if isinstance(e, HTTPException):
        return jsonify({'success': False, 'error': _sanitize_public_error(e)}), (e.code or 500)
    app.logger.error(f"Unhandled server error: {e}", exc_info=True)
    return jsonify({'success': False, 'error': f'Server error: {_sanitize_public_error(e)}'}), 500


if __name__ == '__main__':
    host = (os.environ.get('HOST') or '127.0.0.1').strip() or '127.0.0.1'
    port = _parse_int_env('PORT', 8000, 1, 65535)
    app.run(host=host, port=port, debug=False)
