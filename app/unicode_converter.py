"""
unicode_converter.py - Unicode conversion, formatting, and export utilities for Tamil text.

Provides:
- Translation between Class ID and Tamil Unicode glyphs
- Unicode Hex string formatting (e.g. 'U+0B95')
- Validation and sanitization of Tamil strings
- Export utilities for Plain Text (.txt), Word Document (.docx), and PDF (.pdf)
"""

import os
import io
import threading
from typing import Dict, Any, Optional
import matplotlib
matplotlib.use('Agg')
import matplotlib.font_manager as fm

# Concurrency locks and cached font properties for PDF export
_pdf_export_lock = threading.Lock()
_tamil_font_prop = None
_font_lock = threading.RLock()
_tamil_glyph_to_unicode = {}
_tamil_font_path = None
_unicode_patch_applied = False

def _ensure_tamil_unicode_patch(font_path: Optional[str]) -> None:
    """
    Builds a faithful OpenType glyph-to-Unicode mapping for the bundled Tamil font
    and ensures Matplotlib's PDF backend produces a precise ToUnicode CMap without
    syllable duplication or missing characters.
    """
    global _unicode_patch_applied, _tamil_glyph_to_unicode, _tamil_font_path
    if _unicode_patch_applied or not font_path or not os.path.exists(font_path):
        return

    with _font_lock:
        if _unicode_patch_applied:
            return
        try:
            from fontTools.ttLib import TTFont
            tt = TTFont(font_path)
            cmap = tt.getBestCmap()
            names = tt.getGlyphOrder()
            rev_cmap = {g: chr(cp) for cp, g in cmap.items()}
            glyph_to_unicode = dict(rev_cmap)

            # Explicitly map complex Tamil ligatures
            glyph_to_unicode['shritamil'] = 'ஸ்ரீ'

            # Inspect GSUB substitutions and ligatures
            if 'GSUB' in tt and hasattr(tt['GSUB'], 'table'):
                gsub = tt['GSUB'].table
                for _ in range(2):
                    for lookup in getattr(gsub.LookupList, 'Lookup', []):
                        for subtable in getattr(lookup, 'SubTable', []):
                            if hasattr(subtable, 'mapping'):
                                for inp, out in subtable.mapping.items():
                                    if inp in glyph_to_unicode and out not in glyph_to_unicode:
                                        glyph_to_unicode[out] = glyph_to_unicode[inp]
                            elif hasattr(subtable, 'ligatures'):
                                for first_g, lig_list in subtable.ligatures.items():
                                    for lig in lig_list:
                                        comps = [first_g] + getattr(lig, 'Component', [])
                                        u = ''.join(glyph_to_unicode.get(c, '') for c in comps)
                                        if u and lig.LigGlyph not in glyph_to_unicode:
                                            glyph_to_unicode[lig.LigGlyph] = u

            _tamil_glyph_to_unicode = {idx: glyph_to_unicode[name] for idx, name in enumerate(names) if name in glyph_to_unicode}
            _tamil_font_path = os.path.abspath(font_path)

            import matplotlib.backends._backend_pdf_ps as bpps
            orig_subset_to_unicode = bpps.CharacterTracker.subset_to_unicode

            def smart_subset_to_unicode(self, fontname, subset, subset_charcode):
                fn_str = str(fontname)
                if 'NotoSansTamil' in fn_str or (_tamil_font_path and _tamil_font_path in fn_str):
                    for fp, subsets in self.used.items():
                        if 'NotoSansTamil' in str(fp) or (_tamil_font_path and _tamil_font_path in str(fp)):
                            if subset < len(subsets) and subset_charcode in subsets[subset]:
                                g_idx = subsets[subset][subset_charcode]
                                if g_idx in _tamil_glyph_to_unicode:
                                    return _tamil_glyph_to_unicode[g_idx]
                return orig_subset_to_unicode(self, fontname, subset, subset_charcode)

            bpps.CharacterTracker.subset_to_unicode = smart_subset_to_unicode
            _unicode_patch_applied = True
        except Exception:
            pass

