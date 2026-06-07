import io
import json
import os
import re
from datetime import datetime
from typing import List, Optional, Tuple

from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image as RLImage
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

import reportlab

MAX_ATTACHMENTS = 8
MAX_ATTACHMENT_BYTES = 8 * 1024 * 1024
ALLOWED_ATTACHMENT_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
}

FONT_BODY = "GrievEaseBody"
FONT_BODY_BOLD = "GrievEaseBodyBold"
_FONTS_REGISTERED = False


def register_pdf_fonts():
    """Register Unicode TTF fonts so PDF text is not rendered as black boxes."""
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return

    reportlab_fonts = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
    body_candidates = [
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
        os.path.join(reportlab_fonts, "Vera.ttf"),
    ]
    bold_candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        os.path.join(reportlab_fonts, "VeraBd.ttf"),
    ]

    body_path = next((path for path in body_candidates if path and os.path.isfile(path)), None)
    bold_path = next((path for path in bold_candidates if path and os.path.isfile(path)), None)

    if body_path:
        pdfmetrics.registerFont(TTFont(FONT_BODY, body_path))
    if bold_path:
        pdfmetrics.registerFont(TTFont(FONT_BODY_BOLD, bold_path))
    elif body_path:
        pdfmetrics.registerFont(TTFont(FONT_BODY_BOLD, body_path))

    _FONTS_REGISTERED = bool(body_path)


def pdf_font_name(bold=False):
    register_pdf_fonts()
    if bold and FONT_BODY_BOLD in pdfmetrics.getRegisteredFontNames():
        return FONT_BODY_BOLD
    if FONT_BODY in pdfmetrics.getRegisteredFontNames():
        return FONT_BODY
    return "Helvetica"


def normalize_pdf_text(text):
    """Normalize Unicode punctuation and strip control characters for safe PDF output."""
    if not text:
        return ""
    cleaned = str(text)
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2026": "...",
        "\u00a0": " ",
        "\ufeff": "",
    }
    for src, dest in replacements.items():
        cleaned = cleaned.replace(src, dest)
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", cleaned)
    return cleaned.strip()


