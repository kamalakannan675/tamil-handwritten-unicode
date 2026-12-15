import os
import win32com.client

OUT_PPTX = r'D:\Tamil-Handwritten-OCR-Workspace\antigravity_files\presentations\Tamil_Handwritten_OCR_MCA_Presentation_Final.pptx'
PREVIEW_DIR = r'D:\Tamil-Handwritten-OCR-Workspace\antigravity_files\presentations\slide_previews'
DIAG_DIR = r'D:\Tamil-Handwritten-OCR-Workspace\antigravity_files\diagrams'
SHOT_DIR = r'D:\Tamil-Handwritten-OCR-Workspace\antigravity_files\screenshots'

os.makedirs(os.path.dirname(OUT_PPTX), exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)


def ole_rgb(r, g, b):
    return r + (g << 8) + (b << 16)


# Light-theme palette inspired by Mini Project PPT Format.ppt (#FFFFFF bg, #04617B teal accent)
WHITE = ole_rgb(255, 255, 255)
OFF_WHITE = ole_rgb(248, 250, 252)
BLUE_TINT = ole_rgb(239, 246, 255)
TEAL_TINT = ole_rgb(240, 253, 250)
AMBER_TINT = ole_rgb(255, 251, 235)
RED_TINT = ole_rgb(254, 242, 242)

TEAL = ole_rgb(4, 97, 123)        # #04617B (from template)
TEAL_DARK = ole_rgb(4, 92, 117)   # #045C75 (template footer)
NAVY = ole_rgb(15, 23, 42)        # #0F172A
SLATE = ole_rgb(71, 85, 105)      # #475569
MUTED = ole_rgb(100, 116, 139)    # #64748B
BORDER = ole_rgb(203, 213, 225)   # #CBD5E1
BLUE = ole_rgb(29, 78, 216)       # #1D4ED8
AMBER = ole_rgb(180, 83, 9)       # #B45309
RED = ole_rgb(185, 28, 28)        # #B91C1C

SLIDE_W = 720.0
SLIDE_H = 540.0
TOTAL_SLIDES = 23

# Office constants
PP_LAYOUT_BLANK = 12
MSO_SHAPE_RECT = 1
MSO_SHAPE_ROUNDED_RECT = 5
PP_ALIGN_LEFT = 1
PP_ALIGN_CENTER = 2
PP_ALIGN_RIGHT = 3
MSO_ANCHOR_TOP = 1
MSO_ANCHOR_MIDDLE = 3


def style_text(tf, text, font_name='Segoe UI', size=14, color=NAVY, bold=False, align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_TOP, line_spacing=1.18):
    try:
        tf.WordWrap = -1
    except Exception:
        pass
    try:
        tf.VerticalAnchor = anchor
    except Exception:
        pass
    tf.MarginLeft = 6
    tf.MarginRight = 6
    tf.MarginTop = 4
    tf.MarginBottom = 4
    tr = tf.TextRange
    tr.Text = text
    tr.Font.Name = font_name
    tr.Font.Size = size
    tr.Font.Color.RGB = color
    tr.Font.Bold = -1 if bold else 0
    tr.ParagraphFormat.Alignment = align
    tr.ParagraphFormat.SpaceAfter = 4
    return tr


def add_rect(slide, x, y, w, h, fill_rgb, border_rgb=None, border_pt=1.0, rounded=False):
    shape_type = MSO_SHAPE_ROUNDED_RECT if rounded else MSO_SHAPE_RECT
    sh = slide.Shapes.AddShape(shape_type, x, y, w, h)
    sh.Fill.Solid()
    sh.Fill.ForeColor.RGB = fill_rgb
    if border_rgb is not None:
        sh.Line.Visible = -1
        sh.Line.ForeColor.RGB = border_rgb
        sh.Line.Weight = border_pt
    else:
        sh.Line.Visible = 0
    if rounded and sh.Adjustments.Count >= 1:
        sh.Adjustments[1] = 0.04
    return sh


def add_textbox(slide, x, y, w, h, text, font_name='Segoe UI', size=14, color=NAVY, bold=False, align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_TOP):
    tb = slide.Shapes.AddTextbox(1, x, y, w, h)
    style_text(tb.TextFrame, text, font_name=font_name, size=size, color=color, bold=bold, align=align, anchor=anchor)
    return tb


def add_chrome(slide, slide_num, title, subtitle=''):
    # Explicit white light background
    slide.FollowMasterBackground = 0
    slide.Background.Fill.Solid()
    slide.Background.Fill.ForeColor.RGB = WHITE

    # Top teal accent bar
    add_rect(slide, 0, 0, SLIDE_W, 8, TEAL)
    # Subtle header bottom rule
    add_rect(slide, 32, 76, SLIDE_W - 64, 1.5, BORDER)
    # Small left teal accent pill next to title
    add_rect(slide, 32, 22, 6, 36, TEAL)

    add_textbox(slide, 46, 18, 636, 36, title, font_name='Segoe UI', size=22, color=TEAL, bold=True)
    if subtitle:
        add_textbox(slide, 46, 52, 636, 22, subtitle, font_name='Segoe UI', size=11, color=SLATE, bold=False)

    # Footer bar & slide number
    add_rect(slide, 32, 504, SLIDE_W - 64, 1.0, BORDER)
    add_textbox(slide, 32, 508, 520, 22,
                'Tamil Handwritten Character Recognition & Unicode Conversion System  |  MCA Mini Project',
                font_name='Arial', size=9.5, color=MUTED)
    add_textbox(slide, 600, 506, 88, 24, f'{slide_num} / {TOTAL_SLIDES}',
                font_name='Arial', size=11, color=TEAL_DARK, bold=True, align=PP_ALIGN_RIGHT)


