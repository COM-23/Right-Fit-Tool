import io
import os
import re
from datetime import datetime, date
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.assessment import CounsellorAssessment
from app.models.roadmap import Roadmap
from app.models.student import Student


_FONTS_REGISTERED = False
_BASE_FONT = "Helvetica"
_BOLD_FONT = "Helvetica-Bold"
_ITALIC_FONT = "Helvetica-Oblique"

_DOMAIN_LABELS = {
    "AUTO": "Automotive Engineering",
    "AERO": "Aerospace Engineering",
    "CS_AI": "Computer Science & AI",
    "DATA": "Data Science & Analytics",
    "FIN": "Finance & Quantitative Economics",
    "MBA": "Management & MBA",
    "MECH": "Mechanical Engineering",
    "ECE": "Electrical & Computer Engineering",
    "BIO": "Biotechnology & Life Sciences",
    "CHEM": "Chemical Engineering",
    "CIVIL": "Civil & Infrastructure Engineering",
}

_TIER_BADGES = {
    "SAFE": ("#246b5c", "#EDF7F4"),
    "MODERATE": ("#B45309", "#FEF3C7"),
    "AMBITIOUS": ("#C2410C", "#FFEDD5"),
    "REACH": ("#C2410C", "#FFEDD5"),
    "COMPETITIVE": ("#C2410C", "#FFEDD5"),
    "POTENTIALLY_ELIGIBLE": ("#B45309", "#FEF3C7"),
    "BOOST": ("#B45309", "#FEF3C7"),
}

_TIER_LABELS = {
    "SAFE": "Safe",
    "MODERATE": "Moderate",
    "AMBITIOUS": "Ambitious",
    "REACH": "Reach",
    "COMPETITIVE": "Competitive",
    "POTENTIALLY_ELIGIBLE": "Conditional",
    "BOOST": "Conditional",
}

_STATUS_LABELS = {
    "COMPLETED": ("Completed", "#246b5c"),
    "IN_PROGRESS": ("In Progress", "#FC7133"),
    "PENDING": ("Scheduled", "#78716c"),
}

_OWNER_LABELS = {
    "STUDENT": "Student",
    "COUNSELLOR": "Counsellor",
    "SHARED": "Shared",
}


def _register_clean_fonts() -> tuple[str, str, str]:
    """Register unified Plus Jakarta Sans TTF fonts with Arial/Liberation/DejaVu/Helvetica fallback."""
    global _FONTS_REGISTERED, _BASE_FONT, _BOLD_FONT, _ITALIC_FONT
    if _FONTS_REGISTERED:
        return _BASE_FONT, _BOLD_FONT, _ITALIC_FONT

    fonts_dir = Path(__file__).resolve().parents[1] / "assets" / "fonts"
    font_sets = [
        (
            str(fonts_dir / "PlusJakartaSans-Regular.ttf"),
            str(fonts_dir / "PlusJakartaSans-Bold.ttf"),
            str(fonts_dir / "PlusJakartaSans-Italic.ttf"),
        ),
        (
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
        ),
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
        ),
        (
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
        ),
    ]
    for reg, bold, ital in font_sets:
        if os.path.exists(reg) and os.path.exists(bold):
            try:
                pdfmetrics.registerFont(TTFont("LO_Sans", reg))
                pdfmetrics.registerFont(TTFont("LO_Sans-Bold", bold))
                if os.path.exists(ital):
                    pdfmetrics.registerFont(TTFont("LO_Sans-Italic", ital))
                    _ITALIC_FONT = "LO_Sans-Italic"
                else:
                    _ITALIC_FONT = "LO_Sans"
                pdfmetrics.registerFontFamily(
                    "LO_Sans",
                    normal="LO_Sans",
                    bold="LO_Sans-Bold",
                    italic=_ITALIC_FONT,
                    boldItalic="LO_Sans-Bold",
                )
                _BASE_FONT = "LO_Sans"
                _BOLD_FONT = "LO_Sans-Bold"
                break
            except Exception:
                continue

    _FONTS_REGISTERED = True
    return _BASE_FONT, _BOLD_FONT, _ITALIC_FONT


def _clean_text(value: object) -> str:
    """
    Sanitize text for ReportLab Paragraphs:
    - Replace Indian Rupee sign U+20B9 with 'INR ' so missing glyphs never render as boxes
    - Expand raw uppercase domain codes inside prose
    - Escape XML entities safely
    """
    text = str(value or "").strip()
    text = text.replace("\u20b9", "INR ").replace("INR  ", "INR ")
    text = re.sub(r"\bacross\s+([A-Z_]{2,12})\b", lambda m: f"across {_DOMAIN_LABELS.get(m.group(1), m.group(1))}", text)
    return xml_escape(text)


def _format_inr(amount: object) -> str:
    try:
        val = float(amount or 0)
        return f"INR {val:,.0f}"
    except Exception:
        return "INR 0"


def _format_intake(intake_str: str) -> str:
    raw = (intake_str or "Fall 2027").strip()
    parts = raw.split()
    return " ".join(p.capitalize() if p.isalpha() else p for p in parts)


def _task_sort_key(task) -> tuple:
    stage = str(getattr(task, "stage_name", "") or "")
    m = re.match(r"^\s*(\d+)", stage)
    stage_num = int(m.group(1)) if m else 999
    start_dt = getattr(task, "start_date", None)
    return (start_dt or datetime.max.date(), stage_num, str(getattr(task, "task_title", "")))


