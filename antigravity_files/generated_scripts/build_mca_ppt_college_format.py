import os
import shutil
from pathlib import Path
import win32com.client

WS = Path(r"D:\Tamil-Handwritten-OCR-Workspace")
TEMPLATE_PPT = WS / "Mini Project PPT Format.ppt"
OUT_PPTX = WS / "antigravity_files" / "presentations" / "Tamil_Handwritten_OCR_MCA_Presentation_College_Format_Final.pptx"
OUT_PDF = WS / "antigravity_files" / "presentations" / "Tamil_Handwritten_OCR_MCA_Presentation_College_Format_Final.pdf"
PREVIEW_DIR = WS / "antigravity_files" / "presentations" / "slide_previews_college_format"
DIAG_DIR = WS / "antigravity_files" / "diagrams"
SHOT_DIR = WS / "antigravity_files" / "screenshots"
LOGO_SMALL = Path(r"C:\Users\VS\.gemini\antigravity\brain\8529417f-74ad-4034-85b9-c064c70c9a0e\scratch\ppt_ref\ref_s1_sh2.png")
LOGO_LARGE = Path(r"C:\Users\VS\.gemini\antigravity\brain\8529417f-74ad-4034-85b9-c064c70c9a0e\scratch\ppt_ref\ref_s2_sh4.png")
SCRATCH_PPT = Path(r"C:\Users\VS\.gemini\antigravity\brain\8529417f-74ad-4034-85b9-c064c70c9a0e\scratch\temp_flow_seed.ppt")


def ole_rgb(r, g, b):
    return r + (g << 8) + (b << 16)


WHITE = ole_rgb(255, 255, 255)
BLACK = ole_rgb(0, 0, 0)
NAVY = ole_rgb(15, 23, 42)
SLATE = ole_rgb(51, 65, 85)
TEAL_TITLE = 8085764   # RGB(4, 97, 123) exact template title RGB
TEAL_FOOTER = 7691268  # RGB(4, 92, 117) exact template footer RGB
CARD_BG = ole_rgb(248, 250, 252)
BORDER_GRAY = ole_rgb(203, 213, 225)
HEADER_BG = ole_rgb(226, 232, 240)

PP_ALIGN_LEFT = 1
PP_ALIGN_CENTER = 2
PP_ALIGN_RIGHT = 3
MSO_ANCHOR_TOP = 1
MSO_ANCHOR_MIDDLE = 3
PP_LAYOUT_BLANK = 12


def add_tb(slide, x, y, w, h, text, font_name="Times New Roman", size=16, color=BLACK,
           bold=False, italic=False, align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_TOP, space_after=5):
    tb = slide.Shapes.AddTextbox(1, x, y, w, h)
    tf = tb.TextFrame
    tf.WordWrap = -1
    tf.VerticalAnchor = anchor
    tf.MarginLeft = 4
    tf.MarginRight = 4
    tf.MarginTop = 2
    tf.MarginBottom = 2
    tr = tf.TextRange
    tr.Text = text.replace("\n", "\r")
    tr.Font.Name = font_name
    tr.Font.Size = size
    tr.Font.Color.RGB = color
    tr.Font.Bold = -1 if bold else 0
    tr.Font.Italic = -1 if italic else 0
    # Apply Nirmala UI specifically to runs containing Tamil script glyphs
    if any("\u0B80" <= ch <= "\u0BFF" for ch in text):
        try:
            for ci in range(1, tr.Characters().Count + 1):
                ch_obj = tr.Characters(ci, 1)
                if "\u0B80" <= ch_obj.Text <= "\u0BFF":
                    ch_obj.Font.Name = "Nirmala UI"
        except Exception:
            tr.Font.Name = "Nirmala UI"
    # Explicitly set points mode for LineRuleBefore/After so SpaceAfter is points, NOT blank lines!
    for pi in range(1, tr.Paragraphs().Count + 1):
        pf = tr.Paragraphs(pi).ParagraphFormat
        pf.Alignment = align
        pf.LineRuleWithin = -1
        pf.SpaceWithin = 1.15
        pf.LineRuleBefore = 0
        pf.SpaceBefore = 0
        pf.LineRuleAfter = 0
        pf.SpaceAfter = space_after
    return tb


