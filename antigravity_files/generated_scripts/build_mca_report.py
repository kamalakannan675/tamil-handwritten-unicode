import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

OUT_DOCX = r'D:\Tamil-Handwritten-OCR-Workspace\antigravity_files\documentation\Tamil_Handwritten_OCR_MCA_Project_Report.docx'
DIAG_DIR = r'D:\Tamil-Handwritten-OCR-Workspace\antigravity_files\diagrams'
SHOT_DIR = r'D:\Tamil-Handwritten-OCR-Workspace\antigravity_files\screenshots'
REPO_DIR = r'D:\Tamil-Handwritten-OCR-Workspace\Tamil-Handwritten-OCR'

doc = docx.Document()

style_normal = doc.styles['Normal']
style_normal.font.name = 'Times New Roman'
style_normal.font.size = Pt(12)
style_normal.font.color.rgb = RGBColor(0, 0, 0)
style_normal.paragraph_format.line_spacing = 1.5


def set_a4_margins(section, left=1.0, right=1.0, top=1.0, bottom=1.0):
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.left_margin = Inches(left)
    section.right_margin = Inches(right)
    section.top_margin = Inches(top)
    section.bottom_margin = Inches(bottom)


def add_page_number_footer(section, num_fmt='decimal', restart=False, start_num=1):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    r.font.name = 'Times New Roman'
    r.font.size = Pt(10)
    fld1 = OxmlElement('w:fldChar')
    fld1.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = 'PAGE'
    fld2 = OxmlElement('w:fldChar')
    fld2.set(qn('w:fldCharType'), 'separate')
    fld3 = OxmlElement('w:fldChar')
    fld3.set(qn('w:fldCharType'), 'end')
    r._r.append(fld1)
    r._r.append(instr)
    r._r.append(fld2)
    r._r.append(fld3)

    sectPr = section._sectPr
    pgNumType = sectPr.find(qn('w:pgNumType'))
    if pgNumType is None:
        pgNumType = OxmlElement('w:pgNumType')
        sectPr.append(pgNumType)
    pgNumType.set(qn('w:fmt'), num_fmt)
    if restart:
        pgNumType.set(qn('w:start'), str(start_num))


def add_p(text='', align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, bold=False, italic=False,
          ls=1.5, sb=0, sa=6, font='Times New Roman', color=(0, 0, 0)):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.line_spacing = ls
    p.paragraph_format.space_before = Pt(sb)
    p.paragraph_format.space_after = Pt(sa)
    if text:
        r = p.add_run(text)
        r.font.name = font
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic
        r.font.color.rgb = RGBColor(*color)
    return p


def add_chapter(num, title):
    doc.add_page_break()
    add_p(f'CHAPTER - {num}', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=6)
    add_p(title.upper(), align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=14)


def add_sec_heading(title):
    add_p(title, align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True, ls=1.5, sb=10, sa=6)


def add_bullets(items):
    for item in items:
        p = doc.add_paragraph(style='List Bullet')
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(item)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(12)


def add_table(headers, rows, col_widths=None, caption=None):
    if caption:
        add_p(caption, align=WD_ALIGN_PARAGRAPH.CENTER, size=11, bold=True, ls=1.2, sb=8, sa=4)
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = 'Table Grid'
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_cells = tbl.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = ''
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(h)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(11)
        r.bold = True
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="E2E8F0"/>')
        hdr_cells[i]._tc.get_or_add_tcPr().append(shading)
    for r_idx, row in enumerate(rows):
        cells = tbl.rows[r_idx + 1].cells
        for c_idx, val in enumerate(row):
            cells[c_idx].text = ''
            p = cells[c_idx].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(str(val))
            r.font.name = 'Times New Roman'
            r.font.size = Pt(10.5)
    if col_widths:
        for row in tbl.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = Inches(w)
    add_p('', sa=4, ls=1.0)


