"""
Build Final Redesigned MCA Presentation — Warm Ivory, Deep Navy & Muted Antique Gold Academic Theme
(29 Single-Topic Slides, ZERO College Logos, ZERO Repeated Project-Title Footers)

Source Authority:
  - Content, Technical Details, Tables, Diagrams & Screenshots:
      Tamil_Handwritten_OCR_MCA_Presentation_Final.pptx
  - Academic Front-Matter Structure (Separate Slides 1, 2, 3):
      Tamil_Handwritten_OCR_MCA_Presentation_College_Format_Final.pptx
  - Institutional Supervision & Academic Period (extracted directly from friend's completed docs):
      documentation that my friend completed fully.zip -> Project_Front_1.pdf & Project_Front_2.pdf
        * Principal: Dr. A. SIVAKUMAR, Ph.D., M.I.S.T.E.
        * Dean & Head (HOD): Mr. C. SENTHILKUMARAN, M.C.A., (Ph.D)
        * Academic Period: July 2026 – December 2026
        * Affiliation: Pondicherry University

Installed Fonts Used (verified on Windows 11):
  - Headings: Georgia
  - Body text: Arial (Aptos not installed on this machine)
  - Technical labels / paths / code: Consolas
  - Tamil Unicode (U+0B80..U+0BFF): Nirmala UI (Noto Sans Tamil not installed system-wide)

Deliverables (in D:\\Tamil-Handwritten-OCR-Workspace\\antigravity_files\\presentations\\):
  - Tamil_Handwritten_OCR_MCA_Presentation_Final_Redesigned.pptx
  - Tamil_Handwritten_OCR_MCA_Presentation_Final_Redesigned.pdf
  - slide_previews\\slide_01.png .. slide_29.png
"""

from pathlib import Path
from PIL import Image
import win32com.client

WS = Path(r"D:\Tamil-Handwritten-OCR-Workspace")
PRES_DIR = WS / "antigravity_files" / "presentations"
OUT_PPTX = PRES_DIR / "Tamil_Handwritten_OCR_MCA_Presentation_Final_Redesigned.pptx"
OUT_PDF = PRES_DIR / "Tamil_Handwritten_OCR_MCA_Presentation_Final_Redesigned.pdf"
PREVIEW_DIR = PRES_DIR / "slide_previews"
DIAG_DIR = WS / "antigravity_files" / "diagrams"
SHOT_DIR = WS / "antigravity_files" / "screenshots"


def ole_rgb(r, g, b):
    return r + (g << 8) + (b << 16)


# Sophisticated Warm Ivory / Deep Navy / Muted Antique Gold Academic Palette
IVORY = ole_rgb(247, 245, 240)        # #F7F5F0 (slide background)
WHITE = ole_rgb(255, 255, 255)        # #FFFFFF (clean content panel background)
NAVY = ole_rgb(23, 36, 58)            # #17243A (major headings, table headers, primary accents)
NAVY_SOFT = ole_rgb(38, 56, 86)       # #263856 (secondary heading accent)
GOLD = ole_rgb(176, 141, 87)          # #B08D57 (muted antique gold accent)
GOLD_LIGHT = ole_rgb(246, 240, 229)   # #F6F0E5 (very subtle warm gold tint for emphasis header)
SLATE = ole_rgb(65, 75, 90)           # #414B5A (body text)
MUTED = ole_rgb(107, 114, 128)        # #6B7280 (discreet slide numbers / captions)
LIGHT_GRAY = ole_rgb(229, 231, 235)   # #E5E7EB (thin borders & dividers)
PALE_BLUE = ole_rgb(237, 242, 247)    # #EDF2F7 (alternating table rows & subtle header bands)
AMBER_BG = ole_rgb(253, 248, 240)     # #FDF8F0 (muted warm caution panel)
AMBER_FG = ole_rgb(138, 90, 25)       # #8A5A19 (dark antique amber text)
ROSE_BG = ole_rgb(251, 243, 243)      # #FBF3F3 (restrained muted rose for disadvantages)
ROSE_FG = ole_rgb(139, 44, 44)        # #8B2C2C (restrained burgundy text)

FONT_HEADING = "Georgia"
FONT_BODY = "Arial"
FONT_CODE = "Consolas"
FONT_TAMIL = "Nirmala UI"

SLIDE_W = 720.0
SLIDE_H = 540.0
TOTAL_SLIDES = 29

PP_LAYOUT_BLANK = 12
MSO_SHAPE_RECT = 1
PP_ALIGN_LEFT = 1
PP_ALIGN_CENTER = 2
PP_ALIGN_RIGHT = 3
MSO_ANCHOR_TOP = 1
MSO_ANCHOR_MIDDLE = 3


def has_tamil(text: str) -> bool:
    return any("\u0B80" <= ch <= "\u0BFF" for ch in text)


def apply_tamil_font(tr, text: str, tamil_font: str = FONT_TAMIL):
    if not has_tamil(text):
        return
    try:
        cnt = tr.Characters().Count
        for i in range(1, cnt + 1):
            ch_obj = tr.Characters(i, 1)
            ch = ch_obj.Text
            if ch and "\u0B80" <= ch <= "\u0BFF":
                ch_obj.Font.Name = tamil_font
                ch_obj.Font.NameComplexScript = tamil_font
    except Exception:
        tr.Font.Name = tamil_font


def style_text(
    tf,
    text: str,
    font_name: str = FONT_BODY,
    size: float = 12.5,
    color: int = SLATE,
    bold: bool = False,
    italic: bool = False,
    align: int = PP_ALIGN_LEFT,
    anchor: int = MSO_ANCHOR_TOP,
    line_spacing: float = 1.20,
    space_after: float = 5.0,
    margin_lr: float = 6.0,
    margin_tb: float = 3.0,
):
    try:
        tf.WordWrap = -1
    except Exception:
        pass
    try:
        tf.VerticalAnchor = anchor
    except Exception:
        pass
    tf.MarginLeft = margin_lr
    tf.MarginRight = margin_lr
    tf.MarginTop = margin_tb
    tf.MarginBottom = margin_tb
    clean = text.replace("\r\n", "\r").replace("\n", "\r")
    tr = tf.TextRange
    tr.Text = clean
    tr.Font.Name = font_name
    tr.Font.Size = size
    tr.Font.Color.RGB = color
    tr.Font.Bold = -1 if bold else 0
    tr.Font.Italic = -1 if italic else 0
    apply_tamil_font(tr, clean, FONT_TAMIL)
    for pi in range(1, tr.Paragraphs().Count + 1):
        pf = tr.Paragraphs(pi).ParagraphFormat
        pf.Alignment = align
        pf.LineRuleWithin = -1
        pf.SpaceWithin = line_spacing
        pf.LineRuleBefore = 0
        pf.SpaceBefore = 0
        pf.LineRuleAfter = 0
        pf.SpaceAfter = space_after
    return tr


def add_rect(slide, x, y, w, h, fill_rgb, border_rgb=LIGHT_GRAY, border_pt=0.75):
    sh = slide.Shapes.AddShape(MSO_SHAPE_RECT, x, y, w, h)
    sh.Shadow.Visible = 0
    sh.Fill.Solid()
    sh.Fill.ForeColor.RGB = fill_rgb
    if border_rgb is not None:
        sh.Line.Visible = -1
        sh.Line.ForeColor.RGB = border_rgb
        sh.Line.Weight = border_pt
    else:
        sh.Line.Visible = 0
    return sh


def add_tb(
    slide, x, y, w, h, text,
    font_name=FONT_BODY, size=12.5, color=SLATE, bold=False, italic=False,
    align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_TOP, line_spacing=1.20, space_after=5.0,
    margin_lr=6.0, margin_tb=3.0,
):
    tb = slide.Shapes.AddTextbox(1, x, y, w, h)
    tb.Shadow.Visible = 0
    style_text(
        tb.TextFrame, text, font_name=font_name, size=size, color=color,
        bold=bold, italic=italic, align=align, anchor=anchor,
        line_spacing=line_spacing, space_after=space_after,
        margin_lr=margin_lr, margin_tb=margin_tb,
    )
    return tb


