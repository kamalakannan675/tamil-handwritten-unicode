import os
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

WS = Path(r"D:\Tamil-Handwritten-OCR-Workspace")
REPO = WS / "Tamil-Handwritten-OCR"
DIAG_DIR = WS / "antigravity_files" / "diagrams"
SHOT_DIR = WS / "antigravity_files" / "screenshots"
CREST_IMG = Path(r"C:\Users\VS\.gemini\antigravity\brain\8529417f-74ad-4034-85b9-c064c70c9a0e\scratch\ppt_ref\ref_s2_sh4.png")
OUT_DOCX = WS / "antigravity_files" / "documentation" / "Tamil_Handwritten_OCR_MCA_Project_Report_College_Format_Final.docx"


def set_a4_margins(section, left=1.0, right=1.0, top=1.0, bottom=1.0):
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.left_margin = Inches(left)
    section.right_margin = Inches(right)
    section.top_margin = Inches(top)
    section.bottom_margin = Inches(bottom)
    section.header_distance = Inches(0.5)
    section.footer_distance = Inches(0.5)


def set_page_number_format(section, fmt="decimal", restart=False, start=1):
    sectPr = section._sectPr
    pgNumType = sectPr.find(qn("w:pgNumType"))
    if pgNumType is None:
        pgNumType = OxmlElement("w:pgNumType")
        sectPr.append(pgNumType)
    pgNumType.set(qn("w:fmt"), fmt)
    if restart:
        pgNumType.set(qn("w:start"), str(start))
    elif qn("w:start") in pgNumType.attrib:
        del pgNumType.attrib[qn("w:start")]


def clear_header_footer(section):
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False
    for p in section.header.paragraphs:
        p.text = ""
    for p in section.footer.paragraphs:
        p.text = ""


def add_field(run, instr_text, placeholder_text=""):
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    fld1.set(qn("w:dirty"), "true")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instr_text} "
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "separate")
    run._r.append(fld1)
    run._r.append(instr)
    run._r.append(fld2)
    if placeholder_text:
        t = OxmlElement("w:t")
        t.text = placeholder_text
        run._r.append(t)
    fld3 = OxmlElement("w:fldChar")
    fld3.set(qn("w:fldCharType"), "end")
    run._r.append(fld3)


def add_page_number_footer(section, fmt="decimal", restart=False, start=1, running_header=None):
    clear_header_footer(section)
    set_page_number_format(section, fmt=fmt, restart=restart, start=start)
    if running_header:
        hp = section.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hp.add_run(running_header)
        hr.font.name = "Times New Roman"
        hr.font.size = Pt(9.5)
        hr.font.italic = True
        hr.font.color.rgb = RGBColor(100, 116, 139)

    fp = section.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run()
    r.font.name = "Times New Roman"
    r.font.size = Pt(10.5)
    r.font.color.rgb = RGBColor(0, 0, 0)
    add_field(r, "PAGE")


def apply_font_to_run(run, font_name="Times New Roman", size_pt=12, bold=False, italic=False, color=(0, 0, 0)):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(*color)
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font_name)
    if font_name == "Nirmala UI":
        szCs = rPr.find(qn("w:szCs"))
        if szCs is None:
            szCs = OxmlElement("w:szCs")
            rPr.append(szCs)
        szCs.set(qn("w:val"), str(int(round(size_pt * 2))))


def add_mixed_runs(p, text, font_name="Times New Roman", size_pt=12, bold=False, italic=False, color=(0, 0, 0)):
    """Split text into Tamil-script segments (Nirmala UI) and non-Tamil segments (base font) so neither Times New Roman nor Consolas produces missing-glyph boxes."""
    if not text:
        return
    seg = []
    seg_is_tamil = None
    for ch in text:
        ch_tamil = ("\u0B80" <= ch <= "\u0BFF")
        if seg_is_tamil is None:
            seg_is_tamil = ch_tamil
            seg.append(ch)
        elif ch_tamil == seg_is_tamil:
            seg.append(ch)
        else:
            r = p.add_run("".join(seg))
            use_font = "Nirmala UI" if seg_is_tamil else font_name
            apply_font_to_run(r, font_name=use_font, size_pt=size_pt, bold=bold, italic=italic, color=color)
            seg = [ch]
            seg_is_tamil = ch_tamil
    if seg:
        r = p.add_run("".join(seg))
        use_font = "Nirmala UI" if seg_is_tamil else font_name
        apply_font_to_run(r, font_name=use_font, size_pt=size_pt, bold=bold, italic=italic, color=color)


def apply_tamil_aware_run(run, text, font_name="Times New Roman", size_pt=12, bold=False, italic=False, color=(0, 0, 0)):
    has_tamil = any("\u0B80" <= ch <= "\u0BFF" for ch in text)
    actual_font = "Nirmala UI" if has_tamil else font_name
    apply_font_to_run(run, font_name=actual_font, size_pt=size_pt, bold=bold, italic=italic, color=color)


def add_p(doc, text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, bold=False, italic=False,
          ls=1.5, sb=0, sa=6, font="Times New Roman", color=(0, 0, 0), keep_with_next=False, page_break_before=False):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.line_spacing = ls
    p.paragraph_format.space_before = Pt(sb)
    p.paragraph_format.space_after = Pt(sa)
    p.paragraph_format.keep_with_next = keep_with_next
    p.paragraph_format.page_break_before = page_break_before
    p.paragraph_format.widow_control = True
    if text:
        add_mixed_runs(p, text, font_name=font, size_pt=size, bold=bold, italic=italic, color=color)
    return p


def add_heading_styled(doc, style_name, text, align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True, sb=10, sa=6, page_break_before=False):
    p = doc.add_paragraph(style=style_name)
    p.alignment = align
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(sb)
    p.paragraph_format.space_after = Pt(sa)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.page_break_before = page_break_before
    add_mixed_runs(p, text, font_name="Times New Roman", size_pt=size, bold=bold, color=(0, 0, 0))
    return p


def add_chapter_header(doc, ch_label, title, page_break=True):
    if ch_label == title:
        add_heading_styled(doc, "Heading 1", title, align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, sb=0, sa=12, page_break_before=page_break)
    else:
        add_p(doc, ch_label, align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=4, keep_with_next=True, page_break_before=page_break)
        add_heading_styled(doc, "Heading 1", title, align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, sb=0, sa=12)


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.widow_control = True
        add_mixed_runs(p, item, font_name="Times New Roman", size_pt=12)


def add_seq_caption(doc, label_kind, title_text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = (label_kind == "Table")
    r1 = p.add_run(f"{label_kind} ")
    apply_tamil_aware_run(r1, r1.text, size_pt=10.5, bold=True)
    r_seq = p.add_run()
    apply_tamil_aware_run(r_seq, "1", size_pt=10.5, bold=True)
    add_field(r_seq, f"SEQ {label_kind} \\* ARABIC", "1")
    r2 = p.add_run(f": {title_text}")
    apply_tamil_aware_run(r2, r2.text, size_pt=10.5, bold=True)
    return p


def add_styled_table(doc, headers, rows, col_widths=None, caption=None, size=10.0):
    if caption:
        add_seq_caption(doc, "Table", caption)
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    tblPr = tbl._tbl.tblPr
    tblLayout = parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>')
    tblPr.append(tblLayout)

    for ci, h_text in enumerate(headers):
        cell = tbl.rows[0].cells[ci]
        if col_widths:
            cell.width = Inches(col_widths[ci])
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="E2E8F0"/>')
        cell._tc.get_or_add_tcPr().append(shading)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(h_text)
        apply_tamil_aware_run(r, h_text, size_pt=size, bold=True)

    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))

    for ri, row in enumerate(rows):
        tr = tbl.rows[ri + 1]._tr.get_or_add_trPr()
        tr.append(OxmlElement("w:cantSplit"))
        for ci, val in enumerate(row):
            cell = tbl.rows[ri + 1].cells[ci]
            if col_widths:
                cell.width = Inches(col_widths[ci])
            if ri % 2 == 1:
                shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>')
                cell._tc.get_or_add_tcPr().append(shading)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            txt = str(val)
            r = p.add_run(txt)
            apply_tamil_aware_run(r, txt, size_pt=size)

    add_p(doc, "", ls=1.0, sb=0, sa=4)
    return tbl


def add_figure(doc, img_path, caption, width_in=5.8):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(img_path), width=Inches(width_in))
    add_seq_caption(doc, "Figure", caption)


def read_code_slice(rel_path, start_line, end_line):
    lines = (REPO / rel_path).read_text(encoding="utf-8").splitlines()
    selected = lines[start_line - 1 : end_line]
    return "\n".join(selected)