def _get_tamil_font_properties() -> fm.FontProperties:
    """Thread-safe lazy initializer for Tamil Unicode font properties."""
    global _tamil_font_prop
    if _tamil_font_prop is not None:
        return _tamil_font_prop

    with _font_lock:
        if _tamil_font_prop is not None:
            return _tamil_font_prop

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        bundled_font = os.path.join(base_dir, 'app', 'static', 'fonts', 'NotoSansTamil-Regular.ttf')

        candidate_paths = [
            bundled_font,
            r'C:\Windows\Fonts\Nirmala.ttf',
            r'C:\Windows\Fonts\latha.ttf',
            '/usr/share/fonts/truetype/noto/NotoSansTamil-Regular.ttf',
        ]

        for p in candidate_paths:
            if os.path.exists(p):
                try:
                    fm.fontManager.addfont(p)
                    _tamil_font_prop = fm.FontProperties(fname=p)
                    _ensure_tamil_unicode_patch(p)
                    break
                except Exception:
                    continue

        if _tamil_font_prop is None:
            _tamil_font_prop = fm.FontProperties(family='sans-serif')

        return _tamil_font_prop

def format_prediction_result(class_id: int, confidence: float) -> Dict[str, Any]:
    """Retired legacy single-character helper (uTHCDNet 156-class model removed)."""
    raise RuntimeError(
        "Legacy uTHCDNet format_prediction_result() has been retired and removed from this M1-only distribution."
    )

def _prepare_export_paragraphs(text: str) -> list:
    """
    Normalize Unicode to NFC and line endings to LF, collapse accidental repeated
    inline spaces without disturbing Tamil grapheme clusters or punctuation
    attachment, and group lines into logical paragraphs separated by blank lines.
    """
    import re
    import unicodedata

    if not text:
        return []
    normalized = unicodedata.normalize('NFC', text.replace('\r\n', '\n').replace('\r', '\n'))
    paragraphs = []
    current = []
    for raw_line in normalized.split('\n'):
        clean_line = re.sub(r'[ \t]+', ' ', raw_line).strip()
        if not clean_line:
            if current:
                paragraphs.append(current)
                current = []
        else:
            current.append(clean_line)
    if current:
        paragraphs.append(current)
    return paragraphs


def export_to_txt(text: str) -> io.BytesIO:
    """
    Exports Tamil Unicode string to a clean UTF-8 plain text file buffer.
    Normalizes Unicode NFC and line endings (CRLF / CR -> LF).
    """
    import unicodedata
    buf = io.BytesIO()
    normalized = unicodedata.normalize('NFC', text.replace('\r\n', '\n').replace('\r', '\n'))
    buf.write(normalized.encode('utf-8'))
    buf.seek(0)
    return buf


def _apply_tamil_docx_font(run, docx_mod, font_size_pt: float, color_rgb, bold: bool = False) -> None:
    """Configure consistent Tamil-compatible Word OpenXML fonts and complex-script metadata."""
    from docx.shared import Pt
    run.font.name = 'Nirmala UI'
    run.font.size = Pt(font_size_pt)
    run.font.bold = bold
    run.font.color.rgb = color_rgb

    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(docx_mod.oxml.ns.qn('w:rFonts'))
    if rFonts is None:
        rFonts = docx_mod.oxml.OxmlElement('w:rFonts')
        rPr.append(rFonts)
    for attr in ('w:cs', 'w:ascii', 'w:hAnsi', 'w:eastAsia'):
        rFonts.set(docx_mod.oxml.ns.qn(attr), 'Nirmala UI')

    szCs = rPr.find(docx_mod.oxml.ns.qn('w:szCs'))
    if szCs is None:
        szCs = docx_mod.oxml.OxmlElement('w:szCs')
        rPr.append(szCs)
    szCs.set(docx_mod.oxml.ns.qn('w:val'), str(int(round(font_size_pt * 2))))