def escape_xml(text):
    return (
        normalize_pdf_text(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def safe_paragraph(text, style):
    content = escape_xml(text)
    if not content:
        return Paragraph(" ", style)
    return Paragraph(content, style)


def linkify_urls(text):
    """Wrap bare URLs in anchor tags for ReportLab Paragraph."""
    escaped = escape_xml(text)
    return re.sub(
        r"(https?://[^\s&lt;&gt;&quot;]+)",
        r'<link href="\1" color="#1B4FD8">\1</link>',
        escaped,
    )


def parse_complaint_letter_json(raw):
    if not raw:
        return None
    try:
        data = json.loads(raw) if isinstance(raw, str) else raw
        if isinstance(data, dict) and data.get("body"):
            return data
    except (TypeError, json.JSONDecodeError):
        return None
    return None


def letter_from_complaint_data(complaint_data):
    structured = parse_complaint_letter_json(complaint_data.get("complaint_letter_json"))
    if structured:
        return structured

    body = (complaint_data.get("complaint_body") or "").strip()
    full = (complaint_data.get("complaint") or "").strip()
    subject = complaint_data.get("complaint_subject") or "Formal Grievance"

    if body:
        return {
            "to": complaint_data.get("office_name") or "Concerned Authority",
            "from": f"[Citizen / Complainant]\n{complaint_data.get('location', '')}".strip(),
            "date": datetime.now().strftime("%d %B %Y"),
            "subject": subject,
            "salutation": "Dear Sir/Madam,",
            "body": body,
            "closing": "Yours faithfully,",
            "signature": "[Citizen / Complainant]",
            "labels": {"to": "To", "from": "From", "date": "Date", "subject": "Subject"},
        }

    return parse_formatted_letter(full, subject, complaint_data)


def parse_formatted_letter(full_text, subject, complaint_data):
    """Parse To/From/Date/Subject blocks from a formatted complaint string."""
    lines = [line.rstrip() for line in full_text.splitlines()]
    labels = {"to": "To", "from": "From", "date": "Date", "subject": "Subject"}

    def is_label(line, key):
        lower = line.lower().strip()
        for variant in (labels[key].lower(), f"{labels[key].lower()}:"):
            if lower == variant or lower.startswith(f"{variant}:"):
                return True
        return False

    sections = {"to": [], "from": [], "body": [], "closing": []}
    current = "body"
    salutation = "Dear Sir/Madam,"
    closing = "Yours faithfully,"
    signature = "[Citizen / Complainant]"
    parsed_subject = subject
    parsed_date = datetime.now().strftime("%d %B %Y")

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current in ("to", "from") and sections[current]:
                current = "body"
            continue

        if is_label(stripped, "to"):
            current = "to"
            rest = stripped.split(":", 1)
            if len(rest) > 1 and rest[1].strip():
                sections["to"].append(rest[1].strip())
            continue
        if is_label(stripped, "from"):
            current = "from"
            rest = stripped.split(":", 1)
            if len(rest) > 1 and rest[1].strip():
                sections["from"].append(rest[1].strip())
            continue
        if is_label(stripped, "date"):
            rest = stripped.split(":", 1)
            if len(rest) > 1:
                parsed_date = rest[1].strip()
            current = "body"
            continue
        if is_label(stripped, "subject"):
            rest = stripped.split(":", 1)
            if len(rest) > 1:
                parsed_subject = rest[1].strip()
            current = "body"
            continue

        lower = stripped.lower()
        if lower.startswith("dear ") or "महोदय" in stripped or "ಆದರಣೀಯ" in stripped:
            salutation = stripped
            current = "body"
            continue
        if lower.startswith("yours ") or "भवदीय" in stripped or "ವಿಶ್ವಾಸಿ" in stripped:
            closing = stripped
            current = "closing"
            continue
        if stripped.startswith("[") and current == "closing":
            signature = stripped
            continue

        if current in sections:
            sections[current].append(stripped)

    to_block = "\n".join(sections["to"]) or complaint_data.get("office_name") or "Concerned Authority"
    from_block = "\n".join(sections["from"]) or "[Citizen / Complainant]"
    body_lines = sections["body"]
    if not body_lines and full_text:
        body_lines = [full_text]

    return {
        "to": to_block,
        "from": from_block,
        "date": parsed_date,
        "subject": parsed_subject,
        "salutation": salutation,
        "body": "\n\n".join(body_lines),
        "closing": closing,
        "signature": signature,
        "labels": labels,
    }


def slugify_filename(value, fallback="complaint"):
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", (value or "").strip()).strip("-").lower()
    return cleaned[:60] or fallback


def build_complaint_pdf(complaint_data, attachments=None):
    """Build a submission-ready PDF from complaint fields and optional attachments."""
    register_pdf_fonts()
    attachments = attachments or []
    main_buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    body_font = pdf_font_name(False)
    bold_font = pdf_font_name(True)

    title_style = ParagraphStyle(
        "GrievEaseTitle",
        parent=styles["Heading1"],
        fontName=bold_font,
        fontSize=20,
        textColor=colors.HexColor("#1239A3"),
        spaceAfter=6,
    )
    meta_style = ParagraphStyle(
        "Meta",
        parent=styles["Normal"],
        fontName=body_font,
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=4,
    )
    letter_label_style = ParagraphStyle(
        "LetterLabel",
        parent=styles["Normal"],
        fontName=bold_font,
        fontSize=11,
        textColor=colors.HexColor("#1B4FD8"),
        spaceAfter=2,
    )
    letter_value_style = ParagraphStyle(
        "LetterValue",
        parent=styles["Normal"],
        fontName=body_font,
        fontSize=12,
        leading=17,
        textColor=colors.HexColor("#334155"),
        spaceAfter=10,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName=body_font,
        fontSize=13,
        leading=20,
        alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=12,
    )
    salutation_style = ParagraphStyle(
        "Salutation",
        parent=body_style,
        spaceBefore=6,
        spaceAfter=14,
    )
    closing_style = ParagraphStyle(
        "Closing",
        parent=body_style,
        spaceBefore=16,
        alignment=TA_JUSTIFY,
    )
    section_style = ParagraphStyle(
        "Section",
        parent=styles["Heading2"],
        fontName=bold_font,
        fontSize=14,
        textColor=colors.HexColor("#1B4FD8"),
        spaceBefore=18,
        spaceAfter=10,
    )
    appendix_style = ParagraphStyle(
        "Appendix",
        parent=styles["Normal"],
        fontName=body_font,
        fontSize=11,
        leading=16,
        textColor=colors.HexColor("#475569"),
        spaceAfter=8,
    )
    center_style = ParagraphStyle(
        "Center",
        parent=styles["Normal"],
        fontName=body_font,
        alignment=TA_CENTER,
        fontSize=9,
        textColor=colors.HexColor("#64748B"),
    )

    doc = SimpleDocTemplate(
        main_buffer,
        pagesize=A4,
        leftMargin=0.85 * inch,
        rightMargin=0.85 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=complaint_data.get("complaint_subject") or "Grievance Complaint",
    )

    story = []
    generated_on = datetime.now().strftime("%d %B %Y, %I:%M %p")
    letter = letter_from_complaint_data(complaint_data)
    labels = letter.get("labels") or {}

    story.append(Paragraph("GrievEase — Formal Grievance Letter", title_style))
    story.append(Paragraph(f"Generated on {escape_xml(generated_on)}", center_style))
    story.append(Spacer(1, 0.22 * inch))

    story.append(Paragraph("Complaint Letter", section_style))

    def add_letter_field(label_key, value):
        label = labels.get(label_key, label_key.title())
        story.append(Paragraph(f"<b>{escape_xml(label)}:</b>", letter_label_style))
        story.append(safe_paragraph(value, letter_value_style))

    add_letter_field("to", letter.get("to"))
    add_letter_field("from", letter.get("from"))
    story.append(Paragraph(f"<b>{escape_xml(labels.get('date', 'Date'))}:</b> {escape_xml(letter.get('date', ''))}", letter_value_style))
    story.append(Paragraph(f"<b>{escape_xml(labels.get('subject', 'Subject'))}:</b> {escape_xml(letter.get('subject', ''))}", letter_value_style))

    story.append(safe_paragraph(letter.get("salutation", "Dear Sir/Madam,"), salutation_style))

    body_text = (letter.get("body") or "").strip()
    if body_text:
        for paragraph in re.split(r"\n\s*\n", body_text):
            chunk = paragraph.strip()
            if chunk:
                story.append(safe_paragraph(chunk, body_style))
    else:
        story.append(Paragraph("No complaint body provided.", body_style))

    story.append(safe_paragraph(letter.get("closing", "Yours faithfully,"), closing_style))
    story.append(safe_paragraph(letter.get("signature", "[Citizen / Complainant]"), letter_value_style))

    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("Reference Details", section_style))

    meta_rows = [
        ("Department", complaint_data.get("department")),
        ("Category", complaint_data.get("category")),
        ("Sub-category", complaint_data.get("sub_category")),
        ("Location", complaint_data.get("location")),
        ("Relevant office", complaint_data.get("office_name")),
        ("Office address", complaint_data.get("office_location")),
        ("Helpline", complaint_data.get("office_helpline") or complaint_data.get("office_phone")),
        ("Office email", complaint_data.get("office_email")),
        ("Urgency", complaint_data.get("urgency")),
    ]
    for label, value in meta_rows:
        if value:
            story.append(Paragraph(f"<b>{label}:</b> {escape_xml(str(value))}", meta_style))

    summary = (complaint_data.get("summary") or "").strip()
    if summary:
        story.append(Paragraph("Summary", section_style))
        story.append(safe_paragraph(summary, appendix_style))

    steps = complaint_data.get("steps") or []
    if steps:
        story.append(Paragraph("Steps to File", section_style))
        for index, step in enumerate(steps, start=1):
            story.append(Paragraph(f"{index}. {linkify_urls(str(step))}", appendix_style))

    tips = complaint_data.get("tips") or []
    if tips:
        story.append(Paragraph("Helpful Tips", section_style))
        for tip in tips:
            story.append(Paragraph(f"• {linkify_urls(str(tip))}", appendix_style))

    story.append(Spacer(1, 0.25 * inch))
    story.append(
        Paragraph(
            "This document was prepared with GrievEase for submission to the relevant government department.",
            center_style,
        )
    )

    image_attachments = [item for item in attachments if item.get("kind") == "image"]
    if image_attachments:
        story.append(PageBreak())
        story.append(Paragraph("Supporting Documents (Attachments)", section_style))
        for item in image_attachments:
            story.append(Paragraph(f"<b>{escape_xml(item['name'])}</b>", meta_style))
            image_flowable = image_flowable_from_bytes(item["data"], item.get("mime_type"))
            if image_flowable:
                story.append(image_flowable)
                story.append(Spacer(1, 0.15 * inch))

    doc.build(story)
    main_buffer.seek(0)
    main_pdf = main_buffer.read()

    pdf_attachments = [item for item in attachments if item.get("kind") == "pdf"]
    if not pdf_attachments:
        return main_pdf

    return merge_pdfs(main_pdf, [item["data"] for item in pdf_attachments])


def merge_pdfs(main_pdf_bytes, extra_pdf_bytes_list):
    writer = PdfWriter()
    main_reader = PdfReader(io.BytesIO(main_pdf_bytes))
    for page in main_reader.pages:
        writer.add_page(page)

    for pdf_bytes in extra_pdf_bytes_list:
        try:
            extra_reader = PdfReader(io.BytesIO(pdf_bytes))
            for page in extra_reader.pages:
                writer.add_page(page)
        except Exception:
            continue

    output = io.BytesIO()
    writer.write(output)
    output.seek(0)
    return output.read()


def image_flowable_from_bytes(data, mime_type=None):
    try:
        image = Image.open(io.BytesIO(data))
        if image.mode in ("RGBA", "P"):
            image = image.convert("RGB")
        max_width = 6.5 * inch
        max_height = 8 * inch
        width, height = image.size
        scale = min(max_width / width, max_height / height, 1.0)
        display_w = width * scale
        display_h = height * scale

        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=85)
        buffer.seek(0)
        return RLImage(buffer, width=display_w, height=display_h)
    except Exception:
        return None