def add_code_listing(doc, listing_num, title, rel_path, start_line, end_line, explanation, lang="Python"):
    add_p(
        doc,
        f"Listing {listing_num}: {title} ({rel_path}, Lines {start_line}–{end_line} [{lang}])",
        align=WD_ALIGN_PARAGRAPH.LEFT,
        size=10.5,
        bold=True,
        ls=1.2,
        sb=8,
        sa=2,
        keep_with_next=True,
    )
    add_p(doc, explanation, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=11, ls=1.35, sb=0, sa=4, keep_with_next=True)

    code_text = read_code_slice(rel_path, start_line, end_line)
    # Use a 1-row, 1-cell fixed table with light shading & left accent bar so indentation, single spacing, and clean borders render identically in Word
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    cell.width = Inches(6.27)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>'))
    tcPr.append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        '<w:left w:val="single" w:sz="18" w:space="0" w:color="04617B"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        '</w:tcBorders>'
    ))
    tcPr.append(parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        '<w:top w:w="100" w:type="dxa"/>'
        '<w:left w:w="140" w:type="dxa"/>'
        '<w:bottom w:w="100" w:type="dxa"/>'
        '<w:right w:w="100" w:type="dxa"/>'
        '</w:tcMar>'
    ))

    # Keep short listings (<= 24 lines) from splitting across pages
    code_lines = code_text.splitlines()
    if len(code_lines) <= 24:
        tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))

    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.widow_control = False
    for idx, line in enumerate(code_lines):
        if idx > 0:
            p = cell.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.widow_control = False
        safe_line = line if line else " "
        add_mixed_runs(p, safe_line, font_name="Consolas", size_pt=8.0, color=(15, 23, 42))

    add_p(doc, "", ls=1.0, sb=0, sa=6)


def add_toc_field(doc, heading_text, field_instr, page_break_before=True):
    add_heading_styled(doc, "Heading 1", heading_text, align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, sb=0, sa=12, page_break_before=page_break_before)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.25
    r = p.add_run()
    r.font.name = "Times New Roman"
    r.font.size = Pt(11.5)
    add_field(r, field_instr, "Right-click and select Update Field (populated automatically in Microsoft Word).")


