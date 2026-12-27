import os, zipfile, hashlib, xml.etree.ElementTree as ET
import pypdfium2 as pdfium
import pdfplumber
import win32com.client

PRES_DIR = r"D:\Tamil-Handwritten-OCR-Workspace\antigravity_files\presentations"
main_src = os.path.join(PRES_DIR, "Tamil_Handwritten_OCR_MCA_Presentation_Final.pptx")
college_ref = os.path.join(PRES_DIR, "Tamil_Handwritten_OCR_MCA_Presentation_College_Format_Final.pptx")
out_pptx = os.path.join(PRES_DIR, "Tamil_Handwritten_OCR_MCA_Presentation_Final_Redesigned.pptx")
out_pdf = os.path.join(PRES_DIR, "Tamil_Handwritten_OCR_MCA_Presentation_Final_Redesigned.pdf")
prev_dir = os.path.join(PRES_DIR, "slide_previews")
pdf_check_dir = r"C:\Users\VS\.gemini\antigravity\brain\352310f3-6db2-4e02-b9c8-c4e2ed88435a\scratch\pdf_check_ivory_29"
os.makedirs(pdf_check_dir, exist_ok=True)

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}

# 1. PowerPoint COM reopen
app = win32com.client.Dispatch("PowerPoint.Application")
try:
    pres = app.Presentations.Open(out_pptx, ReadOnly=True, Untitled=False, WithWindow=False)
    print("PowerPoint COM reopen OK | Slides:", pres.Slides.Count, "| WxH:", pres.PageSetup.SlideWidth, "x", pres.PageSetup.SlideHeight)
    pres.Close()
finally:
    app.Quit()

# 2. Hashes & sizes
print("=== FILE SIZES & SHA-256 ===")
for lbl, p in [("Main Source", main_src), ("College Ref", college_ref), ("Final PPTX", out_pptx), ("Final PDF", out_pdf)]:
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    print(f"{lbl:14s}: {os.path.getsize(p):10,d} bytes | SHA-256: {h}")

# 3. Full PPTX XML audit
logo_md5_large = hashlib.md5(open(r"C:\Users\VS\.gemini\antigravity\brain\352310f3-6db2-4e02-b9c8-c4e2ed88435a\scratch\src_a_media\image5.png", "rb").read()).hexdigest()
logo_md5_small = hashlib.md5(open(r"C:\Users\VS\.gemini\antigravity\brain\352310f3-6db2-4e02-b9c8-c4e2ed88435a\scratch\src_a_media\image4.png", "rb").read()).hexdigest()

with zipfile.ZipFile(out_pptx, "r") as z:
    print("ZIP testzip:", z.testzip())
    names = z.namelist()
    media = sorted([n for n in names if n.startswith("ppt/media/")])
    logo_hits = [m for m in media if hashlib.md5(z.read(m)).hexdigest() in (logo_md5_large, logo_md5_small)]
    print("Embedded media count:", len(media), "| College logo MD5 hits:", logo_hits)

    # Check master & layout rels for ANY image references
    ml_img_refs = []
    for n in names:
        if ("slideMasters/_rels/" in n or "slideLayouts/_rels/" in n) and n.endswith(".rels"):
            txt = z.read(n).decode("utf-8", "ignore")
            if "/image" in txt:
                ml_img_refs.append(n)
    print("Master/Layout image relationships:", ml_img_refs)

    slides = sorted(
        [n for n in names if n.startswith("ppt/slides/slide") and n.endswith(".xml")],
        key=lambda x: int(x.split("slide")[-1].split(".")[0]),
    )
    total_sp, total_tbl, total_pic, total_chars = 0, 0, 0, 0
    fonts = set()
    tamil_slides = []
    footer_hits = []
    placeholder_hits = []
    all_text = []
    placeholder_tokens = [
        "[STUDENT NAME]", "[REGISTER NUMBER]", "[INTERNAL GUIDE NAME]",
        "[HOD / DEAN NAME]", "[PRINCIPAL NAME]", "[ACADEMIC PERIOD]",
    ]
    print("=== 29-SLIDE SEQUENCE ===")
    for idx, sf in enumerate(slides, 1):
        sx = ET.fromstring(z.read(sf))
        total_sp += len(sx.findall(".//p:sp", NS))
        total_tbl += len(sx.findall(".//a:tbl", NS))
        total_pic += len(sx.findall(".//p:pic", NS))
        txt = "".join(t.text or "" for t in sx.findall(".//a:t", NS))
        all_text.append(txt)
        if "MCA Mini Project" in txt and "|" in txt and "Tamil Handwritten Character Recognition" in txt:
            footer_hits.append(idx)
        for ph in placeholder_tokens:
            if ph in txt:
                placeholder_hits.append((idx, ph))
        if any("\u0B80" <= c <= "\u0BFF" for c in txt):
            tamil_slides.append(idx)
        for el in sx.iter():
            tag = el.tag.split("}")[-1]
            if tag in ("latin", "ea", "cs") and el.attrib.get("typeface"):
                fonts.add(el.attrib["typeface"])
        total_chars += len(txt)
        txts = ["".join(t.text or "" for t in sp.findall(".//a:t", NS)).strip() for sp in sx.findall(".//p:sp", NS)]
        txts = [t.replace("\n", " ")[:60] for t in txts if t]
        print(f"  {idx:02d}: {txts[0] if txts else '(no text)'}")

    joined = "\n".join(all_text)
    required_strings = [
        "Kamalakannan R", "25800119", "Jeevanantham M", "25800118",
        "Mrs. M. ANANDHI, M.C.A.", "Mr. C. SENTHILKUMARAN", "Dr. A. SIVAKUMAR",
        "July 2026 – December 2026", "Pondicherry University",
    ]
    print("=== REQUIRED ACADEMIC DETAILS ===")
    for rs in required_strings:
        print(f"  {rs!r}: {'FOUND' if rs in joined else 'MISSING'}")
    print("Repeated footer hits:", footer_hits)
    print("Remaining placeholder hits:", placeholder_hits)
    print(f"Slides: {len(slides)} | Editable shapes/textboxes: {total_sp} | Native tables: {total_tbl} | Embedded images: {total_pic} | Total chars: {total_chars}")
    print("Fonts used:", sorted(fonts))
    print("Tamil slides:", tamil_slides)