def _load_logo_flowable(size_pt: float = 34.0):
    """Load the official Learn Overseas icon from frontend/public/lo-icon.webp as a ReportLab Image."""
    logo_path = Path(__file__).resolve().parents[3] / "frontend" / "public" / "lo-icon.webp"
    if not logo_path.exists():
        return None
    try:
        from PIL import Image as PILImage

        with PILImage.open(logo_path) as im:
            rgb_im = im.convert("RGBA")
            bg = PILImage.new("RGB", rgb_im.size, (255, 255, 255))
            bg.paste(rgb_im, mask=rgb_im.split()[3])
            png_buf = io.BytesIO()
            bg.save(png_buf, format="PNG")
            png_buf.seek(0)
            return Image(png_buf, width=size_pt, height=size_pt)
    except Exception:
        return None


class _NumberedCanvas(canvas.Canvas):
    """Draw a subtle advisory footer and Page X of Y numbering on every page."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(total_pages)
            super().showPage()
        super().save()

    def _draw_footer(self, total_pages: int):
        base_font, _, _ = _register_clean_fonts()
        self.saveState()
        page_w, _ = letter
        self.setStrokeColor(colors.HexColor("#E5DCD4"))
        self.setLineWidth(0.6)
        self.line(36, 30, page_w - 36, 30)

        self.setFont(base_font, 7.5)
        self.setFillColor(colors.HexColor("#78716c"))
        self.drawString(36, 19, "Learn Overseas Admissions Advisory  |  Confidential Student Execution Plan")
        self.drawRightString(page_w - 36, 19, f"Page {self._pageNumber} of {total_pages}")
        self.restoreState()


class PDFService:
    @staticmethod
    def generate_roadmap_pdf(
        student: Student,
        roadmap: Roadmap,
        assessment: CounsellorAssessment,
        approved_recommendations: list
    ) -> bytes:
        """
        Generates a polished, branded Study-Abroad Execution Roadmap PDF for Learn Overseas.
        """
        base_font, bold_font, italic_font = _register_clean_fonts()

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=32,
            bottomMargin=42,
            title=f"Learn Overseas Roadmap - {student.first_name} {student.last_name}",
            author="Learn Overseas Admissions Advisory",
        )

        styles = getSampleStyleSheet()

        brand_kicker = ParagraphStyle(
            "BrandKicker",
            parent=styles["Normal"],
            fontName=bold_font,
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#FC7133"),
        )
        doc_title = ParagraphStyle(
            "DocTitle",
            parent=styles["Normal"],
            fontName=bold_font,
            fontSize=15,
            leading=19,
            textColor=colors.HexColor("#1c1917"),
        )
        meta_muted = ParagraphStyle(
            "MetaMuted",
            parent=styles["Normal"],
            fontName=base_font,
            fontSize=8.2,
            leading=11,
            textColor=colors.HexColor("#57534e"),
        )
        section_heading = ParagraphStyle(
            "SectionHeading",
            parent=styles["Normal"],
            fontName=bold_font,
            fontSize=11.5,
            leading=15,
            textColor=colors.HexColor("#1c1917"),
            keepWithNext=True,
        )
        body_text = ParagraphStyle(
            "BodyTextClean",
            parent=styles["Normal"],
            fontName=base_font,
            fontSize=8.5,
            leading=11.8,
            textColor=colors.HexColor("#292524"),
        )
        small_muted = ParagraphStyle(
            "SmallMuted",
            parent=styles["Normal"],
            fontName=base_font,
            fontSize=7.4,
            leading=9.8,
            textColor=colors.HexColor("#78716c"),
        )
        tbl_header = ParagraphStyle(
            "TableHeaderClean",
            parent=styles["Normal"],
            fontName=bold_font,
            fontSize=8.2,
            leading=10.5,
            textColor=colors.white,
        )
        disclaimer_style = ParagraphStyle(
            "DisclaimerClean",
            parent=styles["Normal"],
            fontName=italic_font,
            fontSize=7.2,
            leading=9.8,
            textColor=colors.HexColor("#57534e"),
        )

        elements = []

        # --- Branded Top Header ---
        is_certified = bool(assessment and assessment.approval_status == "APPROVED")
        badge_bg = colors.HexColor("#EDF7F4") if is_certified else colors.HexColor("#FEF3C7")
        badge_fg = "#246b5c" if is_certified else "#B45309"
        badge_border = colors.HexColor("#7DC1B1") if is_certified else colors.HexColor("#F59E0B")
        badge_label = "CERTIFIED PLAN" if is_certified else "PROVISIONAL DRAFT"

        logo_img = _load_logo_flowable(34.0)
        title_block = [
            Paragraph("LEARN OVERSEAS  •  ADMISSIONS ADVISORY", brand_kicker),
            Paragraph("Personalised Study-Abroad Execution Roadmap", doc_title),
            Paragraph(
                f"Prepared on {datetime.now().strftime('%B %d, %Y')}  |  Senior Advisor: Priya Sharma",
                meta_muted,
            ),
        ]
        badge_para = Paragraph(
            f"<font color='{badge_fg}'><b>{badge_label}</b></font>",
            ParagraphStyle(
                "BadgeStyle",
                parent=styles["Normal"],
                fontName=bold_font,
                fontSize=7.8,
                leading=10,
                alignment=1,
            ),
        )
        badge_box = Table([[badge_para]], colWidths=[100])
        badge_box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), badge_bg),
            ("BOX", (0, 0), (-1, -1), 0.75, badge_border),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))

        if logo_img is not None:
            header_table = Table(
                [[logo_img, title_block, badge_box]],
                colWidths=[44, 392, 104],
            )
            header_table.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
        else:
            header_table = Table([[title_block, badge_box]], colWidths=[430, 110])
            header_table.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]))

        elements.append(header_table)
        elements.append(Spacer(1, 6))
        elements.append(HRFlowable(width="100%", thickness=1.6, color=colors.HexColor("#FC7133"), spaceAfter=10))

        # --- Candidate Overview Card ---
        acad = student.academics
        prefs = student.preferences
        fin = student.financials

        target_intake_str = _format_intake(roadmap.target_intake if roadmap and roadmap.target_intake else "Fall 2027")
        target_dep_str = (
            roadmap.target_departure_date.strftime("%B %Y")
            if roadmap and roadmap.target_departure_date
            else "September 2027"
        )
        if acad:
            pct_val = acad.undergraduate_percentage if acad.undergraduate_percentage is not None else getattr(acad, "twelfth_percentage", None)
            stream_val = (getattr(acad, "stream_specialisation", None) or "").strip()
            qual_label = f"{acad.highest_qualification} — {stream_val}" if stream_val else str(acad.highest_qualification or "N/A")
            qual_str = f"{qual_label} ({float(pct_val):.1f}%)" if pct_val is not None else qual_label
        else:
            qual_str = "N/A"
        course_str = prefs.preferred_course if prefs and prefs.preferred_course else "N/A"
        budget_inr = float(getattr(fin, "total_family_budget_inr", 0.0) or 0.0) if fin else 0.0
        loan_req = bool(getattr(fin, "loan_required", False)) if fin else False
        has_collat = bool(getattr(fin, "has_property_collateral", False)) if fin else False
        effective_cap_inr = budget_inr + ((4500000.0 if has_collat else 3000000.0) if loan_req else budget_inr * 0.10)
        funding_mode_str = (
            "Collateral Loan Top-Up" if (loan_req and has_collat)
            else ("Non-Collateral Loan Top-Up" if loan_req else "Self / Family Funded")
        )
        budget_label = "Self Budget + Loan" if loan_req else "Declared Budget"
        budget_str = (
            f"{_format_inr(fin.total_family_budget_inr)} + {funding_mode_str}"
            if fin and fin.total_family_budget_inr
            else funding_mode_str
        )
        cert_human = "Certified by Counsellor" if is_certified else "Pending Counsellor Sign-Off"

        p_stat = (getattr(student, "passport_status", None) or "").upper()
        p_val = (getattr(student, "passport_validity", None) or "").upper()
        p_map = {
            "VALID_5_10Y": "5-10 Years",
            "VALID_2_4Y": "2-4 Years",
            "VALID_1_2Y": "1-2 Years",
            "VALID_6_12M": "6-12 Months",
            "UNDER_6M": "Under 6 Months",
            "MINOR_5Y_OR_18": "Minor (<18)",
            "NOT_SURE_VALID": "Unsure (Verify Booklet)",
        }
        if p_stat == "NOT_AVAILABLE":
            passport_human = "No (Apply Immediately)"
        elif p_stat == "EXPIRED_RENEWING":
            passport_human = "Renewal in Process"
        elif p_stat == "VALID":
            passport_human = f"Yes ({p_map.get(p_val, 'Valid')})"
        else:
            passport_human = "Not Recorded"

        student_data = [
            [
                Paragraph(f"<font color='#78716c'>Candidate Name</font><br/><b>{_clean_text(student.first_name + ' ' + student.last_name)}</b>", body_text),
                Paragraph(f"<font color='#78716c'>Target Intake</font><br/><b>{_clean_text(target_intake_str)}</b>", body_text),
                Paragraph(f"<font color='#78716c'>Passport Status</font><br/><b>{_clean_text(passport_human)}</b>", body_text),
            ],
            [
                Paragraph(f"<font color='#78716c'>Qualification</font><br/><b>{_clean_text(qual_str)}</b>", body_text),
                Paragraph(f"<font color='#78716c'>Target Course</font><br/><b>{_clean_text(course_str)}</b>", body_text),
                Paragraph(f"<font color='#78716c'>{budget_label}</font><br/><b>{_clean_text(budget_str)}</b>", body_text),
            ],
            [
                Paragraph("<font color='#78716c'>Assigned Advisor</font><br/><b>Priya Sharma (Senior Advisor)</b>", body_text),
                Paragraph(f"<font color='#78716c'>Plan Certification</font><br/><b>{_clean_text(cert_human)}</b>", body_text),
                Paragraph(f"<font color='#78716c'>Shortlisted Programs</font><br/><b>{len(approved_recommendations)} Universities</b>", body_text),
            ],
        ]

        # Derive honest profile risk facts (study gap, work exp, backlogs, exam scores)
        cur_year = datetime.now().year
        comp_yr = getattr(acad, "completion_year", None) if acad else None
        work_mo = int(getattr(acad, "work_experience_months", 0) or 0) if acad else 0
        declared_gap = float(getattr(acad, "academic_gap_years", 0.0) or 0.0) if acad else 0.0
        inferred_gap = 0.0
        if comp_yr and 1990 <= int(comp_yr) < cur_year:
            net_unacc = (cur_year - int(comp_yr)) - (work_mo / 12.0)
            if net_unacc >= 2.0:
                inferred_gap = round(net_unacc, 1)
        eff_gap_yrs = max(declared_gap, inferred_gap)
        gap_note_txt = (getattr(acad, "gap_explanation", None) or "").strip() if acad else ""
        active_bl = int(getattr(acad, "active_backlogs", 0) or 0) if acad else 0
        total_bl = int(getattr(acad, "total_backlogs_history", 0) or 0) if acad else 0
        eff_pct = (
            float(acad.undergraduate_percentage)
            if (acad and acad.undergraduate_percentage is not None)
            else (float(acad.twelfth_percentage) if (acad and getattr(acad, "twelfth_percentage", None) is not None) else 0.0)
        )

        if comp_yr:
            gap_suffix = f" ({eff_gap_yrs:.1f} Yrs Gap{' - Documented' if gap_note_txt else (' - Unexplained' if eff_gap_yrs >= 1.0 and work_mo < 12 else '')})" if eff_gap_yrs >= 0.5 else " (No Major Gap)"
            grad_gap_str = f"{int(comp_yr)}{gap_suffix}"
        elif eff_gap_yrs >= 0.5:
            grad_gap_str = f"{eff_gap_yrs:.1f} Yrs Gap{' (Documented)' if gap_note_txt else ' (Unexplained)'}"
        else:
            grad_gap_str = "Not Recorded"

        exp_bl_str = f"{work_mo} Mo Exp | {active_bl} Active / {total_bl} Cleared"
        exam_bits = []
        has_completed_eng = False
        for ex in (getattr(student, "examinations", None) or []):
            ex_st = (getattr(ex, "status", None) or "").upper()
            ex_sc = getattr(ex, "overall_score", None)
            ex_tp = (getattr(ex, "exam_type", None) or "").upper()
            if ex_st == "COMPLETED" and ex_sc is not None:
                exam_bits.append(f"{ex_tp} {float(ex_sc):g}")
                if any(k in ex_tp for k in ("IELTS", "PTE", "TOEFL", "DUOLINGO", "DET")):
                    has_completed_eng = True
            elif ex_st in {"PLANNED", "BOOKED"} and ex_tp:
                exam_bits.append(f"{ex_tp} (Pending)")
        exams_str = " | ".join(exam_bits[:3]) if exam_bits else "No Test Recorded"

        student_data.append([
            Paragraph(f"<font color='#78716c'>Graduation &amp; Gap</font><br/><b>{_clean_text(grad_gap_str)}</b>", body_text),
            Paragraph(f"<font color='#78716c'>Experience &amp; Backlogs</font><br/><b>{_clean_text(exp_bl_str)}</b>", body_text),
            Paragraph(f"<font color='#78716c'>Test Scores</font><br/><b>{_clean_text(exams_str)}</b>", body_text),
        ])

        student_table = Table(student_data, colWidths=[180, 180, 180])
        student_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FAF6F2")),
            ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#E5DCD4")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#ECE2D8")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ]))
        elements.append(student_table)
        elements.append(Spacer(1, 10))

        # --- Critical Profile & Visa Risk Alerts (What-If / Edge-Case Guardrails) ---
        from app.services.domain_taxonomy import DomainTaxonomy
        qual_raw_stream = (getattr(acad, "stream_specialisation", None) or "").strip() if acad else ""
        qual_raw_deg = (getattr(acad, "highest_qualification", None) or "").lower() if acad else ""
        pdf_track = (
            "CLASS_10" if "10th" in qual_raw_deg
            else ("PU_12" if ("12th" in qual_raw_deg or "puc" in qual_raw_deg) else ("MBA" if re.search(r"\bmba\b", (course_str or "").lower()) else "POSTGRADUATE"))
        )
        bg_mismatch, bg_mismatch_msg = DomainTaxonomy.check_background_mismatch(qual_raw_stream, course_str, pdf_track)
        has_critical_gap = bool(acad and eff_gap_yrs >= 5.0 and work_mo < 12 and not gap_note_txt)
        has_unexp_gap = bool(acad and eff_gap_yrs >= 1.5 and work_mo < 12 and not gap_note_txt)

        critical_alerts = []
        if has_critical_gap:
            critical_alerts.append(
                f"<b>Critical Study Gap ({eff_gap_yrs:.1f} Years Unexplained, 0–11 Mo Exp):</b> "
                "High visa refusal / credibility risk across UK (UKVI), Australia (GS/Subclass 500), Canada (IRCC), Ireland, and US. "
                "No employment, medical, or documentary record is on file. Admission Head review is mandatory before applying; "
                "verify only authentic records (work, self-employment/GST, family business, competitive exam prep, or hospital/medical proof) — never fabricate gap certificates."
            )
        elif has_unexp_gap:
            critical_alerts.append(
                f"<b>Study Gap Alert ({eff_gap_yrs:.1f} Years Unexplained):</b> "
                "Universities and embassies require written justification and authentic supporting proof (employment, freelance, exam prep, or medical records)."
            )
        elif acad and eff_gap_yrs > 10.0:
            critical_alerts.append(
                f"<b>Extended Gap ({eff_gap_yrs:.1f} Years Since Graduation):</b> "
                "Exceeds standard 10-year admission tolerance; attach full employment chronology and confirm mature-applicant acceptance with each university."
            )
        if bg_mismatch and bg_mismatch_msg:
            critical_alerts.append(
                f"<b>Prerequisite / Stream Mismatch:</b> {_clean_text(bg_mismatch_msg)}"
            )
        if active_bl > 0:
            critical_alerts.append(
                f"<b>Active Backlogs ({active_bl} Pending):</b> Must be cleared prior to unconditional offer and visa filing (conditional applications only)."
            )
        elif total_bl >= 5:
            critical_alerts.append(
                f"<b>High Backlog History ({total_bl} Cleared):</b> Attach Consolidated Transcript, all attempt marksheets, and Backlog Summary Certificate; Top-100 cutoffs may reject."
            )
        if acad and 0.0 < eff_pct < 55.0:
            critical_alerts.append(
                f"<b>Low Academic Score ({eff_pct:.1f}%):</b> Below standard direct-entry cutoffs; route to Pathway / Foundation / Pre-Master's or Postgraduate Diploma options."
            )
        if not has_completed_eng:
            critical_alerts.append(
                "<b>English Proficiency Missing:</b> No completed IELTS / PTE / TOEFL / Duolingo score on file; offers remain conditional until test results are submitted."
            )
        if p_stat in {"NOT_AVAILABLE", "EXPIRED_RENEWING"} or p_val == "UNDER_6M":
            critical_alerts.append(
                f"<b>Passport Readiness ({passport_human}):</b> Valid passport with 6+ months remaining validity is required before CAS/CoE/LOA/I-20 issuance and visa filing."
            )

        if critical_alerts:
            alert_html = (
                "<font color='#9A3412'><b>PROFILE &amp; VISA RISK ALERTS (ACTION REQUIRED)</b></font><br/>"
                + "<br/>".join(f"• {a}" for a in critical_alerts)
            )
            alert_box = Table([[Paragraph(alert_html, body_text)]], colWidths=[540])
            alert_box.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF7ED")),
                ("BOX", (0, 0), (-1, -1), 0.9, colors.HexColor("#EA580C")),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]))
            elements.append(alert_box)
            elements.append(Spacer(1, 11))
        else:
            elements.append(Spacer(1, 3))

        # --- Saved or Estimated Education Loan Plan (Loan Vidya) ---
        from app.services.currency_service import CurrencyService
        from app.services.accommodation_service import AccommodationService
        deduped_recs = []
        if approved_recommendations:
            seen_base_unis = set()
            for rec in approved_recommendations:
                u_name = (rec.course.university.name or "").strip().lower()
                base_u = u_name.split(",")[0].split(" - ")[0].strip()
                if base_u in seen_base_unis:
                    continue
                seen_base_unis.add(base_u)
                deduped_recs.append(rec)

        loan_plan = getattr(fin, "loan_plan_details", None) if fin else None
        lp = (loan_plan if isinstance(loan_plan, dict) else {}) if fin else {}
        l_amt = float(lp.get("loan_amount_inr") or (fin.loan_amount_needed_inr if fin else 0) or 0)
        if fin and l_amt <= 0 and loan_req:
            max_loan_gap = 0.0
            max_loan_uni = deduped_recs[0].course.university.name if deduped_recs else "Selected Program"
            for rec in deduped_recs:
                top_c = rec.course
                top_u = top_c.university
                top_tuition = (
                    CurrencyService.convert(float(top_c.annual_tuition_fee), top_c.tuition_fee_currency, "INR")
                    if (getattr(top_c, "annual_tuition_fee", None) and float(top_c.annual_tuition_fee) > 0 and getattr(top_c, "tuition_fee_currency", None))
                    else float(top_c.annual_tuition_fee_inr or 0.0)
                )
                top_acc = AccommodationService.get_live_accommodation_benchmark(
                    country=top_u.country or "United Kingdom",
                    city=getattr(top_u, "city", None) or "Central",
                    university_name=top_u.name or "",
                )
                yr1_tot = top_tuition + float(top_acc.get("total_living_annual_inr") or 1200000.0)
                dur_y = max(1.0, float(getattr(top_c, "duration_months", None) or 12) / 12.0)
                full_tot = yr1_tot * dur_y
                gap = max(0.0, full_tot - budget_inr)
                if gap > max_loan_gap:
                    max_loan_gap = gap
                    max_loan_uni = top_u.name or max_loan_uni
            l_amt = max_loan_gap if max_loan_gap >= 300000.0 else 0.0
            lp = dict(lp)
            lp.setdefault("university_name", max_loan_uni)
        if fin and (l_amt >= 300000.0 or (loan_plan and l_amt > 0)):
            l_type_raw = str(lp.get("loan_type") or ("SECURED" if has_collat else "UNSECURED")).upper()
            l_type_label = (
                "Property Collateral" if l_type_raw == "SECURED"
                else ("FD / Liquid Security" if l_type_raw == "FD" else "Non-Collateral")
            )
            l_rate = float(lp.get("interest_rate") or (9.0 if l_type_raw in {"SECURED", "FD"} else 11.5))
            l_tenure = int(lp.get("tenure_years") or (15 if l_type_raw in {"SECURED", "FD"} else 12))
            l_emi = lp.get("estimated_emi_inr")
            l_total = lp.get("total_repayment_inr")
            if not l_emi and l_amt > 0:
                r_m = (l_rate / 12.0) / 100.0
                n_m = l_tenure * 12
                l_emi = (l_amt * r_m * ((1 + r_m) ** n_m)) / (((1 + r_m) ** n_m) - 1) if r_m > 0 else (l_amt / n_m)
                l_total = l_emi * n_m
            l_uni = lp.get("university_name") or (deduped_recs[0].course.university.name if deduped_recs else "Selected Program")
            emi_str = f"{_format_inr(float(l_emi))} / mo" if l_emi else "Calculate in Portal"
            tot_str = _format_inr(float(l_total)) if l_total else "Depends on moratorium"

            elements.append(Paragraph("Education Loan Plan (Loan Vidya)", section_heading))
            elements.append(Spacer(1, 4))
            loan_rows = [
                [
                    Paragraph(f"<font color='#78716c'>Loan Amount</font><br/><b>{_clean_text(_format_inr(l_amt))}</b>", body_text),
                    Paragraph(f"<font color='#78716c'>Loan Type</font><br/><b>{_clean_text(l_type_label)}</b>", body_text),
                    Paragraph(f"<font color='#78716c'>Rate &amp; Tenure</font><br/><b>{l_rate}% p.a. | {l_tenure} Yrs</b>", body_text),
                ],
                [
                    Paragraph(f"<font color='#78716c'>Estimated Monthly EMI</font><br/><b>{_clean_text(emi_str)}</b>", body_text),
                    Paragraph(f"<font color='#78716c'>Total Repayment</font><br/><b>{_clean_text(tot_str)}</b>", body_text),
                    Paragraph(f"<font color='#78716c'>Partner &amp; Flexibility</font><br/><b>Loan Vidya (0% pre-closure after 6m)</b>", body_text),
                ],
            ]
            if lp.get("university_name") or deduped_recs:
                loan_rows.append([
                    Paragraph(f"<font color='#78716c'>Benchmark University</font><br/><b>{_clean_text(str(l_uni))}</b>", body_text),
                    Paragraph("<font color='#78716c'>Moratorium Note</font><br/>Indicative EMI excludes study-period moratorium interest.", body_text),
                    Paragraph("", body_text),
                ])
            loan_table = Table(loan_rows, colWidths=[180, 180, 180])
            loan_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EFF8F6")),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#7DC1B1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D2EAE4")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]))
            elements.append(loan_table)
            elements.append(Spacer(1, 13))

        # --- Section 1: Counsellor Intelligence & Profile Evaluation ---
        if assessment:
            elements.append(Paragraph("1. Profile & Counsellor Assessment", section_heading))
            elements.append(Spacer(1, 5))

            raw_str_items = assessment.strengths_analysis if isinstance(assessment.strengths_analysis, list) else []
            str_items = []
            for x in raw_str_items:
                s_txt = re.sub(r"\ba\s+(8\d%|11%|18%)", r"an \1", str(x))
                sl = s_txt.lower()
                m_gmat = re.search(r"gmat[^\d]{0,20}(\d{3})", s_txt, re.I)
                if m_gmat and int(m_gmat.group(1)) < 600:
                    continue
                if not has_completed_eng and any(k in sl for k in ("english proficiency", "no language barrier", "language barriers", "strong english", "valid ielts", "valid english")):
                    continue
                if bg_mismatch and any(k in sl for k in ("relevant coursework", "relevant background", "relevant degree", "strong background in", "passionate about")):
                    continue
                str_items.append(s_txt)
            raw_opp_items = list(assessment.opportunities_analysis) if isinstance(assessment.opportunities_analysis, list) else []
            opp_items = []
            for o in raw_opp_items:
                ol = str(o).lower()
                if not has_completed_eng and any(k in ol for k in ("english proficiency", "no language barrier", "language barriers", "strong english", "valid ielts")):
                    continue
                if has_critical_gap and any(k in ol for k in ("only one step", "needing only one step", "one step to be accepted", "strong direct")):
                    continue
                opp_items.append(str(o))
            if not str_items:
                if eff_pct > 0:
                    str_items.append(f"Academic score of {eff_pct:.1f}% meets baseline percentage cutoffs across matched universities.")
                if budget_inr > 0:
                    str_items.append(f"Declared budget of INR {budget_inr/100000.0:.1f}L supports tuition and living planning.")
                if p_stat == "VALID":
                    str_items.append(f"Passport status ({passport_human}) is valid for admissions and visa filing.")
            if not opp_items:
                if has_critical_gap:
                    opp_items.append("Conditional pathways remain viable once Admission Head verifies authentic gap documentation and English test scores.")
                else:
                    opp_items.append("Priority Round-1 applications with tailored SOP improve scholarship and seat confirmation odds.")
            risk_items = []
            seen_risk_topics = set()
            if has_critical_gap:
                risk_items.append(f"Critical study gap ({eff_gap_yrs:.1f} yrs unexplained, {work_mo} mo exp): high visa refusal risk; Admission Head review mandatory before applying.")
                seen_risk_topics.add("gap")
            elif has_unexp_gap:
                risk_items.append(f"Unexplained study gap ({eff_gap_yrs:.1f} yrs): prepare written chronology and authentic supporting proof.")
                seen_risk_topics.add("gap")
            if bg_mismatch and bg_mismatch_msg:
                risk_items.append(bg_mismatch_msg)
                seen_risk_topics.add("mismatch")
            if not has_completed_eng:
                risk_items.append("English proficiency test missing: complete IELTS / PTE / TOEFL / Duolingo before unconditional offer.")
                seen_risk_topics.add("english")
            for x in (assessment.risks_analysis if isinstance(assessment.risks_analysis, list) else []):
                rx = str(x).strip()
                rl = rx.lower()
                if not rx or "lower admission in less competitive" in rl:
                    continue
                if "gap" in seen_risk_topics and "study gap" in rl:
                    continue
                if "mismatch" in seen_risk_topics and ("mismatch" in rl or "prerequisite" in rl):
                    continue
                if "english" in seen_risk_topics and ("english exam" in rl or "english proficiency" in rl):
                    continue
                if "cleared backlog" in rl and any("cleared backlog" in prev.lower() for prev in risk_items):
                    continue
                risk_items.append(rx)
            risk_joined = " ".join(risk_items).lower()
            if loan_req and l_amt > 0 and "funding" not in risk_joined and "loan" not in risk_joined:
                risk_items.append(f"Funding plan: benchmark program requires up to INR {l_amt/100000.0:.1f}L via {funding_mode_str}; initiate bank valuation early.")
            if any(float(getattr(r.course, "duration_months", 12) or 12) >= 24 for r in deduped_recs) and "multi-year" not in risk_joined:
                risk_items.append("Multi-year commitment: confirm full 2-year tuition + living funding, not just Year 1.")
            if any("united kingdom" in (getattr(r.course.university, "country", "") or "").lower() for r in deduped_recs) and "28" not in risk_joined:
                risk_items.append("UKVI compliance: self-funded bank balance must season for 28 consecutive days before visa filing.")
            if (getattr(acad, "work_experience_months", 0) or 0) <= 0:
                str_items = [s for s in str_items if "work experience" not in str(s).lower()]
            rec_cats = {(getattr(r, "category", "") or "").upper() for r in (approved_recommendations or [])}
            if rec_cats == {"SAFE"}:
                opp_items = [("Strong direct-entry SAFE matches available" if "safe and moderate" in str(o).lower() else o) for o in opp_items]

            swot_rows = []
            if str_items:
                bullets = "<br/>".join([f"• {_clean_text(s)}" for s in str_items[:3]])
                swot_rows.append([
                    Paragraph("<font color='#246b5c'><b>Strengths</b></font>", body_text),
                    Paragraph(bullets, body_text),
                ])
            if opp_items:
                bullets = "<br/>".join([f"• {_clean_text(o)}" for o in opp_items[:2]])
                swot_rows.append([
                    Paragraph("<font color='#2563EB'><b>Opportunities</b></font>", body_text),
                    Paragraph(bullets, body_text),
                ])
            if risk_items:
                bullets = "<br/>".join([f"• {_clean_text(r)}" for r in risk_items[:5]])
                swot_rows.append([
                    Paragraph("<font color='#C2410C'><b>Risks &amp; Action</b></font>", body_text),
                    Paragraph(bullets, body_text),
                ])

            if swot_rows:
                swot_table = Table(swot_rows, colWidths=[102, 438])
                swot_style = [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFFFFF")),
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#FAF6F2")),
                    ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#E5DCD4")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#EFE7DF")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
                swot_table.setStyle(TableStyle(swot_style))
                elements.append(swot_table)
                elements.append(Spacer(1, 13))

        # --- Section 2: University & Program Shortlist ---
        shortlist_title = (
            "2. Approved University & Program Shortlist"
            if is_certified
            else "2. Recommended University & Program Shortlist"
        )
        elements.append(Paragraph(shortlist_title, section_heading))
        elements.append(Spacer(1, 5))

        uni_rows = [[
            Paragraph("<b>Tier</b>", tbl_header),
            Paragraph("<b>University &amp; Country</b>", tbl_header),
            Paragraph("<b>Program</b>", tbl_header),
            Paragraph("<b>Annual Tuition</b>", tbl_header),
        ]]

        if deduped_recs:
            for rec in deduped_recs:
                course = rec.course
                uni = course.university
                tier_raw = (rec.category or "MATCH").upper()
                tier_fg, _ = _TIER_BADGES.get(tier_raw, ("#44403c", "#f5f5f4"))
                tier_label = (
                    "Action Req."
                    if (has_critical_gap and tier_raw in {"POTENTIALLY_ELIGIBLE", "BOOST"})
                    else _TIER_LABELS.get(tier_raw, tier_raw.replace("_", " ").title())
                )
                live_inr = (
                    CurrencyService.convert(float(course.annual_tuition_fee), course.tuition_fee_currency, "INR")
                    if (getattr(course, "annual_tuition_fee", None) and float(course.annual_tuition_fee) > 0 and getattr(course, "tuition_fee_currency", None))
                    else float(course.annual_tuition_fee_inr or 0.0)
                )
                acc_bench = AccommodationService.get_live_accommodation_benchmark(
                    country=uni.country or "United Kingdom",
                    city=getattr(uni, "city", None) or "Central",
                    university_name=uni.name or "",
                )
                yr1_living_inr = float(acc_bench.get("total_living_annual_inr") or 1200000.0)
                yr1_coa_inr = live_inr + yr1_living_inr
                dur_months = int(getattr(course, "duration_months", None) or 12)
                dur_years = max(1.0, dur_months / 12.0)
                full_coa_inr = yr1_coa_inr * dur_years

                inr_str = _format_inr(live_inr)
                local_curr = (getattr(course, "tuition_fee_currency", None) or "").strip()
                local_amt = getattr(course, "annual_tuition_fee", None)
                local_note = f"<br/><font color='#78716c'>{_clean_text(local_curr)} {float(local_amt):,.0f} / yr</font>" if (local_curr and local_amt) else ""

                budget_flag = ""
                if budget_inr > 0 and yr1_coa_inr > effective_cap_inr:
                    over_l = (yr1_coa_inr - effective_cap_inr) / 100000.0
                    budget_flag = f"<br/><font color='#b45309'><b>Over Budget (+INR {over_l:.1f}L above cap)</b></font>"
                elif budget_inr > 0 and loan_req and yr1_coa_inr > budget_inr:
                    loan_need_l = (yr1_coa_inr - budget_inr) / 100000.0
                    if dur_years > 1.1 and full_coa_inr > effective_cap_inr:
                        collat_note = " (Collateral Loan Needed)" if not has_collat and full_coa_inr > 5000000.0 else ""
                        budget_flag = f"<br/><font color='#b45309'>Loan Needed: INR {loan_need_l:.1f}L Yr-1 | {dur_years:.1f}-Yr Total ~INR {full_coa_inr/100000.0:.1f}L{collat_note}</font>"
                    else:
                        budget_flag = f"<br/><font color='#0f766e'>Loan Covered (Est. Loan: INR {loan_need_l:.1f}L)</font>"
                elif budget_inr > 0 and dur_years > 1.1 and full_coa_inr > effective_cap_inr:
                    budget_flag = f"<br/><font color='#b45309'>{dur_years:.1f}-Yr Total ~INR {full_coa_inr/100000.0:.1f}L (Multi-Yr Funding)</font>"

                uni_rows.append([
                    Paragraph(f"<font color='{tier_fg}'><b>{_clean_text(tier_label)}</b></font>", body_text),
                    Paragraph(f"<b>{_clean_text(uni.name)}</b><br/><font color='#78716c'>{_clean_text(uni.country)}</font>", body_text),
                    Paragraph(_clean_text(course.course_name), body_text),
                    Paragraph(f"<b>{_clean_text(inr_str)}</b>{local_note}{budget_flag}", body_text),
                ])
        else:
            uni_rows.append([
                Paragraph("-", body_text),
                Paragraph("No university recommendations finalised yet.", small_muted),
                Paragraph("-", body_text),
                Paragraph("-", body_text),
            ])

        uni_table = Table(uni_rows, colWidths=[68, 172, 195, 105], repeatRows=1)
        uni_style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#292524")),
            ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#D6CFC7")),
            ("INNERGRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#EAE2DA")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ]
        for idx in range(1, len(uni_rows)):
            if idx % 2 == 0:
                uni_style.append(("BACKGROUND", (0, idx), (-1, idx), colors.HexColor("#FAF6F2")))
        uni_table.setStyle(TableStyle(uni_style))
        elements.append(uni_table)
        elements.append(Spacer(1, 14))

        # --- Section 3: Step-by-Step 20-Stage Admission & Visa Plan ---
        elements.append(Paragraph("3. Step-by-Step Admission & Visa Plan", section_heading))
        elements.append(Spacer(1, 5))

        task_rows = [[
            Paragraph("<b>Step &amp; Milestone</b>", tbl_header),
            Paragraph("<b>Owner</b>", tbl_header),
            Paragraph("<b>Target Window</b>", tbl_header),
            Paragraph("<b>Status</b>", tbl_header),
        ]]

        raw_tasks = list(roadmap.tasks) if (roadmap and roadmap.tasks) else []
        tasks_list = sorted(raw_tasks, key=_task_sort_key)

        shortlisted_countries = {
            ((getattr(getattr(getattr(r, "course", None), "university", None), "country", None) or "").strip().lower())
            for r in (approved_recommendations or [])
        }
        doc_tokens = []
        if "united kingdom" in shortlisted_countries:
            doc_tokens.append("CAS")
        if "australia" in shortlisted_countries:
            doc_tokens.append("CoE")
        if "canada" in shortlisted_countries:
            doc_tokens.append("LOA")
        if "united states" in shortlisted_countries:
            doc_tokens.append("I-20")
        visa_doc_label = " / ".join(doc_tokens) if doc_tokens else "Offer Confirmation / Visa Letter"
        passport_already_valid = (
            (getattr(student, "passport_status", None) or "").upper() == "VALID"
            and p_val in {"VALID_1_2Y", "VALID_2_4Y", "VALID_5_10Y"}
        )
        english_already_met = False
        for ex in (getattr(student, "examinations", None) or []):
            if (getattr(ex, "status", None) or "").upper() != "COMPLETED" or getattr(ex, "overall_score", None) is None:
                continue
            et = (getattr(ex, "exam_type", None) or "").upper()
            sc = float(ex.overall_score or 0.0)
            if ("IELTS" in et and sc >= 6.0) or ("PTE" in et and sc >= 55.0) or ("TOEFL" in et and sc >= 80.0) or ("DUOLINGO" in et and sc >= 110.0) or ("DET" in et and sc >= 110.0):
                english_already_met = True
                break

        if tasks_list:
            step_num = 1
            for t in tasks_list:
                raw_stage = str(t.stage_name or "").strip()
                raw_title = str(t.task_title or "").strip()
                combo_low = f"{raw_stage} {raw_title}".lower()
                if passport_already_valid and ("apply for passport" in combo_low or "passport renewal" in combo_low or "new passport" in combo_low):
                    continue
                if english_already_met and ("examination preparation" in combo_low or "examination completion" in combo_low):
                    continue
                clean_stage = re.sub(r"^\d+[A-Za-z]?\.\s*", "", raw_stage)
                clean_stage = re.sub(r"\bCAS\s*/\s*(?:LOA\s*/\s*CoE|[I1]-20)\b", visa_doc_label, clean_stage, flags=re.IGNORECASE)
                clean_stage = re.sub(r"\s*\(Offer Confirmation\s*/\s*Visa Letter\)", "", clean_stage, flags=re.IGNORECASE)
                clean_stage = clean_stage.replace("Visa Letter (Visa Letter)", "Visa Letter").strip()
                clean_title = re.sub(r"\bCAS\s*/\s*(?:LOA\s*/\s*CoE|[I1]-20)\b", visa_doc_label, raw_title, flags=re.IGNORECASE)

                owner_lbl = _OWNER_LABELS.get((t.owner_type or "").upper(), (t.owner_type or "Student").title())
                eff_start = t.start_date
                eff_due = t.due_date
                eff_status = (t.status or "").upper()
                if eff_status == "COMPLETED" and eff_start and eff_start > datetime.now().date():
                    eff_status = "IN_PROGRESS"
                status_lbl, status_fg = _STATUS_LABELS.get(eff_status, ("Scheduled", "#78716c"))
                window_str = f"{eff_start.strftime('%d %b %Y')} - {eff_due.strftime('%d %b %Y')}"

                task_rows.append([
                    Paragraph(f"<b>{step_num}. {_clean_text(clean_stage)}</b><br/><font color='#57534e'>{_clean_text(clean_title)}</font>", body_text),
                    Paragraph(_clean_text(owner_lbl), body_text),
                    Paragraph(_clean_text(window_str), small_muted),
                    Paragraph(f"<font color='{status_fg}'><b>{_clean_text(status_lbl)}</b></font>", body_text),
                ])
                step_num += 1
        else:
            task_rows.append([
                Paragraph("Timeline milestones are being prepared for this intake.", small_muted),
                Paragraph("-", body_text),
                Paragraph("-", body_text),
                Paragraph("-", body_text),
            ])

        task_table = Table(task_rows, colWidths=[275, 70, 122, 73], repeatRows=1)
        task_style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#FC7133")),
            ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#E5DCD4")),
            ("INNERGRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#EAE2DA")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ]
        for idx in range(1, len(task_rows)):
            if idx % 2 == 0:
                task_style.append(("BACKGROUND", (0, idx), (-1, idx), colors.HexColor("#FAF6F2")))
        task_table.setStyle(TableStyle(task_style))
        elements.append(task_table)
        elements.append(Spacer(1, 14))

        # --- Section 4: Compliance & Advisory Disclaimer Box ---
        disclaimer_para = (
            "<b>IMPORTANT NOTICE &amp; COMPLIANCE DISCLAIMER</b><br/>"
            "This study-abroad roadmap is compiled by Learn Overseas using published institutional admission "
            "requirements and student-declared credentials. Neither university admission nor visa approval is guaranteed; "
            "final decisions rest exclusively with the respective university admissions committees and sovereign immigration "
            "authorities. Tuition fees, loan rates, living costs, and foreign exchange rates are indicative and subject to change."
        )
        disclaimer_box = Table([[Paragraph(disclaimer_para, disclaimer_style)]], colWidths=[540])
        disclaimer_box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FAF6F2")),
            ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#D6CFC7")),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ]))
        elements.append(disclaimer_box)

        doc.build(elements, canvasmaker=_NumberedCanvas)
        buffer.seek(0)
        return buffer.getvalue()