def parse_attachment_uploads(files) -> Tuple[List[dict], Optional[str]]:
    """Validate uploaded files and classify as image or pdf."""
    if not files:
        return [], None

    parsed = []
    for upload in files:
        if not upload or not getattr(upload, "filename", None):
            continue
        if len(parsed) >= MAX_ATTACHMENTS:
            return [], f"Maximum {MAX_ATTACHMENTS} attachments allowed."

        mime_type = (upload.mimetype or "").lower()
        if mime_type not in ALLOWED_ATTACHMENT_TYPES:
            return [], f"Unsupported file type: {upload.filename}"

        data = upload.read()
        if not data:
            continue
        if len(data) > MAX_ATTACHMENT_BYTES:
            return [], f"File too large (max 8 MB each): {upload.filename}"

        kind = "pdf" if mime_type == "application/pdf" else "image"
        parsed.append(
            {
                "name": upload.filename,
                "mime_type": mime_type,
                "data": data,
                "kind": kind,
            }
        )

    return parsed, None


def complaint_data_from_form(form):
    steps = [value.strip() for value in form.getlist("steps") if value.strip()]
    tips = [value.strip() for value in form.getlist("tips") if value.strip()]

    if not steps:
        raw_steps = (form.get("steps_json") or "").strip()
        if raw_steps:
            try:
                steps = [str(item).strip() for item in json.loads(raw_steps) if str(item).strip()]
            except Exception:
                steps = []

    if not tips:
        raw_tips = (form.get("tips_json") or "").strip()
        if raw_tips:
            try:
                tips = [str(item).strip() for item in json.loads(raw_tips) if str(item).strip()]
            except Exception:
                tips = []

    return {
        "complaint_subject": (form.get("complaint_subject") or "").strip(),
        "complaint": (form.get("complaint") or "").strip(),
        "complaint_body": (form.get("complaint_body") or "").strip(),
        "complaint_letter_json": (form.get("complaint_letter_json") or "").strip(),
        "summary": (form.get("summary") or "").strip(),
        "department": (form.get("department") or "").strip(),
        "category": (form.get("category") or "").strip(),
        "sub_category": (form.get("sub_category") or "").strip(),
        "location": (form.get("location") or "").strip(),
        "office_name": (form.get("office_name") or "").strip(),
        "office_location": (form.get("office_location") or "").strip(),
        "office_phone": (form.get("office_phone") or "").strip(),
        "office_email": (form.get("office_email") or "").strip(),
        "office_helpline": (form.get("office_helpline") or "").strip(),
        "urgency": (form.get("urgency") or "").strip(),
        "steps": steps,
        "tips": tips,
    }