def export_to_docx(text: str, title: str = "Tamil Handwritten OCR Output") -> io.BytesIO:
    """
    Exports Tamil Unicode string to a Microsoft Word (.docx) document buffer.
    Preserves line boundaries and blank-line paragraph groupings with 1-inch
    margins, 12.5pt Tamil typography, and Word OpenXML complex-script metadata.
    """
    import docx
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = docx.Document()

    # 1. Page Margins (1.0 inch all around)
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # 2. Document Title
    heading = doc.add_heading(level=1)
    run_title = heading.add_run(title)
    _apply_tamil_docx_font(run_title, docx, 17, RGBColor(15, 23, 42), bold=True)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading.paragraph_format.space_before = Pt(0)
    heading.paragraph_format.space_after = Pt(4)
    heading.paragraph_format.keep_with_next = True

    # 3. Subtitle / Metadata
    p_meta = doc.add_paragraph()
    r_meta = p_meta.add_run("Generated by Tamil Handwritten Character Recognition and Unicode Conversion System")
    r_meta.font.name = 'Nirmala UI'
    r_meta.font.size = Pt(9.5)
    r_meta.font.italic = True
    r_meta.font.color.rgb = RGBColor(100, 116, 139)
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_meta.paragraph_format.space_before = Pt(0)
    p_meta.paragraph_format.space_after = Pt(16)
    p_meta.paragraph_format.keep_with_next = True

    # 4. Content Section: Preserve logical lines & paragraph boundaries
    paragraphs = _prepare_export_paragraphs(text)
    if not paragraphs:
        paragraphs = [['']]

    for para_idx, para_lines in enumerate(paragraphs):
        is_heading_like = (para_idx == 0 and len(para_lines) == 1 and len(para_lines[0].split()) <= 4)
        for line_pos, line in enumerate(para_lines):
            is_last_in_para = (line_pos == len(para_lines) - 1)
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.28
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(10 if is_last_in_para else 2)
            if is_heading_like:
                p.paragraph_format.keep_with_next = True

            if line:
                r = p.add_run(line)
                _apply_tamil_docx_font(
                    r,
                    docx,
                    13.5 if is_heading_like else 12.5,
                    RGBColor(15, 23, 42),
                    bold=is_heading_like,
                )

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf


def reorder_tamil_visual_to_logical(text: str) -> str:
    """
    Converts visual-order Tamil glyph sequences (produced by coordinate-based
    PDF text extractors for pre-base and two-part vowel signs) into standard
    logical Unicode order.
    """
    import re
    text = re.sub('([ெ])([க-ஹ])([ா])', lambda m: m.group(2) + 'ொ', text)
    text = re.sub('([ே])([க-ஹ])([ா])', lambda m: m.group(2) + 'ோ', text)
    text = re.sub('([ெ])([க-ஹ])([ௗ])', lambda m: m.group(2) + 'ௌ', text)
    text = re.sub('([ெேை])([க-ஹ])', lambda m: m.group(2) + m.group(1), text)
    return text