def add_rich_bullets(
    slide, x, y, w, h, items,
    size=12.5, color=SLATE, lead_color=NAVY, font_name=FONT_BODY,
    line_spacing=1.22, space_after=7.5, bullet_char="▪  ",
    margin_lr=6.0, margin_tb=3.0,
):
    lines = []
    leads = []
    for it in items:
        if isinstance(it, tuple):
            lead, body = it
            lines.append(f"{bullet_char}{lead}{body}")
            leads.append((len(bullet_char), len(lead)))
        else:
            lines.append(f"{bullet_char}{it}")
            leads.append(None)
    tb = add_tb(
        slide, x, y, w, h, "\r".join(lines),
        font_name=font_name, size=size, color=color,
        line_spacing=line_spacing, space_after=space_after,
        margin_lr=margin_lr, margin_tb=margin_tb,
    )
    tr = tb.TextFrame.TextRange
    for pi, lead_info in enumerate(leads, 1):
        # Color bullet glyph muted antique gold for restrained elegance
        if bullet_char:
            try:
                bsub = tr.Paragraphs(pi).Characters(1, 1)
                bsub.Font.Color.RGB = GOLD
            except Exception:
                pass
        if lead_info is not None:
            offset, length = lead_info
            sub = tr.Paragraphs(pi).Characters(offset + 1, length)
            sub.Font.Bold = -1
            if lead_color is not None:
                sub.Font.Color.RGB = lead_color
    return tb


def add_academic_chrome(slide, slide_num: int, title: str = None, subtitle: str = "", title_size: float = 21.0, show_divider: bool = True):
    """
    Warm ivory academic chrome:
      - NO college logos anywhere (not on slide, master, or layout).
      - NO repeated project-title footer text.
      - Subtle deep-navy top hairline + muted gold accent bar beside Georgia heading.
      - Discreet bottom-right slide number only.
    """
    slide.FollowMasterBackground = 0
    slide.Background.Fill.Solid()
    slide.Background.Fill.ForeColor.RGB = IVORY
    try:
        slide.HeadersFooters.SlideNumber.Visible = 0
    except Exception:
        pass

    # Subtle formal top edge (deep navy + thin antique gold accent)
    add_rect(slide, 0, 0, SLIDE_W, 5.0, NAVY, border_rgb=None)
    add_rect(slide, 0, 5.0, SLIDE_W, 1.5, GOLD, border_rgb=None)

    if title:
        # Left antique gold accent tick next to heading
        add_rect(slide, 38.0, 26.0, 3.5, 32.0 if subtitle else 28.0, GOLD, border_rgb=None)
        add_tb(
            slide, 50.0, 22.0, 632.0, 32.0, title,
            font_name=FONT_HEADING, size=title_size, color=NAVY, bold=True,
            align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_MIDDLE,
            line_spacing=1.05, space_after=0, margin_lr=0, margin_tb=0,
        )
        if subtitle:
            add_tb(
                slide, 50.0, 55.0, 632.0, 18.0, subtitle,
                font_name=FONT_BODY, size=10.5, color=MUTED, italic=True,
                align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_TOP,
                line_spacing=1.05, space_after=0, margin_lr=0, margin_tb=0,
            )
            if show_divider:
                add_rect(slide, 38.0, 77.0, 644.0, 0.85, LIGHT_GRAY, border_rgb=None)
        elif show_divider:
            add_rect(slide, 38.0, 63.0, 644.0, 0.85, LIGHT_GRAY, border_rgb=None)

    # Discreet slide number ONLY (no repeated project-title footer text!)
    add_tb(
        slide, 630.0, 508.0, 52.0, 20.0, f"{slide_num} / {TOTAL_SLIDES}",
        font_name=FONT_BODY, size=9.5, color=MUTED, bold=False,
        align=PP_ALIGN_RIGHT, anchor=MSO_ANCHOR_MIDDLE,
        space_after=0, margin_lr=0, margin_tb=0,
    )


def add_panel(
    slide, x, y, w, h, heading=None, items=None,
    fill=WHITE, border=LIGHT_GRAY, header_fill=PALE_BLUE, heading_color=NAVY,
    accent_bar=GOLD, body_size=12.5, heading_size=13.0, line_spacing=1.22,
    space_after=7.5, lead_color=NAVY, header_h=29.0, bullet_char="▪  ",
    body_font=FONT_BODY,
):
    add_rect(slide, x, y, w, h, fill, border_rgb=border, border_pt=0.85)
    cur_y = y + 10.0
    if heading:
        add_rect(slide, x + 0.5, y + 0.5, w - 1.0, header_h, header_fill, border_rgb=None)
        add_rect(slide, x + 0.5, y + 0.5, 4.0, header_h, accent_bar, border_rgb=None)
        add_tb(
            slide, x + 13.0, y + 1.0, w - 22.0, header_h - 1.0, heading,
            font_name=FONT_HEADING, size=heading_size, color=heading_color, bold=True,
            align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_MIDDLE,
            line_spacing=1.05, space_after=0, margin_lr=2.0, margin_tb=0,
        )
        cur_y = y + header_h + 10.0
    if items:
        add_rich_bullets(
            slide, x + 12.0, cur_y, w - 24.0, y + h - cur_y - 8.0, items,
            size=body_size, color=SLATE, lead_color=lead_color,
            font_name=body_font, line_spacing=line_spacing, space_after=space_after,
            bullet_char=bullet_char,
        )


def add_table_ivory(
    slide, x, y, w, h, headers, rows,
    col_widths=None, header_size=11.0, body_size=10.5, row_heights=None,
    first_col_font=FONT_BODY, first_col_bold=True,
):
    tbl_shape = slide.Shapes.AddTable(len(rows) + 1, len(headers), x, y, w, h)
    tbl = tbl_shape.Table
    if col_widths:
        for idx, cw in enumerate(col_widths):
            tbl.Columns(idx + 1).Width = cw
    if row_heights:
        for ridx, rh in enumerate(row_heights):
            tbl.Rows(ridx + 1).Height = rh

    for ci, hdr in enumerate(headers):
        cell = tbl.Cell(1, ci + 1)
        cell.Shape.Fill.Solid()
        cell.Shape.Fill.ForeColor.RGB = NAVY
        style_text(
            cell.Shape.TextFrame, hdr,
            font_name=FONT_HEADING, size=header_size, color=WHITE, bold=True,
            align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_MIDDLE,
            line_spacing=1.08, space_after=0, margin_lr=8, margin_tb=4,
        )
    for ri, row in enumerate(rows):
        bg = WHITE if ri % 2 == 0 else PALE_BLUE
        for ci, val in enumerate(row):
            cell = tbl.Cell(ri + 2, ci + 1)
            cell.Shape.Fill.Solid()
            cell.Shape.Fill.ForeColor.RGB = bg
            style_text(
                cell.Shape.TextFrame, str(val),
                font_name=first_col_font if ci == 0 else FONT_BODY,
                size=body_size - 0.5 if (ci == 0 and first_col_font == FONT_CODE) else body_size,
                color=NAVY if (first_col_bold and ci == 0) else SLATE,
                bold=(first_col_bold and ci == 0),
                align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_MIDDLE,
                line_spacing=1.12, space_after=0, margin_lr=8, margin_tb=4,
            )
    for r in range(1, tbl.Rows.Count + 1):
        for c in range(1, tbl.Columns.Count + 1):
            cell = tbl.Cell(r, c)
            for b_idx in (1, 2, 3, 4):
                try:
                    ln = cell.Borders(b_idx)
                    ln.Visible = -1
                    if r == 1 and b_idx == 3:
                        ln.ForeColor.RGB = GOLD
                        ln.Weight = 1.5
                    elif r == 1 and b_idx in (2, 4):
                        ln.ForeColor.RGB = NAVY_SOFT
                        ln.Weight = 0.6
                    else:
                        ln.ForeColor.RGB = LIGHT_GRAY
                        ln.Weight = 0.6
                except Exception:
                    pass
    return tbl_shape