def add_rect_card(slide, x, y, w, h, fill=CARD_BG, border=BORDER_GRAY, border_pt=0.75):
    sh = slide.Shapes.AddShape(1, x, y, w, h)
    sh.Fill.Solid()
    sh.Fill.ForeColor.RGB = fill
    if border is not None:
        sh.Line.Visible = -1
        sh.Line.ForeColor.RGB = border
        sh.Line.Weight = border_pt
    else:
        sh.Line.Visible = 0
    return sh


def add_table(slide, x, y, w, h, headers, rows, col_widths=None, font_size=12.5):
    tbl_shape = slide.Shapes.AddTable(len(rows) + 1, len(headers), x, y, w, h)
    tbl = tbl_shape.Table
    if col_widths:
        for ci, cw in enumerate(col_widths):
            tbl.Columns(ci + 1).Width = cw
    for ci, hdr in enumerate(headers):
        cell = tbl.Cell(1, ci + 1)
        cell.Shape.Fill.Solid()
        cell.Shape.Fill.ForeColor.RGB = HEADER_BG
        cell.Shape.TextFrame.MarginLeft = 5
        cell.Shape.TextFrame.MarginRight = 5
        cell.Shape.TextFrame.MarginTop = 3
        cell.Shape.TextFrame.MarginBottom = 3
        tr = cell.Shape.TextFrame.TextRange
        tr.Text = hdr
        tr.Font.Name = "Times New Roman"
        tr.Font.Size = font_size
        tr.Font.Bold = -1
        tr.Font.Color.RGB = BLACK
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tbl.Cell(ri + 2, ci + 1)
            cell.Shape.Fill.Solid()
            cell.Shape.Fill.ForeColor.RGB = WHITE if ri % 2 == 0 else CARD_BG
            cell.Shape.TextFrame.MarginLeft = 5
            cell.Shape.TextFrame.MarginRight = 5
            cell.Shape.TextFrame.MarginTop = 3
            cell.Shape.TextFrame.MarginBottom = 3
            txt = str(val)
            has_tamil = any("\u0B80" <= ch <= "\u0BFF" for ch in txt)
            tr = cell.Shape.TextFrame.TextRange
            tr.Text = txt
            tr.Font.Name = "Nirmala UI" if has_tamil else "Times New Roman"
            tr.Font.Size = font_size - 0.5
            tr.Font.Bold = 0
            tr.Font.Color.RGB = BLACK
    return tbl_shape


def add_flow_chrome(slide, slide_num, title_text=None, title_size=26):
    # Preserve Flow SlideMaster wave background; hide master SlideNumber so only our single footer renders cleanly
    slide.FollowMasterBackground = -1
    try:
        slide.HeadersFooters.SlideNumber.Visible = 0
    except Exception:
        pass
    if LOGO_SMALL.exists():
        slide.Shapes.AddPicture(str(LOGO_SMALL), 0, -1, 16.0, 14.0, 56.0, 56.0)
    if title_text:
        add_tb(
            slide, 84.0, 52.0, 610.0, 44.0, title_text,
            font_name="Algerian", size=title_size, color=TEAL_TITLE,
            bold=False, align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_MIDDLE, space_after=0,
        )
    # Exact template slide number placement & font
    add_tb(
        slide, 624.0, 500.5, 60.0, 28.8, str(slide_num),
        font_name="Arial", size=12.0, color=TEAL_FOOTER,
        bold=False, align=PP_ALIGN_RIGHT, anchor=MSO_ANCHOR_TOP, space_after=0,
    )


def add_pic_framed(slide, img_path, x, y, w, h):
    add_rect_card(slide, x - 2, y - 2, w + 4, h + 4, fill=WHITE, border=BORDER_GRAY, border_pt=0.75)
    # LockAspectRatio via Picture object after loading at native aspect or explicit fitted box
    pic = slide.Shapes.AddPicture(str(img_path), 0, -1, x, y, -1, -1)
    scale = min(w / pic.Width, h / pic.Height)
    new_w = pic.Width * scale
    new_h = pic.Height * scale
    pic.LockAspectRatio = -1
    pic.Width = new_w
    pic.Left = x + (w - new_w) / 2.0
    pic.Top = y + (h - new_h) / 2.0
    return pic