def export_to_pdf(text: str, title: str = "Tamil Handwritten OCR Output") -> io.BytesIO:
    """
    Exports Tamil Unicode text to a clean, paginated PDF buffer.
    Uses Matplotlib's FreeType/HarfBuzz vector renderer with bundled NotoSansTamil-Regular,
    clean paragraph spacing, and OpenType ToUnicode CMap repair.
    """
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.backends.backend_pdf import PdfPages, FigureCanvasPdf

    tamil_prop = _get_tamil_font_properties()
    _ensure_tamil_unicode_patch(tamil_prop.get_file())
    matplotlib.rcParams['pdf.fonttype'] = 42

    with _pdf_export_lock:
        # 1. Page Geometry & Typography Metrics
        page_width_in, page_height_in = 8.5, 11.0
        margin_x_in = 0.85
        margin_top_in = 0.80
        margin_bot_in = 0.80
        usable_width_in = page_width_in - (2 * margin_x_in)
        usable_width_pt = usable_width_in * 72.0

        title_fontsize = 16
        sub_fontsize = 9.5
        body_fontsize = 12.5
        line_height_pt = body_fontsize * 1.50
        line_height_in = line_height_pt / 72.0
        para_gap_in = line_height_in * 0.55

        # 2. Margin-Aware Word Wrapping preserving paragraph groups & line boundaries
        paragraphs = _prepare_export_paragraphs(text)
        entries = []  # tuples of (text_str, height_in)

        fig_temp = Figure(figsize=(page_width_in, page_height_in), dpi=100)
        try:
            canvas_temp = FigureCanvasAgg(fig_temp)
            ax_temp = fig_temp.add_axes([0, 0, 1, 1])
            renderer = canvas_temp.get_renderer()

            for p_idx, para_lines in enumerate(paragraphs):
                if p_idx > 0:
                    entries.append(('', para_gap_in))
                for raw_l in para_lines:
                    words = raw_l.split(' ')
                    current_line = []
                    for word in words:
                        test_line = ' '.join(current_line + [word])
                        t = ax_temp.text(0, 0, test_line, fontproperties=tamil_prop, fontsize=body_fontsize)
                        bbox = t.get_window_extent(renderer=renderer)
                        w_pt = bbox.width * 72.0 / 100.0
                        t.remove()
                        if w_pt <= usable_width_pt or not current_line:
                            current_line.append(word)
                        else:
                            entries.append((' '.join(current_line), line_height_in))
                            current_line = [word]
                    if current_line:
                        entries.append((' '.join(current_line), line_height_in))
        finally:
            fig_temp.clear()

        if not entries:
            entries = [('', line_height_in)]

        # 3. Height-Accurate Multi-Page Pagination (skipping leading paragraph spacers at page top)
        header_height_in = 0.85
        first_page_budget = page_height_in - margin_top_in - margin_bot_in - header_height_in
        other_page_budget = page_height_in - margin_top_in - margin_bot_in

        pages_entries = []
        cur_page = []
        used_h = 0.0
        cur_budget = first_page_budget

        for txt, step_h in entries:
            if not cur_page and not txt:
                # Never start a continuation page with an empty paragraph spacer
                continue
            if cur_page and (used_h + step_h) > cur_budget:
                pages_entries.append(cur_page)
                cur_page = []
                used_h = 0.0
                cur_budget = other_page_budget
                if not txt:
                    continue
            cur_page.append((txt, step_h))
            used_h += step_h

        if cur_page or not pages_entries:
            pages_entries.append(cur_page)

        total_pages = len(pages_entries)

        # 4. Render Pages to PDF Buffer (using isolated Figure & PdfCanvas)
        buf = io.BytesIO()
        with PdfPages(buf) as pdf:
            for p_idx, page_content in enumerate(pages_entries):
                fig = Figure(figsize=(page_width_in, page_height_in), dpi=150)
                try:
                    FigureCanvasPdf(fig)
                    ax = fig.add_axes([0, 0, 1, 1])
                    ax.set_xlim(0, page_width_in)
                    ax.set_ylim(0, page_height_in)
                    ax.axis('off')

                    y_cursor = page_height_in - margin_top_in

                    if p_idx == 0:
                        ax.text(page_width_in / 2.0, y_cursor, title,
                                ha='center', va='top', fontsize=title_fontsize, fontweight='bold',
                                color='#0f172a', fontproperties=tamil_prop)
                        y_cursor -= (title_fontsize * 1.35 / 72.0)

                        ax.text(page_width_in / 2.0, y_cursor,
                                'Generated by Tamil Handwritten Character Recognition and Unicode Conversion System',
                                ha='center', va='top', fontsize=sub_fontsize, fontstyle='italic',
                                color='#64748b', family='sans-serif')
                        y_cursor -= (sub_fontsize * 1.65 / 72.0)

                        ax.plot([margin_x_in, page_width_in - margin_x_in], [y_cursor, y_cursor],
                                color='#cbd5e1', lw=0.75)
                        y_cursor -= 0.28

                    for line_txt, step_h in page_content:
                        if line_txt:
                            ax.text(margin_x_in, y_cursor, line_txt,
                                    ha='left', va='top', fontproperties=tamil_prop,
                                    fontsize=body_fontsize, color='#0f172a')
                        y_cursor -= step_h

                    ax.text(page_width_in / 2.0, margin_bot_in / 2.0,
                            f'Page {p_idx + 1} of {total_pages}',
                            ha='center', va='center', fontsize=9, color='#94a3b8', family='sans-serif')

                    pdf.savefig(fig)
                finally:
                    fig.clear()

        buf.seek(0)
        return buf