def add_figure(img_path, caption, width_in=6.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(4)
    p.add_run().add_picture(img_path, width=Inches(width_in))
    add_p(caption, align=WD_ALIGN_PARAGRAPH.CENTER, size=11, bold=True, ls=1.2, sb=0, sa=10)


def add_code_block(title, code_text):
    add_p(title, align=WD_ALIGN_PARAGRAPH.LEFT, size=11.5, bold=True, ls=1.2, sb=8, sa=4)
    tbl = doc.add_table(rows=1, cols=1)
    tbl.style = 'Table Grid'
    cell = tbl.rows[0].cells[0]
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>')
    cell._tc.get_or_add_tcPr().append(shading)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.05
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(code_text)
    r.font.name = 'Courier New'
    r.font.size = Pt(8.5)
    add_p('', sa=6, ls=1.0)


# ================= SECTION 0: COVER, BONAFIDE, DECLARATION =================
sec0 = doc.sections[0]
set_a4_margins(sec0, 1.0, 1.0, 1.0, 1.0)

add_p('TAMIL HANDWRITTEN CHARACTER RECOGNITION AND\nUNICODE CONVERSION SYSTEM',
      align=WD_ALIGN_PARAGRAPH.CENTER, size=18, bold=True, ls=1.4, sb=24, sa=20)
add_p('MINI PROJECT REPORT', align=WD_ALIGN_PARAGRAPH.CENTER, size=16, bold=True, ls=1.4, sb=12, sa=18)
add_p('Submitted by', align=WD_ALIGN_PARAGRAPH.CENTER, size=13, italic=True, ls=1.4, sb=10, sa=10)
add_p('[STUDENT NAME]', align=WD_ALIGN_PARAGRAPH.CENTER, size=16, bold=True, ls=1.4, sb=6, sa=4)
add_p('Register No: [REGISTER NUMBER]', align=WD_ALIGN_PARAGRAPH.CENTER, size=16, bold=True, ls=1.4, sb=0, sa=22)
add_p('Under the guidance of', align=WD_ALIGN_PARAGRAPH.CENTER, size=13, italic=True, ls=1.4, sb=12, sa=8)
add_p('[INTERNAL GUIDE NAME],\nAssistant Professor in MCA', align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, ls=1.4, sb=0, sa=28)
add_p('in partial fulfillment for the award of the degree of', align=WD_ALIGN_PARAGRAPH.CENTER, size=12, ls=1.4, sb=8, sa=8)
add_p('MASTER OF COMPUTER APPLICATIONS', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.4, sb=4, sa=20)
add_p('PONDICHERRY UNIVERSITY\nDEPARTMENT OF COMPUTER APPLICATIONS\nCHRIST COLLEGE OF ENGINEERING AND TECHNOLOGY\n(AN ISO 9001: 2015 CERTIFIED INSTITUTION)\nMOOLAKULAM, PUDUCHERRY - 605 010\n[MONTH AND YEAR]',
      align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, ls=1.4, sb=10, sa=0)

doc.add_page_break()
add_p('DEPARTMENT OF COMPUTER APPLICATIONS', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.4, sb=6, sa=8)
add_p('BONAFIDE CERTIFICATE', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.4, sb=4, sa=20)

p_cert = doc.add_paragraph()
p_cert.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p_cert.paragraph_format.line_spacing = 1.6
p_cert.paragraph_format.space_after = Pt(24)
for txt, b in [
    ('Certified that this project report ', False),
    ('“TAMIL HANDWRITTEN CHARACTER RECOGNITION AND UNICODE CONVERSION SYSTEM”', True),
    (' is the bonafide record of work done by ', False),
    ('[STUDENT NAME] (Reg. No. : [REGISTER NUMBER])', True),
    (' in fulfillment of Post Graduate degree of ', False),
    ('“MASTER OF COMPUTER APPLICATIONS”', True),
    (' in Christ College of Engineering & Technology, during ', False),
    ('[ACADEMIC PERIOD]', True),
    (', who carried out the project work under my supervision.', False),
]:
    r = p_cert.add_run(txt)
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.bold = b

sig_tbl = doc.add_table(rows=2, cols=2)
sig_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
sig_data = [
    ['INTERNAL GUIDE', 'HEAD OF THE DEPARTMENT'],
    ['[INTERNAL GUIDE NAME]\nAssistant Professor,\nDepartment of Computer Applications,\nChrist College of Engineering & Technology,\nPuducherry – 605 010.',
     '[HOD / DEAN NAME]\nDean & Head,\nDepartment of Computer Applications,\nChrist College of Engineering & Technology,\nPuducherry – 605 010.'],
]
for ri, row in enumerate(sig_data):
    for ci, txt in enumerate(row):
        c = sig_tbl.rows[ri].cells[ci]
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.3
        r = p.add_run(txt)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(11.5)
        r.bold = (ri == 0)
        borders = parse_xml(f'<w:tcBorders {nsdecls("w")}><w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/></w:tcBorders>')
        c._tc.get_or_add_tcPr().append(borders)

add_p('Submitted for the University Examination held on ______________________',
      align=WD_ALIGN_PARAGRAPH.CENTER, size=12, ls=1.5, sb=42, sa=32)

ex_tbl = doc.add_table(rows=1, cols=2)
ex_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
for ci, txt in enumerate(['Internal Examiner', 'External Examiner']):
    c = ex_tbl.rows[0].cells[ci]
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(txt)
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.bold = True
    borders = parse_xml(f'<w:tcBorders {nsdecls("w")}><w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/></w:tcBorders>')
    c._tc.get_or_add_tcPr().append(borders)

doc.add_page_break()
add_p('DECLARATION', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=10, sa=18)
add_p('I, [STUDENT NAME] (Register No: [REGISTER NUMBER]), hereby declare that the mini project report entitled “TAMIL HANDWRITTEN CHARACTER RECOGNITION AND UNICODE CONVERSION SYSTEM” submitted to Christ College of Engineering & Technology, Puducherry, in partial fulfillment of the requirement for the award of the degree of Master of Computer Applications (MCA), is an original record of work carried out by me under the guidance of [INTERNAL GUIDE NAME], Department of Computer Applications. This work has not been submitted elsewhere for any degree or diploma.',
      align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, ls=1.5, sb=8, sa=36)
add_p('Place: Puducherry\nDate: [SUBMISSION DATE]', align=WD_ALIGN_PARAGRAPH.LEFT, size=12, ls=1.5, sb=18, sa=20)
add_p('Signature of the Candidate\n([STUDENT NAME])', align=WD_ALIGN_PARAGRAPH.RIGHT, size=12, bold=True, ls=1.4, sb=12, sa=0)

# ================= SECTION 1: ROMAN FRONT MATTER =================
sec1 = doc.add_section()
set_a4_margins(sec1, 0.75, 0.75, 1.0, 1.0)
add_page_number_footer(sec1, num_fmt='lowerRoman', restart=True, start_num=3)

add_p('ACKNOWLEDGEMENT', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=14)
add_p('First and foremost, I would like to thank the Almighty for showering blessings and helping me pursue and complete this project “TAMIL HANDWRITTEN CHARACTER RECOGNITION AND UNICODE CONVERSION SYSTEM” successfully.')
add_p('The successful completion of any technical endeavor would be incomplete without acknowledging the people who guided and supported it. With profound gratitude, I thank [PRINCIPAL NAME], Principal, Christ College of Engineering & Technology, for providing an encouraging academic environment.')
add_p('I am greatly indebted to [HOD / DEAN NAME], Dean & Head, Department of Computer Applications, for valuable support, encouragement, and constructive feedback throughout the mini project.')
add_p('I express my deep sense of gratitude to [INTERNAL GUIDE NAME], Assistant Professor, Department of Computer Applications, for continuous guidance, technical reviews, and encouragement during the development and verification of this system.')
add_p('It is my duty to thank my parents and family members for their constant inspiration, patience, and support, as well as my friends for their timely assistance.')

doc.add_page_break()
add_p('ABSTRACT', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=14)
add_p('The Tamil Handwritten Character Recognition and Unicode Conversion System is a local, stateless web application built with Python, Flask, PyTorch, Pillow, NumPy, and SciPy that converts scanned or photographed handwritten Tamil pages into editable, standards-compliant UTF-8 NFC Tamil Unicode text and downloadable TXT, DOCX, and PDF documents.')
add_p('Handwritten Tamil digitization is challenging due to 247-plus compound syllable combinations formed from base consonants, dependent vowel signs (including pre-base visual markers), pulli (virama) marks, ruled notebook lines, and varying word gaps. Rather than relying on isolated character classification or external cloud APIs, the system implements an automated end-to-end full-page pipeline: memory-safe libjpeg DCT downsampling and LANCZOS resizing for 600 DPI scans, Otsu binarization, horizontal ruling-line and border-artifact filtering, projection-based line and adaptive word segmentation, and word-level recognition using the locked TamilCRNN M1 architecture (4-stage CNN, Linear(512, 256), 2-layer Bidirectional LSTM, and 73-class greedy CTC decoder with 4,350,153 trainable parameters).')
add_p('Stage A geometric punctuation analysis, evidence-gated word refusion, geminate virama repair, Stage B contextual Tamil punctuation restoration, and NFC normalization produce clean text inside an interactive browser editor rendered with bundled NotoSansTamil-Regular.ttf. Fresh verification on Windows 11 Pro (Python 3.11.7, torch 2.14.0+cpu) achieved 181 passed and 2 skipped tests out of 183 collected (0 failures), demonstrated full-page OCR on a 4960x7014 600 DPI sample (15 lines, 71 words, 560 characters) with interactive Tamil editing and verified TXT, DOCX, and PDF exports.')

doc.add_page_break()
add_p('TABLE OF CONTENTS', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=12)
toc_rows = [
    ['—', 'ACKNOWLEDGEMENT', 'iii'],
    ['—', 'ABSTRACT', 'iv'],
    ['—', 'LIST OF TABLES', 'vi'],
    ['—', 'LIST OF FIGURES', 'vii'],
    ['CHAPTER - 1', 'INTRODUCTION (1.1 About the Project, 1.2 Plan of the Report)', 'Ch. 1'],
    ['CHAPTER - 2', 'PROBLEM DEFINITION AND FEASIBILITY ANALYSIS', 'Ch. 2'],
    ['CHAPTER - 3', 'PROBLEM ANALYSIS', 'Ch. 3'],
    ['CHAPTER - 4', 'SYSTEM REQUIREMENTS AND SPECIFICATION', 'Ch. 4'],
    ['CHAPTER - 5', 'SYSTEM DESIGN', 'Ch. 5'],
    ['CHAPTER - 6', 'IMPLEMENTATION', 'Ch. 6'],
    ['CHAPTER - 7', 'TESTING', 'Ch. 7'],
    ['CHAPTER - 8', 'CONCLUSION AND FUTURE ENHANCEMENTS', 'Ch. 8'],
    ['—', 'BIBLIOGRAPHY', 'Back'],
    ['—', 'APPENDIX - A: SOFTWARE SPECIFICATION', 'App. A'],
    ['—', 'APPENDIX - B: SOURCE CODE LISTINGS', 'App. B'],
    ['—', 'APPENDIX - C: APPLICATION SCREENSHOTS', 'App. C'],
]
add_table(['CHAPTER NO', 'TITLE', 'SECTION / REF'], toc_rows, col_widths=[1.4, 4.3, 1.0])

doc.add_page_break()
add_p('LIST OF TABLES', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=12)
lot_rows = [
    ['Table 1.1', 'Report Organization Plan', 'Chapter 1'],
    ['Table 2.1', 'Comparison of Existing Approaches vs. Proposed System', 'Chapter 2'],
    ['Table 3.1', 'Project Codebase Size Breakdown (Observed Source Files)', 'Chapter 3'],
    ['Table 4.1', 'Verified Windows Hardware and Software Specification', 'Chapter 4'],
    ['Table 5.1', 'Flask REST API Route Specifications', 'Chapter 5'],
    ['Table 5.2', 'Frozen Production Model and Vocabulary Integrity Hashes', 'Chapter 5'],
    ['Table 6.1', 'Module Responsibilities Across app/ and src/', 'Chapter 6'],
    ['Table 7.1', 'Windows Automated Pytest Execution Summary (183 Collected)', 'Chapter 7'],
    ['Table 7.2', 'Windows Error-Handling and Format Validation Results', 'Chapter 7'],
    ['Table 7.3', 'Windows Export Verification Summary (TXT, DOCX, PDF)', 'Chapter 7'],
    ['Table 7.4', 'Windows Performance and Memory Profile (Stage 2 Measured)', 'Chapter 7'],
]
add_table(['TABLE NO.', 'NAME', 'LOCATION'], lot_rows, col_widths=[1.2, 4.3, 1.2])

add_p('LIST OF FIGURES', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=14, sa=12)
lof_rows = [
    ['Figure 5.1', 'System Architecture — Tamil Handwritten OCR & Unicode Conversion', 'Chapter 5'],
    ['Figure 5.2', 'Application Workflow — End-to-End User & System Flow', 'Chapter 5'],
    ['Figure 5.3', 'OCR Processing Pipeline & Image Preprocessing Flow', 'Chapter 5'],
    ['Figure 5.4', 'TamilCRNN M1 Neural Network Architecture', 'Chapter 5'],
    ['Figure 5.5', 'Data Flow Diagram (Level 1)', 'Chapter 5'],
    ['Figure 5.6', 'UML Use Case Diagram', 'Chapter 5'],
    ['Figure C.1–C.8', 'Windows Web UI, Error Handling, OCR, Editing & Export Screenshots', 'Appendix C'],
]
add_table(['FIGURE NO.', 'NAME', 'LOCATION'], lof_rows, col_widths=[1.3, 4.2, 1.2])

# ================= SECTION 2: MAIN CONTENT =================
sec2 = doc.add_section()
set_a4_margins(sec2, 1.0, 1.0, 1.0, 1.0)
add_page_number_footer(sec2, num_fmt='decimal', restart=True, start_num=1)

add_p('CHAPTER - 1', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=6)
add_p('INTRODUCTION', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=14)
add_sec_heading('1.1 ABOUT THE PROJECT')
add_p('The Tamil Handwritten Character Recognition and Unicode Conversion System is a deep learning and computer vision web application designed to transcribe handwritten Tamil pages into editable, standards-compliant Tamil Unicode (UTF-8, NFC normalized) text. Built for local execution on a Windows laptop using Python, Flask, PyTorch CPU, Pillow, NumPy, and SciPy, the application processes full-page handwritten images (PNG, JPG, JPEG, BMP) without requiring cloud connectivity, external OCR APIs, user accounts, or a database server.')
add_p('Unlike isolated single-character prototypes, the system implements a complete document pipeline: memory-bounded decoding for 600 DPI scanned pages via libjpeg DCT downsampling, Otsu adaptive thresholding, horizontal ruling-line and border-artifact suppression, projection-based line and adaptive word segmentation, word-level inference using the locked 73-class TamilCRNN M1 model, Stage A and Stage B Tamil punctuation handling, and an interactive browser text editor backed by bundled NotoSansTamil-Regular.ttf. Users can review and edit recognized text before exporting formatted TXT, A4 DOCX, and A4 vector PDF documents.')

add_sec_heading('1.2 PLAN OF THE REPORT')
add_p('This mini project report follows the academic structure prescribed for the MCA curriculum, documenting problem formulation, feasibility, requirements, system design, implementation details, Windows verification evidence, and conclusions.')
add_sec_heading('1.2.1 Report Chart')
add_table(['Chapter', 'Focus Area'], [
    ['Chapter 1', 'Introduction, project overview, and report plan'],
    ['Chapter 2', 'Problem definition, existing vs. proposed system, feasibility analysis'],
    ['Chapter 3', 'Problem analysis, purpose, scope, resources, complexity, scheduling'],
    ['Chapter 4', 'System requirements: Windows hardware, software, performance, validation'],
    ['Chapter 5', 'System design: stateless architecture, API spec, asset lock, 6 diagrams'],
    ['Chapter 6', 'Implementation: image prep, segmentation, CRNN, Unicode, exports, security'],
    ['Chapter 7', 'Testing on Windows 11 Pro: 183-test pytest run, OCR demo, exports, timings'],
    ['Chapter 8', 'Conclusion, known limitations, and future enhancements'],
], col_widths=[1.5, 4.7], caption='Table 1.1: Report Organization Plan')

add_chapter(2, 'PROBLEM DEFINITION AND FEASIBILITY ANALYSIS')
add_sec_heading('2.1 INTRODUCTION')
add_p('Digitizing handwritten Tamil notebooks, letters, and records remains a manual and time-consuming task because Tamil script combines 12 vowels, 18 consonants, 216 compound uyirmei syllables, aytham, and Grantha characters using attached vowel signs and pulli marks. Pre-base vowel signs (ெ, ே, ை) and split two-part vowel signs (ொ, ோ, ௌ) create complex visual layouts that traditional optical scanners misinterpret.')

add_sec_heading('2.2 EXISTING SYSTEM')
add_p('In manual workflows, users transcribe handwritten Tamil sheets by re-typing text line by line using phonetic or Tamil99 keyboards and formatting documents manually in word processors. Earlier baseline automated experiments in this codebase relied on isolated character classification (legacy 156-class uTHCDNet, now retired and removed from the M1-only distribution), which lacked full-page line/word segmentation and could not directly export structured Unicode documents.')
add_sec_heading('2.2.1 Disadvantages of Existing System')
add_bullets([
    'High manual transcription effort and typing errors on long handwritten pages.',
    'Legacy isolated-character classifiers cannot process full-page photographs or variable word spacing.',
    'Lack of integrated pre-flight resolution checks, Tamil Unicode NFC repair, and punctuation restoration.',
    'Absence of unified TXT, A4 DOCX, and Tamil-font-embedded PDF export in a local offline tool.',
])

add_sec_heading('2.3 PROPOSED SYSTEM')
add_p('The proposed system provides an end-to-end local Flask web application powered by TamilCRNN M1 (4-stage CNN + 2-layer BiLSTM + CTC) paired with zero-OpenCV PageSegmenter layout analysis. A user uploads a handwritten page image, receives an automatic pre-flight quality check, triggers full-page OCR, edits the recognized Tamil Unicode output directly in the browser, and downloads TXT, DOCX, or PDF outputs.')
add_sec_heading('2.3.1 Advantages of Proposed System')
add_bullets([
    'Processes full-page 600 DPI handwritten documents locally on Windows CPU without cloud dependencies.',
    'Memory-safe libjpeg Image.draft() DCT downsampling prevents out-of-memory crashes on 4 GB RAM laptops.',
    'Handles ruled notebook paper, border shadows, combining-mark attachment, geminate virama repair, and NFC normalization.',
    'Provides human-in-the-loop editing and consistent A4 DOCX (Nirmala UI) and vector PDF (NotoSansTamil-Regular.ttf) exports.',
])
add_table(['Aspect', 'Existing Manual / Legacy Baseline', 'Proposed TamilCRNN M1 Web System'], [
    ['Input Unit', 'Manual typing or single cropped glyph', 'Full-page PNG/JPG/JPEG/BMP up to 10 MB'],
    ['Segmentation', 'None / manual cropping', 'Otsu + rule suppression + line/word projection'],
    ['Model', 'Retired 156-class CNN (removed)', 'Locked 73-class TamilCRNN M1 (4.35M params)'],
    ['Unicode & Punctuation', 'Manual formatting', 'NFC normalization, virama repair, Stage A+B punctuation'],
    ['Exports', 'None', 'UTF-8 TXT, A4 DOCX, A4 Vector PDF'],
], col_widths=[1.4, 2.3, 2.5], caption='Table 2.1: Comparison of Existing Approaches vs. Proposed System')

add_sec_heading('2.4 FEASIBILITY ANALYSIS')
add_sec_heading('2.4.1 Economical Feasibility')
add_p('The system uses 100% open-source libraries (Python, Flask, PyTorch CPU, Pillow, NumPy, SciPy, Matplotlib, python-docx) and pre-trained local weights, incurring zero software licensing or cloud inference costs.')
add_sec_heading('2.4.2 Technical Feasibility')
add_p('Verified directly on a standard Windows 11 Pro laptop (Intel Pentium Gold G6400 @ 4.00 GHz, 3.83 GB RAM) using Python 3.11.7 and PyTorch 2.14.0+cpu. Full-page 600 DPI OCR runs in 6.1–9.3 seconds with ~291–350 MB working-set memory.')
add_sec_heading('2.4.3 Social Feasibility')
add_p('Designed with a clean, single-page two-panel light interface and large Noto Sans Tamil typography so students, researchers, and administrative users can digitize and edit Tamil documents effortlessly.')

add_chapter(3, 'PROBLEM ANALYSIS')
add_sec_heading('3.1 PURPOSE')
add_p('The purpose of the project is to bridge the gap between physical handwritten Tamil documents and editable digital Unicode files on standard personal computers without relying on external internet services.')
add_sec_heading('3.2 SCOPE')
add_p('The system supports single-page raster images (.png, .jpg, .jpeg, .bmp up to 10 MB), pre-flight resolution checks, full-page Tamil OCR via TamilCRNN M1, interactive browser editing, clipboard copy, and TXT/DOCX/PDF export. It intentionally excludes user authentication, databases, cloud deployment, and online model retraining.')
add_sec_heading('3.3 RESOURCES')
add_sec_heading('3.3.1 Human Resources')
add_p('Developed and verified as an MCA mini project under faculty supervision, combining deep learning inference integration, computer vision segmentation, web UI engineering, and Windows QA testing.')
add_sec_heading('3.3.2 Reusable Software Resources')
add_p('Core runtime leverages PyTorch, NumPy, SciPy, Pillow, Flask, python-docx, Matplotlib, FontTools, and bundled NotoSansTamil-Regular.ttf.')
add_sec_heading('3.3.3 Environmental Resources')
add_p('Target demonstration runs locally on Windows 11 Pro (Python 3.11.7, Git 2.52.0, Chrome/Edge browser) using frozen checkpoints tracked via Git LFS.')
add_sec_heading('3.4 PROJECT COMPLEXITY')
add_p('Key technical complexity arises from: (a) projecting tightly spaced handwritten lines without clipping Tamil ascenders/descenders, (b) suppressing ruled lines without erasing horizontal Tamil strokes, (c) handling 600 DPI 35 MP images inside tight RAM budgets, and (d) embedding Tamil OpenType glyphs cleanly in PDF exports.')
add_sec_heading('3.5 PROJECT SIZE')
add_table(['Module / Area', 'Representative Files', 'Role'], [
    ['Web Backend & Export (app/)', 'main.py (934 L), unicode_converter.py (556 L)', 'Flask routes, image prep, TXT/DOCX/PDF'],
    ['Web Frontend (app/templates, static)', 'index.html (124 L), app.js (518 L), style.css', 'Two-panel UI, editor, export actions'],
    ['OCR & Model (src/)', 'crnn.py (83 L), page_segmentation.py (896 L), punctuation.py (508 L), full_page_ocr.py (903 L), ctc_decoder.py (210 L), vocab.py (187 L)', 'Segmentation, CRNN, CTC, Unicode'],
    ['Automated Tests (tests/)', '20 test_*.py modules (183 test items)', 'Unit, API, security, export & E2E checks'],
], col_widths=[1.8, 2.5, 1.9], caption='Table 3.1: Project Codebase Size Breakdown (Observed Source Files)')

add_sec_heading('3.6 PROJECT ESTIMATION & 3.7 PROJECT SCHEDULING')
add_p('The project progressed through model/pipeline locking, security and export hardening, Windows environment verification, documentation, and presentation preparation. Stage 2 Windows execution, regression testing, and performance profiling were completed and verified prior to final report compilation.')

add_chapter(4, 'SYSTEM REQUIREMENTS AND SPECIFICATION')
add_sec_heading('4.1 INTRODUCTION')
add_p('This chapter specifies the verified hardware, software, performance, behavioral, and validation requirements observed on the Windows 11 Pro test environment.')
add_sec_heading('4.1.1 Purpose & 4.1.2 Scope')
add_p('Defines the baseline resources needed to run Python Flask OCR inference locally and verify outputs across browser and document viewers.')
add_sec_heading('4.2 HARDWARE REQUIREMENT & 4.3 SOFTWARE REQUIREMENT')
add_table(['Category', 'Verified Windows Specification'], [
    ['Operating System', 'Microsoft Windows 11 Pro (Version 10.0.26200, 64-bit)'],
    ['Processor', 'Intel(R) Pentium(R) Gold G6400 CPU @ 4.00 GHz (2 Cores, 4 Logical Processors)'],
    ['RAM', '4 GB minimum (3.83 GB / 4,020,656 KB tested; 8 GB recommended)'],
    ['Disk Space', '~2 GB free for Python packages, PyTorch CPU, and 33.2 MB Git LFS checkpoints'],
    ['Python Runtime', 'Python 3.11.7 (64-bit AMD64)'],
    ['Core Libraries', 'torch 2.14.0+cpu, Flask 3.1.0, Pillow 12.1.1, numpy 2.4.6, scipy 1.17.1, matplotlib 3.11.2, fonttools 4.65.0, python-docx 1.2.0'],
    ['Testing Libraries', 'pytest 9.2.0, pypdfium2 5.6.0, pdfplumber 0.11.9, sympy 1.14.0'],
    ['Web Browser', 'Google Chrome or Microsoft Edge'],
], col_widths=[2.0, 4.2], caption='Table 4.1: Verified Windows Hardware and Software Specification')

add_sec_heading('4.4 PERFORMANCE REQUIREMENT')
add_p('On the 4 GB RAM Windows laptop (TORCH_NUM_THREADS=1), cold module import completes in ~29.71s, model weight loading in 0.72s, and warm 600 DPI full-page OCR inference in 6.1–7.6s per page with peak working set memory of 350.23 MB.')
add_sec_heading('4.5 BEHAVIORAL REQUIREMENT')
add_p('The interface must disable Recognize Text when no valid image is attached, warn users on low-resolution scans (< 30 px median line height), preserve user edits in #tamil-editor, and reject empty exports or invalid file types gracefully.')
add_sec_heading('4.6 VALIDATION CRITERIA')
add_p('Accepted images must be PNG, JPG, JPEG, or BMP <= 10 MB and <= 12,000 px max raw edge (<= 100 MP JPEG raw / <= 25 MP decoded). All recognized text must be UTF-8 NFC normalized.')
add_sec_heading('4.7 OTHER REQUIREMENTS (RELIABILITY, MAINTAINABILITY, USABILITY)')
add_p('Thread locks (_ocr_init_lock, _ocr_processing_lock, _pdf_export_lock) protect concurrent requests; baseline security headers (X-Content-Type-Options, X-Frame-Options, Referrer-Policy, no-store Cache-Control) harden responses; modular separation across app/ and src/ enables clean maintenance.')

add_chapter(5, 'SYSTEM DESIGN')
add_sec_heading('5.1 INTRODUCTION & 5.2 BASIC DESIGN APPROACH')
add_p('The system follows a modular, stateless client-server architecture separating web presentation (app/templates, app/static), HTTP request orchestration and export generation (app/main.py, app/unicode_converter.py), and computer vision + neural OCR logic (src/ocr, src/models, src/inference, src/data).')
add_sec_heading('5.3 DESIGN CONCEPT (MODULARITY, COUPLING, COHESION)')
add_p('High cohesion is achieved by isolating page segmentation (PageSegmenter), neural architecture (TamilCRNN), CTC decoding (ctc_greedy_decode), punctuation restoration (punctuation.py), and document exporters (unicode_converter.py) into single-responsibility modules with loose interface coupling.')
add_sec_heading('5.4 USER INTERFACE DESIGN')
add_p('index.html presents a responsive two-panel layout: an Upload Image panel (dropzone, preview, Replace Image / Remove buttons, pre-flight alert, Recognize Text button, status/error banners) and a Recognized Text panel (line/word/char stat pills, editable Tamil textarea, Copy Text, Download TXT, Export DOCX, and Export PDF buttons).')
add_sec_heading('5.5 DATA ARCHITECTURE & IN-MEMORY PIPELINE DESIGN (NO DATABASE)')
add_p('By intentional design, the application uses no relational or NoSQL database, no user authentication tables, and no persistent server-side upload directory writes during OCR. Uploaded bytes, PIL images, word tensors, and generated TXT/DOCX/PDF files exist strictly in transient in-memory BytesIO buffers. Read-only disk assets consist solely of the frozen model checkpoints and vocabulary JSON.')

add_table(['Route', 'Method', 'Purpose'], [
    ['/', 'GET', 'Serve interactive Jinja2 web interface'],
    ['/health', 'GET', 'Lightweight liveness probe (200 {"status": "ok"})'],
    ['/api/health', 'GET', 'Model readiness check (200 healthy / 503 unavailable)'],
    ['/api/ocr/preflight', 'POST', 'Estimate median line height and scan quality without CRNN inference'],
    ['/api/ocr/document', 'POST', 'Execute full-page OCR and return Tamil Unicode JSON'],
    ['/api/ocr/test_sample', 'GET', 'Diagnostic endpoint (404 DIAGNOSTIC_DISABLED by default)'],
    ['/api/export/txt', 'POST', 'Download UTF-8 NFC plain text (.txt)'],
    ['/api/export/docx', 'POST', 'Download A4 Word document (.docx) with Nirmala UI'],
    ['/api/export/pdf', 'POST', 'Download A4 vector PDF (.pdf) with NotoSansTamil-Regular.ttf'],
    ['/api/predict', 'POST', 'Retired legacy endpoint (400 invalid input / 503 LEGACY_MODEL_REMOVED)'],
], col_widths=[1.8, 0.8, 3.6], caption='Table 5.1: Flask REST API Route Specifications')

add_table(['Asset Path', 'Size (Bytes)', 'Verified SHA-256'], [
    ['checkpoints/crnn/best_model_finetuned_inference_only.pt', '17,425,083', '04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392'],
    ['checkpoints/crnn/best_model.pt', '17,421,557', 'cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb'],
    ['reports/tamil_ctc_char_vocab.json', '2,427', '421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7'],
    ['checkpoints/crnn/tamil_ctc_char_vocab.json', '2,427', '421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7'],
], col_widths=[2.4, 1.0, 2.8], caption='Table 5.2: Frozen Production Model and Vocabulary Integrity Hashes')

add_sec_heading('5.6 SYSTEM DIAGRAMS')
add_figure(os.path.join(DIAG_DIR, '01_system_architecture.png'), 'Figure 5.1: System Architecture — Tamil Handwritten OCR & Unicode Conversion', 6.1)
add_figure(os.path.join(DIAG_DIR, '02_application_workflow.png'), 'Figure 5.2: Application Workflow — End-to-End User & System Flow', 6.1)
add_figure(os.path.join(DIAG_DIR, '03_ocr_processing_pipeline.png'), 'Figure 5.3: OCR Processing Pipeline & Image Preprocessing Flow', 6.1)
add_figure(os.path.join(DIAG_DIR, '04_tamil_crnn_architecture.png'), 'Figure 5.4: TamilCRNN M1 Neural Network Architecture', 6.1)
add_figure(os.path.join(DIAG_DIR, '05_data_flow_diagram.png'), 'Figure 5.5: Data Flow Diagram (Level 1)', 6.1)
add_figure(os.path.join(DIAG_DIR, '06_use_case_diagram.png'), 'Figure 5.6: UML Use Case Diagram', 6.0)

add_chapter(6, 'IMPLEMENTATION')
add_sec_heading('6.1 INTRODUCTION')
add_p('The implementation bridges classical computer vision segmentation, PyTorch sequence modeling, Unicode orthography repair, and desktop/browser document generation in pure Python and JavaScript.')
add_sec_heading('6.2 IMPLEMENTATION DETAILS')
add_sec_heading('6.2.1 Input Design & High-Resolution 600 DPI Decoding')
add_p('app/main.py validates uploads up to 10 MB, checks raster formats (PNG, JPEG, BMP) and pixel budgets before full decompression, uses Pillow Image.draft() DCT downsampling (1/2 for 4960x7014 scans -> 2480x3507), normalizes EXIF orientation, composites transparent layers onto white, and resizes to max_dim=2200 using LANCZOS.')
add_sec_heading('6.2.2 Output Design & Document Exports')
add_p('PageSegmenter binarizes pages using Otsu thresholding, suppresses horizontal ruling lines, splits lines via smoothed horizontal projection with bounded non-overlapping crop bounds, segments words via vertical gap thresholding, and detects paragraph breaks. TamilCRNN M1 predicts 73-class CTC logits per word crop (H=64, W in [16, 512]). Stage A geometric punctuation, evidence-gated word refusion, geminate virama repair, Stage B contextual punctuation restoration, and NFC normalization assemble original_text and enhanced_text. Exporters in app/unicode_converter.py generate UTF-8 TXT, A4 DOCX (Nirmala UI + OpenXML w:cs), and A4 vector PDF (NotoSansTamil-Regular.ttf with Matplotlib StyleFlags compatibility guard and ToUnicode CMap patching).')
add_sec_heading('6.2.3 Exception Handling & 6.2.4 Security')
add_p('Flask error handlers return structured JSON for 400, 404, 405, 413, 415, and 500 conditions while sanitizing internal filesystem paths via _sanitize_public_error(). Baseline security headers (X-Content-Type-Options: nosniff, X-Frame-Options: SAMEORIGIN, Referrer-Policy: same-origin, Cache-Control: no-store) are applied on dynamic routes, XML control characters are stripped prior to export, and diagnostic routes remain disabled by default.')

add_table(['Module', 'Key Classes / Functions'], [
    ['app/main.py', '_decode_and_prepare_image_with_meta, get_full_page_ocr_engine, ocr_preflight, ocr_document, export_*_route'],
    ['app/unicode_converter.py', 'sanitize_export_text, export_to_txt, export_to_docx, export_to_pdf, _pdf_style_flags_compat'],
    ['src/models/crnn.py', 'TamilCRNN (4-stage CNN + Linear(512, 256) + 2-layer BiLSTM + Linear(512, 73))'],
    ['src/ocr/page_segmentation.py', 'otsu_threshold, binarize_image, filter_horizontal_rules, PageSegmenter'],
    ['src/ocr/punctuation.py', 'analyze_word_crop_punctuation (Stage A), restore_tamil_punctuation (Stage B)'],
    ['src/ocr/full_page_ocr.py', 'TamilFullPageOCR, refuse_adjacent_word_segments, validate_tamil_unicode_sequence'],
    ['src/inference/ctc_decoder.py', 'ctc_greedy_decode, compute_ctc_word_confidence, compute_cer, compute_wer'],
    ['src/data/vocab.py', 'TamilCTCCharacterVocabulary, repair_geminate_virama, TAMIL_COMBINING_MARKS'],
], col_widths=[2.1, 4.1], caption='Table 6.1: Module Responsibilities Across app/ and src/')

add_chapter(7, 'TESTING')
add_sec_heading('7.1 INTRODUCTION')
add_p('All verification was performed exclusively on Windows 11 Pro (Python 3.11.7, torch 2.14.0+cpu, pytest 9.2.0) against repository commit 2723993750d9d7a298d55abf89c1c31c570b3af3.')
add_sec_heading('7.2 TEST PLAN & ACTUAL WINDOWS EXECUTION RESULTS')
add_sec_heading('7.2.1 Automated Unit & Integration Suite (pytest)')
add_table(['Metric', 'Actual Windows Result'], [
    ['Command', 'python -m pytest -v tests -ra --tb=short'],
    ['Tests Collected', '183 (across 20 test_*.py modules)'],
    ['Passed', '181'],
    ['Failed', '0'],
    ['Skipped', '2 (test_bounded_padding.py:116 missing hand-written.png; test_crnn_dataset.py:170 slow 5.1 GB zip test disabled)'],
    ['Errors', '0'],
    ['Duration / Exit Code', '141.00s pytest (164.136s wall time) / Exit Code 0'],
], col_widths=[2.2, 4.0], caption='Table 7.1: Windows Automated Pytest Execution Summary (183 Collected)')

add_sec_heading('7.2.2 Browser Workflow, OCR Demonstration & Error Handling')
add_p('The live Flask server (python app/main.py) served http://127.0.0.1:8000. Uploading authorized 600 DPI full-page sample_1.jpg (4960x7014 -> 1556x2200) yielded 15 lines, 71 words, and 560 UTF-8 NFC Tamil characters in 10.50s server time. Appending “திருத்தப்பட்ட தமிழ் உரை: தமிழ் வாழ்க.” in the browser editor updated counters to 16 lines, 76 words, and 598 characters. Note: Browser JavaScript console log inspection remained NOT TESTED because the browser subagent terminated with HTTP 429 RESOURCE_EXHAUSTED on its final summary turn; server logs showed a standard 404 on /favicon.ico.')

add_table(['Test Case', 'HTTP / UI Result', 'Status'], [
    ['GET /health & GET /api/health', '200 OK; TamilCRNN, 73 classes, engine loaded', 'PASS'],
    ['PNG & BMP image upload', '200 OK on both formats', 'PASS'],
    ['Invalid .txt upload (UI + API)', 'UI error alert; API 400 Unsupported file format', 'PASS'],
    ['Corrupt .jpg upload (UI + API)', '400 Corrupted or unreadable image file (exposes BytesIO repr)', 'PASS'],
    ['Missing image / empty export', '400 Missing image / No text provided for export', 'PASS'],
    ['Retired /api/predict', '400 invalid base64; 503 LEGACY_MODEL_REMOVED on valid PNG', 'PASS'],
], col_widths=[2.2, 3.0, 1.0], caption='Table 7.2: Windows Error-Handling and Format Validation Results')

add_sec_heading('7.2.3 Export Verification (TXT, DOCX, PDF)')
add_table(['Format', 'Size (Bytes)', 'Observed Verification Result', 'Status'], [
    ['TXT', '1,608', 'UTF-8 NFC valid; all 16 lines including edited Tamil line preserved', 'PASS'],
    ['DOCX', '37,493', 'Valid OpenXML; 18 paragraphs; last paragraph matches edited Tamil line', 'PASS'],
    ['PDF', '64,243', '1 A4 page; pypdfium2 render confirms crisp NotoSansTamil rendering of edited line (pdfplumber extracts visual-order pre-base vowel ை)', 'PASS (Visual)'],
], col_widths=[0.9, 1.0, 3.3, 1.0], caption='Table 7.3: Windows Export Verification Summary (TXT, DOCX, PDF)')

add_sec_heading('7.2.4 Windows Performance & Memory Measurements')
add_table(['Measurement', 'Min / Start', 'Max / Peak', 'Average / Final'], [
    ['Cold import app.main', '—', '—', '29.7052s'],
    ['TamilFullPageOCR weight load', '—', '—', '0.7196s'],
    ['sample_1.jpg decode + prep (3 runs)', '0.2151s', '0.2496s', '0.2269s'],
    ['sample_1.jpg segmentation (3 runs)', '0.1105s', '2.9191s', '1.0474s'],
    ['sample_1.jpg CRNN inference/post (3 runs)', '5.8063s', '6.1207s', '5.9320s'],
    ['sample_1.jpg total request (3 runs)', '6.1328s', '9.2903s', '7.2072s'],
    ['sample_2 / sample_3 / sample_4 (1 run each)', '6.1045s', '7.5942s', '6.1078s (sample_3)'],
    ['Working Set RSS (start -> after OCR)', '13.57 MB', '350.23 MB (peak)', '291.49 MB (after OCR)'],
], col_widths=[2.5, 1.2, 1.2, 1.3], caption='Table 7.4: Windows Performance and Memory Profile (Stage 2 Measured)')

add_chapter(8, 'CONCLUSION AND FUTURE ENHANCEMENTS')
add_sec_heading('8.1 CONCLUSION')
add_p('The Tamil Handwritten Character Recognition and Unicode Conversion System successfully delivers a self-contained local Windows web application for converting handwritten Tamil pages into editable UTF-8 NFC Unicode text and formatted TXT, DOCX, and PDF documents. Fresh Windows 11 Pro verification confirmed 181/183 automated tests passing (2 skipped, 0 failures), working full-page OCR across all four 600 DPI samples, live Tamil text editing, verified multi-format exports, and bounded CPU memory usage within ~350 MB peak working set.')
add_sec_heading('8.2 FUTURE ENHANCEMENT')
add_bullets([
    'Beam search CTC decoding paired with a Tamil lexicon / statistical language model to reduce visually ambiguous character substitutions.',
    'Automatic geometric skew detection and deskewing for angled smartphone photographs.',
    'Logical Unicode text-layer alignment in exported PDFs for copy-paste extractors handling pre-base vowel signs.',
    'Multi-page batch processing and minor UX cleanup (custom favicon.ico and sanitized corrupt-image error text).',
])

doc.add_page_break()
add_p('BIBLIOGRAPHY', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=12)
bib_items = [
    '1. Graves, A., Fernández, S., Gomez, F., & Schmidhuber, J. (2006). Connectionist Temporal Classification: Labelling Unsegmented Sequence Data with Recurrent Neural Networks. ICML.',
    '2. Shi, B., Bai, X., & Yao, C. (2017). An End-to-End Trainable Neural Network for Image-Based Sequence Recognition and Its Application to Scene Text Recognition. IEEE TPAMI, 39(11).',
    '3. Otsu, N. (1979). A Threshold Selection Method from Gray-Level Histograms. IEEE Transactions on Systems, Man, and Cybernetics, 9(1), 62–66.',
    '4. Thillaiarasu, N., et al. uTHCD: A New Benchmarking for Tamil Handwritten OCR. Reference paper archived in research/.',
    '5. PyTorch Documentation: https://pytorch.org/docs/stable/index.html',
    '6. Flask Web Framework Documentation: https://flask.palletsprojects.com/',
    '7. Pillow (PIL Fork) Documentation: https://pillow.readthedocs.io/',
    '8. Unicode Standard — Tamil Block (U+0B80–U+0BFF): https://www.unicode.org/charts/PDF/U0B80.pdf',
]
for b in bib_items:
    add_p(b, align=WD_ALIGN_PARAGRAPH.LEFT, size=11.5, ls=1.4, sa=6)

doc.add_page_break()
add_p('APPENDIX - A', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=6)
add_p('SOFTWARE SPECIFICATION', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=14)
add_p('Python 3.11.7 provides the runtime; Flask 3.1.0 exposes the REST and HTML endpoints; PyTorch 2.14.0+cpu executes TamilCRNN M1 CPU inference; Pillow 12.1.1, NumPy 2.4.6, and SciPy 1.17.1 handle DCT decoding and page segmentation; python-docx 1.2.0, Matplotlib 3.11.2, and FontTools 4.65.0 generate DOCX and vector PDF exports with NotoSansTamil-Regular.ttf; pytest 9.2.0, pypdfium2 5.6.0, and pdfplumber 0.11.9 support automated verification.')

doc.add_page_break()
add_p('APPENDIX - B', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=6)
add_p('SOURCE CODE LISTINGS (KEY EXCERPTS)', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=12)

with open(os.path.join(REPO_DIR, 'src', 'models', 'crnn.py'), 'r', encoding='utf-8') as f:
    crnn_code = f.read()
add_code_block('Listing B.1: src/models/crnn.py (TamilCRNN M1 Architecture)', crnn_code.strip())

with open(os.path.join(REPO_DIR, 'src', 'inference', 'ctc_decoder.py'), 'r', encoding='utf-8') as f:
    ctc_lines = ''.join(f.readlines()[97:136])
add_code_block('Listing B.2: src/inference/ctc_decoder.py (ctc_greedy_decode)', ctc_lines.strip())

with open(os.path.join(REPO_DIR, 'app', 'main.py'), 'r', encoding='utf-8') as f:
    main_lines = ''.join(f.readlines()[726:798])
add_code_block('Listing B.3: app/main.py (/api/ocr/document handler)', main_lines.strip())

doc.add_page_break()
add_p('APPENDIX - C', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=6)
add_p('APPLICATION SCREENSHOTS (WINDOWS 11 PRO)', align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, ls=1.5, sb=0, sa=12)

shots = [
    ('01_windows_home_initial.png', 'Figure C.1: Initial Web Application Interface (http://127.0.0.1:8000)', 5.6),
    ('02_windows_invalid_file_error.png', 'Figure C.2: Client Validation Error on Invalid .txt Upload', 3.4),
    ('03_windows_corrupt_image_error.png', 'Figure C.3: Backend HTTP 400 Error on Corrupted JPEG Upload', 3.4),
    ('04_windows_sample1_uploaded_preflight.png', 'Figure C.4: Authorized sample_1.jpg Preview & Pre-Flight Optimization', 3.4),
    ('05_windows_sample1_ocr_output.png', 'Figure C.5: Recognized Tamil Unicode Output (15 lines, 71 words, 560 chars)', 3.4),
    ('06_windows_edited_tamil_output.png', 'Figure C.6: Interactive Editing (Appended தமிழ் வாழ்க., 16 lines, 76 words, 598 chars)', 3.4),
    ('07_windows_pdf_exported.png', 'Figure C.7: Export Status Confirmation After PDF Download', 3.4),
    ('08_windows_exported_pdf_page_1.png', 'Figure C.8: Rendered Page 1 of Exported A4 Vector PDF (NotoSansTamil)', 4.5),
]
for fname, cap, w in shots:
    add_figure(os.path.join(SHOT_DIR, fname), cap, width_in=w)

doc.save(OUT_DOCX)
print('Saved MCA Project Report DOCX to:', OUT_DOCX, 'bytes:', os.path.getsize(OUT_DOCX))
