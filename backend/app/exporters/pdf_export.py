from io import BytesIO
from typing import Any


def export_spec_pdf(spec_doc: dict[str, Any]) -> bytes:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    except ImportError as exc:
        raise RuntimeError("reportlab is required for PDF export. Install with: pip install reportlab") from exc

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    title = spec_doc.get("doc_title") or f"{spec_doc.get('project_name', 'YouI')} UI Design Specification"
    story.append(Paragraph(title, styles["Title"]))
    story.append(Spacer(1, 12))

    body_text = spec_doc.get("formatted_doc_text", "")
    for line in body_text.splitlines():
        stripped = line.strip()
        if not stripped:
            story.append(Spacer(1, 6))
        elif stripped.startswith("## "):
            story.append(Paragraph(stripped[3:], styles["Heading2"]))
        elif stripped.startswith("### "):
            story.append(Paragraph(stripped[4:], styles["Heading3"]))
        else:
            safe_line = stripped.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(safe_line, styles["Normal"]))

    doc.build(story)
    return buffer.getvalue()
