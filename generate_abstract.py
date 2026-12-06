"""
Diploma Chatbot - Abstract Document Generator
Generates both Word (.docx) and PDF (.pdf) documents
Run: pip install python-docx fpdf2
Then: python generate_abstract.py
"""

# ─────────────────────────────────────────────
# ABSTRACT CONTENT
# ─────────────────────────────────────────────
TITLE = "Diploma Chatbot: An Intelligent Query Assistant for Diploma Students"

ABSTRACT_PARAGRAPHS = [
    (
        "In today's fast-paced educational environment, students and prospective learners "
        "frequently require timely and accurate information regarding diploma programs, course "
        "details, and enrollment procedures. Traditional query resolution methods — such as "
        "manual inquiry counters and email support — are often slow, inconsistent, and "
        "unavailable outside working hours. This project presents a Diploma Chatbot, an "
        "intelligent, web-based conversational assistant designed to automate and streamline "
        "the process of answering student and public queries related to diploma education."
    ),
    (
        "The system is developed using Python and the Flask micro-framework as the backend, "
        "with HTML, CSS, and JavaScript forming the interactive frontend interface. Natural "
        "language understanding is enhanced through integration with the Groq API, enabling "
        "the chatbot to process and respond to user inputs efficiently. The core response "
        "mechanism is built on keyword matching, which maps user queries to predefined intents "
        "covering topics such as course information, eligibility criteria, enrollment procedures, "
        "fee structures, and admission deadlines."
    ),
    (
        "The chatbot serves two primary user groups — students and the general public — "
        "providing instant, accurate, and consistent responses without human intervention. "
        "Key benefits of the system include significant reduction in manual query handling "
        "for administrative staff and round-the-clock (24/7) availability, ensuring users "
        "receive support at any time of day."
    ),
    (
        "The Diploma Chatbot demonstrates how lightweight yet effective AI-assisted tools, "
        "built on accessible web technologies, can meaningfully improve institutional "
        "communication, reduce administrative workload, and enhance the overall user experience "
        "in educational settings."
    ),
]

KEYWORDS = (
    "Keywords: Diploma Chatbot, Keyword Matching, Flask, Groq API, Student Query Automation, "
    "Enrollment Assistant, 24/7 Support, Conversational AI, Python, Web Application"
)


# ─────────────────────────────────────────────
# WORD DOCUMENT GENERATOR
# ─────────────────────────────────────────────
def generate_word():
    try:
        from docx import Document
        from docx.shared import Pt, RGBColor, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc = Document()

        # Page margins
        section = doc.sections[0]
        section.top_margin    = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin   = Inches(1.2)
        section.right_margin  = Inches(1.2)

        # ── Title ──────────────────────────────
        title_para = doc.add_paragraph()
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title_para.add_run("ABSTRACT")
        run.bold = True
        run.font.size = Pt(16)
        run.font.color.rgb = RGBColor(0x1A, 0x73, 0xE8)

        doc.add_paragraph()  # spacer

        # ── Subtitle ───────────────────────────
        sub_para = doc.add_paragraph()
        sub_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        sub_run = sub_para.add_run(TITLE)
        sub_run.bold = True
        sub_run.font.size = Pt(13)

        doc.add_paragraph()  # spacer

        # ── Body paragraphs ───────────────────
        for para_text in ABSTRACT_PARAGRAPHS:
            para = doc.add_paragraph()
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            run = para.add_run(para_text)
            run.font.size = Pt(12)
            para.paragraph_format.space_after = Pt(10)
            para.paragraph_format.first_line_indent = Inches(0.3)

        doc.add_paragraph()  # spacer

        # ── Keywords ──────────────────────────
        kw_para = doc.add_paragraph()
        kw_run = kw_para.add_run(KEYWORDS)
        kw_run.italic = True
        kw_run.font.size = Pt(11)

        doc.save("Diploma_Chatbot_Abstract.docx")
        print("✅  Word document saved: Diploma_Chatbot_Abstract.docx")

    except ImportError:
        print("❌  python-docx not installed. Run: pip install python-docx")


# ─────────────────────────────────────────────
# PDF DOCUMENT GENERATOR
# ─────────────────────────────────────────────
def generate_pdf():
    try:
        from fpdf import FPDF

        class PDF(FPDF):
            def header(self):
                self.set_font("Helvetica", "B", 10)
                self.set_text_color(100, 100, 100)
                self.cell(0, 8, "Diploma Chatbot Project | Abstract", align="C")
                self.ln(4)
                self.set_draw_color(26, 115, 232)
                self.set_line_width(0.5)
                self.line(10, self.get_y(), 200, self.get_y())
                self.ln(6)

            def footer(self):
                self.set_y(-15)
                self.set_font("Helvetica", "I", 8)
                self.set_text_color(150, 150, 150)
                self.cell(0, 10, f"Page {self.page_no()}", align="C")

        pdf = PDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.set_margins(20, 20, 20)

        # ── Title ─────────────────────────────
        pdf.set_font("Helvetica", "B", 18)
        pdf.set_text_color(26, 115, 232)
        pdf.cell(0, 12, "ABSTRACT", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

        # ── Subtitle ──────────────────────────
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(30, 30, 30)
        pdf.multi_cell(0, 8, TITLE, align="C")
        pdf.ln(6)

        # ── Divider ───────────────────────────
        pdf.set_draw_color(26, 115, 232)
        pdf.set_line_width(0.4)
        pdf.line(20, pdf.get_y(), 190, pdf.get_y())
        pdf.ln(6)

        # ── Body ──────────────────────────────
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(40, 40, 40)
        for para_text in ABSTRACT_PARAGRAPHS:
            pdf.multi_cell(0, 7, para_text, align="J")
            pdf.ln(4)

        pdf.ln(2)

        # ── Keywords ──────────────────────────
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(80, 80, 80)
        pdf.multi_cell(0, 7, KEYWORDS, align="L")

        pdf.output("Diploma_Chatbot_Abstract.pdf")
        print("✅  PDF document saved: Diploma_Chatbot_Abstract.pdf")

    except ImportError:
        print("❌  fpdf2 not installed. Run: pip install fpdf2")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("📄 Generating Diploma Chatbot Abstract documents...\n")
    generate_word()
    generate_pdf()
    print("\n✅  Done! Check your D:\\CHATBOT folder.")