# 4. PDF validation
doc = pdfium.PdfDocument(out_pdf)
dims = sorted({(round(doc[i].get_width(), 1), round(doc[i].get_height(), 1)) for i in range(len(doc))})
print("PDF pages (pypdfium2):", len(doc), "| Dimensions (pt):", dims)
for idx in (1, 2, 3, 6, 11, 15, 21, 22, 25, 27):
    doc[idx - 1].render(scale=1.5).to_pil().save(os.path.join(pdf_check_dir, f"pdf_page_{idx:02d}.png"))

with pdfplumber.open(out_pdf) as pdf:
    empty_pages = [i + 1 for i, p in enumerate(pdf.pages) if not (p.extract_text() or "").strip()]
    tam = {f"p{i}": any("\u0B80" <= c <= "\u0BFF" for c in (pdf.pages[i - 1].extract_text() or "")) for i in tamil_slides}
    pdf_footer_hits = [
        i + 1 for i, p in enumerate(pdf.pages)
        if "Tamil Handwritten Character Recognition & Unicode Conversion System" in (p.extract_text() or "")
        and "| MCA Mini Project" in (p.extract_text() or "")
    ]
    print("PDF pages (pdfplumber):", len(pdf.pages), "| Empty pages:", empty_pages, "| Tamil:", tam)
    print("PDF repeated footer hits:", pdf_footer_hits)

# 5. Preview count
pngs = sorted([f for f in os.listdir(prev_dir) if f.endswith(".png")])
print("Preview PNG count:", len(pngs), "| First:", pngs[0], "| Last:", pngs[-1])

# 6. Protected model & vocab hashes
protected = {
    "best_model_finetuned_inference_only.pt": r"D:\Tamil-Handwritten-OCR-Workspace\Tamil-Handwritten-OCR\checkpoints\crnn\best_model_finetuned_inference_only.pt",
    "best_model.pt": r"D:\Tamil-Handwritten-OCR-Workspace\Tamil-Handwritten-OCR\checkpoints\crnn\best_model.pt",
    "reports/tamil_ctc_char_vocab.json": r"D:\Tamil-Handwritten-OCR-Workspace\Tamil-Handwritten-OCR\reports\tamil_ctc_char_vocab.json",
    "checkpoints/tamil_ctc_char_vocab.json": r"D:\Tamil-Handwritten-OCR-Workspace\Tamil-Handwritten-OCR\checkpoints\crnn\tamil_ctc_char_vocab.json",
}
expected = {
    "best_model_finetuned_inference_only.pt": "04a582030b804be8a2e1fca3e9611195689a72b70c7325aea29e4f08f5cfa392",
    "best_model.pt": "cb7147047c86cdb256a927b9dac76b8dad91ad12751b2f76a4366dd3877c8eeb",
    "reports/tamil_ctc_char_vocab.json": "421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7",
    "checkpoints/tamil_ctc_char_vocab.json": "421a891154f3b30ac8aeccc8dbbce3f9c6fab752e02d2e43ae2c0accf650cea7",
}
print("=== PROTECTED ASSETS ===")
for k, p in protected.items():
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    print(f"{k}: {'MATCH' if h == expected[k] else 'MISMATCH'}")