def configure_styles(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    normal.paragraph_format.line_spacing = 1.5

    for hname, sz in [("Heading 1", 14), ("Heading 2", 12), ("Heading 3", 12)]:
        st = doc.styles[hname]
        st.font.name = "Times New Roman"
        st.font.size = Pt(sz)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.keep_with_next = True

    for toc_name in ("TOC 1", "TOC 2", "TOC 3", "Table of Figures"):
        try:
            tst = doc.styles[toc_name]
            tst.font.name = "Times New Roman"
            tst.font.size = Pt(11.0)
            tst.paragraph_format.line_spacing = 1.15
            tst.paragraph_format.space_before = Pt(0)
            tst.paragraph_format.space_after = Pt(2)
        except KeyError:
            pass


def build():
    doc = docx.Document()
    configure_styles(doc)

    # Enable updateFields in Word settings XML
    settings = doc.settings.element
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    settings.append(upd)

    # =========================================================================
    # SECTION 1: COVER PAGE & BONAFIDE CERTIFICATE (Unnumbered A4, 1.0" margins)
    # =========================================================================
    sec1 = doc.sections[0]
    set_a4_margins(sec1, 1.0, 1.0, 1.0, 1.0)
    clear_header_footer(sec1)

    add_p(doc, "TAMIL HANDWRITTEN CHARACTER RECOGNITION AND", align=WD_ALIGN_PARAGRAPH.CENTER, size=18, bold=True, ls=1.35, sb=10, sa=2)
    add_p(doc, "UNICODE CONVERSION SYSTEM", align=WD_ALIGN_PARAGRAPH.CENTER, size=18, bold=True, ls=1.35, sb=0, sa=22)
    add_p(doc, "A MINI PROJECT REPORT", align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.35, sb=0, sa=18)
    add_p(doc, "Submitted by", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, italic=True, ls=1.35, sb=0, sa=10)
    add_p(doc, "[STUDENT NAME]", align=WD_ALIGN_PARAGRAPH.CENTER, size=16, bold=True, ls=1.35, sb=0, sa=4)
    add_p(doc, "Register No: [REGISTER NUMBER]", align=WD_ALIGN_PARAGRAPH.CENTER, size=16, bold=True, ls=1.35, sb=0, sa=20)
    add_p(doc, "Under the guidance of", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, italic=True, ls=1.35, sb=0, sa=6)
    add_p(doc, "[INTERNAL GUIDE NAME]", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, ls=1.35, sb=0, sa=2)
    add_p(doc, "Assistant Professor, Department of Computer Applications", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=False, ls=1.35, sb=0, sa=22)

    p_crest = doc.add_paragraph()
    p_crest.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_crest.paragraph_format.space_before = Pt(4)
    p_crest.paragraph_format.space_after = Pt(14)
    if CREST_IMG.exists():
        p_crest.add_run().add_picture(str(CREST_IMG), width=Inches(1.15))

    add_p(doc, "MASTER OF COMPUTER APPLICATIONS", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, ls=1.3, sb=0, sa=2)
    add_p(doc, "PONDICHERRY UNIVERSITY", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, ls=1.3, sb=0, sa=2)
    add_p(doc, "DEPARTMENT OF COMPUTER APPLICATIONS", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, ls=1.3, sb=0, sa=2)
    add_p(doc, "CHRIST COLLEGE OF ENGINEERING & TECHNOLOGY", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, ls=1.3, sb=0, sa=2)
    add_p(doc, "(AN ISO 9001:2015 CERTIFIED INSTITUTION)", align=WD_ALIGN_PARAGRAPH.CENTER, size=10.5, bold=True, ls=1.3, sb=0, sa=2)
    add_p(doc, "MOOLAKULAM, PUDUCHERRY – 605 010", align=WD_ALIGN_PARAGRAPH.CENTER, size=11, bold=True, ls=1.3, sb=0, sa=4)
    add_p(doc, "[MONTH AND YEAR]", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, ls=1.3, sb=0, sa=0)

    # Bonafide Certificate
    doc.add_page_break()
    add_p(doc, "CHRIST COLLEGE OF ENGINEERING & TECHNOLOGY", align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.35, sb=0, sa=2)
    add_p(doc, "DEPARTMENT OF COMPUTER APPLICATIONS", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, ls=1.35, sb=0, sa=14)
    add_p(doc, "BONAFIDE CERTIFICATE", align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=16)

    cert_text = (
        "Certified that this project report “TAMIL HANDWRITTEN CHARACTER RECOGNITION AND "
        "UNICODE CONVERSION SYSTEM” is the bonafide record of work done by “[STUDENT NAME] "
        "(Reg. No. : [REGISTER NUMBER])” in fulfillment of the Post Graduate degree of "
        "“MASTER OF COMPUTER APPLICATIONS” in Christ College of Engineering & Technology, "
        "during [ACADEMIC PERIOD], who carried out the project work under my supervision."
    )
    add_p(doc, cert_text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, ls=1.5, sb=0, sa=36)

    sig_tbl = doc.add_table(rows=1, cols=2)
    sig_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ci, lines in enumerate([
        ["INTERNAL GUIDE", "[INTERNAL GUIDE NAME]", "Department of Computer Applications", "Christ College of Engineering & Technology", "Puducherry – 605 010."],
        ["HEAD OF THE DEPARTMENT", "[HOD / DEAN NAME]", "Department of Computer Applications", "Christ College of Engineering & Technology", "Puducherry – 605 010."],
    ]):
        cell = sig_tbl.rows[0].cells[ci]
        cell.width = Inches(3.1)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.line_spacing = 1.35
        r0 = p.add_run("\n".join(lines[:2]) + "\n")
        apply_tamil_aware_run(r0, r0.text, size_pt=11, bold=True)
        r1 = p.add_run("\n".join(lines[2:]))
        apply_tamil_aware_run(r1, r1.text, size_pt=11)

    add_p(doc, "", ls=1.5, sb=0, sa=24)
    add_p(doc, "Submitted for the University Examination held on ___________________", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, ls=1.5, sb=12, sa=32)

    exam_tbl = doc.add_table(rows=1, cols=2)
    exam_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ci, lbl in enumerate(["Internal Examiner", "External Examiner"]):
        cell = exam_tbl.rows[0].cells[ci]
        cell.width = Inches(3.1)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.RIGHT
        r = p.add_run(lbl)
        apply_tamil_aware_run(r, lbl, size_pt=12, bold=True)

    # =========================================================================
    # SECTION 2: FRONT MATTER (Lowercase Roman numbering i, ii, iii...)
    # =========================================================================
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_a4_margins(sec2, 1.0, 1.0, 1.0, 1.0)
    add_page_number_footer(sec2, fmt="lowerRoman", restart=True, start=1)

    # Declaration
    add_heading_styled(doc, "Heading 1", "DECLARATION", align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, sb=0, sa=14)
    add_p(
        doc,
        "I hereby declare that the mini-project report entitled “TAMIL HANDWRITTEN CHARACTER "
        "RECOGNITION AND UNICODE CONVERSION SYSTEM” submitted to the Department of Computer Applications, "
        "Christ College of Engineering & Technology, Puducherry, in partial fulfillment of the requirement "
        "for the award of the degree of Master of Computer Applications (MCA) during [ACADEMIC PERIOD], is an "
        "authentic record of project work carried out under the supervision of [INTERNAL GUIDE NAME], "
        "Department of Computer Applications, and has not previously formed the basis for the award of any "
        "degree, diploma, or similar title.",
        size=12, ls=1.5, sb=0, sa=28,
    )
    add_p(doc, "Place: Puducherry\nDate: ___________________", align=WD_ALIGN_PARAGRAPH.LEFT, size=12, ls=1.5, sb=12, sa=18)
    add_p(doc, "[STUDENT NAME]\nRegister No: [REGISTER NUMBER]", align=WD_ALIGN_PARAGRAPH.RIGHT, size=12, bold=True, ls=1.4, sb=6, sa=0)

    # Acknowledgement
    add_heading_styled(doc, "Heading 1", "ACKNOWLEDGEMENT", align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, sb=0, sa=14, page_break_before=True)
    for para in [
        "First and foremost, I express sincere gratitude to the Almighty for granting strength, perseverance, and clarity throughout the verification and documentation of this project titled “Tamil Handwritten Character Recognition and Unicode Conversion System”.",
        "The completion of any academic undertaking depends on guidance and institutional support. I extend respectful gratitude to [PRINCIPAL NAME], Principal, Christ College of Engineering & Technology, Puducherry, for providing academic facilities and encouragement across the MCA programme.",
        "I am deeply indebted to [HOD / DEAN NAME], Dean and Head, Department of Computer Applications, Christ College of Engineering & Technology, for timely academic direction, encouragement, and constructive feedback during [ACADEMIC PERIOD].",
        "I convey my sincere thanks to [INTERNAL GUIDE NAME], Department of Computer Applications, for continuous technical supervision, critical review of verification artifacts, and academic guidance throughout the project.",
        "Finally, I thank my parents, family members, and peers for their steady encouragement and support during all stages of testing and report preparation.",
    ]:
        add_p(doc, para, size=12, ls=1.5, sb=0, sa=10)

    # Abstract
    add_heading_styled(doc, "Heading 1", "ABSTRACT", align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, sb=0, sa=14, page_break_before=True)
    for para in [
        "Digitizing handwritten Tamil documents into editable, searchable, and portable digital formats remains challenging because handwritten Tamil script combines vowels, consonants, compound uyirmei forms, pulli (virama) marks, and detached combining signs across uneven line spacing and scanning resolutions. Manual retyping of legacy notes, manuscripts, and administrative forms is slow and error-prone.",
        "This project presents an offline, browser-accessible Tamil Handwritten Character Recognition and Unicode Conversion System built using Python, Flask, Jinja2 HTML/CSS/JavaScript templates, NumPy, Pillow, SciPy, PyTorch, Matplotlib, and python-docx. The system operates strictly in-memory on uploaded raster images (PNG, JPG, JPEG, BMP) without requiring any database server, user authentication service, or external cloud API.",
        "Full-page documents undergo preflight resolution analysis, grayscale normalization, horizontal projection line segmentation, and vertical projection word segmentation calibrated for Tamil glyph gaps. Each segmented word crop is recognized by the existing TamilCRNN M1 architecture—a 4-stage CNN backbone, 2-layer Bidirectional LSTM, and greedy CTC decoder mapped to a 73-class Tamil character vocabulary. Punctuation restoration (Stage A and Stage B), conservative virama artifact guarding, and Unicode NFC normalization reconstruct coherent lines and paragraphs.",
        "Users inspect and edit recognized Tamil text directly in a browser workspace rendered with bundled Noto Sans Tamil / Nirmala UI typography and export results to UTF-8 TXT, A4 DOCX, and A4 PDF formats. Fresh verification conducted exclusively on Windows 11 Pro (Python 3.11.7, PyTorch 2.14.0+cpu) recorded 181 passed pytest cases out of 183 collected (2 documented skips, 0 failures), validated end-to-end sample OCR, editing, and TXT/DOCX/PDF export fidelity, and transparently documented remaining limitations.",
    ]:
        add_p(doc, para, size=12, ls=1.5, sb=0, sa=8)

    # Automatic Table of Contents, List of Tables, List of Figures (page_break_before avoids blank extra pages!)
    add_toc_field(doc, "TABLE OF CONTENTS", 'TOC \\o "1-3" \\h \\z \\u', page_break_before=True)
    add_toc_field(doc, "LIST OF TABLES", 'TOC \\h \\z \\c "Table"', page_break_before=True)
    add_toc_field(doc, "LIST OF FIGURES", 'TOC \\h \\z \\c "Figure"', page_break_before=True)

    # =========================================================================
    # SECTION 3: MAIN CHAPTERS 1-8, BIBLIOGRAPHY, APPENDICES A-C (Arabic 1+)
    # =========================================================================
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_a4_margins(sec3, 1.0, 1.0, 1.0, 1.0)
    add_page_number_footer(
        sec3, fmt="decimal", restart=True, start=1,
        running_header="Tamil Handwritten Character Recognition and Unicode Conversion System",
    )

    # -------------------- CHAPTER 1 --------------------
    add_chapter_header(doc, "CHAPTER - 1", "1. INTRODUCTION", page_break=False)
    add_heading_styled(doc, "Heading 2", "1.1 ABOUT THE PROJECT", size=12, bold=True)
    add_p(doc, "The Tamil Handwritten Character Recognition and Unicode Conversion System is a local web-based document digitization application developed in Python and Flask. The system accepts scanned or photographed handwritten Tamil pages, segments them into ordered text lines and word crops, performs neural sequence inference using the pretrained TamilCRNN M1 model, reconstructs normalized Unicode (NFC) paragraphs, permits interactive editing in the browser, and exports the final Tamil content to TXT, DOCX, and PDF documents.")
    add_p(doc, "Tamil orthography presents distinct optical challenges relative to Latin scripts: vowel modifiers attach to the left (e.g., ெ, ே, ை), right (ா), top, or wrap both sides of a consonant, while crisp pulli (virama ்) dots distinguish pure consonants from vocalized forms. Conventional generic OCR tools frequently split detached pre-base kombu strokes from their base consonant or corrupt visual-to-logical ordering. The implemented pipeline counters these issues through calibrated projection segmentation, 4-stage CNN + 2-layer BiLSTM sequence modeling with Connectionist Temporal Classification (CTC), rule-based geminate and virama repair, non-destructive orthographic validation, and Unicode NFC normalization.")

    add_heading_styled(doc, "Heading 2", "1.2 PLAN OF THE REPORT", size=12, bold=True)
    add_p(doc, "This report is organized across eight technical chapters followed by bibliography and three structured appendices covering technical references, curated verbatim source-code excerpts, and Windows execution evidence.")
    add_heading_styled(doc, "Heading 3", "1.2.1 Report Chart", size=12, bold=True)
    add_styled_table(
        doc,
        ["Chapter / Section", "Title", "Core Focus"],
        [
            ["Chapter 1", "Introduction", "Project motivation, Tamil script challenges, and report roadmap"],
            ["Chapter 2", "Literature Survey & Feasibility Analysis", "Related OCR paradigms, existing limitations, proposed system, feasibility"],
            ["Chapter 3", "Project Planning and Estimation", "Scope, resources, module complexity, effort estimation, work schedule"],
            ["Chapter 4", "Requirement Analysis", "Hardware/software specs, performance, behavioral, reliability & usability"],
            ["Chapter 5", "System Design", "Modular architecture, coupling/cohesion, stateless design, UML & DFDs"],
            ["Chapter 6", "Implementation & Model Architecture", "Input/output design, security, OCR pipeline, training vs inference analysis"],
            ["Chapter 7", "Testing and Results", "Windows 11 verification across unit, integration, UI, perf, system & recovery"],
            ["Chapter 8", "Conclusion and Future Scope", "Verified achievements, current boundaries, and future extensions"],
            ["Appendices A–C", "Docs, Code & Screenshots", "API/checksums, 11 curated source listings, Windows UI/export screenshots"],
        ],
        col_widths=[1.3, 2.3, 2.67],
        caption="Organization of Chapters and Appendices",
    )

    # -------------------- CHAPTER 2 --------------------
    add_chapter_header(doc, "CHAPTER - 2", "2. LITERATURE SURVEY AND FEASIBILITY ANALYSIS")
    add_heading_styled(doc, "Heading 2", "2.1 INTRODUCTION", size=12, bold=True)
    add_p(doc, "Optical Character Recognition (OCR) bridges handwritten physical records and searchable Unicode computation. While printed Latin OCR achieved widespread maturity decades ago, offline handwritten Indic OCR—and Tamil handwriting recognition in particular—requires handling writer stroke variability, ligature geometry, small diacritic dots, and out-of-vocabulary word forms.")

    add_heading_styled(doc, "Heading 2", "2.2 LITERATURE SURVEY / RELATED WORK", size=12, bold=True)
    add_p(doc, "Early Tamil handwritten character recognizers relied on isolated glyph cropping paired with handcrafted geometric descriptors (zoning histograms, Fourier descriptors, or SVM classifiers). Those isolated-character pipelines break down on continuous words where touching strokes or overlapping modifiers render explicit character-box pre-segmentation unreliable.")
    add_p(doc, "Modern offline handwriting recognition adopts segmentation-free sequence modeling (CRNN + CTC), introduced by Shi et al. (2017) following Graves et al. (2006) on Connectionist Temporal Classification. Convolutional layers extract vertical-column visual features along the width dimension, Bidirectional LSTMs capture left-to-right and right-to-left Tamil stroke dependencies, and CTC aligns variable-width images to variable-length Unicode token sequences without requiring character-level bounding-box labels.")
    add_p(doc, "Large benchmark corpora such as the IIIT-INDIC-HW handwritten Tamil word dataset (103,518 word images across 13,294 unique Tamil words and 72 character tokens) enable sequence models to learn character transitions directly and generalize to unseen out-of-vocabulary words.")

    add_heading_styled(doc, "Heading 2", "2.3 EXISTING SYSTEM", size=12, bold=True)
    add_p(doc, "Prior workflows in the project environment comprised manual transcription of scanned sheets alongside an earlier legacy character classifier endpoint (uTHCDNet via /api/predict) which operated on single isolated base64 glyphs rather than full multi-line documents and has been retired (returning HTTP 503 LEGACY_MODEL_REMOVED).")
    add_heading_styled(doc, "Heading 3", "2.3.1 Disadvantages of Existing System", size=12, bold=True)
    add_bullets(doc, [
        "Manual transcription of handwritten notes and forms is labor-intensive and inconsistent.",
        "Legacy isolated-character classifiers (/api/predict, retired) lacked multi-line segmentation and full-page reconstruction.",
        "Naive vertical projection heuristics detach thin Tamil kombu strokes (ெ, ே, ை) or pulli marks from neighboring base consonants.",
        "Generic document exporters often fail to embed complex-script OpenType font metadata, rendering Tamil glyphs as broken boxes or split codepoints.",
    ])

    add_heading_styled(doc, "Heading 2", "2.4 PROPOSED SYSTEM", size=12, bold=True)
    add_p(doc, "The implemented system delivers a local Flask web application backed by PageSegmenter and TamilFullPageOCR using the pretrained TamilCRNN M1 model. Users upload full-page scans or photographs through a responsive browser interface, inspect preflight warnings if resolution is low, trigger full-page recognition, edit the Unicode text in-place, and export formatted TXT, DOCX, and PDF documents.")
    add_heading_styled(doc, "Heading 3", "2.4.1 Advantages of Proposed System", size=12, bold=True)
    add_bullets(doc, [
        "Fully local execution on Windows 11 CPU without internet dependency, external API costs, or database configuration.",
        "Detects both horizontal lines and Tamil word boundaries with bounded padding and fragment refusion to keep pre-base modifiers attached.",
        "Handles punctuation outside the 73-class CRNN vocabulary via Stage-A crop geometry analysis and Stage-B contextual token restoration.",
        "Exports Unicode NFC text faithfully across TXT (UTF-8), DOCX (Nirmala UI complex-script metadata), and vector PDF (bundled NotoSansTamil-Regular.ttf).",
    ])

    add_heading_styled(doc, "Heading 2", "2.5 FEASIBILITY ANALYSIS", size=12, bold=True)
    add_p(doc, "Three feasibility dimensions were evaluated against the verified Windows deployment:")
    add_bullets(doc, [
        "2.5.1 Economical Feasibility: Built entirely on open-source Python libraries (Flask, PyTorch CPU, Pillow, SciPy, Matplotlib, python-docx) and an existing ~17.4 MB pretrained checkpoint, incurring zero software licensing or cloud hosting fees.",
        "2.5.2 Technical Feasibility: Proven operational on standard commodity hardware (Windows 11 Pro, Intel Pentium Gold G6400 @ 4.00 GHz, 3.83 GB RAM), completing 4960x7014 full-page OCR in ~6.1–9.3 s with peak RSS under 351 MB.",
        "2.5.3 Social Feasibility: Enables students, archivists, educators, and administrative offices working with Tamil handwritten materials to digitize notes into standard Unicode without specialized typing proficiency.",
    ])

    # -------------------- CHAPTER 3 --------------------
    add_chapter_header(doc, "CHAPTER - 3", "3. PROJECT PLANNING AND ESTIMATION")
    add_heading_styled(doc, "Heading 2", "3.1 PURPOSE", size=12, bold=True)
    add_p(doc, "Chapter 3 establishes project scope boundaries, resource allocation, structural complexity, and schedule planning aligned with the verified modular repository layout inside Tamil-Handwritten-OCR/.")

    add_heading_styled(doc, "Heading 2", "3.2 SCOPE", size=12, bold=True)
    add_p(doc, "In-scope functionality covers local single-user image upload (PNG, JPG, JPEG, BMP), preflight resolution advisory, full-page Tamil OCR via TamilCRNN M1, client-side editing, and stateless TXT/DOCX/PDF generation. Out-of-scope features intentionally excluded from the system include multi-user authentication, persistent database storage, remote cloud hosting, and real-time model retraining on the demonstration host.")

    add_heading_styled(doc, "Heading 2", "3.3 RESOURCES", size=12, bold=True)
    add_heading_styled(doc, "Heading 3", "3.3.1 Human Resources", size=12, bold=True)
    add_p(doc, "Implemented as an individual MCA Mini Project by [STUDENT NAME] ([REGISTER NUMBER]) under academic review by [INTERNAL GUIDE NAME], Christ College of Engineering & Technology.")
    add_heading_styled(doc, "Heading 3", "3.3.2 Reusable Software Resources", size=12, bold=True)
    add_p(doc, "Core reused open-source ecosystems include Python 3.11.7, Flask 3.1.0, PyTorch 2.14.0+cpu, NumPy 2.4.6, Pillow 12.1.1, SciPy 1.17.1, Matplotlib 3.11.2, python-docx 1.2.0, pytest 9.2.0, and the SIL Open Font License NotoSansTamil-Regular.ttf typeface.")
    add_heading_styled(doc, "Heading 3", "3.3.3 Environmental Resources", size=12, bold=True)
    add_p(doc, "Verified target execution environment is a Windows 11 Pro 64-bit workstation running Flask's WSGI development server locally on port 8000 with modern Chromium-based browsers (Google Chrome / Microsoft Edge) and local Git LFS asset storage.")

    add_heading_styled(doc, "Heading 2", "3.4 PROJECT COMPLEXITY", size=12, bold=True)
    add_p(doc, "Following structured software engineering sizing criteria (structural fan-out across interface, segmentation, inference, Unicode post-processing, and exporter subsystems), system complexity scales across four architectural layers rather than database schema tables because the runtime state is completely in-memory.")

    add_heading_styled(doc, "Heading 2", "3.5 PROJECT SIZE", size=12, bold=True)
    add_p(doc, "The core runtime application spans 8 core modules across app/ (main.py, unicode_converter.py, index.html, app.js, style.css) and src/ (models/crnn.py, data/vocab.py, data/dataset.py, inference/ctc_decoder.py, ocr/page_segmentation.py, ocr/full_page_ocr.py, ocr/punctuation.py), plus 183 automated test cases under tests/.")

    add_heading_styled(doc, "Heading 2", "3.6 PROJECT ESTIMATION", size=12, bold=True)
    add_p(doc, "Using the Organic COCOMO baseline appropriate for small, self-contained academic software modules (~4.5 KLOC verified application & test source), effort estimation is modeled purely as an academic planning reference: Effort E = a * (KLOC)^b where a = 2.4, b = 1.05 -> ~11.6 person-months nominal full-cycle baseline compressed across focused MCA mini-project verification and documentation milestones.")

    add_heading_styled(doc, "Heading 2", "3.7 PROJECT SCHEDULING", size=12, bold=True)
    add_styled_table(
        doc,
        ["Phase", "Activity", "Milestone Deliverable"],
        [
            ["Phase 1", "Workspace & Asset Audit", "INITIAL_WORKSPACE_AUDIT.md & SHA-256 verification"],
            ["Phase 2", "Windows Environment & Pytest Run", "181/183 pytest pass log on Windows 11"],
            ["Phase 3", "Flask UI, OCR & Export Verification", "Sample 1–4 timings, TXT/DOCX/PDF output checks"],
            ["Phase 4", "Technical Docs & UML/System Diagrams", "8 Markdown manuals, 6 PNG diagrams"],
            ["Phase 5", "Academic Report & College PPTX", "College-format DOCX, 23-slide PPTX, PDF exports"],
            ["Phase 6", "GitHub Root Migration & Verification", "Workspace-root sync on main (d2e3eaf)"],
        ],
        col_widths=[1.1, 2.5, 2.67],
        caption="MCA Verification, Documentation and Submission Schedule",
    )

    # -------------------- CHAPTER 4 --------------------
    add_chapter_header(doc, "CHAPTER - 4", "4. REQUIREMENT ANALYSIS")
    add_heading_styled(doc, "Heading 2", "4.1 INTRODUCTION", size=12, bold=True)
    add_p(doc, "This chapter specifies the hardware, software, functional, performance, and quality requirements derived directly from the verified Flask and PyTorch implementation.")
    add_heading_styled(doc, "Heading 3", "4.1.1 Purpose", size=12, bold=True)
    add_p(doc, "To establish concrete operational thresholds ensuring reliable full-page Tamil handwritten OCR execution, bounded memory footprint, and loss-free Tamil Unicode export on standard college Windows laptops.")
    add_heading_styled(doc, "Heading 3", "4.1.2 Scope", size=12, bold=True)
    add_p(doc, "Covers local HTTP request handling on 127.0.0.1:8000, upload limits (MAX_CONTENT_LENGTH_MB = 10 MB, MAX_OCR_IMAGE_DIMENSION = 2200 px, MAX_EXPORT_TEXT_CHARS = 500,000), CPU inference execution, and browser-based download workflows.")

    add_heading_styled(doc, "Heading 2", "4.2 HARDWARE REQUIREMENTS", size=12, bold=True)
    add_styled_table(
        doc,
        ["Component", "Verified Windows Test Host", "Recommended Minimum"],
        [
            ["Processor", "Intel Pentium Gold G6400 @ 4.00 GHz (2C/4T)", "64-bit Dual-Core x86_64 CPU"],
            ["Memory (RAM)", "3.83 GB installed physical RAM", "4 GB RAM (close background browsers during demo)"],
            ["Storage", "Local workspace (~1.1 GB incl. tests/artifacts)", "2 GB free disk space (more if adding 5.1 GB dataset)"],
            ["Display", "1200x900+ desktop resolution", "1280x720 or higher"],
        ],
        col_widths=[1.4, 2.5, 2.37],
        caption="Hardware Requirements and Verified Host Baseline",
    )

    add_heading_styled(doc, "Heading 2", "4.3 SOFTWARE REQUIREMENTS", size=12, bold=True)
    add_styled_table(
        doc,
        ["Layer", "Software / Library", "Verified Windows Version"],
        [
            ["Operating System", "Microsoft Windows 11 Pro (64-bit)", "10.0.26200"],
            ["Runtime", "Python (CPython 64-bit)", "3.11.7"],
            ["Web Framework", "Flask & Jinja2 Templates", "Flask 3.1.0"],
            ["Deep Learning", "PyTorch (CPU) & TorchVision", "torch 2.14.0+cpu / torchvision 0.29.0+cpu"],
            ["Image & Math", "Pillow, NumPy, SciPy", "12.1.1 / 2.4.6 / 1.17.1"],
            ["Exporters", "python-docx, Matplotlib, FontTools", "1.2.0 / 3.11.2 / 4.65.0"],
            ["Test Runner", "pytest (+ pypdfium2, pdfplumber)", "pytest 9.2.0 / 5.6.0 / 0.11.9"],
        ],
        col_widths=[1.4, 2.5, 2.37],
        caption="Verified Windows Software Stack",
    )

    add_heading_styled(doc, "Heading 2", "4.4 PERFORMANCE REQUIREMENTS", size=12, bold=True)
    add_p(doc, "High-resolution inputs (e.g., 4960x7014 A4 @ 600 DPI) must be memory-bounded before full decoding using JPEG draft decimation and EXIF orientation normalization down to MAX_OCR_IMAGE_DIMENSION = 2200 px (~1556x2200). Sequential OCR execution is serialized by _ocr_processing_lock with garbage collection in finally blocks so working set remains below ~360 MB on constrained hosts.")

    add_heading_styled(doc, "Heading 2", "4.5 BEHAVIORAL REQUIREMENTS", size=12, bold=True)
    add_bullets(doc, [
        "Invalid extensions (.txt, etc.) must be rejected on both client UI and backend API (HTTP 400).",
        "Corrupt image payloads must fail gracefully with sanitized error messages (HTTP 400).",
        "Preflight checks (/api/ocr/preflight) must advise users on low line-height scans without blocking recognition.",
        "User edits inside the #tamilEditor textarea must update word/line/character statistics live and propagate identically to TXT, DOCX, and PDF exports.",
    ])

    add_heading_styled(doc, "Heading 2", "4.6 VALIDATION CRITERIA", size=12, bold=True)
    add_p(doc, "System validation requires passing the Windows-compatible automated pytest suite, matching SHA-256 digests on protected checkpoints/vocabularies, confirming Tamil Unicode NFC normalization, and inspecting opened TXT, DOCX, and PDF output files.")

    add_heading_styled(doc, "Heading 2", "4.7 OTHER QUALITY REQUIREMENTS", size=12, bold=True)
    add_heading_styled(doc, "Heading 3", "4.7.1 Reliability", size=12, bold=True)
    add_p(doc, "Thread-safe lazy singleton initialization (_ocr_init_lock) with 5-second retry cooldown prevents concurrent startup races, while global Flask HTTP error handlers guarantee deterministic JSON error schemas on 400/404/405/413/415/500 responses.")
    add_heading_styled(doc, "Heading 3", "4.7.2 Maintainability", size=12, bold=True)
    add_p(doc, "Clear separation of concerns across app/ (HTTP routes, UI, exporters) and src/ (model, CTC decoder, segmentation, OCR orchestration, punctuation) allows feature flags (ENHANCED_SEGMENTATION, ENHANCED_PREPROCESSING, WORD_REFUSION) to be toggled safely via environment variables.")
    add_heading_styled(doc, "Heading 3", "4.7.3 Usability", size=12, bold=True)
    add_p(doc, "Drag-and-drop / file picker preview, abortable preflight status banners, responsive light-mode layout, bundled Tamil font fallback, and one-click export buttons streamline non-technical operator workflows.")

    # -------------------- CHAPTER 5 --------------------
    add_chapter_header(doc, "CHAPTER - 5", "5. SYSTEM DESIGN")
    add_heading_styled(doc, "Heading 2", "5.1 INTRODUCTION", size=12, bold=True)
    add_p(doc, "Chapter 5 documents the modular software architecture, component interactions, user interface layout, deliberate database-free runtime model, and system/UML diagrams grounded strictly in the implemented codebase.")

    add_heading_styled(doc, "Heading 2", "5.2 BASIC DESIGN APPROACH", size=12, bold=True)
    add_p(doc, "The application adopts a synchronous Request-Response Modular Pipeline design. Incoming HTTP multipart uploads are validated and memory-bounded at the Flask controller boundary before passing a normalized PIL Image into an isolated OCR engine singleton, returning structured JSON for browser presentation and client-triggered exports.")

    add_heading_styled(doc, "Heading 2", "5.3 DESIGN CONCEPT", size=12, bold=True)
    add_heading_styled(doc, "Heading 3", "5.3.1 Modularity", size=12, bold=True)
    add_p(doc, "Responsibilities are partitioned into independent Python packages: app.main (HTTP transport & validation), app.unicode_converter (TXT/DOCX/PDF export formatting), src.ocr.page_segmentation (binarization & layout bounds), src.ocr.full_page_ocr (pipeline coordination & Unicode repair), src.models.crnn (neural architecture), src.inference.ctc_decoder (greedy CTC & confidence), and src.ocr.punctuation (Stage A/B punctuation recovery).")
    add_heading_styled(doc, "Heading 3", "5.3.2 Coupling", size=12, bold=True)
    add_p(doc, "Inter-module coupling is minimized via explicit data contracts: PIL Images enter PageSegmenter, NumPy binary masks and bounding tuples pass into TamilFullPageOCR, and UTF-8 NFC strings pass to app.unicode_converter. No global shared mutable document store couples routes to inference internals.")
    add_heading_styled(doc, "Heading 3", "5.3.3 Cohesion", size=12, bold=True)
    add_p(doc, "Each module exhibits high functional cohesion: src/models/crnn.py defines only tensor transformations without I/O; ctc_decoder.py handles only token collapsing and metric math; unicode_converter.py handles only export stream synthesis.")

    add_heading_styled(doc, "Heading 2", "5.4 USER INTERFACE DESIGN", size=12, bold=True)
    add_p(doc, "Rendered via app/templates/index.html and app/static/js/app.js, the single-page UI follows a clean two-step card workflow: (1) Image Upload/Drop Zone with client extension verification, thumbnail preview, preflight banner, and 'Recognize Text' trigger; (2) Editable Tamil Unicode Textarea (#tamilEditor) with live line/word/character counters and TXT, DOCX, and PDF download actions.")

    add_heading_styled(doc, "Heading 2", "5.5 STATELESS IN-MEMORY ARCHITECTURE (NO DATABASE / NO ER DIAGRAM)", size=12, bold=True)
    add_p(doc, "Unlike enterprise web portals that persist user accounts or history rows in SQL/NoSQL databases, this application is intentionally stateless and database-free. Uploaded images are decoded inside io.BytesIO memory buffers, processed under _ocr_processing_lock, converted directly to JSON responses or streamed export BytesIO downloads, and reclaimed via release_system_memory() in finally blocks. Consequently, no database schema, SQL tables, or Entity-Relationship (ER) diagram exists or is required.")

    add_heading_styled(doc, "Heading 2", "5.6 SYSTEM AND UML DIAGRAMS", size=12, bold=True)
    add_p(doc, "Figures 5.1 through 5.6 depict the implemented architecture, end-to-end execution workflow, OCR pipeline, neural model layers, Level-1 Data Flow, and user interaction actors.")
    add_figure(doc, DIAG_DIR / "01_system_architecture.png", "System Architecture of Tamil Handwritten OCR System", width_in=5.9)
    add_figure(doc, DIAG_DIR / "02_application_workflow.png", "Application Workflow from Upload to Export", width_in=5.8)
    add_figure(doc, DIAG_DIR / "03_ocr_processing_pipeline.png", "OCR Preprocessing, Segmentation and Recognition Pipeline", width_in=5.9)
    add_figure(doc, DIAG_DIR / "04_tamil_crnn_architecture.png", "TamilCRNN M1 Neural Architecture (CNN + BiLSTM + CTC)", width_in=5.9)
    add_figure(doc, DIAG_DIR / "05_data_flow_diagram.png", "Data Flow Diagram (Stateless Memory-Bounded Flow)", width_in=5.8)
    add_figure(doc, DIAG_DIR / "06_use_case_diagram.png", "Use Case Diagram Showing Local User Interactions", width_in=5.6)

    # -------------------- CHAPTER 6 --------------------
    add_chapter_header(doc, "CHAPTER - 6", "6. IMPLEMENTATION AND MODEL ARCHITECTURE")
    add_heading_styled(doc, "Heading 2", "6.1 INTRODUCTION", size=12, bold=True)
    add_p(doc, "This chapter details the software implementation, input/output engineering, security controls, Tamil Unicode pipeline, and the crucial distinction between the supplied pretrained model checkpoints and local runtime inference.")

    add_heading_styled(doc, "Heading 2", "6.2 IMPLEMENTATION DETAILS", size=12, bold=True)
    add_heading_styled(doc, "Heading 3", "6.2.1 Input Design", size=12, bold=True)
    add_p(doc, "Both /api/ocr/preflight and /api/ocr/document accept multipart form-data ('image') or strict validated base64 JSON payloads up to 10 MB. Function _decode_and_prepare_image_with_meta() enforces ALLOWED_IMAGE_FORMATS (PNG, JPEG, BMP), checks decompression limits (MAX_OCR_RAW_DIMENSION = 12000, MAX_OCR_JPEG_RAW_PIXELS = 100M), applies PIL Image.draft() subsampling on oversized JPEGs, corrects EXIF orientation, and downscales cleanly to MAX_OCR_IMAGE_DIMENSION = 2200 px.")
    add_heading_styled(doc, "Heading 3", "6.2.2 Output Design", size=12, bold=True)
    add_p(doc, "OCR responses return JSON metadata (original_text, enhanced_text, total_lines, total_words, image_sha256, image_optimization metrics). Client-side exports hit /api/export/txt (UTF-8 NFC), /api/export/docx (A4 Nirmala UI with OpenXML w:cs complex-script tags), and /api/export/pdf (A4 Matplotlib FreeType/HarfBuzz vector PDF embedding bundled NotoSansTamil-Regular.ttf and D4c ToUnicode CMap repair).")
    add_heading_styled(doc, "Heading 3", "6.2.3 Exception Handling", size=12, bold=True)
    add_p(doc, "Custom exception hierarchy (_PayloadTooLargeError -> 413, _UnsupportedMediaError -> 415, _BadImageError -> 400) separates client input defects from unexpected server faults (500), logged with 8-char request correlation IDs and sanitized error strings.")
    add_heading_styled(doc, "Heading 3", "6.2.4 Security", size=12, bold=True)
    add_p(doc, "After-request middleware injects X-Content-Type-Options: nosniff, X-Frame-Options: SAMEORIGIN, Referrer-Policy: same-origin, and no-store cache headers on dynamic API routes. Export inputs reject control bytes cleanly via sanitize_export_text() and enforce MAX_EXPORT_TEXT_CHARS = 500,000.")

    add_heading_styled(doc, "Heading 2", "6.3 VERIFIED OCR PIPELINE AND TAMIL UNICODE PROCESSING", size=12, bold=True)
    add_bullets(doc, [
        "Segmentation: PageSegmenter converts RGB to grayscale, applies Otsu thresholding, strips horizontal notebook rules, segments lines via horizontal projection valley refinement, computes bounded line y-crops, and detects word bounding boxes using gap thresholds calibrated to line height (gap_ratio = 0.18).",
        "Word Crop Normalization: Preprocessed to H = 64 px, width rounded to multiples of 4 (up to W_max = 512 px), background-inverted intensity normalized to [0.0, 1.0].",
        "CTC & Orthographic Post-Processing: Greedy argmax collapsing across T = W/4 time steps -> Unicode NFC normalization -> geminate pulli repair and logit-gated consecutive virama guard -> advisory validate_tamil_unicode_sequence() diagnostics.",
        "Punctuation Stage A & B: Outer trailing dot/comma/colon ink clusters separated via geometric crop analysis before recognition and contextually restored via restore_tamil_punctuation().",
    ])

    add_heading_styled(doc, "Heading 2", "6.4 MODEL TRAINING INFRASTRUCTURE, CHECKPOINTS AND INFERENCE WORKFLOW", size=12, bold=True)
    add_p(doc, "A rigorous distinction must be drawn between model training (executed externally prior to deployment to produce saved weights) and model inference (executed locally on Windows during this project):")
    add_bullets(doc, [
        "Network Architecture (src/models/crnn.py): Input (B, 1, 64, W) passes through 4 VGG-style Conv2d+BatchNorm2d+ReLU+MaxPool blocks (channels 64 -> 128 -> 256 -> 512; height reduced 64 -> 1, width downsampled W -> W/4), Linear(512, 256) projection, 2-layer Bidirectional LSTM (hidden_size=256, dropout=0.2), and Linear(512, 73) producing (T, B, 73) logits.",
        "Vocabulary (reports/tamil_ctc_char_vocab.json): 73 total classes (index 0 = CTC blank, 71 Tamil Unicode characters U+0B80..U+0BFF, 1 ASCII hyphen '-').",
        "Training Pipeline Codebase (src/training/train_crnn.py & notebooks/kaggle_tamil_crnn_training.ipynb): Implements PyTorch AMP mixed precision, nn.CTCLoss(blank=0, zero_infinity=True), Adam optimizer (default lr=5e-4, weight_decay=1e-5, gradient clipping max_norm=5.0), ReduceLROnPlateau scheduler (factor=0.5, patience=2), and early stopping on validation CER over datasets/raw/tamil_word_dataset.zip (audited in reports/dataset_audit.md as 103,518 word images: 75,736 Train / 11,598 Val / 16,184 Test).",
        "Supplied Checkpoints & Embedded Metadata (Verified via torch.load read-only inspection): Two .pt files exist under checkpoints/crnn/. Base checkpoint best_model.pt records epoch = 21 with val_metrics {'val_loss': 0.063329, 'val_cer': 0.010057, 'val_wer': 0.073461, 'val_acc': 0.926539, 'num_samples': 11598}. Production checkpoint best_model_finetuned_inference_only.pt records epoch = 6 with val_metrics {'epoch': 6, 'train_loss': 0.010329, 'val_loss': 0.056382, 'val_cer': 0.009141, 'val_wer': 0.069236, 'val_acc': 0.930764, 'lr': 2e-05, 'duration_sec': 468.59} and provenance field base_checkpoint_sha256 linking it to best_model.pt. It omits optimizer/scaler state intentionally so only weights and evaluation metadata are distributed for inference.",
        "Local Workspace Training Disclosure: Full per-epoch training history logs (training_log.json / latest_checkpoint.pt from external Kaggle GPU training) are NOT stored in this repository. Crucially, no model training or fine-tuning was executed by the student on this Windows host or during earlier Android verification: experiments/m1_accuracy_improvement/logs/finetune_feasibility_probe.log explicitly records \"training_executed\": false (blocked locally by absence of the 4.77 GB training ZIP). The production checkpoint was loaded strictly in eval() / torch.inference_mode() mode.",
    ])

    add_styled_table(
        doc,
        ["Aspect", "External Pretraining / Codebase Infrastructure", "Local Windows Runtime (Verified)"],
        [
            ["Primary Role", "Optimize CRNN weights on GPU over 103,518-word corpus", "Load immutable checkpoint in inference_mode()"],
            ["Dataset Dependency", "tamil_word_dataset.zip (75,736 train / 11,598 val words)", "None at runtime (single user-uploaded image)"],
            ["Optimizer / Loss", "Adam + CTCLoss(blank=0) in train_crnn.py", "Not loaded; inference-only .pt omits optimizer_state_dict"],
            ["Local Execution Status", "training_executed: false (probe log verified; external Kaggle history partial)", "PASS — 0.7196s model load; 6.1–9.3s/page OCR"],
        ],
        col_widths=[1.45, 2.5, 2.32],
        caption="Comparison of Model Training Infrastructure vs. Verified Local Runtime Inference",
    )

    # -------------------- CHAPTER 7 --------------------
    add_chapter_header(doc, "CHAPTER - 7", "7. TESTING AND RESULTS")
    add_heading_styled(doc, "Heading 2", "7.1 INTRODUCTION", size=12, bold=True)
    add_p(doc, "All test results presented in this chapter originate from verified Windows 11 Pro verification documented in antigravity_files/reports/WINDOWS_FINAL_TEST_REPORT.md (Python 3.11.7, PyTorch 2.14.0+cpu). In strict compliance with environment scope policies, historical Android and Kaggle logs are excluded from Windows pass claims, and no tests were modified or fabricated.")

    add_heading_styled(doc, "Heading 2", "7.2 TEST PLAN AND EXECUTION RESULTS", size=12, bold=True)
    add_styled_table(
        doc,
        ["Test Category", "Scope / Method Verified on Windows 11", "Observed Result", "Status"],
        [
            ["7.2.1 Unit Testing", "pytest -v tests -ra --tb=short (segmentation, CRNN shapes, CTC decoder, Unicode rules, exporters)", "183 collected: 181 passed, 0 failed, 2 skipped (141.00s pytest / 164.14s wall, exit 0)", "PASS"],
            ["7.2.2 Integration Testing", "Flask app routes (/health, /api/health, /api/ocr/preflight, /api/ocr/document, /api/export/*, /api/predict 503)", "All checked endpoints returned expected HTTP codes & JSON/binary payloads", "PASS"],
            ["7.2.3 UI Testing", "Manual/automated browser upload of sample_1.jpg, UI edit append, PDF/DOCX/TXT downloads; Console log check", "UI upload/OCR/edit/export evidenced via Flask logs & screenshots; JS Console NOT verified (subagent 429 quota)", "PASS (UI flow) / NOT TESTED (Console)"],
            ["7.2.4 Performance Testing", "Historical Stage 2 Windows measurements (TORCH_NUM_THREADS=1) across sample_1..4 (4960x7014 @ 600 DPI)", "Cold import 29.71s; model load 0.72s; sample_1 avg 7.21s; peak RSS 350.23 MB", "PASS (Historical Win baseline)"],
            ["7.2.5 System Testing", "End-to-end sample_1.jpg (15 lines, 71 words, 560 chars) -> append edit -> verified opened TXT, DOCX (18 paras), PDF (1 A4 page)", "Edited text 'திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.' intact across all 3 exports", "PASS"],
            ["7.2.6 Recovery Testing", "Missing image (400), invalid .txt (400), corrupt JPEG (400), empty export (400), PNG/BMP checks", "All error paths handled gracefully without server crash", "PASS"],
            ["7.2.7 Acceptance Testing", "Offline Windows college demonstration workflow check + protected SHA-256 hash verification", "All 4 asset hashes exact; college submission folder self-contained (manual dataset ZIP pending)", "PASS (With caveats)"],
        ],
        col_widths=[1.2, 2.25, 1.85, 0.97],
        caption="Summary of Verified Windows Testing Outcomes Across Software Testing Categories",
        size=9.5,
    )

    add_heading_styled(doc, "Heading 3", "7.2.1 Unit Testing", size=12, bold=True)
    add_p(doc, "The automated pytest suite verified 181 tests cleanly across all Windows-runnable modules. Two skips were legitimately triggered: tests/test_bounded_padding.py:116 (requires external hand-written.png fixture) and tests/test_crnn_dataset.py:170 (optional slow test gated on the 4.77 GB training ZIP not yet present locally).")
    add_heading_styled(doc, "Heading 3", "7.2.2 Integration Testing", size=12, bold=True)
    add_p(doc, "Direct HTTP integration checks confirmed /api/health reports 73 vocab classes and best_model_finetuned_inference_only.pt (17,425,083 B), valid PNG and BMP uploads return HTTP 200, and retired /api/predict returns HTTP 503 LEGACY_MODEL_REMOVED.")
    add_heading_styled(doc, "Heading 3", "7.2.3 User Interface Testing", size=12, bold=True)
    add_p(doc, "UI execution on http://127.0.0.1:8000 is corroborated by screenshots (01–07) and downloaded browser exports. Because the browser automation subagent encountered a 429 RESOURCE_EXHAUSTED error on its final turn, automated JavaScript console inspection remains explicitly marked NOT TESTED. Minor observed defects include a 404 on /favicon.ico and an exposed <_io.BytesIO object at ...> detail in corrupt-image 400 responses.")
    add_heading_styled(doc, "Heading 3", "7.2.4 Performance Testing (Historical Windows Baseline)", size=12, bold=True)
    add_styled_table(
        doc,
        ["Authorized Sample", "Original Size / DPI", "Prepared Size", "Total Request (s)", "Output Lines / Words / Chars"],
        [
            ["sample_1.jpg (3-run avg)", "4960x7014 / 600 DPI", "1556x2200", "7.2072 (6.13–9.29)", "15 lines / 71 words / 560 chars"],
            ["sample_2.jpg (single)", "4960x7014 / 600 DPI", "1556x2200", "6.1045", "15 lines / 69 words / 554 chars"],
            ["sample_3.jpg (single)", "4960x7014 / 600 DPI", "1556x2200", "6.1078", "16 lines / 68 words / 558 chars"],
            ["sample_4.jpg (single)", "4960x7014 / 600 DPI", "1556x2200", "7.5942", "19 lines / 96 words / 712 chars"],
        ],
        col_widths=[1.45, 1.35, 1.0, 1.15, 1.32],
        caption="Historical Windows Performance Metrics on 4 Authorized 600 DPI Samples",
        size=9.5,
    )
    add_heading_styled(doc, "Heading 3", "7.2.5 System Testing", size=12, bold=True)
    add_p(doc, "Full-page OCR on sample_1.jpg followed by appending 'திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.' produced verified UTF-8 NFC text (tamil_handwritten_ocr.txt), an 18-paragraph Word document (tamil_handwritten_ocr.docx), and a clean visually rendered A4 PDF (tamil_handwritten_ocr.pdf). Importantly, inspection revealed that while the PDF renders glyphs cleanly visually via NotoSansTamil-Regular.ttf, automated text extraction via pdfplumber extracts pre-base Tamil vowel sign 'ை' before its consonant (e.g., 'உைர')—documented transparently as an extraction limitation.")
    add_heading_styled(doc, "Heading 3", "7.2.6 Recovery Testing", size=12, bold=True)
    add_p(doc, "Fault injection tests confirmed controlled recovery (HTTP 400 JSON alerts without process exit or memory corruption) on empty uploads, invalid .txt files, truncated JPEG streams, missing JSON image keys, and empty export payloads.")
    add_heading_styled(doc, "Heading 3", "7.2.7 Acceptance Testing", size=12, bold=True)
    add_p(doc, "The application satisfies local Windows MCA demonstration acceptance criteria once personal placeholder metadata is populated and the user optionally copies tamil_word_dataset.zip into Tamil-Handwritten-OCR/datasets/.")

    # -------------------- CHAPTER 8 --------------------
    add_chapter_header(doc, "CHAPTER - 8", "8. CONCLUSION AND FUTURE ENHANCEMENTS")
    add_heading_styled(doc, "Heading 2", "8.1 CONCLUSION", size=12, bold=True)
    add_p(doc, "The Tamil Handwritten Character Recognition and Unicode Conversion System demonstrates an end-to-end offline pipeline combining calibrated page/word segmentation, TamilCRNN M1 sequence recognition, Tamil Unicode orthographic validation, interactive client editing, and multi-format export. Fresh Windows 11 verification confirmed 181/183 pytest passes, intact SHA-256 checkpoint integrity, deterministic TXT/DOCX/PDF export generation, and responsive CPU execution under tight memory bounds.")

    add_heading_styled(doc, "Heading 2", "8.2 FUTURE ENHANCEMENTS", size=12, bold=True)
    add_bullets(doc, [
        "Execute controlled domain fine-tuning on workstation GPU once tamil_word_dataset.zip and multi-writer handwriting crops are curated.",
        "Replace greedy CTC decoding with beam-search / Tamil lexicon language-model rescoring to resolve stroke-similar consonant ambiguities.",
        "Improve PDF text-layer glyph reordering so programmatic text copy/extract matches visual pre-base vowel sign order cleanly.",
        "Sanitize corrupt-image 400 error strings to omit internal BytesIO representation text and add an explicit favicon.ico static asset.",
    ])

    # -------------------- BIBLIOGRAPHY --------------------
    add_chapter_header(doc, "BIBLIOGRAPHY", "BIBLIOGRAPHY")
    bib_entries = [
        "[1] A. Graves, S. Fernandez, F. Gomez, and J. Schmidhuber, 'Connectionist Temporal Classification: Labelling Unsegmented Sequence Data with Recurrent Neural Networks,' Proc. 23rd Int. Conf. Machine Learning (ICML), pp. 369–376, 2006.",
        "[2] B. Shi, X. Bai, and C. Yao, 'An End-to-End Trainable Neural Network for Image-Based Sequence Recognition and Its Application to Scene Text Recognition,' IEEE Trans. Pattern Analysis and Machine Intelligence, vol. 39, no. 11, pp. 2298–2304, 2017.",
        "[3] IIIT-INDIC-HW Tamil Handwritten Word Dataset Specification (103,518 word images), documented locally in Tamil-Handwritten-OCR/reports/dataset_audit.md.",
        "[4] The Unicode Consortium, 'The Unicode Standard — Tamil Block (U+0B80..U+0BFF),' Unicode Inc., Mountain View, CA, USA.",
        "[5] PyTorch Contributors, 'PyTorch Documentation (nn.CTCLoss, nn.LSTM, torch.inference_mode),' https://pytorch.org/docs/.",
        "[6] Pallets Projects, 'Flask 3.1 Web Framework & Jinja2 Documentation,' https://flask.palletsprojects.com/.",
        "[7] Google Fonts / SIL Open Font License, 'Noto Sans Tamil (NotoSansTamil-Regular.ttf),' bundled in app/static/fonts/.",
        "[8] python-docx & Matplotlib Vector PDF Backend Documentation, https://python-docx.readthedocs.io/ and https://matplotlib.org/.",
    ]
    for b in bib_entries:
        add_p(doc, b, size=11.5, ls=1.45, sb=0, sa=8)

    # -------------------- APPENDIX A --------------------
    add_chapter_header(doc, "APPENDIX - A", "ADDITIONAL TECHNICAL DOCUMENTATION")
    add_p(doc, "This appendix summarizes protected model asset hashes, exposed HTTP API endpoints, and dataset archival instructions verified in the repository.")
    add_styled_table(
        doc,
        ["Protected Asset (`Tamil-Handwritten-OCR/...`)", "Verified SHA-256 Digest"],
        [
            ["checkpoints/crnn/best_model_finetuned_inference_only.pt", "04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392"],
            ["checkpoints/crnn/best_model.pt", "cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb"],
            ["reports/tamil_ctc_char_vocab.json", "421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7"],
            ["checkpoints/crnn/tamil_ctc_char_vocab.json", "421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7"],
        ],
        col_widths=[2.7, 3.57],
        caption="Protected Production Model and Vocabulary SHA-256 Integrity Digests",
        size=9.0,
    )
    add_styled_table(
        doc,
        ["Method & Route", "Purpose & Input", "Response"],
        [
            ["GET /", "Render single-page Tamil OCR web UI", "HTML5 Jinja2 view"],
            ["GET /health", "Lightweight liveness check", "200 JSON {\"status\": \"ok\"}"],
            ["GET /api/health", "M1 engine readiness & checkpoint metadata", "200 healthy / 503 unavailable"],
            ["POST /api/ocr/preflight", "Image optimization & line-height advisory", "200 JSON warnings / 4xx errors"],
            ["POST /api/ocr/document", "Full-page Tamil OCR inference", "200 JSON text & metadata"],
            ["POST /api/export/txt", "UTF-8 NFC plain text download", "text/plain attachment"],
            ["POST /api/export/docx", "A4 Word (.docx) Tamil download", "DOCX attachment"],
            ["POST /api/export/pdf", "A4 vector PDF Tamil download", "application/pdf attachment"],
            ["POST /api/predict", "Retired legacy classifier probe", "400 invalid / 503 LEGACY_MODEL_REMOVED"],
        ],
        col_widths=[1.8, 2.5, 1.97],
        caption="Implemented Flask HTTP Endpoints in app/main.py",
        size=9.5,
    )
    add_p(doc, "Dataset Archival Policy (datasets/README.md): The full training archive (tamil_word_dataset.zip) is intentionally excluded from GitHub via Tamil-Handwritten-OCR/.gitignore (line 56: datasets/tamil_word_dataset.zip) and will be copied manually into D:/Tamil-Handwritten-OCR-Workspace/Tamil-Handwritten-OCR/datasets/tamil_word_dataset.zip after repository synchronization.")

    # -------------------- APPENDIX B --------------------
    add_chapter_header(doc, "APPENDIX - B", "SELECTED SOURCE-CODE LISTINGS")
    add_p(doc, "The following eleven contiguous excerpts are extracted verbatim from the verified application codebase to document web initialization, input validation, segmentation, TamilCRNN inference, CTC decoding, Unicode validation, document exports, and browser UI handling.")

    listings = [
        ("B.1", "Flask App Initialization, Limits & Security Headers", "app/main.py", 112, 153,
         "Configures the Flask instance, upload size ceiling (10 MB default), memory/dimension caps, and baseline after-request security and no-store cache headers."),
        ("B.2", "Upload Byte Extraction & Strict Base64 Validation", "app/main.py", 416, 468,
         "Extracts image payloads uniformly from multipart uploads or strict base64 JSON URIs while rejecting unsupported media formats and oversized payloads."),
        ("B.3", "Full-Page Document OCR API Handler", "app/main.py", 727, 814,
         "Handles /api/ocr/document requests, applies memory-safe image decoding, synchronizes sequential OCR engine calls with _ocr_processing_lock, logs SHA-256 hashes, and reclaims memory."),
        ("B.4", "TamilCRNN M1 Neural Architecture", "src/models/crnn.py", 17, 83,
         "Implements the 4-block VGG-style CNN backbone (64->512 channels, height 64->1, width W->W/4), Linear projection, 2-layer BiLSTM, and 73-class CTC classification head."),
        ("B.5", "Hybrid Histogram Projection Line Segmentation", "src/ocr/page_segmentation.py", 362, 442,
         "Detects coarse horizontal line bands followed by smoothed projection valley detection to split touching ascender/descender lines cleanly."),
        ("B.6", "Calibrated Vertical Projection Word Segmentation", "src/ocr/page_segmentation.py", 507, 564,
         "Segments each text line into word intervals while preserving small intra-word gaps characteristic of detached Tamil modifiers."),
        ("B.7", "Model Loading & Adaptive Word Crop Preprocessing", "src/ocr/full_page_ocr.py", 241, 333,
         "Initializes vocabulary and weights onto CPU/GPU and normalizes word crops to H=64 and W multiple of 4 with intensity inversion."),
        ("B.8", "CTC Greedy Decoder with Unicode NFC Normalization", "src/inference/ctc_decoder.py", 98, 135,
         "Collapses consecutive repeated frame indices, strips CTC blank index 0, decodes character IDs, and normalizes Unicode strings to NFC."),
        ("B.9", "Non-Destructive Tamil Unicode Orthographic Sequence Validator", "src/ocr/full_page_ocr.py", 86, 155,
         "Scans normalized text for orphaned leading combining marks, vowel-plus-combining violations, consecutive viramas, and double vowel signs without altering characters."),
        ("B.10", "UTF-8 TXT and Complex-Script DOCX Exporter", "app/unicode_converter.py", 247, 367,
         "Normalizes line endings to UTF-8 NFC plain text and builds A4 DOCX files tagged with explicit Nirmala UI complex-script metadata."),
        ("B.11", "Frontend Document Recognition & Live Stats Flow", "app/static/js/app.js", 310, 385,
         "Submits selected images via AbortController-managed fetch('/api/ocr/document'), handles errors safely, and updates live line/word/character editor counters."),
    ]
    for num, title, path, s_ln, e_ln, exp in listings:
        add_code_listing(doc, num, title, path, s_ln, e_ln, exp)

    # -------------------- APPENDIX C --------------------
    add_chapter_header(doc, "APPENDIX - C", "WINDOWS APPLICATION SCREENSHOTS AND OUTPUT EVIDENCE")
    add_p(doc, "All screenshots below capture genuine execution of http://127.0.0.1:8000 on Windows 11 Pro during Stage 2 verification, alongside rendered Page 1 of the exported Tamil Unicode PDF.")

    shots = [
        ("01_windows_home_initial.png", "Initial Home Screen Loaded on Windows 11 Pro Browser (127.0.0.1:8000)", 5.6),
        ("02_windows_invalid_file_error.png", "Client Validation Alert Blocking Invalid Non-Image (.txt) Selection", 5.6),
        ("03_windows_corrupt_image_error.png", "Backend HTTP 400 Error Alert Handling Corrupted JPEG Input", 5.6),
        ("04_windows_sample1_uploaded_preflight.png", "Authorized 600 DPI Sample 1 Loaded with Preflight Optimization Notice", 5.6),
        ("05_windows_sample1_ocr_output.png", "Recognized Tamil Unicode Output (15 Lines, 71 Words, 560 Characters)", 5.6),
        ("06_windows_edited_tamil_output.png", "Edited Tamil Unicode Output After Appending Verification Sentence (16 Lines, 76 Words)", 5.6),
        ("07_windows_pdf_exported.png", "UI Status Confirmation After Triggering A4 PDF Export", 5.6),
        ("08_windows_exported_pdf_page_1.png", "Visual Inspection of Downloaded Exported PDF Page 1 (Noto Sans Tamil)", 4.6),
    ]
    for fname, cap, w in shots:
        add_figure(doc, SHOT_DIR / fname, cap, width_in=w)

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    print(f"Saved college-format DOCX: {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build()