def add_card(slide, x, y, w, h, heading, bullets, fill=OFF_WHITE, border=BORDER, heading_color=TEAL, body_size=12.5, font_name='Segoe UI'):
    add_rect(slide, x, y, w, h, fill, border_rgb=border, border_pt=1.2, rounded=True)
    add_rect(slide, x, y, w, 4, heading_color)
    add_textbox(slide, x + 10, y + 8, w - 20, 26, heading, font_name='Segoe UI', size=13.5, color=heading_color, bold=True)
    body = '\r'.join(f'• {b}' for b in bullets)
    add_textbox(slide, x + 10, y + 36, w - 20, h - 44, body, font_name=font_name, size=body_size, color=NAVY)


def add_table_slide(slide, x, y, w, h, headers, rows, font_size=11.5, col_widths=None):
    tbl_shape = slide.Shapes.AddTable(len(rows) + 1, len(headers), x, y, w, h)
    tbl = tbl_shape.Table
    if col_widths:
        for idx, cw in enumerate(col_widths):
            tbl.Columns(idx + 1).Width = cw
    for ci, htxt in enumerate(headers):
        cell = tbl.Cell(1, ci + 1)
        cell.Shape.Fill.Solid()
        cell.Shape.Fill.ForeColor.RGB = TEAL
        style_text(cell.Shape.TextFrame, htxt, font_name='Segoe UI', size=font_size, color=WHITE, bold=True, align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_MIDDLE)
    for ri, row in enumerate(rows):
        bg = WHITE if ri % 2 == 0 else OFF_WHITE
        for ci, val in enumerate(row):
            cell = tbl.Cell(ri + 2, ci + 1)
            cell.Shape.Fill.Solid()
            cell.Shape.Fill.ForeColor.RGB = bg
            style_text(cell.Shape.TextFrame, str(val), font_name='Segoe UI', size=font_size - 0.5, color=NAVY, bold=(ci == 0), align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_MIDDLE)
    return tbl_shape


def add_pic_fit(slide, img_path, box_x, box_y, box_w, box_h, border=BORDER):
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    scale = min(box_w / iw, box_h / ih)
    pw, ph = iw * scale, ih * scale
    px = box_x + (box_w - pw) / 2.0
    py = box_y + (box_h - ph) / 2.0
    if border is not None:
        add_rect(slide, px - 2, py - 2, pw + 4, ph + 4, WHITE, border_rgb=border, border_pt=1.0)
    slide.Shapes.AddPicture(img_path, 0, -1, px, py, pw, ph)