def build():
    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    for f in PREVIEW_DIR.glob("*.png"):
        f.unlink()

    # Copy original template to scratch ONLY; never modify Mini Project PPT Format.ppt
    shutil.copy2(TEMPLATE_PPT, SCRATCH_PPT)

    ppt_app = win32com.client.Dispatch("PowerPoint.Application")
    pres = ppt_app.Presentations.Open(str(SCRATCH_PPT), ReadOnly=False, Untitled=False, WithWindow=False)
    try:
        # Remove all 20 sample slides while retaining the Flow SlideMaster & Design
        while pres.Slides.Count > 0:
            pres.Slides(pres.Slides.Count).Delete()

        master = pres.Designs(1).SlideMaster
        blank_layout = None
        for idx in range(1, master.CustomLayouts.Count + 1):
            cl = master.CustomLayouts(idx)
            if "blank" in cl.Name.lower():
                blank_layout = cl
                break

        def new_slide():
            if blank_layout is not None:
                return pres.Slides.AddSlide(pres.Slides.Count + 1, blank_layout)
            return pres.Slides.Add(pres.Slides.Count + 1, PP_LAYOUT_BLANK)

        # ------------------------------------------------------------------
        # SLIDE 1: Project Title (Core Template Slide 1)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 1, title_text=None)
        add_tb(
            s, 48.0, 175.0, 624.0, 110.0,
            "TAMIL HANDWRITTEN CHARACTER RECOGNITION AND UNICODE CONVERSION SYSTEM",
            font_name="Algerian", size=29.0, color=TEAL_TITLE, align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE,
        )
        add_tb(
            s, 90.0, 305.0, 540.0, 65.0,
            "MCA MINI PROJECT PRESENTATION\nLocal Windows Platform | Python Flask + TamilCRNN M1",
            font_name="Times New Roman", size=18.0, color=SLATE, bold=True, align=PP_ALIGN_CENTER,
        )

        # ------------------------------------------------------------------
        # SLIDE 2: Submitted By (Core Template Slide 2)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 2, title_text="SUBMITTED BY", title_size=28)
        add_tb(
            s, 48.0, 106.0, 624.0, 56.0,
            "Tamil Handwritten Character Recognition and Unicode Conversion System",
            font_name="Times New Roman", size=20.0, color=TEAL_TITLE, bold=True, align=PP_ALIGN_CENTER,
        )
        add_tb(
            s, 48.0, 166.0, 624.0, 185.0,
            "Submitted by\n[STUDENT NAME]\nRegister No: [REGISTER NUMBER]\n"
            "Department of Computer Applications\nChrist College of Engineering & Technology\n"
            "Moolakulam, Puducherry – 605 010\n[ACADEMIC PERIOD]",
            font_name="Times New Roman", size=19.0, color=BLACK, bold=True, align=PP_ALIGN_CENTER, space_after=4,
        )
        if LOGO_LARGE.exists():
            s.Shapes.AddPicture(str(LOGO_LARGE), 0, -1, 316.0, 382.0, 88.0, 88.0)

        # ------------------------------------------------------------------
        # SLIDE 3: Under the Guidance Of (Core Template Slide 3)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 3, title_text="UNDER THE GUIDANCE OF", title_size=28)
        add_rect_card(s, 72.0, 140.0, 576.0, 310.0)
        add_tb(
            s, 92.0, 162.0, 536.0, 265.0,
            "Internal Project Guide\n[INTERNAL GUIDE NAME]\nAssistant Professor\nDepartment of Computer Applications\n\n"
            "Head of the Department: [HOD / DEAN NAME]\nPrincipal: [PRINCIPAL NAME]\nChrist College of Engineering & Technology, Puducherry",
            font_name="Times New Roman", size=17.5, color=BLACK, bold=True, align=PP_ALIGN_CENTER, space_after=4,
        )

        # ------------------------------------------------------------------
        # SLIDE 4: Abstract (Core Template Slide 4)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 4, title_text="ABSTRACT", title_size=28)
        add_tb(
            s, 44.0, 112.0, 632.0, 368.0,
            "• Manual transcription of handwritten Tamil documents into digital Unicode text is slow, error-prone, and difficult to search or edit.\n\n"
            "• This project implements an offline, browser-accessible Tamil Handwritten Character Recognition and Unicode Conversion System using Python, Flask, Jinja2, PyTorch, and bundled Noto Sans Tamil typography.\n\n"
            "• Multi-line scanned images undergo projection-based line/word segmentation, recognition via the pretrained TamilCRNN M1 model (CNN + 2-layer BiLSTM + CTC across 73 classes), punctuation restoration, and Unicode NFC normalization.\n\n"
            "• Recognized output is editable in the browser and exports cleanly to UTF-8 TXT, A4 DOCX, and A4 PDF on a standard Windows 11 laptop without database or cloud dependencies.",
            font_name="Times New Roman", size=16.5, color=BLACK, align=PP_ALIGN_LEFT, space_after=8,
        )

        # ------------------------------------------------------------------
        # SLIDE 5: Project Description - Problem (Core Template Slide 5)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 5, title_text="PROJECT DESCRIPTION - PROBLEM", title_size=25)
        add_tb(
            s, 44.0, 112.0, 632.0, 368.0,
            "• Tamil Orthographic Complexity: Compound uyirmei characters combine consonants with left/right/split vowel modifiers (ெ, ே, ை, ா) and small pulli (்) dots.\n\n"
            "• Handwriting & Layout Variability: Uneven baseline skew, narrow inter-word gaps, and ruled notebook backgrounds break naive character segmentation.\n\n"
            "• Punctuation Outside CTC Vocabulary: Standard 73-class word OCR models omit sentence punctuation markers such as periods, commas, and colons.\n\n"
            "• Portable Offline Requirement: College evaluation requires a self-contained Windows CPU application producing valid editable Tamil documents without cloud servers.",
            font_name="Times New Roman", size=16.5, color=BLACK, align=PP_ALIGN_LEFT, space_after=8,
        )

        # ------------------------------------------------------------------
        # SLIDE 6: Existing System (Core Template Slide 6)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 6, title_text="EXISTING SYSTEM", title_size=28)
        add_tb(
            s, 44.0, 118.0, 632.0, 355.0,
            "• Manual Typing Workflow: Operators retype handwritten notebooks and paper forms manually using phonetic or Tamil99 keyboards.\n\n"
            "• Retired Legacy Single-Character Classifier: An earlier uTHCDNet base64 classifier endpoint (/api/predict) processed only isolated single character crops.\n\n"
            "• Word-Only Offline Notebooks: Raw research datasets such as IIIT-INDIC-HW provide isolated word crops without full-page line/paragraph reconstruction.\n\n"
            "• Status in Current Codebase: Legacy /api/predict is retired cleanly with HTTP 503 (LEGACY_MODEL_REMOVED) in favor of full-page M1 OCR.",
            font_name="Times New Roman", size=17.0, color=BLACK, align=PP_ALIGN_LEFT, space_after=8,
        )

        # ------------------------------------------------------------------
        # SLIDE 7: Disadvantage of Existing System (Core Template Slide 7)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 7, title_text="DISADVANTAGE OF EXISTING SYSTEM", title_size=24)
        add_tb(
            s, 44.0, 118.0, 632.0, 355.0,
            "• Cannot process scanned A4 multi-line pages end-to-end without manual cropping.\n\n"
            "• High manual labor effort and human transcription errors on lengthy Tamil passages.\n\n"
            "• Standard horizontal/vertical cutters detach pre-base vowel signs (kombu) from consonant stems.\n\n"
            "• Lacks built-in Tamil Unicode NFC validation, interactive browser correction, and formatted TXT/DOCX/PDF exports.\n\n"
            "• Unbounded image loading risks out-of-memory errors on high-resolution 600 DPI scans.",
            font_name="Times New Roman", size=17.0, color=BLACK, align=PP_ALIGN_LEFT, space_after=8,
        )

        # ------------------------------------------------------------------
        # SLIDE 8: Proposed System (Core Template Slide 8)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 8, title_text="PROPOSED SYSTEM", title_size=28)
        add_tb(
            s, 44.0, 116.0, 632.0, 360.0,
            "• End-to-End Local Web Application: Flask backend (app/main.py) serving an intuitive browser interface (index.html, app.js) over http://127.0.0.1:8000.\n\n"
            "• Memory-Bounded Ingestion: Pre-decodes large 600 DPI JPEGs via PIL draft subsampling and normalizes dimensions to <= 2200 px before inference.\n\n"
            "• Full-Page Segmentation & Pretrained M1 CRNN: PageSegmenter extracts ordered lines/words and invokes TamilCRNN M1 in torch.inference_mode().\n\n"
            "• Stateless In-Memory Pipeline: Processes uploads directly inside BytesIO buffers without databases, login barriers, or internet dependency.",
            font_name="Times New Roman", size=16.5, color=BLACK, align=PP_ALIGN_LEFT, space_after=8,
        )

        # ------------------------------------------------------------------
        # SLIDE 9: Proposed System Features (Core Template Slide 9)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 9, title_text="PROPOSED SYSTEM FEATURES", title_size=26)
        add_tb(
            s, 44.0, 114.0, 632.0, 365.0,
            "• Supports PNG, JPG, JPEG, and BMP uploads via file picker or drag-and-drop (up to 10 MB).\n\n"
            "• Non-blocking quality preflight check (/api/ocr/preflight) warns users on low-resolution scans.\n\n"
            "• Adaptive notebook rule removal, bounded line cropping, and word fragment refusion.\n\n"
            "• Stage-A crop geometry and Stage-B contextual punctuation recovery outside the 73-class model.\n\n"
            "• Live editable Unicode textarea with real-time line/word/character counters and UTF-8 TXT, A4 DOCX, and A4 PDF downloads.",
            font_name="Times New Roman", size=16.5, color=BLACK, align=PP_ALIGN_LEFT, space_after=8,
        )

        # ------------------------------------------------------------------
        # SLIDE 10: System Specification (Core Template Slide 10)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 10, title_text="SYSTEM SPECIFICATION", title_size=27)
        add_table(
            s, 36.0, 114.0, 648.0, 185.0,
            ["Software Component", "Verified Windows 11 Specification"],
            [
                ["Operating System", "Microsoft Windows 11 Pro (64-bit, 10.0.26200)"],
                ["Language & Web Framework", "Python 3.11.7 | Flask 3.1.0 + Jinja2 + HTML5/CSS3/JS"],
                ["OCR & Image Stack", "PyTorch 2.14.0+cpu, NumPy 2.4.6, Pillow 12.1.1, SciPy 1.17.1"],
                ["Export & Test Tools", "python-docx 1.2.0, Matplotlib 3.11.2, FontTools 4.65.0, pytest 9.2.0"],
            ],
            col_widths=[220.0, 428.0], font_size=13.0,
        )
        add_table(
            s, 36.0, 326.0, 648.0, 145.0,
            ["Hardware Component", "Verified Windows Laptop Baseline"],
            [
                ["Processor", "Intel(R) Pentium(R) Gold G6400 CPU @ 4.00 GHz (2 Cores / 4 Threads)"],
                ["Memory (RAM)", "3.83 GB Installed Physical RAM (~350 MB Peak RSS during Full-Page OCR)"],
                ["Disk Space", "Local project workspace (~1.1 GB incl. checkpoints, docs & test evidence)"],
            ],
            col_widths=[220.0, 428.0], font_size=13.0,
        )

        # ------------------------------------------------------------------
        # SLIDE 11: Modules (Core Template Slide 11)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 11, title_text="MODULES", title_size=28)
        add_tb(
            s, 48.0, 112.0, 624.0, 370.0,
            "1. Web Interface & Validation Module (app/templates/index.html, app/static/js/app.js)\n"
            "2. Flask Request Routing & Memory Control Module (app/main.py)\n"
            "3. Page Preprocessing & Segmentation Module (src/ocr/page_segmentation.py)\n"
            "4. Full-Page OCR & Word Refusion Coordinator (src/ocr/full_page_ocr.py)\n"
            "5. TamilCRNN M1 Model & CTC Vocabulary Module (src/models/crnn.py, src/data/vocab.py)\n"
            "6. Punctuation & Unicode Post-Processing Module (ctc_decoder.py, punctuation.py)\n"
            "7. Document Export Module — TXT, DOCX & PDF (app/unicode_converter.py)",
            font_name="Times New Roman", size=15.5, color=BLACK, bold=True, align=PP_ALIGN_LEFT, space_after=10,
        )

        # ------------------------------------------------------------------
        # SLIDE 12: Modules Description (Core Template Slide 12)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 12, title_text="MODULES DESCRIPTION", title_size=27)
        add_table(
            s, 30.0, 110.0, 660.0, 368.0,
            ["Module", "Key Responsibility"],
            [
                ["app/main.py", "Routes (/api/health, /api/ocr/preflight, /api/ocr/document, /api/export/*), JPEG draft subsampling, locks & error handlers."],
                ["src/ocr/page_segmentation.py", "Otsu binarization, horizontal rule filtering, valley line splitting, bounded line crops & word box extraction."],
                ["src/ocr/full_page_ocr.py", "Loads checkpoint, preprocesses H=64 word crops, runs inference, merges split fragments & guards virama artifacts."],
                ["src/models/crnn.py", "4-stage CNN (64->512) + 2-layer BiLSTM (hidden 256) + 73-class CTC classification head."],
                ["src/inference/ctc_decoder.py", "Greedy CTC collapse, blank=0 removal, Unicode NFC normalization & uncalibrated softmax confidence stats."],
                ["src/ocr/punctuation.py", "Stage-A peripheral punctuation crop separation and Stage-B restored punctuation insertion."],
                ["app/unicode_converter.py", "UTF-8 TXT export, A4 Nirmala UI DOCX export, and Matplotlib NotoSansTamil vector PDF generation."],
            ],
            col_widths=[195.0, 465.0], font_size=12.0,
        )

        # ------------------------------------------------------------------
        # SLIDE 13: Overall Data Flow Diagram (Core Template Slide 13)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 13, title_text="OVERALL DATA FLOW DIAGRAM", title_size=26)
        add_pic_framed(s, DIAG_DIR / "05_data_flow_diagram.png", 44.0, 108.0, 632.0, 382.0)

        # ------------------------------------------------------------------
        # SLIDE 14: System Architecture (Core Template Slide 14)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 14, title_text="SYSTEM ARCHITECTURE", title_size=27)
        add_pic_framed(s, DIAG_DIR / "01_system_architecture.png", 44.0, 108.0, 632.0, 382.0)

        # ------------------------------------------------------------------
        # SLIDE 15: Description / Screen Shots (Core Template Slide 15)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 15, title_text="DESCRIPTION — APPLICATION UI", title_size=25)
        add_pic_framed(s, SHOT_DIR / "04_windows_sample1_uploaded_preflight.png", 34.0, 108.0, 318.0, 290.0)
        add_pic_framed(s, SHOT_DIR / "05_windows_sample1_ocr_output.png", 368.0, 108.0, 318.0, 290.0)
        add_rect_card(s, 34.0, 412.0, 652.0, 74.0)
        add_tb(
            s, 42.0, 418.0, 636.0, 64.0,
            "Description: Windows browser verification (127.0.0.1:8000) showing upload of 600 DPI sample_1.jpg (left, optimized to 1556x2200) and recognized Tamil Unicode output (right: 15 lines, 71 words, 560 characters).",
            font_name="Times New Roman", size=14.0, color=BLACK, bold=True, align=PP_ALIGN_LEFT,
        )

        # ------------------------------------------------------------------
        # SLIDE 16: Report / Editing & Export (Core Template Slide 16)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 16, title_text="REPORT — EDITING & EXPORT OUTPUT", title_size=24)
        add_pic_framed(s, SHOT_DIR / "06_windows_edited_tamil_output.png", 34.0, 108.0, 355.0, 295.0)
        add_pic_framed(s, SHOT_DIR / "08_windows_exported_pdf_page_1.png", 406.0, 108.0, 280.0, 295.0)
        add_rect_card(s, 34.0, 416.0, 652.0, 70.0)
        add_tb(
            s, 42.0, 422.0, 636.0, 60.0,
            "Appended verified string “திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.” (16 lines, 76 words, 598 chars). Opened exported files confirmed edited text intact across UTF-8 TXT, 18-para DOCX, and A4 Noto Sans Tamil PDF.",
            font_name="Times New Roman", size=13.5, color=BLACK, bold=True, align=PP_ALIGN_LEFT,
        )

        # ------------------------------------------------------------------
        # SLIDE 17: Future Enhancement (Core Template Slide 17)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 17, title_text="FUTURE ENHANCEMENT", title_size=27)
        add_tb(
            s, 44.0, 118.0, 632.0, 355.0,
            "• Workstation/GPU Domain Fine-Tuning: Curate multi-writer handwriting samples and train with tamil_word_dataset.zip replay using run_finetune.py.\n\n"
            "• Beam-Search & Lexicon Decoding: Upgrade greedy CTC decoding to contextual Tamil beam search to reduce visually similar stroke confusions.\n\n"
            "• PDF Copy-Layer Reordering: Align underlying PDF text extraction order cleanly with visual pre-base vowel signs (e.g., ை).\n\n"
            "• UI Polish: Add /favicon.ico static asset and sanitize internal BytesIO details in corrupt-image HTTP 400 error responses.",
            font_name="Times New Roman", size=16.5, color=BLACK, align=PP_ALIGN_LEFT, space_after=8,
        )

        # ------------------------------------------------------------------
        # SLIDE 18: Conclusion (Core Template Slide 18)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 18, title_text="CONCLUSION", title_size=28)
        add_tb(
            s, 44.0, 118.0, 632.0, 355.0,
            "• Successfully verified an offline, self-contained Windows application for handwritten Tamil document recognition and Unicode document export.\n\n"
            "• Combines memory-bounded image preparation, calibrated line/word segmentation, TamilCRNN M1 CTC inference, orthographic validation, and live editing.\n\n"
            "• Passed 181/183 pytest checks on Windows 11 Pro (2 documented skips, 0 failures) with unchanged SHA-256 digests on protected checkpoints and vocabularies.\n\n"
            "• Prepared complete academic documentation, source excerpts, diagrams, and GitHub workspace synchronization for MCA mini-project submission.",
            font_name="Times New Roman", size=16.5, color=BLACK, align=PP_ALIGN_LEFT, space_after=8,
        )

        # ------------------------------------------------------------------
        # SLIDE 19: Bibliography (Core Template Slide 19)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 19, title_text="BIBLIOGRAPHY", title_size=28)
        add_tb(
            s, 40.0, 112.0, 640.0, 372.0,
            "Reference Literature & Official Documentation:\n"
            "[1] A. Graves et al., 'Connectionist Temporal Classification,' ICML, 2006.\n"
            "[2] B. Shi, X. Bai, C. Yao, 'End-to-End Scene Text Recognition (CRNN),' IEEE TPAMI, 2017.\n"
            "[3] IIIT-INDIC-HW Tamil Word Dataset Specification (103,518 words), reports/dataset_audit.md.\n"
            "[4] The Unicode Consortium, Tamil Unicode Block Standard (U+0B80..U+0BFF).\n\n"
            "Technical Frameworks & Fonts:\n"
            "[5] PyTorch (nn.CTCLoss, nn.LSTM, inference_mode): https://pytorch.org/docs/\n"
            "[6] Flask 3.1 & Jinja2 Documentation: https://flask.palletsprojects.com/\n"
            "[7] python-docx & Matplotlib Vector PDF Backend; Google Noto Sans Tamil (OFL).",
            font_name="Times New Roman", size=14.5, color=BLACK, align=PP_ALIGN_LEFT, space_after=5,
        )

        # ------------------------------------------------------------------
        # SLIDE 20: Thank You (Core Template Slide 20)
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 20, title_text=None)
        add_tb(
            s, 60.0, 185.0, 600.0, 90.0,
            "THANK YOU",
            font_name="Algerian", size=54.0, color=TEAL_TITLE, align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE,
        )
        add_tb(
            s, 100.0, 295.0, 520.0, 80.0,
            "Questions & Live Localhost Demonstration\nhttp://127.0.0.1:8000",
            font_name="Times New Roman", size=19.0, color=SLATE, bold=True, align=PP_ALIGN_CENTER,
        )

        # ------------------------------------------------------------------
        # SLIDE 21: Supplementary 1 - TamilCRNN OCR Architecture
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 21, title_text="TAMILCRNN OCR ARCHITECTURE", title_size=24)
        add_pic_framed(s, DIAG_DIR / "04_tamil_crnn_architecture.png", 36.0, 104.0, 648.0, 232.0)
        add_rect_card(s, 36.0, 348.0, 648.0, 138.0)
        add_tb(
            s, 44.0, 354.0, 632.0, 128.0,
            "• Network (src/models/crnn.py): 4 VGG-style CNN blocks (64->512, height 64->1, width W->W/4) -> Linear(512,256) -> 2-layer BiLSTM (hidden 256) -> Linear(512, 73).\n"
            "• Production Weights: Supplied pretrained inference-only checkpoint best_model_finetuned_inference_only.pt (Epoch 6 metadata: val_cer 0.009141, val_acc 93.08%), derived from Epoch 21 base best_model.pt.\n"
            "• Accurate Disclosure: Model was NOT retrained on Windows (training_executed: false in feasibility probe); runtime loads checkpoint strictly in inference_mode().",
            font_name="Times New Roman", size=12.5, color=BLACK, align=PP_ALIGN_LEFT, space_after=4,
        )

        # ------------------------------------------------------------------
        # SLIDE 22: Supplementary 2 - Tamil Unicode Processing & Output Generation
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 22, title_text="TAMIL UNICODE & OUTPUT GENERATION", title_size=22)
        add_pic_framed(s, DIAG_DIR / "03_ocr_processing_pipeline.png", 36.0, 104.0, 648.0, 228.0)
        add_rect_card(s, 36.0, 344.0, 648.0, 142.0)
        add_tb(
            s, 44.0, 350.0, 632.0, 132.0,
            "• CTC Decoding & NFC: Greedy argmax collapse + blank(0) removal + Unicode NFC normalization across 73-token Tamil vocab.\n"
            "• Linguistic Post-Processing: Stage-A/B punctuation restoration, geminate pulli repair & non-destructive validate_tamil_unicode_sequence() checks.\n"
            "• Exports (app/unicode_converter.py): UTF-8 NFC TXT | A4 Nirmala UI DOCX (w:cs metadata) | A4 vector PDF (NotoSansTamil-Regular.ttf; visual exact, pdfplumber pre-base 'ை' extraction quirk documented).",
            font_name="Times New Roman", size=12.5, color=BLACK, align=PP_ALIGN_LEFT, space_after=4,
        )

        # ------------------------------------------------------------------
        # SLIDE 23: Supplementary 3 - Testing and Demonstration Results
        # ------------------------------------------------------------------
        s = new_slide()
        add_flow_chrome(s, 23, title_text="TESTING & DEMONSTRATION RESULTS", title_size=23)
        add_table(
            s, 36.0, 108.0, 648.0, 210.0,
            ["Windows 11 Verification Gate", "Observed Result", "Status"],
            [
                ["Automated Test Suite (pytest)", "183 collected: 181 passed, 0 failed, 2 skipped (141.00s, exit 0)", "PASS"],
                ["Real Demo (sample_1.jpg @ 600 DPI)", "15 lines, 71 words, 560 chars -> edited 16 lines / 598 chars", "PASS"],
                ["Export Formats (TXT / DOCX / PDF)", "Edited text preserved in opened TXT, 18-para DOCX & A4 PDF", "PASS"],
                ["Historical Windows Timings", "Import 29.71s | Load 0.72s | Sample 1 avg 7.21s | Peak 350.23 MB", "PASS"],
                ["Automated Browser JS Console", "Subagent quota 429 interrupted final turn before console summary", "NOT TESTED"],
            ],
            col_widths=[225.0, 338.0, 85.0], font_size=12.0,
        )
        add_rect_card(s, 36.0, 334.0, 648.0, 152.0)
        add_tb(
            s, 44.0, 340.0, 632.0, 140.0,
            "Key Verification & Submission Safeguards:\n"
            "• All 4 production model/vocab SHA-256 checksums match expected values identically.\n"
            "• Error handling verified across missing file, .txt rejection, corrupt JPEG (400), empty export (400), and retired /api/predict (503).\n"
            "• Note on skips: test_bounded_padding.py:116 (missing hand-written.png) & test_crnn_dataset.py:170 (manual tamil_word_dataset.zip pending).\n"
            "• Workspace migrated & verified on GitHub main (commit d2e3eaf94c3a547a8c7a890bd7bbf3c7b380f374).",
            font_name="Times New Roman", size=12.5, color=BLACK, align=PP_ALIGN_LEFT, space_after=4,
        )

        # Save PPTX and export PDF + Slide PNG Previews
        pres.SaveAs(str(OUT_PPTX), 24)  # ppSaveAsOpenXMLPresentation
        pres.SaveAs(str(OUT_PDF), 32)   # ppSaveAsPDF
        for i in range(1, pres.Slides.Count + 1):
            pres.Slides(i).Export(str(PREVIEW_DIR / f"slide_{i:02d}.png"), "PNG", 960, 720)
        print(f"Saved college-format PPTX: {OUT_PPTX} ({OUT_PPTX.stat().st_size:,} B), slides={pres.Slides.Count}")
        print(f"Saved college-format PPTX PDF: {OUT_PDF} ({OUT_PDF.stat().st_size:,} B)")
    finally:
        pres.Close()
        if SCRATCH_PPT.exists():
            SCRATCH_PPT.unlink()


if __name__ == "__main__":
    build()
