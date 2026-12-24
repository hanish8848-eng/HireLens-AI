from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

def make_report(result):
    buf = BytesIO()
    styles = getSampleStyleSheet()
    styles["Title"].textColor = colors.HexColor("#173c47")
    story = []
    def add(value, style="BodyText"):
        story.extend([Paragraph(escape(str(value)), styles[style]), Spacer(1,7)])
    add("HireLens AI | Resume Analysis", "Title")
    add("Target role: "+result["role"])
    add(f"Compatibility estimate: {result['score']}/100", "Heading1")
    add(result["notice"])
    for f in result["factors"]:
        v = "N/A" if f["score"] is None else str(f["score"])+"/100"
        add(f"{f['label']}: {v} (base weight {f['weight']}%)", "Heading3")
        add(f["detail"])
    for label,key in [("Matched skills","matched"),("Learning gaps","missing"),("Recommendations","recommendations"),("Interview practice","interview")]:
        add(label,"Heading2")
        for item in result[key] or ["None detected"]: add(item)
    add("Learning roadmap","Heading2")
    for item in result["roadmap"]: add(item["skill"]+": "+item["action"])
    SimpleDocTemplate(buf, title="HireLens AI Resume Analysis").build(story)
    return buf.getvalue()