app = win32com.client.Dispatch('PowerPoint.Application')
try:
    pres = app.Presentations.Add(WithWindow=False)
    pres.PageSetup.SlideWidth = SLIDE_W
    pres.PageSetup.SlideHeight = SLIDE_H

    def new_slide():
        return pres.Slides.Add(pres.Slides.Count + 1, PP_LAYOUT_BLANK)

    # SLIDE 1: Title Slide
    s = new_slide()
    s.FollowMasterBackground = 0
    s.Background.Fill.Solid()
    s.Background.Fill.ForeColor.RGB = WHITE
    add_rect(s, 0, 0, SLIDE_W, 18, TEAL)
    add_rect(s, 0, SLIDE_H - 14, SLIDE_W, 14, TEAL)
    add_rect(s, 54, 108, 612, 290, OFF_WHITE, border_rgb=BORDER, border_pt=1.5, rounded=True)
    add_rect(s, 54, 108, 10, 290, TEAL)
    add_textbox(s, 84, 130, 560, 28, 'MCA MINI PROJECT PRESENTATION', font_name='Segoe UI', size=13, color=TEAL, bold=True)
    add_textbox(s, 84, 168, 560, 110, 'Tamil Handwritten Character Recognition\nand Unicode Conversion System',
                font_name='Segoe UI', size=28, color=NAVY, bold=True)
    add_textbox(s, 84, 284, 560, 58,
                'End-to-End Page Segmentation, TamilCRNN M1 (CNN + BiLSTM + CTC),\nUTF-8 NFC Unicode Reconstruction & TXT / DOCX / PDF Export',
                font_name='Segoe UI', size=14, color=SLATE)
    add_textbox(s, 84, 356, 560, 28,
                'Verified Environment: Windows 11 Pro  |  Python 3.11.7  |  PyTorch 2.14.0+cpu  |  Flask 3.1.0',
                font_name='Segoe UI', size=11.5, color=TEAL_DARK, bold=True)
    add_textbox(s, 600, 496, 88, 22, f'1 / {TOTAL_SLIDES}', font_name='Arial', size=11, color=TEAL_DARK, bold=True, align=PP_ALIGN_RIGHT)

    # SLIDE 2: Student, Guide & Institutional Details
    s = new_slide()
    add_chrome(s, 2, 'Candidate & Academic Supervision', 'Department of Computer Applications — Christ College of Engineering and Technology')
    add_card(s, 36, 98, 315, 225, 'Submitted By', [
        'Student Name: [STUDENT NAME]',
        'Register No.: [REGISTER NUMBER]',
        'Degree: Master of Computer Applications (MCA)',
        'Institution: Christ College of Engineering and Technology, Moolakulam, Puducherry - 605 010',
        'Affiliation: Pondicherry University',
    ], fill=BLUE_TINT, border=BLUE, heading_color=BLUE, body_size=12.5)
    add_card(s, 369, 98, 315, 225, 'Under the Guidance Of', [
        'Internal Guide: [INTERNAL GUIDE NAME]',
        'Designation: Assistant Professor in MCA',
        'Head of Department: [HOD / DEAN NAME]',
        'Academic Period: [ACADEMIC PERIOD]',
        'Demonstration Platform: Local Windows 11 Pro',
    ], fill=TEAL_TINT, border=TEAL, heading_color=TEAL, body_size=12.5)
    add_card(s, 36, 342, 648, 146, 'Project Summary', [
        'Goal: Digitize handwritten Tamil pages into editable UTF-8 NFC Unicode text and formatted A4 documents.',
        'Model: Frozen 73-class TamilCRNN M1 (4.35M trainable parameters) executed locally on CPU.',
        'Scope: Stateless local web application (no database, no user authentication, no cloud OCR backend).',
    ], fill=OFF_WHITE, border=BORDER, heading_color=NAVY, body_size=12.5)

    # SLIDE 3: Abstract & Project Objectives
    s = new_slide()
    add_chrome(s, 3, 'Abstract & Project Objectives', 'Bridging handwritten Tamil pages and editable Unicode documents')
    add_card(s, 36, 96, 648, 138, 'Abstract', [
        'Converts scanned or photographed handwritten Tamil pages (PNG, JPG, JPEG, BMP) into standards-compliant UTF-8 NFC Unicode text via a local Flask web interface.',
        'Combines memory-safe 600 DPI DCT decoding, Otsu binarization, projection line/word segmentation, TamilCRNN M1 inference, two-stage punctuation, interactive editing, and TXT/DOCX/PDF export.',
    ], fill=BLUE_TINT, border=BLUE, heading_color=BLUE, body_size=12.5)
    add_card(s, 36, 250, 648, 240, 'Key Objectives', [
        'Support drag-and-drop and file-picker upload up to 10 MB with pre-flight resolution checks.',
        'Safely process 600 DPI full-page scans (4960 x 7014) within 4 GB Windows RAM limits.',
        'Segment ruled/unruled handwritten lines and words without heavy OpenCV dependencies.',
        'Recognize Tamil words via 4-stage CNN + 2-layer BiLSTM + 73-class greedy CTC decoding.',
        'Enforce Tamil Unicode NFC normalization, geminate virama repair, and Stage A/B punctuation.',
        'Enable live browser editing and export to UTF-8 TXT, A4 DOCX (Nirmala UI), and A4 PDF (NotoSansTamil).',
    ], fill=OFF_WHITE, border=BORDER, heading_color=TEAL, body_size=12)

    # SLIDE 4: Problem Statement
    s = new_slide()
    add_chrome(s, 4, 'Problem Statement', 'Why handwritten Tamil full-page digitization is technically challenging')
    add_card(s, 36, 96, 316, 188, 'Tamil Script Complexity', [
        '247+ compound uyirmei syllables formed from base consonants + combining vowel signs.',
        'Pre-base markers (ெ, ே, ை) visually precede the consonant they logically follow.',
        'Pulli (virama ்) dots and tight diacritics are sensitive to low-resolution scaling.',
    ], fill=OFF_WHITE, border=BORDER, heading_color=TEAL, body_size=12, font_name='Nirmala UI')
    add_card(s, 368, 96, 316, 188, 'Page Layout & Capture Challenges', [
        'Ruled notebook lines intersect ascenders and horizontal character strokes.',
        'Tightly spaced lines, finger/border shadows, and varying inter-word gaps.',
        '600 DPI scans (~35 MP raw) risk memory exhaustion on 4 GB laptops if decoded naively.',
    ], fill=OFF_WHITE, border=BORDER, heading_color=BLUE, body_size=12)
    add_card(s, 36, 300, 648, 188, 'Need for an Integrated Local Desktop Solution', [
        'Manual re-typing of Tamil handwritten notes is slow, tedious, and error-prone.',
        'Isolated single-character classifiers cannot transcribe multi-line pages end-to-end.',
        'Users require an offline-capable tool with interactive Unicode review before generating final TXT, Word, or PDF documents.',
    ], fill=AMBER_TINT, border=AMBER, heading_color=AMBER, body_size=12.5)

    # SLIDE 5: Existing System & Disadvantages
    s = new_slide()
    add_chrome(s, 5, 'Existing System & Disadvantages', 'Limitations of manual transcription and legacy isolated-character baselines')
    add_card(s, 36, 96, 648, 152, 'Existing Approaches', [
        'Manual Typing: Users visually read handwritten sheets and re-type text via Tamil99 or phonetic keyboards.',
        'Legacy Isolated-Character Model: Earlier experiments used a 156-class uTHCDNet character classifier (now retired and removed from this M1-only distribution; /api/predict returns HTTP 503 LEGACY_MODEL_REMOVED).',
    ], fill=OFF_WHITE, border=BORDER, heading_color=SLATE, body_size=12.5)
    add_card(s, 36, 266, 648, 222, 'Disadvantages of Existing System', [
        'No Automated Full-Page Segmentation: Cannot extract lines and words automatically from document scans.',
        'High Human Effort: Manual typing of multi-paragraph pages consumes significant time and introduces typos.',
        'No Unicode Orthography Guards: Lacks combining-mark attachment, geminate virama repair, and NFC checks.',
        'No Pre-Flight Feedback: Low-resolution uploads fail silently without guiding the user.',
        'No Unified Document Export: Does not produce formatted A4 DOCX or embedded-font Tamil PDF outputs.',
    ], fill=RED_TINT, border=RED, heading_color=RED, body_size=12)

    # SLIDE 6: Proposed System & Features
    s = new_slide()
    add_chrome(s, 6, 'Proposed System & Key Features', 'Stateless Flask web application powered by PageSegmenter and TamilCRNN M1')
    add_card(s, 36, 96, 316, 392, 'Proposed Architecture Highlights', [
        'Memory-Aware 600 DPI Decoder: Uses libjpeg Image.draft() DCT scaling (1/2, 1/4, 1/8) + LANCZOS resize to max 2200 px.',
        'Zero-OpenCV Segmentation: Pure NumPy/Pillow/SciPy binarization, rule suppression, and projection splitting.',
        'TamilCRNN M1 Engine: 4-stage CNN + 2-layer BiLSTM + 73-class greedy CTC decoder.',
        'Stateless Local Execution: Runs entirely on 127.0.0.1:8000 with no DB, auth, or cloud dependency.',
    ], fill=TEAL_TINT, border=TEAL, heading_color=TEAL, body_size=12)
    add_card(s, 368, 96, 316, 392, 'User-Facing Features', [
        'Pre-Flight Advisory: Estimates median line height before full OCR inference.',
        'Two-Stage Punctuation: Stage A geometric marks (., ,, :, -, ..., ") + Stage B contextual restoration.',
        'Interactive Tamil Editor: #tamil-editor with NotoSansTamil font and live line/word/char counters.',
        'Multi-Format Export: One-click Copy, UTF-8 TXT, A4 DOCX (Nirmala UI), and A4 vector PDF.',
        'Hardened Security: 10 MB limit, pixel caps, strict base64 checks, and security HTTP headers.',
    ], fill=BLUE_TINT, border=BLUE, heading_color=BLUE, body_size=12)

    # SLIDE 7: System Specification (Verified Windows Environment)
    s = new_slide()
    add_chrome(s, 7, 'System Specification', 'Verified Windows 11 Pro hardware and software environment (Stage 2)')
    add_table_slide(s, 36, 96, 648, 386,
        ['Component', 'Verified Windows Specification'],
        [
            ['Operating System', 'Microsoft Windows 11 Pro (10.0.26200, 64-bit)'],
            ['Processor', 'Intel(R) Pentium(R) Gold G6400 CPU @ 4.00 GHz (2 Cores / 4 Logical)'],
            ['Installed RAM', '4 GB minimum (3.83 GB / 4,020,656 KB verified; 8 GB recommended)'],
            ['Python Runtime', 'Python 3.11.7 (64-bit AMD64)'],
            ['Web Framework & Frontend', 'Flask 3.1.0, Jinja2, HTML5, CSS3, Vanilla JS, NotoSansTamil-Regular.ttf'],
            ['Deep Learning & Math', 'torch 2.14.0+cpu (TORCH_NUM_THREADS=1), numpy 2.4.6, scipy 1.17.1'],
            ['Imaging & Export Stack', 'Pillow 12.1.1, python-docx 1.2.0, matplotlib 3.11.2, fonttools 4.65.0'],
            ['Testing & Verification', 'pytest 9.2.0, pypdfium2 5.6.0, pdfplumber 0.11.9, sympy 1.14.0'],
            ['Browser & VCS', 'Google Chrome / Microsoft Edge; Git 2.52.0.windows.1 + Git LFS'],
        ],
        font_size=11.5, col_widths=[210, 438]
    )

    # SLIDE 8: System Architecture
    s = new_slide()
    add_chrome(s, 8, 'System Architecture', 'Three-layer stateless architecture (Presentation -> Flask API -> OCR Engine)')
    add_pic_fit(s, os.path.join(DIAG_DIR, '01_system_architecture.png'), 36, 86, 648, 368)
    add_textbox(s, 36, 462, 648, 36,
                'Note: Architecture reflects actual source code — stateless in-memory BytesIO processing with zero database, authentication, or cloud backend.',
                font_name='Segoe UI', size=11, color=SLATE, bold=True, align=PP_ALIGN_CENTER)

    # SLIDE 9: Application Workflow
    s = new_slide()
    add_chrome(s, 9, 'Application Workflow', 'Interactive end-to-end user flow from upload to document export')
    add_pic_fit(s, os.path.join(DIAG_DIR, '02_application_workflow.png'), 36, 88, 648, 360)
    add_textbox(s, 36, 458, 648, 38,
                'Invalid extensions are blocked on the client; corrupt bytes, oversized payloads, and missing images return structured HTTP 400/413/415 JSON errors.',
                font_name='Segoe UI', size=11, color=SLATE, align=PP_ALIGN_CENTER)

    # SLIDE 10: Image Preprocessing & Page Segmentation
    s = new_slide()
    add_chrome(s, 10, 'Image Preprocessing & Page Segmentation', 'From 600 DPI scan to clean line and word crops')
    add_pic_fit(s, os.path.join(DIAG_DIR, '03_ocr_processing_pipeline.png'), 36, 86, 648, 330)
    add_card(s, 36, 424, 648, 72, 'Key Techniques (app/main.py & src/ocr/page_segmentation.py)', [
        'JPEG Image.draft(1/2..1/8) + EXIF transpose + white alpha composite + LANCZOS (<=2200 px); Otsu binarization, horizontal rule suppression, bounded line splitting, and stray-speck-safe adaptive word segmentation.',
    ], fill=TEAL_TINT, border=TEAL, heading_color=TEAL, body_size=10.5)

    # SLIDE 11: TamilCRNN M1 Model Architecture
    s = new_slide()
    add_chrome(s, 11, 'OCR Model Architecture — TamilCRNN M1', '4-stage CNN + Linear projection + 2-layer BiLSTM + 73-class CTC head')
    add_pic_fit(s, os.path.join(DIAG_DIR, '04_tamil_crnn_architecture.png'), 36, 86, 648, 326)
    add_card(s, 36, 420, 648, 76, 'Production Checkpoint Integrity (Verified SHA-256 on Windows)', [
        'Active: best_model_finetuned_inference_only.pt (17,425,083 B, SHA-256 04a58203...cfa392) | Base: best_model.pt (17,421,557 B, cb714704...7c8eeb) | Vocab: tamil_ctc_char_vocab.json (73 classes, 421a8911...0cea7).',
    ], fill=AMBER_TINT, border=AMBER, heading_color=AMBER, body_size=10.5)

    # SLIDE 12: Tamil Unicode Conversion & Punctuation
    s = new_slide()
    add_chrome(s, 12, 'Tamil Unicode Reconstruction & Punctuation', 'Orthography-aware post-processing after greedy CTC decoding')
    add_card(s, 36, 96, 316, 188, 'CTC Decoding & Confidence', [
        'ctc_greedy_decode() collapses repeated frame tokens and strips <blank> (ID 0).',
        'Maps 72 Tamil/hyphen tokens to UTF-8 NFC.',
        'compute_ctc_word_confidence() reports uncalibrated softmax margins.',
    ], fill=BLUE_TINT, border=BLUE, heading_color=BLUE, body_size=12)
    add_card(s, 368, 96, 316, 188, 'Virama Repair & Word Refusion', [
        'guard_consecutive_virama_with_logits() & repair_geminate_virama() fix misplaced pulli sequences.',
        'D4c word refusion merges split fragments while protecting short standalone words.',
        'Orphan combining marks attach cleanly during line assembly.',
    ], fill=TEAL_TINT, border=TEAL, heading_color=TEAL, body_size=12)
    add_card(s, 36, 300, 648, 190, 'Two-Stage Punctuation & Non-Destructive Validation', [
        'Stage A (analyze_word_crop_punctuation): Geometric component analysis detects ., ,, :, -, ..., " while safeguarding Tamil pulli and vowel kombu strokes.',
        'Stage B (restore_tamil_punctuation): Contextual finite-predicate and interrogative rules restore sentence-ending marks into enhanced_text while keeping original_text intact.',
        'validate_tamil_unicode_sequence(): Flags leading combining marks, consecutive viramas, or invalid vowel signs without mutating text.',
    ], fill=OFF_WHITE, border=BORDER, heading_color=NAVY, body_size=11.5)

    # SLIDE 13: System Modules
    s = new_slide()
    add_chrome(s, 13, 'System Modules & Responsibilities', 'Modular separation across Flask web layer, OCR engine, and exporters')
    add_table_slide(s, 36, 96, 648, 392,
        ['Module Path', 'Primary Responsibilities'],
        [
            ['app/main.py (934 L)', 'Flask routes, 600 DPI Image.draft() prep, lazy M1 init, thread locks, security headers'],
            ['app/unicode_converter.py (556 L)', 'UTF-8 TXT, A4 DOCX (Nirmala UI), A4 vector PDF (NotoSansTamil + CMap patch)'],
            ['app/templates & static/', 'Two-panel Jinja2 UI (index.html), responsive CSS, Fetch API controller (app.js)'],
            ['src/models/crnn.py (83 L)', 'TamilCRNN 4-stage CNN + Linear(512, 256) + 2-layer BiLSTM + CTC head'],
            ['src/ocr/page_segmentation.py (896 L)', 'Otsu thresholding, rule/border filtering, line/word segmentation, preflight'],
            ['src/ocr/punctuation.py (508 L)', 'Stage A geometric punctuation isolation & Stage B contextual restoration'],
            ['src/ocr/full_page_ocr.py (903 L)', 'End-to-end orchestrator, word refusion, NFC assembly, anomaly validator'],
            ['src/inference/ctc_decoder.py & vocab.py', 'Greedy CTC decode, confidence metrics, Levenshtein CER/WER, virama repair'],
        ],
        font_size=11, col_widths=[230, 418]
    )

    # SLIDE 14: Data Flow Diagram
    s = new_slide()
    add_chrome(s, 14, 'Overall Data Flow Diagram (Level 1)', 'In-memory data movement with read-only model, vocab, and font assets')
    add_pic_fit(s, os.path.join(DIAG_DIR, '05_data_flow_diagram.png'), 36, 86, 648, 398)

    # SLIDE 15: UML Use Case Diagram
    s = new_slide()
    add_chrome(s, 15, 'UML Use Case Diagram', 'Single-actor local web application interactions')
    add_pic_fit(s, os.path.join(DIAG_DIR, '06_use_case_diagram.png'), 36, 86, 648, 398)

    # SLIDE 16: Web UI & Error Handling Screenshots
    s = new_slide()
    add_chrome(s, 16, 'User Interface & Error Handling (Windows 11)', 'Actual browser screenshots captured from http://127.0.0.1:8000')
    add_pic_fit(s, os.path.join(SHOT_DIR, '01_windows_home_initial.png'), 36, 92, 270, 325)
    add_textbox(s, 36, 424, 270, 56, 'Initial Home UI\nClean two-panel upload & output workspace', font_name='Segoe UI', size=10.5, color=NAVY, align=PP_ALIGN_CENTER)
    add_pic_fit(s, os.path.join(SHOT_DIR, '02_windows_invalid_file_error.png'), 322, 92, 174, 325)
    add_textbox(s, 322, 424, 174, 56, 'Client Guard (.txt)\nUnsupported format alert', font_name='Segoe UI', size=10.5, color=NAVY, align=PP_ALIGN_CENTER)
    add_pic_fit(s, os.path.join(SHOT_DIR, '03_windows_corrupt_image_error.png'), 510, 92, 174, 325)
    add_textbox(s, 510, 424, 174, 56, 'Backend HTTP 400\nCorrupt JPEG error alert', font_name='Segoe UI', size=10.5, color=NAVY, align=PP_ALIGN_CENTER)

    # SLIDE 17: Real OCR Demonstration (sample_1.jpg)
    s = new_slide()
    add_chrome(s, 17, 'Live Windows OCR Demonstration (sample_1.jpg)', 'Authorized 600 DPI full-page scan (4960 x 7014 -> 1556 x 2200)')
    add_pic_fit(s, os.path.join(SHOT_DIR, '04_windows_sample1_uploaded_preflight.png'), 36, 88, 200, 345)
    add_pic_fit(s, os.path.join(SHOT_DIR, '05_windows_sample1_ocr_output.png'), 250, 88, 200, 345)
    add_card(s, 466, 94, 218, 338, 'Observed OCR Output', [
        'Input: sample_1.jpg (2,971 KB, 600 DPI).',
        'Pre-flight: 5.26s, status=good, optimized 4960x7014 -> 1556x2200.',
        'OCR Inference: 10.50s server time (10.21s core OCR).',
        'Output: 15 lines, 71 words, 560 chars (UTF-8 NFC valid).',
        'Sample text: "சிறிய கதை / ஒரு கிராழ்தில் ஒரு விவசாயி வாழ்ந்தான்..."',
    ], fill=TEAL_TINT, border=TEAL, heading_color=TEAL, body_size=11, font_name='Nirmala UI')
    add_textbox(s, 36, 444, 648, 44,
                'Note: Minor character substitutions (e.g., கிராழ்தில் vs கிராமத்தில்) reflect greedy CTC decoding without a Tamil language model, motivating the editable UI.',
                font_name='Nirmala UI', size=10.5, color=SLATE, align=PP_ALIGN_CENTER)

    # SLIDE 18: Interactive Editing & Multi-Format Export Verification
    s = new_slide()
    add_chrome(s, 18, 'Interactive Editing & Document Exports', 'Appended Tamil edit verified across TXT, DOCX, and visual PDF renders')
    add_pic_fit(s, os.path.join(SHOT_DIR, '06_windows_edited_tamil_output.png'), 36, 88, 205, 345)
    add_pic_fit(s, os.path.join(SHOT_DIR, '08_windows_exported_pdf_page_1.png'), 255, 88, 205, 345)
    add_card(s, 474, 94, 210, 338, 'Verified Export Artifacts', [
        'Edited Text Appended: "திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க." (16 lines, 76 words, 598 chars).',
        'TXT (1,608 B): UTF-8 NFC exact match.',
        'DOCX (37,493 B): 18 paragraphs, A4 Nirmala UI, edit verified.',
        'PDF (64,243 B): 1 A4 page, crisp NotoSansTamil render verified via pypdfium2.',
    ], fill=BLUE_TINT, border=BLUE, heading_color=BLUE, body_size=11, font_name='Nirmala UI')
    add_textbox(s, 36, 444, 648, 44,
                'All three browser-downloaded files were opened and inspected in Stage 2 (antigravity_files/test-results/exports/).',
                font_name='Segoe UI', size=10.5, color=SLATE, align=PP_ALIGN_CENTER)

    # SLIDE 19: Testing Methodology & Windows Test Results
    s = new_slide()
    add_chrome(s, 19, 'Testing Methodology & Windows Test Results', 'Fresh verification executed exclusively on Windows 11 Pro (Stage 2)')
    add_table_slide(s, 36, 94, 320, 250,
        ['Pytest Metric', 'Actual Windows Result'],
        [
            ['Test Modules', '20 test_*.py files'],
            ['Collected', '183'],
            ['Passed', '181'],
            ['Failed / Errors', '0 / 0'],
            ['Skipped', '2 (missing hand-written.png; slow 5.1 GB zip disabled)'],
            ['Duration', '141.00s pytest (164.136s wall)'],
            ['Exit Code', '0 (PASS)'],
        ],
        font_size=11, col_widths=[120, 200]
    )
    add_card(s, 372, 94, 312, 250, 'API & Functional Verification', [
        '/health & /api/health: PASS (200 OK, 73 classes).',
        'Formats: JPEG (4 samples), PNG, BMP: PASS.',
        'Error Guards: .txt, corrupt .jpg, missing image, empty export, retired /api/predict (503): PASS.',
        'Browser Console Check: NOT TESTED (browser subagent stopped with 429 quota error on final turn; /favicon.ico 404 observed in server logs).',
    ], fill=TEAL_TINT, border=TEAL, heading_color=TEAL, body_size=11)
    add_card(s, 36, 360, 648, 128, 'Four 600 DPI Full-Page Demonstration Images (samples/600dpi_full_page_samples/)', [
        'All 4 files verified present on Windows: sample_1.jpg (3.04 MB), sample_2.jpg (2.99 MB), sample_3.jpg (2.88 MB), sample_4.jpg (3.50 MB) — each 4960 x 7014 RGB at 600 x 600 DPI.',
        'Private benchmark fixtures (tests/fixtures/real_world_600dpi/) and tamil_word_dataset.zip remain excluded from GitHub.',
    ], fill=OFF_WHITE, border=BORDER, heading_color=NAVY, body_size=11)

    # SLIDE 20: Windows Performance & Memory Profile
    s = new_slide()
    add_chrome(s, 20, 'Windows Performance & Memory Results', 'Measured on Intel Pentium Gold G6400 @ 4.00 GHz, 3.83 GB RAM (TORCH_NUM_THREADS=1)')
    add_table_slide(s, 36, 94, 648, 250,
        ['Sample / Stage', 'Prep / Seg', 'Inference + Post', 'Total Time', 'Output'],
        [
            ['Cold Import (app.main) / Model Load', '—', '—', '29.71s / 0.72s', '246.2 MB RSS'],
            ['sample_1.jpg (3 runs: min / max / avg)', '0.23s / 1.05s avg', '5.81–6.12s (5.93s avg)', '6.13–9.29s (7.21s avg)', '15 L, 71 W, 560 C'],
            ['sample_2.jpg (4960x7014 -> 1556x2200)', '0.21s / 0.11s', '5.7821s', '6.1045s', '15 L, 69 W, 554 C'],
            ['sample_3.jpg (4960x7014 -> 1556x2200)', '0.21s / 0.16s', '5.7396s', '6.1078s', '16 L, 68 W, 558 C'],
            ['sample_4.jpg (4960x7014 -> 1556x2200)', '0.21s / 0.14s', '7.2422s', '7.5942s', '19 L, 96 W, 712 C'],
        ],
        font_size=10.5, col_widths=[205, 110, 125, 115, 93]
    )
    add_card(s, 36, 362, 648, 124, 'Windows Memory Footprint (Working Set RSS)', [
        'Process Start: 13.57 MB  ->  After Import: 211.05 MB  ->  After Model Load: 246.20 MB  ->  After sample_1 OCR: 291.49 MB (Peak Working Set: 350.23 MB).',
        'Note: Run 1 segmentation (2.92s vs ~0.11s warm) reflects initial lazy SciPy loading; repeated runs stabilize around ~6.1s total.',
    ], fill=BLUE_TINT, border=BLUE, heading_color=BLUE, body_size=11.5)

    # SLIDE 21: Limitations & Future Scope
    s = new_slide()
    add_chrome(s, 21, 'Limitations & Future Scope', 'Honest technical boundaries and planned enhancements')
    add_card(s, 36, 96, 316, 390, 'Observed Limitations', [
        'Greedy CTC Decoding: No beam search or Tamil dictionary rescoring; visually similar strokes require user review.',
        'Layout Assumptions: Sensitive to heavy camera skew, multi-column text, and <20 px line height.',
        'PDF Text Extraction Order: Visual render is crisp, while pdfplumber extracts pre-base vowel ை before its consonant.',
        'Minor UI/API Notes: Cold import ~29.7s on 4 GB RAM; corrupt JPEG error exposes BytesIO repr; /favicon.ico 404; browser console NOT TESTED.',
    ], fill=AMBER_TINT, border=AMBER, heading_color=AMBER, body_size=11, font_name='Nirmala UI')
    add_card(s, 368, 96, 316, 390, 'Future Enhancements', [
        'CTC Prefix Beam Search & Tamil Language Model rescoring for higher word accuracy.',
        'Automatic Skew Estimation & Deskewing for angled mobile camera captures.',
        'Logical Unicode Text-Layer Ordering in PDF exports for exact copy-paste extraction.',
        'Multi-Page Document Batching with clean progress feedback.',
        'Minor Polish: Add favicon.ico and strip internal BytesIO object repr from user error strings.',
    ], fill=TEAL_TINT, border=TEAL, heading_color=TEAL, body_size=11.5)

    # SLIDE 22: Conclusion & Bibliography
    s = new_slide()
    add_chrome(s, 22, 'Conclusion & Bibliography', 'Summary of verified deliverables and core references')
    add_card(s, 36, 94, 648, 178, 'Conclusion', [
        'Delivered a verified local Windows Tamil Handwritten OCR web application using frozen TamilCRNN M1 weights, Otsu/projection segmentation, Tamil Unicode NFC repair, and TXT/DOCX/PDF export.',
        'Windows 11 Pro verification passed 181/183 tests (0 failures), demonstrated full-page OCR + Tamil editing + multi-format exports on 600 DPI samples, and stayed within 350.23 MB peak working-set RAM.',
    ], fill=TEAL_TINT, border=TEAL, heading_color=TEAL, body_size=11.5)
    add_card(s, 36, 286, 648, 202, 'Bibliography', [
        'Books / Papers: Graves et al. (2006) "Connectionist Temporal Classification" (ICML); Shi et al. (2017) "CRNN" (IEEE TPAMI); Otsu (1979) "Threshold Selection Method" (IEEE TSMC); Thillaiarasu et al. "uTHCD Benchmark" (research/).',
        'Websites / Standards: PyTorch Docs (pytorch.org); Flask Docs (flask.palletsprojects.com); Pillow Docs (pillow.readthedocs.io); Unicode Tamil Block U+0B80–U+0BFF (unicode.org).',
    ], fill=OFF_WHITE, border=BORDER, heading_color=NAVY, body_size=11.5)

    # SLIDE 23: Thank You
    s = new_slide()
    s.FollowMasterBackground = 0
    s.Background.Fill.Solid()
    s.Background.Fill.ForeColor.RGB = WHITE
    add_rect(s, 0, 0, SLIDE_W, 18, TEAL)
    add_rect(s, 0, SLIDE_H - 14, SLIDE_W, 14, TEAL)
    add_rect(s, 90, 150, 540, 220, OFF_WHITE, border_rgb=BORDER, border_pt=1.5, rounded=True)
    add_textbox(s, 110, 195, 500, 70, 'Thank You', font_name='Segoe UI', size=42, color=TEAL, bold=True, align=PP_ALIGN_CENTER)
    add_textbox(s, 110, 275, 500, 60,
                'Tamil Handwritten Character Recognition and Unicode Conversion System\nQuestions & Live Windows Demonstration',
                font_name='Segoe UI', size=14, color=SLATE, align=PP_ALIGN_CENTER)
    add_textbox(s, 600, 496, 88, 22, f'{TOTAL_SLIDES} / {TOTAL_SLIDES}', font_name='Arial', size=11, color=TEAL_DARK, bold=True, align=PP_ALIGN_RIGHT)

    # Save .pptx (24 = ppSaveAsOpenXMLPresentation)
    pres.SaveAs(OUT_PPTX, 24)
    print('Saved PPTX:', OUT_PPTX, 'Slides:', pres.Slides.Count, 'Bytes:', os.path.getsize(OUT_PPTX))

    # Export every slide to PNG for visual inspection
    for i in range(1, pres.Slides.Count + 1):
        out_png = os.path.join(PREVIEW_DIR, f'slide_{i:02d}.png')
        pres.Slides(i).Export(out_png, 'PNG', 1200, 900)
    print('Exported', pres.Slides.Count, 'slide PNGs to', PREVIEW_DIR)

    pres.Close()
finally:
    app.Quit()