def add_pic_framed(slide, img_path, box_x, box_y, box_w, box_h, border=LIGHT_GRAY, pad=4.0):
    p_str = str(img_path)
    with Image.open(p_str) as im:
        iw, ih = im.size
    avail_w = box_w - 2 * pad
    avail_h = box_h - 2 * pad
    scale = min(avail_w / iw, avail_h / ih)
    pw, ph = iw * scale, ih * scale
    px = box_x + (box_w - pw) / 2.0
    py = box_y + (box_h - ph) / 2.0
    if border is not None:
        add_rect(slide, px - pad, py - pad, pw + 2 * pad, ph + 2 * pad, WHITE, border_rgb=border, border_pt=0.9)
    pic = slide.Shapes.AddPicture(p_str, 0, -1, px, py, pw, ph)
    pic.LockAspectRatio = -1
    return (px, py, pw, ph)


def build():
    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    for old_png in PREVIEW_DIR.glob("*.png"):
        old_png.unlink()

    # Start from a completely clean blank presentation — ZERO inherited masters, logos, or wave graphics!
    app = win32com.client.Dispatch("PowerPoint.Application")
    pres = app.Presentations.Add(WithWindow=False)
    try:
        pres.PageSetup.SlideWidth = SLIDE_W
        pres.PageSetup.SlideHeight = SLIDE_H

        def new_slide():
            return pres.Slides.Add(pres.Slides.Count + 1, PP_LAYOUT_BLANK)

        # ==================================================================
        # SLIDE 1 — TITLE PAGE (Dedicated Cover, NO Logo, NO Repeated Footer)
        # ==================================================================
        s = new_slide()
        add_academic_chrome(s, 1, title=None)
        # Clean centered formal white frame with deep navy left accent + muted gold hairline
        add_rect(s, 48.0, 68.0, 624.0, 396.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=1.0)
        add_rect(s, 48.0, 68.0, 8.0, 396.0, NAVY, border_rgb=None)
        add_rect(s, 56.0, 68.0, 2.2, 396.0, GOLD, border_rgb=None)

        add_tb(
            s, 86.0, 102.0, 554.0, 24.0,
            "MCA MINI PROJECT PRESENTATION",
            font_name=FONT_BODY, size=11.5, color=GOLD, bold=True,
            align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_TOP, space_after=0,
        )
        add_rect(s, 92.0, 132.0, 88.0, 2.0, GOLD, border_rgb=None)
        add_tb(
            s, 86.0, 154.0, 554.0, 120.0,
            "TAMIL HANDWRITTEN CHARACTER\nRECOGNITION AND UNICODE\nCONVERSION SYSTEM",
            font_name=FONT_HEADING, size=23.0, color=NAVY, bold=True,
            align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_TOP, line_spacing=1.22, space_after=0,
        )
        add_tb(
            s, 86.0, 294.0, 554.0, 62.0,
            "End-to-End Page Segmentation, TamilCRNN M1 (CNN + BiLSTM + CTC),\nUTF-8 NFC Unicode Reconstruction and TXT / DOCX / PDF Export.",
            font_name=FONT_BODY, size=13.0, color=SLATE,
            align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_TOP, line_spacing=1.34, space_after=0,
        )
        add_rect(s, 92.0, 378.0, 540.0, 0.85, LIGHT_GRAY, border_rgb=None)
        add_tb(
            s, 86.0, 394.0, 554.0, 26.0,
            "Verified Environment: Windows 11 Pro  |  Python 3.11.7  |  PyTorch 2.14.0+cpu  |  Flask 3.1.0",
            font_name=FONT_CODE, size=9.2, color=NAVY_SOFT, bold=True,
            align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_TOP, space_after=0,
        )
        add_tb(
            s, 86.0, 422.0, 554.0, 22.0,
            "Academic Period: July 2026 – December 2026",
            font_name=FONT_BODY, size=10.0, color=MUTED, italic=True,
            align=PP_ALIGN_LEFT, anchor=MSO_ANCHOR_TOP, space_after=0,
        )

        # ==================================================================
        # SLIDE 2 — SUBMITTED BY (Strictly Separate — Both Students, NO Logo)
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 2, "SUBMITTED BY",
            "Candidate and institutional identification",
            title_size=23.0,
        )

        # Two clean equal student cards side by side
        add_rect(s, 48.0, 114.0, 302.0, 152.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=1.0)
        add_rect(s, 48.0, 114.0, 302.0, 4.0, NAVY, border_rgb=None)
        add_rect(s, 48.0, 118.0, 302.0, 1.5, GOLD, border_rgb=None)
        add_tb(
            s, 66.0, 140.0, 266.0, 22.0, "STUDENT 1",
            font_name=FONT_BODY, size=10.0, color=GOLD, bold=True,
            align=PP_ALIGN_CENTER, space_after=0,
        )
        add_tb(
            s, 66.0, 168.0, 266.0, 36.0, "Kamalakannan R",
            font_name=FONT_HEADING, size=19.5, color=NAVY, bold=True,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, space_after=0,
        )
        add_tb(
            s, 66.0, 210.0, 266.0, 30.0, "Register Number: 25800119",
            font_name=FONT_CODE, size=12.0, color=SLATE, bold=True,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, space_after=0,
        )

        add_rect(s, 370.0, 114.0, 302.0, 152.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=1.0)
        add_rect(s, 370.0, 114.0, 302.0, 4.0, NAVY, border_rgb=None)
        add_rect(s, 370.0, 118.0, 302.0, 1.5, GOLD, border_rgb=None)
        add_tb(
            s, 388.0, 140.0, 266.0, 22.0, "STUDENT 2",
            font_name=FONT_BODY, size=10.0, color=GOLD, bold=True,
            align=PP_ALIGN_CENTER, space_after=0,
        )
        add_tb(
            s, 388.0, 168.0, 266.0, 36.0, "Jeevanantham M",
            font_name=FONT_HEADING, size=19.5, color=NAVY, bold=True,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, space_after=0,
        )
        add_tb(
            s, 388.0, 210.0, 266.0, 30.0, "Register Number: 25800118",
            font_name=FONT_CODE, size=12.0, color=SLATE, bold=True,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, space_after=0,
        )

        # Clean centered institutional details card (NO guide, NO project summary, NO logo)
        add_rect(s, 48.0, 294.0, 624.0, 174.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=1.0)
        add_rect(s, 48.0, 294.0, 624.0, 2.5, GOLD, border_rgb=None)
        add_tb(
            s, 72.0, 316.0, 576.0, 138.0,
            "Degree: Master of Computer Applications (MCA)\n"
            "Department of Computer Applications\n"
            "Christ College of Engineering & Technology\n"
            "Moolakulam, Puducherry – 605 010\n"
            "Affiliated to Pondicherry University",
            font_name=FONT_HEADING, size=13.5, color=NAVY, bold=False,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_TOP, line_spacing=1.35, space_after=4.0,
        )

        # ==================================================================
        # SLIDE 3 — UNDER THE GUIDANCE OF (Strictly Separate — Verified Doc Details)
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 3, "UNDER THE GUIDANCE OF",
            "Project supervision and institutional leadership",
            title_size=23.0,
        )

        # Prominent Internal Guide card
        add_rect(s, 68.0, 112.0, 584.0, 166.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=1.0)
        add_rect(s, 68.0, 112.0, 584.0, 4.0, NAVY, border_rgb=None)
        add_rect(s, 68.0, 116.0, 584.0, 1.5, GOLD, border_rgb=None)
        add_tb(
            s, 92.0, 132.0, 536.0, 22.0, "INTERNAL PROJECT GUIDE",
            font_name=FONT_BODY, size=10.5, color=GOLD, bold=True,
            align=PP_ALIGN_CENTER, space_after=0,
        )
        add_tb(
            s, 92.0, 160.0, 536.0, 40.0, "Mrs. M. ANANDHI, M.C.A.",
            font_name=FONT_HEADING, size=22.0, color=NAVY, bold=True,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, space_after=0,
        )
        add_rect(s, 276.0, 206.0, 168.0, 1.25, GOLD, border_rgb=None)
        add_tb(
            s, 92.0, 218.0, 536.0, 44.0,
            "Assistant Professor, Department of Computer Applications\nChrist College of Engineering & Technology, Puducherry – 605 010",
            font_name=FONT_BODY, size=12.0, color=SLATE,
            align=PP_ALIGN_CENTER, line_spacing=1.30, space_after=0,
        )

        # Two equal leadership cards below (verified from friend's completed Project_Front_1 & Project_Front_2)
        add_rect(s, 68.0, 298.0, 282.0, 128.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=1.0)
        add_rect(s, 68.0, 298.0, 282.0, 2.5, GOLD, border_rgb=None)
        add_tb(
            s, 82.0, 312.0, 254.0, 20.0, "HEAD OF DEPARTMENT / DEAN",
            font_name=FONT_BODY, size=9.2, color=GOLD, bold=True,
            align=PP_ALIGN_CENTER, space_after=0,
        )
        add_tb(
            s, 82.0, 336.0, 254.0, 36.0, "Mr. C. SENTHILKUMARAN,\nM.C.A., (Ph.D)",
            font_name=FONT_HEADING, size=12.2, color=NAVY, bold=True,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, line_spacing=1.18, space_after=0,
        )
        add_tb(
            s, 82.0, 378.0, 254.0, 38.0, "Dean & Head, Associate Professor\nDepartment of Computer Applications",
            font_name=FONT_BODY, size=10.2, color=SLATE,
            align=PP_ALIGN_CENTER, line_spacing=1.22, space_after=0,
        )

        add_rect(s, 370.0, 298.0, 282.0, 128.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=1.0)
        add_rect(s, 370.0, 298.0, 282.0, 2.5, GOLD, border_rgb=None)
        add_tb(
            s, 384.0, 312.0, 254.0, 20.0, "PRINCIPAL",
            font_name=FONT_BODY, size=9.2, color=GOLD, bold=True,
            align=PP_ALIGN_CENTER, space_after=0,
        )
        add_tb(
            s, 384.0, 336.0, 254.0, 36.0, "Dr. A. SIVAKUMAR,\nPh.D., M.I.S.T.E.",
            font_name=FONT_HEADING, size=12.5, color=NAVY, bold=True,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, line_spacing=1.18, space_after=0,
        )
        add_tb(
            s, 384.0, 378.0, 254.0, 38.0, "Principal\nChrist College of Engineering & Technology",
            font_name=FONT_BODY, size=10.2, color=SLATE,
            align=PP_ALIGN_CENTER, line_spacing=1.22, space_after=0,
        )

        # Clean Academic Period strip below
        add_rect(s, 68.0, 444.0, 584.0, 40.0, GOLD_LIGHT, border_rgb=GOLD, border_pt=0.8)
        add_tb(
            s, 84.0, 446.0, 552.0, 36.0,
            "Academic Period:  July 2026 – December 2026",
            font_name=FONT_HEADING, size=12.5, color=NAVY, bold=True,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, space_after=0,
        )

        # ==================================================================
        # SLIDE 4 — ABSTRACT (Dedicated Single-Topic Slide)
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 4, "Abstract",
            "Project overview, model scope, and offline execution goal",
        )
        add_panel(
            s, 38.0, 98.0, 644.0, 198.0,
            heading="Project Abstract", header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                "Converts scanned or photographed handwritten Tamil pages (PNG, JPG, JPEG, BMP) into standards-compliant UTF-8 NFC Unicode text via a local Flask web interface.",
                "Combines memory-safe 600 DPI DCT decoding, Otsu binarization, projection line/word segmentation, TamilCRNN M1 inference, two-stage punctuation, interactive editing, and TXT/DOCX/PDF export.",
            ],
            body_size=13.5, heading_size=13.5, line_spacing=1.30, space_after=12.0,
        )
        add_panel(
            s, 38.0, 316.0, 644.0, 168.0,
            heading="Project Summary", header_fill=GOLD_LIGHT, accent_bar=GOLD,
            items=[
                ("Goal: ", "Digitize handwritten Tamil pages into editable UTF-8 NFC Unicode text and formatted A4 documents."),
                ("Model: ", "Frozen 73-class TamilCRNN M1 (4.35M trainable parameters) executed locally on CPU."),
                ("Scope: ", "Stateless local web application (no database, no user authentication, no cloud OCR backend)."),
            ],
            body_size=12.8, heading_size=13.2, line_spacing=1.26, space_after=9.0,
        )

        # ==================================================================
        # SLIDE 5 — PROJECT OBJECTIVES (Dedicated Single-Topic Slide)
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 5, "Project Objectives",
            "Core technical objectives of the Tamil Handwritten OCR system",
        )
        add_panel(
            s, 38.0, 98.0, 644.0, 384.0,
            heading="Key Objectives", header_fill=PALE_BLUE, accent_bar=GOLD,
            items=[
                "Support drag-and-drop and file-picker upload up to 10 MB with pre-flight resolution checks.",
                "Safely process 600 DPI full-page scans (4960 x 7014) within 4 GB Windows RAM limits.",
                "Segment ruled/unruled handwritten lines and words without heavy OpenCV dependencies.",
                "Recognize Tamil words via 4-stage CNN + 2-layer BiLSTM + 73-class greedy CTC decoding.",
                "Enforce Tamil Unicode NFC normalization, geminate virama repair, and Stage A/B punctuation.",
                "Enable live browser editing and export to UTF-8 TXT, A4 DOCX (Nirmala UI), and A4 PDF (NotoSansTamil).",
            ],
            body_size=13.5, heading_size=13.5, line_spacing=1.30, space_after=15.0,
        )

        # ==================================================================
        # SLIDE 6 — PROBLEM STATEMENT
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 6, "Problem Statement",
            "Why handwritten Tamil full-page digitization is technically challenging",
        )
        add_panel(
            s, 38.0, 98.0, 312.0, 194.0,
            heading="Tamil Script Complexity", header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                "247+ compound uyirmei syllables formed from base consonants + combining vowel signs.",
                "Pre-base markers (ெ, ே, ை) visually precede the consonant they logically follow.",
                "Pulli (virama ்) dots and tight diacritics are sensitive to low-resolution scaling.",
            ],
            body_size=12.0, heading_size=12.5, line_spacing=1.24, space_after=8.0,
        )
        add_panel(
            s, 370.0, 98.0, 312.0, 194.0,
            heading="Page Layout & Capture Challenges", header_fill=PALE_BLUE, accent_bar=GOLD,
            items=[
                "Ruled notebook lines intersect ascenders and horizontal character strokes.",
                "Tightly spaced lines, finger/border shadows, and varying inter-word gaps.",
                "600 DPI scans (~35 MP raw) risk memory exhaustion on 4 GB laptops if decoded naively.",
            ],
            body_size=12.0, heading_size=12.5, line_spacing=1.24, space_after=8.0,
        )
        add_panel(
            s, 38.0, 310.0, 644.0, 174.0,
            heading="Need for an Integrated Local Desktop Solution",
            fill=AMBER_BG, header_fill=GOLD_LIGHT, heading_color=AMBER_FG, accent_bar=GOLD,
            items=[
                "Manual re-typing of Tamil handwritten notes is slow, tedious, and error-prone.",
                "Isolated single-character classifiers cannot transcribe multi-line pages end-to-end.",
                "Users require an offline-capable tool with interactive Unicode review before generating final TXT, Word, or PDF documents.",
            ],
            body_size=12.5, heading_size=12.8, line_spacing=1.26, space_after=9.0,
        )

        # ==================================================================
        # SLIDE 7 — EXISTING SYSTEM
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 7, "Existing System",
            "Manual transcription workflows and retired isolated-character baseline",
        )
        add_panel(
            s, 38.0, 108.0, 644.0, 156.0,
            heading="Manual Typing Approach", header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                "Users visually read handwritten sheets and re-type text via Tamil99 or phonetic keyboards.",
            ],
            body_size=14.0, heading_size=13.5, line_spacing=1.32, space_after=10.0,
        )
        add_panel(
            s, 38.0, 290.0, 644.0, 186.0,
            heading="Legacy Isolated-Character Model (Retired)",
            fill=AMBER_BG, header_fill=GOLD_LIGHT, heading_color=AMBER_FG, accent_bar=GOLD,
            items=[
                "Earlier experiments used a 156-class uTHCDNet character classifier.",
                "Now retired and removed from this M1-only distribution; the legacy /api/predict endpoint returns HTTP 503 LEGACY_MODEL_REMOVED.",
            ],
            body_size=13.5, heading_size=13.5, line_spacing=1.30, space_after=11.0,
        )

        # ==================================================================
        # SLIDE 8 — DISADVANTAGES OF EXISTING SYSTEM
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 8, "Disadvantages of Existing System",
            "Operational and technical gaps motivating the proposed full-page system",
            title_size=20.0,
        )
        add_panel(
            s, 38.0, 98.0, 644.0, 384.0,
            heading="Identified Disadvantages",
            fill=ROSE_BG, header_fill=PALE_BLUE, heading_color=ROSE_FG,
            accent_bar=ROSE_FG, lead_color=ROSE_FG,
            items=[
                ("No Automated Full-Page Segmentation: ", "Cannot extract lines and words automatically from document scans."),
                ("High Human Effort: ", "Manual typing of multi-paragraph pages consumes significant time and introduces typos."),
                ("No Unicode Orthography Guards: ", "Lacks combining-mark attachment, geminate virama repair, and NFC checks."),
                ("No Pre-Flight Feedback: ", "Low-resolution uploads fail silently without guiding the user."),
                ("No Unified Document Export: ", "Does not produce formatted A4 DOCX or embedded-font Tamil PDF outputs."),
            ],
            body_size=13.0, heading_size=13.5, line_spacing=1.28, space_after=15.0,
        )

        # ==================================================================
        # SLIDE 9 — PROPOSED SYSTEM
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 9, "Proposed System",
            "Stateless Flask web application powered by PageSegmenter and TamilCRNN M1",
        )
        add_panel(
            s, 38.0, 100.0, 312.0, 180.0,
            heading="Memory-Aware 600 DPI Decoder", header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                "Uses libjpeg Image.draft() DCT scaling (1/2, 1/4, 1/8) + LANCZOS resize to max 2200 px.",
            ],
            body_size=12.8, heading_size=12.5, line_spacing=1.30,
        )
        add_panel(
            s, 370.0, 100.0, 312.0, 180.0,
            heading="Zero-OpenCV Segmentation", header_fill=GOLD_LIGHT, accent_bar=GOLD,
            items=[
                "Pure NumPy/Pillow/SciPy binarization, rule suppression, and projection splitting.",
            ],
            body_size=12.8, heading_size=12.5, line_spacing=1.30,
        )
        add_panel(
            s, 38.0, 302.0, 312.0, 180.0,
            heading="TamilCRNN M1 Engine", header_fill=GOLD_LIGHT, accent_bar=GOLD,
            items=[
                "4-stage CNN + 2-layer BiLSTM + 73-class greedy CTC decoder executed locally on CPU.",
            ],
            body_size=12.8, heading_size=12.5, line_spacing=1.30,
        )
        add_panel(
            s, 370.0, 302.0, 312.0, 180.0,
            heading="Stateless Local Execution", header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                "Runs entirely on 127.0.0.1:8000 with no DB, auth, or cloud dependency.",
            ],
            body_size=12.8, heading_size=12.5, line_spacing=1.30,
        )

        # ==================================================================
        # SLIDE 10 — PROPOSED SYSTEM FEATURES
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 10, "Proposed System Features",
            "User-facing capabilities from pre-flight checks to multi-format exports",
        )
        add_panel(
            s, 38.0, 98.0, 644.0, 384.0,
            heading="User-Facing Features", header_fill=PALE_BLUE, accent_bar=GOLD,
            items=[
                ("Pre-Flight Advisory: ", "Estimates median line height before full OCR inference."),
                ("Two-Stage Punctuation: ", "Stage A geometric marks (., ,, :, -, ..., \") + Stage B contextual restoration."),
                ("Interactive Tamil Editor: ", "#tamil-editor with NotoSansTamil font and live line/word/char counters."),
                ("Multi-Format Export: ", "One-click Copy, UTF-8 TXT, A4 DOCX (Nirmala UI), and A4 vector PDF."),
                ("Hardened Security: ", "10 MB limit, pixel caps, strict base64 checks, and security HTTP headers."),
            ],
            body_size=13.0, heading_size=13.5, line_spacing=1.28, space_after=15.0,
        )

        # ==================================================================
        # SLIDE 11 — SYSTEM SPECIFICATION
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 11, "System Specification",
            "Verified Windows 11 Pro hardware and software environment (Stage 2)",
        )
        add_table_ivory(
            s, 38.0, 96.0, 644.0, 386.0,
            ["Component", "Verified Windows Specification"],
            [
                ["Operating System", "Microsoft Windows 11 Pro (10.0.26200, 64-bit)"],
                ["Processor", "Intel(R) Pentium(R) Gold G6400 CPU @ 4.00 GHz (2 Cores / 4 Logical)"],
                ["Installed RAM", "4 GB minimum (3.83 GB / 4,020,656 KB verified; 8 GB recommended)"],
                ["Python Runtime", "Python 3.11.7 (64-bit AMD64)"],
                ["Web Framework & Frontend", "Flask 3.1.0, Jinja2, HTML5, CSS3, Vanilla JS, NotoSansTamil-Regular.ttf"],
                ["Deep Learning & Math", "torch 2.14.0+cpu (TORCH_NUM_THREADS=1), numpy 2.4.6, scipy 1.17.1"],
                ["Imaging & Export Stack", "Pillow 12.1.1, python-docx 1.2.0, matplotlib 3.11.2, fonttools 4.65.0"],
                ["Testing & Verification", "pytest 9.2.0, pypdfium2 5.6.0, pdfplumber 0.11.9, sympy 1.14.0"],
                ["Browser & VCS", "Google Chrome / Microsoft Edge; Git 2.52.0.windows.1 + Git LFS"],
            ],
            col_widths=[206.0, 438.0], header_size=11.5, body_size=10.6,
            row_heights=[35] + [39.0] * 9,
        )

        # ==================================================================
        # SLIDE 12 — SYSTEM ARCHITECTURE
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 12, "System Architecture",
            "Three-layer stateless architecture (Presentation -> Flask API -> OCR Engine)",
        )
        add_pic_framed(s, DIAG_DIR / "01_system_architecture.png", 38.0, 90.0, 644.0, 362.0, border=LIGHT_GRAY, pad=4.0)
        add_rect(s, 38.0, 460.0, 644.0, 32.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=0.8)
        add_tb(
            s, 44.0, 461.0, 632.0, 30.0,
            "Note: Architecture reflects actual source code — stateless in-memory BytesIO processing with zero database, authentication, or cloud backend.",
            font_name=FONT_BODY, size=9.1, color=SLATE, bold=True,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, space_after=0, margin_lr=2.0,
        )

        # ==================================================================
        # SLIDE 13 — APPLICATION WORKFLOW
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 13, "Application Workflow",
            "Interactive end-to-end user flow from upload to document export",
        )
        add_pic_framed(s, DIAG_DIR / "02_application_workflow.png", 38.0, 90.0, 644.0, 362.0, border=LIGHT_GRAY, pad=4.0)
        add_rect(s, 38.0, 460.0, 644.0, 32.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=0.8)
        add_tb(
            s, 44.0, 461.0, 632.0, 30.0,
            "Invalid extensions are blocked on the client; corrupt bytes, oversized payloads, and missing images return structured HTTP 400/413/415 JSON errors.",
            font_name=FONT_BODY, size=9.0, color=SLATE,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, space_after=0, margin_lr=2.0,
        )

        # ==================================================================
        # SLIDE 14 — IMAGE PREPROCESSING & SEGMENTATION
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 14, "Image Preprocessing & Segmentation",
            "From 600 DPI scan to clean line and word crops",
            title_size=19.8,
        )
        add_pic_framed(s, DIAG_DIR / "03_ocr_processing_pipeline.png", 38.0, 88.0, 644.0, 314.0, border=LIGHT_GRAY, pad=4.0)
        add_panel(
            s, 38.0, 410.0, 644.0, 82.0,
            heading="Key Techniques (app/main.py & src/ocr/page_segmentation.py)",
            header_fill=PALE_BLUE, accent_bar=NAVY, header_h=24.0,
            items=[
                "JPEG Image.draft(1/2..1/8) + EXIF transpose + white alpha composite + LANCZOS (<=2200 px); Otsu binarization, horizontal rule suppression, bounded line splitting, and stray-speck-safe adaptive word segmentation.",
            ],
            body_size=10.3, heading_size=11.0, line_spacing=1.18, space_after=0,
        )

        # ==================================================================
        # SLIDE 15 — OCR MODEL ARCHITECTURE — TAMILCRNN M1
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 15, "OCR Model Architecture — TamilCRNN M1",
            "4-stage CNN + Linear projection + 2-layer BiLSTM + 73-class CTC head",
            title_size=19.2,
        )
        add_pic_framed(s, DIAG_DIR / "04_tamil_crnn_architecture.png", 38.0, 88.0, 644.0, 312.0, border=LIGHT_GRAY, pad=4.0)
        add_panel(
            s, 38.0, 408.0, 644.0, 84.0,
            heading="Production Checkpoint Integrity (Verified SHA-256 on Windows)",
            fill=AMBER_BG, header_fill=GOLD_LIGHT, heading_color=AMBER_FG, accent_bar=GOLD, header_h=24.0,
            items=[
                "Active: best_model_finetuned_inference_only.pt (17,425,083 B, SHA-256 04a58203...cfa392) | Base: best_model.pt (17,421,557 B, cb714704...7c8eeb) | Vocab: tamil_ctc_char_vocab.json (73 classes, 421a8911...0cea7).",
            ],
            body_size=9.3, heading_size=11.0, line_spacing=1.20, space_after=0, body_font=FONT_CODE,
        )

        # ==================================================================
        # SLIDE 16 — UNICODE RECONSTRUCTION & PUNCTUATION
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 16, "Unicode Reconstruction & Punctuation",
            "Orthography-aware post-processing after greedy CTC decoding",
            title_size=19.5,
        )
        add_panel(
            s, 38.0, 96.0, 312.0, 190.0,
            heading="CTC Decoding & Confidence", header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                "ctc_greedy_decode() collapses repeated frame tokens and strips <blank> (ID 0).",
                "Maps 72 Tamil/hyphen tokens to UTF-8 NFC.",
                "compute_ctc_word_confidence() reports uncalibrated softmax margins.",
            ],
            body_size=11.2, heading_size=12.2, line_spacing=1.22, space_after=7.0,
        )
        add_panel(
            s, 370.0, 96.0, 312.0, 190.0,
            heading="Virama Repair & Word Refusion", header_fill=GOLD_LIGHT, accent_bar=GOLD,
            items=[
                "guard_consecutive_virama_with_logits() & repair_geminate_virama() fix misplaced pulli sequences.",
                "D4c word refusion merges split fragments while protecting short standalone words.",
                "Orphan combining marks attach cleanly during line assembly.",
            ],
            body_size=11.0, heading_size=12.2, line_spacing=1.22, space_after=6.5,
        )
        add_panel(
            s, 38.0, 304.0, 644.0, 182.0,
            heading="Two-Stage Punctuation & Non-Destructive Validation",
            header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                ("Stage A (analyze_word_crop_punctuation): ", "Geometric component analysis detects ., ,, :, -, ..., \" while safeguarding Tamil pulli and vowel kombu strokes."),
                ("Stage B (restore_tamil_punctuation): ", "Contextual finite-predicate and interrogative rules restore sentence-ending marks into enhanced_text while keeping original_text intact."),
                ("validate_tamil_unicode_sequence(): ", "Flags leading combining marks, consecutive viramas, or invalid vowel signs without mutating text."),
            ],
            body_size=11.2, heading_size=12.5, line_spacing=1.24, space_after=8.0,
        )

        # ==================================================================
        # SLIDE 17 — SYSTEM MODULES & RESPONSIBILITIES
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 17, "System Modules & Responsibilities",
            "Modular separation across Flask web layer, OCR engine, and exporters",
        )
        add_table_ivory(
            s, 38.0, 96.0, 644.0, 388.0,
            ["Module Path", "Primary Responsibilities"],
            [
                ["app/main.py (934 L)", "Flask routes, 600 DPI Image.draft() prep, lazy M1 init, thread locks, security headers"],
                ["app/unicode_converter.py (556 L)", "UTF-8 TXT, A4 DOCX (Nirmala UI), A4 vector PDF (NotoSansTamil + CMap patch)"],
                ["app/templates & static/", "Two-panel Jinja2 UI (index.html), responsive CSS, Fetch API controller (app.js)"],
                ["src/models/crnn.py (83 L)", "TamilCRNN 4-stage CNN + Linear(512, 256) + 2-layer BiLSTM + CTC head"],
                ["src/ocr/page_segmentation.py (896 L)", "Otsu thresholding, rule/border filtering, line/word segmentation, preflight"],
                ["src/ocr/punctuation.py (508 L)", "Stage A geometric punctuation isolation & Stage B contextual restoration"],
                ["src/ocr/full_page_ocr.py (903 L)", "End-to-end orchestrator, word refusion, NFC assembly, anomaly validator"],
                ["src/inference/ctc_decoder.py & vocab.py", "Greedy CTC decode, confidence metrics, Levenshtein CER/WER, virama repair"],
            ],
            col_widths=[252.0, 392.0], header_size=11.0, body_size=10.2,
            row_heights=[34] + [44.2] * 8, first_col_font=FONT_CODE,
        )

        # ==================================================================
        # SLIDE 18 — OVERALL DATA FLOW DIAGRAM (LEVEL 1)
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 18, "Overall Data Flow Diagram (Level 1)",
            "In-memory data movement with read-only model, vocab, and font assets",
            title_size=19.8,
        )
        add_pic_framed(s, DIAG_DIR / "05_data_flow_diagram.png", 38.0, 90.0, 644.0, 398.0, border=LIGHT_GRAY, pad=5.0)

        # ==================================================================
        # SLIDE 19 — UML USE CASE DIAGRAM
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 19, "UML Use Case Diagram",
            "Single-actor local web application interactions",
        )
        add_pic_framed(s, DIAG_DIR / "06_use_case_diagram.png", 38.0, 90.0, 644.0, 398.0, border=LIGHT_GRAY, pad=5.0)

        # ==================================================================
        # SLIDE 20 — USER INTERFACE & ERROR HANDLING
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 20, "User Interface & Error Handling",
            "Actual Windows 11 browser screenshots captured from http://127.0.0.1:8000",
        )
        add_pic_framed(s, SHOT_DIR / "01_windows_home_initial.png", 38.0, 96.0, 266.0, 326.0, border=LIGHT_GRAY, pad=3.0)
        add_rect(s, 38.0, 432.0, 266.0, 50.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=0.8)
        add_rect(s, 38.0, 432.0, 266.0, 2.5, GOLD, border_rgb=None)
        add_tb(
            s, 44.0, 436.0, 254.0, 44.0,
            "Initial Home UI\nClean two-panel upload & output workspace",
            font_name=FONT_BODY, size=10.0, color=SLATE,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, line_spacing=1.20, space_after=0,
        )
        add_pic_framed(s, SHOT_DIR / "02_windows_invalid_file_error.png", 316.0, 96.0, 178.0, 326.0, border=LIGHT_GRAY, pad=3.0)
        add_rect(s, 316.0, 432.0, 178.0, 50.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=0.8)
        add_rect(s, 316.0, 432.0, 178.0, 2.5, GOLD, border_rgb=None)
        add_tb(
            s, 322.0, 436.0, 166.0, 44.0,
            "Client Guard (.txt)\nUnsupported format alert",
            font_name=FONT_BODY, size=10.0, color=SLATE,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, line_spacing=1.20, space_after=0,
        )
        add_pic_framed(s, SHOT_DIR / "03_windows_corrupt_image_error.png", 504.0, 96.0, 178.0, 326.0, border=LIGHT_GRAY, pad=3.0)
        add_rect(s, 504.0, 432.0, 178.0, 50.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=0.8)
        add_rect(s, 504.0, 432.0, 178.0, 2.5, GOLD, border_rgb=None)
        add_tb(
            s, 510.0, 436.0, 166.0, 44.0,
            "Backend HTTP 400\nCorrupt JPEG error alert",
            font_name=FONT_BODY, size=10.0, color=SLATE,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, line_spacing=1.20, space_after=0,
        )

        # ==================================================================
        # SLIDE 21 — LIVE WINDOWS OCR DEMONSTRATION
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 21, "Live Windows OCR Demonstration",
            "Authorized 600 DPI full-page scan — sample_1.jpg (4960 x 7014 -> 1556 x 2200)",
        )
        add_pic_framed(s, SHOT_DIR / "04_windows_sample1_uploaded_preflight.png", 38.0, 92.0, 198.0, 340.0, border=LIGHT_GRAY, pad=3.0)
        add_pic_framed(s, SHOT_DIR / "05_windows_sample1_ocr_output.png", 248.0, 92.0, 198.0, 340.0, border=LIGHT_GRAY, pad=3.0)
        add_panel(
            s, 458.0, 92.0, 224.0, 340.0,
            heading="Observed OCR Output", header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                ("Input: ", "sample_1.jpg (2,971 KB, 600 DPI)."),
                ("Pre-flight: ", "5.26s, status=good, optimized 4960x7014 -> 1556x2200."),
                ("OCR Inference: ", "10.50s server time (10.21s core OCR)."),
                ("Output: ", "15 lines, 71 words, 560 chars (UTF-8 NFC valid)."),
                ("Sample text: ", "\"சிறிய கதை / ஒரு கிராழ்தில் ஒரு விவசாயி வாழ்ந்தான்...\""),
            ],
            body_size=10.5, heading_size=12.0, line_spacing=1.20, space_after=7.0,
        )
        add_rect(s, 38.0, 444.0, 644.0, 44.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=0.8)
        add_tb(
            s, 46.0, 449.0, 628.0, 34.0,
            "Note: Minor character substitutions (e.g., கிராழ்தில் vs கிராமத்தில்)  reflect greedy CTC decoding without a Tamil language model,\nmotivating the editable UI.",
            font_name=FONT_BODY, size=9.6, color=SLATE,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_TOP, line_spacing=1.22, space_after=0,
        )

        # ==================================================================
        # SLIDE 22 — INTERACTIVE EDITING & DOCUMENT EXPORTS
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 22, "Interactive Editing & Document Exports",
            "Appended Tamil edit verified across TXT, DOCX, and visual PDF renders",
            title_size=20.0,
        )
        add_pic_framed(s, SHOT_DIR / "06_windows_edited_tamil_output.png", 38.0, 92.0, 198.0, 340.0, border=LIGHT_GRAY, pad=3.0)
        add_pic_framed(s, SHOT_DIR / "08_windows_exported_pdf_page_1.png", 248.0, 92.0, 198.0, 340.0, border=LIGHT_GRAY, pad=3.0)
        add_panel(
            s, 458.0, 92.0, 224.0, 340.0,
            heading="Verified Export Artifacts", header_fill=GOLD_LIGHT, accent_bar=GOLD,
            items=[
                ("Edited Text Appended: ", "\"திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.\" (16 lines, 76 words, 598 chars)."),
                ("TXT (1,608 B): ", "UTF-8 NFC exact match."),
                ("DOCX (37,493 B): ", "18 paragraphs, A4 Nirmala UI, edit verified."),
                ("PDF (64,243 B): ", "1 A4 page, crisp NotoSansTamil render verified via pypdfium2."),
            ],
            body_size=10.5, heading_size=12.0, line_spacing=1.22, space_after=8.0,
        )
        add_rect(s, 38.0, 446.0, 644.0, 38.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=0.8)
        add_tb(
            s, 46.0, 450.0, 628.0, 30.0,
            "All three browser-downloaded files were opened and inspected in Stage 2 (antigravity_files/test-results/exports/).",
            font_name=FONT_BODY, size=9.8, color=SLATE,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, space_after=0,
        )

        # ==================================================================
        # SLIDE 23 — TESTING METHODOLOGY & RESULTS
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 23, "Testing Methodology & Results",
            "Fresh verification executed exclusively on Windows 11 Pro (Stage 2)",
        )
        add_table_ivory(
            s, 38.0, 96.0, 320.0, 248.0,
            ["Pytest Metric", "Actual Windows Result"],
            [
                ["Test Modules", "20 test_*.py files"],
                ["Collected", "183"],
                ["Passed", "181"],
                ["Failed / Errors", "0 / 0"],
                ["Skipped", "2 (missing hand-written.png; slow 5.1 GB zip disabled)"],
                ["Duration", "141.00s pytest (164.136s wall)"],
                ["Exit Code", "0 (PASS)"],
            ],
            col_widths=[116.0, 204.0], header_size=10.5, body_size=10.0,
            row_heights=[30] + [31.1] * 7,
        )
        add_panel(
            s, 372.0, 96.0, 310.0, 248.0,
            heading="API & Functional Verification", header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                ("/health & /api/health: ", "PASS (200 OK, 73 classes)."),
                ("Formats: ", "JPEG (4 samples), PNG, BMP: PASS."),
                ("Error Guards: ", ".txt, corrupt .jpg, missing image, empty export, retired /api/predict (503): PASS."),
                ("Browser Console Check: ", "NOT TESTED (browser subagent stopped with 429 quota error on final turn; /favicon.ico 404 observed in server logs)."),
            ],
            body_size=10.5, heading_size=12.0, line_spacing=1.20, space_after=6.5,
        )
        add_panel(
            s, 38.0, 360.0, 644.0, 126.0,
            heading="Four 600 DPI Full-Page Demonstration Images (samples/600dpi_full_page_samples/)",
            header_fill=GOLD_LIGHT, accent_bar=GOLD, header_h=26.0,
            items=[
                "All 4 files verified present on Windows: sample_1.jpg (3.04 MB), sample_2.jpg (2.99 MB), sample_3.jpg (2.88 MB), sample_4.jpg (3.50 MB) — each 4960 x 7014 RGB at 600 x 600 DPI.",
                "Private benchmark fixtures (tests/fixtures/real_world_600dpi/) and tamil_word_dataset.zip remain excluded from GitHub.",
            ],
            body_size=10.5, heading_size=11.0, line_spacing=1.22, space_after=6.0,
        )

        # ==================================================================
        # SLIDE 24 — PERFORMANCE & MEMORY RESULTS
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 24, "Performance & Memory Results",
            "Intel Pentium Gold G6400 @ 4.00 GHz, 3.83 GB RAM (TORCH_NUM_THREADS=1)",
        )
        add_table_ivory(
            s, 38.0, 96.0, 644.0, 246.0,
            ["Sample / Stage", "Prep / Seg", "Inference + Post", "Total Time", "Output"],
            [
                ["Cold Import (app.main) / Model Load", "—", "—", "29.71s / 0.72s", "246.2 MB RSS"],
                ["sample_1.jpg (3 runs: min / max / avg)", "0.23s / 1.05s avg", "5.81–6.12s (5.93s avg)", "6.13–9.29s (7.21s avg)", "15 L, 71 W, 560 C"],
                ["sample_2.jpg (4960x7014 -> 1556x2200)", "0.21s / 0.11s", "5.7821s", "6.1045s", "15 L, 69 W, 554 C"],
                ["sample_3.jpg (4960x7014 -> 1556x2200)", "0.21s / 0.16s", "5.7396s", "6.1078s", "16 L, 68 W, 558 C"],
                ["sample_4.jpg (4960x7014 -> 1556x2200)", "0.21s / 0.14s", "7.2422s", "7.5942s", "19 L, 96 W, 712 C"],
            ],
            col_widths=[196.0, 108.0, 122.0, 110.0, 108.0], header_size=10.5, body_size=9.8,
            row_heights=[34] + [42.4] * 5,
        )
        add_panel(
            s, 38.0, 358.0, 644.0, 128.0,
            heading="Windows Memory Footprint (Working Set RSS)", header_fill=PALE_BLUE, accent_bar=GOLD,
            items=[
                "Process Start: 13.57 MB  ->  After Import: 211.05 MB  ->  After Model Load: 246.20 MB  ->  After sample_1 OCR: 291.49 MB (Peak Working Set: 350.23 MB).",
                "Note: Run 1 segmentation (2.92s vs ~0.11s warm) reflects initial lazy SciPy loading; repeated runs stabilize around ~6.1s total.",
            ],
            body_size=10.8, heading_size=12.0, line_spacing=1.24, space_after=6.5,
        )

        # ==================================================================
        # SLIDE 25 — OBSERVED LIMITATIONS
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 25, "Observed Limitations",
            "Honest technical boundaries observed during Windows 11 verification",
        )
        add_panel(
            s, 38.0, 98.0, 644.0, 384.0,
            heading="Technical & Verification Boundaries",
            fill=AMBER_BG, header_fill=GOLD_LIGHT, heading_color=AMBER_FG,
            accent_bar=GOLD, lead_color=AMBER_FG,
            items=[
                ("Greedy CTC Decoding: ", "No beam search or Tamil dictionary rescoring; visually similar strokes require user review."),
                ("Layout Assumptions: ", "Sensitive to heavy camera skew, multi-column text, and <20 px line height."),
                ("PDF Text Extraction Order: ", "Visual render is crisp, while pdfplumber extracts pre-base vowel ை before its consonant."),
                ("Minor UI/API Notes: ", "Cold import ~29.7s on 4 GB RAM; corrupt JPEG error exposes BytesIO repr; /favicon.ico 404; browser console NOT TESTED."),
            ],
            body_size=13.0, heading_size=13.5, line_spacing=1.30, space_after=16.0,
        )

        # ==================================================================
        # SLIDE 26 — FUTURE ENHANCEMENTS
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 26, "Future Enhancements",
            "Planned improvements beyond the current offline Windows baseline",
        )
        add_panel(
            s, 38.0, 98.0, 644.0, 384.0,
            heading="Proposed Roadmap", header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                "CTC Prefix Beam Search & Tamil Language Model rescoring for higher word accuracy.",
                "Automatic Skew Estimation & Deskewing for angled mobile camera captures.",
                "Logical Unicode Text-Layer Ordering in PDF exports for exact copy-paste extraction.",
                "Multi-Page Document Batching with clean progress feedback.",
                ("Minor Polish: ", "Add favicon.ico and strip internal BytesIO object repr from user error strings."),
            ],
            body_size=13.2, heading_size=13.5, line_spacing=1.30, space_after=15.0,
        )

        # ==================================================================
        # SLIDE 27 — CONCLUSION
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 27, "Conclusion",
            "Summary of verified deliverables and outcomes on Windows 11 Pro",
        )
        add_panel(
            s, 38.0, 102.0, 644.0, 232.0,
            heading="Verified Project Outcomes", header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                "Delivered a verified local Windows Tamil Handwritten OCR web application using frozen TamilCRNN M1 weights, Otsu/projection segmentation, Tamil Unicode NFC repair, and TXT/DOCX/PDF export.",
                "Windows 11 Pro verification passed 181/183 tests (0 failures), demonstrated full-page OCR + Tamil editing + multi-format exports on 600 DPI samples, and stayed within 350.23 MB peak working-set RAM.",
            ],
            body_size=13.5, heading_size=13.5, line_spacing=1.32, space_after=16.0,
        )
        stats = [
            ("181 / 183", "Pytest Passed (0 Failed)"),
            ("73 Classes", "TamilCRNN M1 CTC Vocab"),
            ("350.23 MB", "Peak Working Set RSS"),
            ("TXT | DOCX | PDF", "Verified Exports"),
        ]
        sw = 149.0
        sgap = 16.0
        for idx, (val, lbl) in enumerate(stats):
            sx = 38.0 + idx * (sw + sgap)
            add_rect(s, sx, 362.0, sw, 98.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=0.9)
            add_rect(s, sx, 362.0, sw, 4.0, NAVY, border_rgb=None)
            add_rect(s, sx, 366.0, sw, 1.5, GOLD, border_rgb=None)
            add_tb(
                s, sx + 4.0, 382.0, sw - 8.0, 34.0, val,
                font_name=FONT_HEADING, size=13.0 if "TXT" in val else 16.5, color=NAVY, bold=True,
                align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, space_after=0,
            )
            add_tb(
                s, sx + 4.0, 420.0, sw - 8.0, 30.0, lbl,
                font_name=FONT_BODY, size=9.8, color=MUTED,
                align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_TOP, space_after=0,
            )

        # ==================================================================
        # SLIDE 28 — BIBLIOGRAPHY
        # ==================================================================
        s = new_slide()
        add_academic_chrome(
            s, 28, "Bibliography",
            "Core research papers, standards, and technical documentation",
        )
        add_panel(
            s, 38.0, 98.0, 644.0, 210.0,
            heading="Books & Research Papers", header_fill=PALE_BLUE, accent_bar=NAVY,
            items=[
                "Graves et al. (2006) \"Connectionist Temporal Classification\" (ICML).",
                "Shi et al. (2017) \"CRNN\" (IEEE TPAMI).",
                "Otsu (1979) \"Threshold Selection Method\" (IEEE TSMC).",
                "Thillaiarasu et al. \"uTHCD Benchmark\" (research/).",
            ],
            body_size=13.0, heading_size=13.0, line_spacing=1.28, space_after=11.0,
        )
        add_panel(
            s, 38.0, 326.0, 644.0, 156.0,
            heading="Websites & Standards", header_fill=GOLD_LIGHT, accent_bar=GOLD,
            items=[
                "PyTorch Docs (pytorch.org)  |  Flask Docs (flask.palletsprojects.com).",
                "Pillow Docs (pillow.readthedocs.io)  |  Unicode Tamil Block U+0B80–U+0BFF (unicode.org).",
            ],
            body_size=13.0, heading_size=13.0, line_spacing=1.28, space_after=12.0,
        )

        # ==================================================================
        # SLIDE 29 — THANK YOU (Elegant Ivory/Navy/Gold Closing Slide, NO Logo)
        # ==================================================================
        s = new_slide()
        add_academic_chrome(s, 29, title=None)
        add_rect(s, 86.0, 134.0, 548.0, 260.0, WHITE, border_rgb=LIGHT_GRAY, border_pt=1.0)
        add_rect(s, 86.0, 134.0, 548.0, 5.0, NAVY, border_rgb=None)
        add_rect(s, 86.0, 139.0, 548.0, 1.8, GOLD, border_rgb=None)
        add_tb(
            s, 110.0, 178.0, 500.0, 74.0,
            "Thank You",
            font_name=FONT_HEADING, size=42.0, color=NAVY, bold=True,
            align=PP_ALIGN_CENTER, anchor=MSO_ANCHOR_MIDDLE, space_after=0,
        )
        add_rect(s, 290.0, 260.0, 140.0, 2.0, GOLD, border_rgb=None)
        add_tb(
            s, 110.0, 282.0, 500.0, 68.0,
            "Tamil Handwritten Character Recognition and Unicode Conversion System\nQuestions & Live Windows Demonstration",
            font_name=FONT_BODY, size=13.0, color=SLATE,
            align=PP_ALIGN_CENTER, line_spacing=1.35, space_after=0,
        )

        # Save PPTX (24) & export PDF (32)
        pres.SaveAs(str(OUT_PPTX), 24)
        pres.SaveAs(str(OUT_PDF), 32)
        print(f"Saved Final Redesigned PPTX: {OUT_PPTX} | Slides: {pres.Slides.Count} | Bytes: {OUT_PPTX.stat().st_size:,}")
        print(f"Saved Final Redesigned PDF:  {OUT_PDF} | Bytes: {OUT_PDF.stat().st_size:,}")

        # Export all 29 slides to 1200x900 PNGs inside slide_previews\
        for i in range(1, pres.Slides.Count + 1):
            pres.Slides(i).Export(str(PREVIEW_DIR / f"slide_{i:02d}.png"), "PNG", 1200, 900)
        print(f"Exported {pres.Slides.Count} slide PNG previews (1200x900) to {PREVIEW_DIR}")
    finally:
        pres.Close()
        app.Quit()


if __name__ == "__main__":
    build()
