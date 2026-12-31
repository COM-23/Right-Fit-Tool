import io
import os
import re
from datetime import datetime, date, timedelta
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
    sub_b = 1 if re.match(r"^\s*\d+[A-Za-z]\b", stage) else 0
    start_dt = getattr(task, "start_date", None)
    return (stage_num, sub_b, start_dt or datetime.max.date(), str(getattr(task, "task_title", "")))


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
            spaceAfter=5,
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
        elements.append(Spacer(1, 5))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#FC7133"), spaceAfter=7))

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
        from app.services.dynamic_rules import compute_loan_cap_inr, LOAN_CAP_SECURED_MAX_INR
        effective_cap_inr = budget_inr + (compute_loan_cap_inr(has_collat, True) if loan_req else budget_inr * 0.10)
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

        from app.services.domain_taxonomy import DomainTaxonomy
        from app.services.eligibility_engine import EligibilityEngine
        from app.services.evaluation_snapshot import build_evaluation_snapshot
        from app.services.visa_floors import get_visa_floor_annual_local

        deduped_recs, eval_snapshot = build_evaluation_snapshot(
            student,
            approved_recommendations or [],
            assessment,
        )

        shortlist_count_lbl = f"{len(deduped_recs)} {'University' if len(deduped_recs) == 1 else 'Universities'}"
        raw_cand_name = f"{student.first_name or ''} {student.last_name or ''}".strip()
        disp_cand_name = " ".join(w if (len(w) <= 3 and w.isupper()) else (w[:1].upper() + w[1:] if w.islower() else w) for w in raw_cand_name.split())
        student_data = [
            [
                Paragraph(f"<font color='#78716c'>Candidate Name</font><br/><b>{_clean_text(disp_cand_name)}</b>", body_text),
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
                Paragraph(f"<font color='#78716c'>Shortlisted Programs</font><br/><b>{shortlist_count_lbl}</b>", body_text),
            ],
        ]

        # Derive honest profile risk facts (study gap, work exp, backlogs, exam scores)
        cur_year = datetime.now().year
        comp_yr = getattr(acad, "completion_year", None) if acad else None
        work_mo = int(getattr(acad, "work_experience_months", 0) or 0) if acad else 0
        declared_gap = float(getattr(acad, "academic_gap_years", 0.0) or 0.0) if acad else 0.0
        from app.services.eligibility_engine import EligibilityEngine
        acad_status_pdf = EligibilityEngine.resolve_academic_status(acad)
        is_pursuing_pdf = (acad_status_pdf == "PURSUING")
        inferred_gap = 0.0
        if (not is_pursuing_pdf) and comp_yr and 1990 <= int(comp_yr) < cur_year:
            net_unacc = (cur_year - int(comp_yr)) - (work_mo / 12.0)
            if net_unacc >= 2.0:
                inferred_gap = round(net_unacc, 1)
        eff_gap_yrs = declared_gap if is_pursuing_pdf else max(declared_gap, inferred_gap)
        gap_note_txt = (getattr(acad, "gap_explanation", None) or "").strip() if acad else ""
        active_bl = int(getattr(acad, "active_backlogs", 0) or 0) if acad else 0
        total_bl = int(getattr(acad, "total_backlogs_history", 0) or 0) if acad else 0
        eff_pct = (
            float(acad.undergraduate_percentage)
            if (acad and acad.undergraduate_percentage is not None)
            else (float(acad.twelfth_percentage) if (acad and getattr(acad, "twelfth_percentage", None) is not None) else 0.0)
        )

        if comp_yr:
            if is_pursuing_pdf:
                grad_gap_str = f"{int(comp_yr)} (Still Studying — Final Year)"
            else:
                gap_suffix = f" (Passed Out | {eff_gap_yrs:.1f} Yrs Gap{' - Documented' if gap_note_txt else (' - Unexplained' if eff_gap_yrs >= 1.0 and work_mo < 12 else '')})" if eff_gap_yrs >= 0.5 else " (Passed Out | No Major Gap)"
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
                ex_lbl = f"{ex_tp} {float(ex_sc):g}"
                if ex_tp == "IELTS":
                    _sp = [
                        ("L", getattr(ex, "score_sub_listening", None)),
                        ("R", getattr(ex, "score_sub_reading", None)),
                        ("W", getattr(ex, "score_sub_writing", None)),
                        ("S", getattr(ex, "score_sub_speaking", None)),
                    ]
                    _vs = [f"{k}:{float(v):g}" for k, v in _sp if v is not None]
                    if _vs:
                        ex_lbl += f" ({' '.join(_vs)})"
                exam_bits.append(ex_lbl)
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
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ]))
        elements.append(student_table)
        elements.append(Spacer(1, 6))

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
        has_unexp_gap = bool(acad and not gap_note_txt and ((eff_gap_yrs >= 1.5 and work_mo < 12) or eff_gap_yrs >= 2.0))

        critical_alerts = []
        if roadmap and getattr(roadmap, "target_departure_date", None):
            dep_dt = roadmap.target_departure_date
            dep_days = (dep_dt - datetime.now().date()).days
            if dep_days < 90:
                when_txt = f"{dep_days} days remaining" if dep_days >= 0 else f"{abs(dep_days)} days past target departure"
                critical_alerts.append(
                    f"<b>Imminent / Past Intake Alert ({_clean_text(target_intake_str)} — {when_txt}):</b> "
                    "Less than 90 days remain before departure, which is typically insufficient for document collection, offers, loan sanction, and student visa filing. "
                    "Defer target intake to Fall 2027 or Spring 2028 unless an offer and visa filing are already underway."
                )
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

        is_phd_pdf = bool(re.search(r"\b(phd|ph\.d\.|doctorate|dphil|doctor of philosophy)\b", (course_str or "").lower()))
        loan_bench = eval_snapshot.get("loan_benchmark") or {}
        l_amt = float(loan_bench.get("loan_amount_inr") or 0.0)
        lp = dict(loan_bench) if loan_bench else {}
        if fin and l_amt > 0:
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
            elements.append(Spacer(1, 2))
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
                mora_txt = "Indicative EMI excludes study-period moratorium interest."
                if l_amt > 15000000.0:
                    mora_txt += " Exceeds INR 1.5 Cr secured cap — combine scholarships / funded stipends."
                elif is_phd_pdf:
                    mora_txt += " Most PhDs offer funded studentships, GTA/GRA stipends, or fee waivers — confirm funding before taking a full loan."
                loan_rows.append([
                    Paragraph(f"<font color='#78716c'>Benchmark University</font><br/><b>{_clean_text(str(l_uni).replace('`', chr(39)))}</b>", body_text),
                    Paragraph(f"<font color='#78716c'>Moratorium &amp; Funding Note</font><br/>{_clean_text(mora_txt)}", body_text),
                    Paragraph("", body_text),
                ])
            loan_table = Table(loan_rows, colWidths=[180, 180, 180])
            loan_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EFF8F6")),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#7DC1B1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D2EAE4")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ]))
            elements.append(loan_table)
            elements.append(Spacer(1, 8))

        # --- Section 1: Counsellor Intelligence & Profile Evaluation ---
        if assessment:
            elements.append(Paragraph("1. Profile & Counsellor Assessment", section_heading))
            elements.append(Spacer(1, 5))

            raw_str_items = assessment.strengths_analysis if isinstance(assessment.strengths_analysis, list) else []
            str_items = []
            for x in raw_str_items:
                s_txt = re.sub(r"\ba\s+(8\d%|11%|18%)", r"an \1", str(x))
                sl = s_txt.lower()
                if "gmat" in sl and any(k in (course_str or "").lower() for k in ("computer", "ai", "artificial", "data", "software", "computing")):
                    continue
                if 0.0 < eff_pct < 62.0 and any(k in sl for k in ("solid academic", "strong academic", "high academic", "excellent academic", "impressive academic")):
                    continue
                if (eff_pct < 70.0 or not has_completed_eng) and any(k in sl for k in ("unrestricted eligibility", "uk tier 1")):
                    continue
                m_gmat = re.search(r"gmat[^\d]{0,20}(\d{3})", s_txt, re.I)
                if m_gmat and int(m_gmat.group(1)) < 600:
                    continue
                if not has_completed_eng and any(k in sl for k in ("english proficiency", "no language barrier", "language barriers", "strong english", "valid ielts", "valid english")):
                    continue
                if bg_mismatch and any(k in sl for k in ("relevant coursework", "relevant background", "relevant degree", "strong background in", "passionate about")):
                    continue
                is_pursuing_pdf = EligibilityEngine.resolve_academic_status(acad) == "PURSUING"
                comp_yr_pdf = getattr(acad, "completion_year", None) if acad else None
                if is_pursuing_pdf and "undergraduate graduation performance" in sl:
                    s_txt = re.sub(
                        r"undergraduate graduation performance",
                        f"current undergraduate standing (final year, expected {comp_yr_pdf or 'TBD'})",
                        s_txt,
                        flags=re.I,
                    )
                elif is_phd_pdf and "undergraduate graduation performance" in sl:
                    s_txt = re.sub(r"undergraduate graduation performance", "prior degree performance", s_txt, flags=re.I)
                str_items.append(s_txt)
            raw_opp_items = list(assessment.opportunities_analysis) if isinstance(assessment.opportunities_analysis, list) else []
            opp_items = []
            for o in raw_opp_items:
                ol = str(o).lower()
                if not has_completed_eng and any(k in ol for k in ("english proficiency", "no language barrier", "language barriers", "strong english", "valid ielts")):
                    continue
                if has_critical_gap and any(k in ol for k in ("only one step", "needing only one step", "one step to be accepted", "strong direct")):
                    continue
                # Drop stale hardcoded stay-back bullets; live shortlist-driven PSW bullet is appended below
                if "stay-back post-study work permits" in ol or "post-study work rights across shortlisted" in ol:
                    continue
                opp_items.append(str(o))
            if not str_items:
                if eff_pct > 0:
                    str_items.append(f"Academic score of {eff_pct:.1f}% meets baseline percentage cutoffs across matched universities.")
                if budget_inr > 0:
                    str_items.append(f"Declared budget of INR {budget_inr/100000.0:.1f}L supports tuition and living planning.")
                if p_stat == "VALID":
                    str_items.append(f"Passport status ({passport_human}) is valid for admissions and visa filing.")
            # Always credit strong completed English scores (e.g. TOEFL 110 / IELTS 7.0+)
            if not any(any(k in str(s).lower() for k in ("toefl", "ielts", "pte", "duolingo")) for s in str_items):
                for ex in (getattr(student, "examinations", None) or []):
                    if (getattr(ex, "status", None) or "").upper() != "COMPLETED" or getattr(ex, "overall_score", None) is None:
                        continue
                    et = (getattr(ex, "exam_type", None) or "").upper()
                    sc = float(ex.overall_score or 0.0)
                    if "TOEFL" in et and sc >= 95:
                        str_items.insert(0, f"Strong English proficiency: TOEFL iBT {sc:g} clears direct-entry language cutoffs across shortlisted destinations.")
                        break
                    if "IELTS" in et and sc >= 7.0:
                        str_items.insert(0, f"Strong English proficiency: IELTS {sc:.1f} clears direct-entry language cutoffs across shortlisted destinations.")
                        break
                    if "PTE" in et and sc >= 65:
                        str_items.insert(0, f"Strong English proficiency: PTE {sc:g} clears direct-entry language cutoffs across shortlisted destinations.")
                        break
                    if ("DUOLINGO" in et or "DET" in et) and sc >= 125:
                        str_items.insert(0, f"Strong English proficiency: Duolingo {sc:g} clears direct-entry language cutoffs.")
                        break
            # Credit strong GMAT Focus (605+ / ~69th pct) or Classic (650+) for Business/MBA/Finance targets (NOT Law LLMs containing 'Management')
            is_law_target_pdf = bool(re.search(r"\b(llm|law|laws|legal|llb)\b", (course_str or "").lower()))
            is_biz_target_pdf = (not is_law_target_pdf) and any(k in (course_str or "").lower() for k in ("mba", "business", "management", "finance", "commerce", "mim"))
            if is_biz_target_pdf and not any("gmat" in str(s).lower() for s in str_items):
                for ex in (getattr(student, "examinations", None) or []):
                    if (getattr(ex, "status", None) or "").upper() != "COMPLETED" or getattr(ex, "overall_score", None) is None:
                        continue
                    if "GMAT" in (getattr(ex, "exam_type", None) or "").upper():
                        sc = int(round(float(ex.overall_score or 0.0)))
                        is_focus = (205 <= sc <= 805 and sc % 10 == 5)
                        if (is_focus and sc >= 605) or (not is_focus and sc >= 650):
                            scale_lbl = "Focus Edition" if is_focus else "Classic"
                            insert_idx = 2 if len(str_items) >= 2 else len(str_items)
                            str_items.insert(insert_idx, f"Competitive aptitude score: GMAT {sc} ({scale_lbl}) strengthens MBA/Management applications.")
                            break
            if not opp_items:
                if has_critical_gap:
                    opp_items.append("Conditional pathways remain viable once Admission Head verifies authentic gap documentation and English test scores.")
                else:
                    opp_items.append("Priority Round-1 applications with tailored SOP improve scholarship and seat confirmation odds.")
            risk_items = []
            seen_risk_topics = set()
            is_pursuing_pdf = EligibilityEngine.resolve_academic_status(acad) == "PURSUING"
            comp_yr_pdf = getattr(acad, "completion_year", None) if acad else None
            if is_pursuing_pdf:
                risk_items.append(
                    f"Conditional offer (still studying, expected {comp_yr_pdf or 'TBD'}): submit Bonafide / Expected Graduation Certificate and maintain GPA with 0 active backlogs to convert to Unconditional Offer."
                )
                seen_risk_topics.add("pursuing")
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
            dur_vals = [
                (36.0 if (is_phd_pdf and float(getattr(r.course, "duration_months", 12) or 12) < 24) else float(getattr(r.course, "duration_months", 12) or 12))
                for r in deduped_recs
            ]
            max_dur_months = max(dur_vals, default=12.0)
            min_dur_months = min(dur_vals, default=12.0)
            if max_dur_months >= 24 and "multi-year" not in risk_joined:
                max_dur_yrs = max_dur_months / 12.0
                dur_lbl = f"{int(round(max_dur_yrs))}" if abs(max_dur_yrs - round(max_dur_yrs)) < 0.15 else f"{max_dur_yrs:.1f}"
                if min_dur_months <= 13:
                    has_mid_dur = any(14 <= d <= 22 for d in dur_vals)
                    mix_lbl = f"12-{int(round(max_dur_months))} mo" if has_mid_dur else f"1-year and {dur_lbl}-year"
                    risk_items.append(f"Duration mix: {mix_lbl} programs shortlisted — confirm full {dur_lbl}-year tuition + living funding for multi-year options.")
                else:
                    risk_items.append(f"Multi-year commitment: confirm full {dur_lbl}-year tuition + living funding, not just Year 1.")
            if any("united kingdom" in (getattr(r.course.university, "country", "") or "").lower() for r in deduped_recs) and "28" not in risk_joined:
                risk_items.append("UKVI compliance: self-funded bank balance must season for 28 consecutive days before visa filing.")
            if (getattr(acad, "work_experience_months", 0) or 0) <= 0:
                str_items = [s for s in str_items if "work experience" not in str(s).lower()]
            rec_cats = {(getattr(r, "category", "") or "").upper() for r in deduped_recs}
            if deduped_recs:
                amb_cnt = sum(1 for r in deduped_recs if (getattr(r, "category", "") or "").upper() in {"AMBITIOUS", "REACH", "COMPETITIVE"})
                mod_cnt = sum(1 for r in deduped_recs if (getattr(r, "category", "") or "").upper() == "MODERATE")
                safe_cnt = sum(1 for r in deduped_recs if (getattr(r, "category", "") or "").upper() == "SAFE")
                cond_cnt = sum(1 for r in deduped_recs if (getattr(r, "category", "") or "").upper() in {"POTENTIALLY_ELIGIBLE", "BOOST"})
                safe_mod_cnt = safe_cnt + mod_cnt
                # Keep Fee verification counts strictly synced with deduped_recs (never stale cached assessment counts)
                ver_27_cnt = sum(1 for r in deduped_recs if str(getattr(r.course, "fee_academic_year", "") or "").strip() == "2027-28")
                prior_cnt = len(deduped_recs) - ver_27_cnt
                risk_items = [
                    (
                        f"Fee verification: {ver_27_cnt} match(es) carry verified 2027-28 data; {prior_cnt} use prior-year/provisional references — confirm net fees and delivery mode on official offer letters."
                        if "fee verification:" in str(rx).lower()
                        else rx
                    )
                    for rx in risk_items
                ]
                # Replace stale cached tier count bullets with live deduped_recs counts
                tier_opp_lines = []
                if safe_cnt > 0:
                    tier_opp_lines.append(f"{safe_cnt} Safe match course(s) identified with comfortable margin above cutoffs.")
                if mod_cnt > 0:
                    tier_opp_lines.append(f"{mod_cnt} Target (Moderate) match course(s) aligned with published requirements.")
                if amb_cnt > 0:
                    if is_phd_pdf:
                        tier_opp_lines.append(f"{amb_cnt} Ambitious PhD/Doctorate option(s) identified — admission depends on supervisor acceptance, research proposal fit, and lab/scholarship funding.")
                    elif safe_cnt == 0 and mod_cnt == 0:
                        tier_opp_lines.append(f"{amb_cnt} Ambitious reach option(s) identified — add Safe/Target backup options before filing.")
                    else:
                        tier_opp_lines.append(f"{amb_cnt} Ambitious reach option(s) available as high-upside applications alongside Safe/Target backups.")
                if cond_cnt > 0:
                    cond_blob_pdf = " ".join(
                        " ".join(str(m) for m in (getattr(r, "missing_requirements", None) or []))
                        for r in deduped_recs
                        if (getattr(r, "category", "") or "").upper() in {"POTENTIALLY_ELIGIBLE", "BOOST"}
                    ).lower()
                    pdf_gap_reasons = []
                    if "work experience" in cond_blob_pdf or "months" in cond_blob_pdf:
                        pdf_gap_reasons.append("work-experience")
                    if any(k in cond_blob_pdf for k in ("ielts", "toefl", "pte", "duolingo", "english", "gmat", "gre")):
                        pdf_gap_reasons.append("exam")
                    if any(k in cond_blob_pdf for k in ("budget", "loan", "fund", "tuition", "collateral")):
                        pdf_gap_reasons.append("financing")
                    cond_blob_no_eng = re.sub(r"\b(?:ielts|toefl|pte|duolingo|gmat|gre)\s+(?:sub[- ])?score\b", "", cond_blob_pdf)
                    if any(k in cond_blob_no_eng for k in ("gpa", "percentage", "grade", "marks", "backlog", "academic")):
                        pdf_gap_reasons.append("academic")
                    pdf_reason_lbl = " / ".join(pdf_gap_reasons) if pdf_gap_reasons else "listed"
                    tier_opp_lines.append(f"{cond_cnt} Conditional / Profile Boost institution(s) unlockable once {pdf_reason_lbl} requirement(s) are met.")
                non_tier_opp = [
                    o for o in opp_items
                    if not any(tok in str(o).lower() for tok in (
                        "safe match course(s)", "target (moderate) match course(s)",
                        "ambitious reach option(s)", "profile boost institution(s)",
                        "profile boost / conditional", "conditional / profile boost",
                        "safe and moderate", "total eligible", "many matched programs",
                    ))
                ]
                opp_items = tier_opp_lines + non_tier_opp
                active_ctrs_pdf = {
                    (getattr(getattr(r.course, "university", None), "country", None) or "").strip().lower()
                    for r in deduped_recs
                }
                uk_psw_pdf = "UK Graduate Route (3 yr for PhD)" if is_phd_pdf else "UK Graduate Route (18 mo from Jan 1, 2027)"
                psw_pdf_map = [
                    ("united kingdom", uk_psw_pdf),
                    ("ireland", "Ireland Stamp 1G (up to 2 yr)"),
                    ("australia", "Australia 485 (2-3 yr)"),
                    ("canada", "Canada PGWP (up to 3 yr)"),
                    ("united states", "US OPT (1 yr, 3 yr STEM)"),
                    ("germany", "Germany Job-Seeker (18 mo)"),
                    ("new zealand", "NZ Post-Study Work (up to 3 yr)"),
                ]
                psw_pdf_items = [lbl for key, lbl in psw_pdf_map if key in active_ctrs_pdf]
                if psw_pdf_items and (getattr(prefs, "post_study_work_priority", "") or "").upper() == "HIGH":
                    opp_items.append(f"Post-study work rights across shortlisted destinations: {', '.join(psw_pdf_items)}.")
            if rec_cats == {"SAFE"}:
                opp_items = [("Strong direct-entry SAFE matches available" if "safe and moderate" in str(o).lower() else o) for o in opp_items]

            raw_weak_items = [str(w).strip() for w in (assessment.weaknesses_analysis if isinstance(assessment.weaknesses_analysis, list) else []) if str(w).strip()]
            weak_items = []
            for w in raw_weak_items:
                if eff_gap_yrs < 0.5 and re.search(r"study\s+gap\s+of\s+0(?:\.0+)?\s*year", w, re.I):
                    continue
                weak_items.append(w)

            # Avoid printing the exact same pursuing/conditional-offer bullet in both Focus Areas and Risks & Action
            if any("conditional offer" in w.lower() and ("pursuing" in w.lower() or "expected" in w.lower()) for w in weak_items):
                risk_items = [
                    rx for rx in risk_items
                    if not ("conditional offer (still studying" in str(rx).lower())
                ]

            # Single-source-of-truth guard: inject critical typed alerts even if saved DB assessment row is stale
            _active_ctrs_norm = {
                (getattr(getattr(r.course, "university", None), "country", None) or "").strip().lower()
                for r in deduped_recs
            }
            from app.services.evaluation_snapshot import _SCHENGEN_COUNTRIES as _PDF_SCHENGEN
            if not (_active_ctrs_norm & _PDF_SCHENGEN):
                _reg_lbls = []
                if "united states" in _active_ctrs_norm:
                    _reg_lbls.append("USA")
                if "ireland" in _active_ctrs_norm:
                    _reg_lbls.append("Ireland")
                if "australia" in _active_ctrs_norm:
                    _reg_lbls.append("Australia")
                if "canada" in _active_ctrs_norm:
                    _reg_lbls.append("Canada")
                if "united kingdom" in _active_ctrs_norm:
                    _reg_lbls.append("UK")
                _reg_repl = "/".join(_reg_lbls) if _reg_lbls else "international"
                risk_items = [
                    re.sub(r"violates\s+USA/Schengen/Ireland\s+visa\s+rules", f"violates {_reg_repl} visa rules", rx, flags=re.I)
                    for rx in risk_items
                ]

            from app.services.dynamic_rules import compute_submission_window as _compute_sub_win_pdf
            _fresh_sub_win = _compute_sub_win_pdf(
                [
                    {
                        "category": getattr(r, "category", None),
                        "fee_lock_deadline": getattr(r.course, "fee_lock_deadline", None),
                        "priority_deadline": getattr(r.course, "priority_deadline", None),
                        "final_deadline": getattr(r.course, "final_deadline", None),
                    }
                    for r in (deduped_recs or [])
                ],
                as_of=datetime.now().date(),
            )
            if _fresh_sub_win.get("earliest_deadline"):
                _cond_tag_pdf = " (conditional option only)" if _fresh_sub_win.get("is_conditional_only") else ""
                _dl_line_fresh = f"Earliest matched deadline: {_fresh_sub_win['earliest_deadline']}{_cond_tag_pdf} (target submission by {_fresh_sub_win['end']}, urgency: {_fresh_sub_win['urgency']})."
                _replaced_dl = False
                _new_risks_dl = []
                for _rx in risk_items:
                    if str(_rx).strip().lower().startswith("earliest matched deadline:"):
                        if not _replaced_dl:
                            _new_risks_dl.append(_dl_line_fresh)
                            _replaced_dl = True
                    else:
                        _new_risks_dl.append(_rx)
                risk_items = _new_risks_dl

            _weak_blob = " ".join(weak_items).lower()
            _risk_blob = " ".join(risk_items).lower()
            for _al in (eval_snapshot.get("structured_alerts") or []):
                _txt = str(_al.get("text") or "").strip()
                if not _txt:
                    continue
                _code = _al.get("code")
                if _al.get("section") == "weaknesses":
                    _dup = (
                        (_code == "IELTS_SUBSCORE_LOW" and "sub-score" in _weak_blob)
                        or (_code == "UG_BELOW_60" and "below typical 60-65%" in _weak_blob)
                    )
                    if not _dup:
                        weak_items.append(_txt)
                        _weak_blob += " " + _txt.lower()
                else:
                    _dup = (
                        (_code == "PASSPORT_VALID_1_2Y" and "passport validity note" in _risk_blob)
                        or (_code == "MARRIED_DEPENDENT_RISK" and "dependent visa alert" in _risk_blob)
                        or (_code == "THREE_YEAR_DEGREE_CHECK" and "3-year degree check" in _risk_blob)
                    )
                    if not _dup:
                        risk_items.insert(0, _txt)
                        _risk_blob += " " + _txt.lower()

            swot_body = ParagraphStyle(
                "SwotBodyCompact",
                parent=styles["Normal"],
                fontName=base_font,
                fontSize=7.8,
                leading=10.3,
                textColor=colors.HexColor("#292524"),
            )
            swot_rows = []
            if str_items:
                bullets = "<br/>".join([f"• {_clean_text(s)}" for s in str_items[:5]])
                swot_rows.append([
                    Paragraph("<font color='#246b5c'><b>Strengths</b></font>", swot_body),
                    Paragraph(bullets, swot_body),
                ])
            if weak_items:
                bullets = "<br/>".join([f"• {_clean_text(w)}" for w in weak_items[:4]])
                swot_rows.append([
                    Paragraph("<font color='#B45309'><b>Focus Areas</b></font>", swot_body),
                    Paragraph(bullets, swot_body),
                ])
            if opp_items:
                bullets = "<br/>".join([f"• {_clean_text(o)}" for o in opp_items[:5]])
                swot_rows.append([
                    Paragraph("<font color='#2563EB'><b>Opportunities</b></font>", swot_body),
                    Paragraph(bullets, swot_body),
                ])
            if risk_items:
                bullets = "<br/>".join([f"• {_clean_text(r)}" for r in risk_items[:5]])
                swot_rows.append([
                    Paragraph("<font color='#C2410C'><b>Risks &amp; Action</b></font>", swot_body),
                    Paragraph(bullets, swot_body),
                ])

            if swot_rows:
                swot_table = Table(swot_rows, colWidths=[96, 444])
                swot_style = [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFFFFF")),
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#FAF6F2")),
                    ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#E5DCD4")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#EFE7DF")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ]
                swot_table.setStyle(TableStyle(swot_style))
                elements.append(swot_table)
                elements.append(Spacer(1, 6))

        # --- Section 2: University & Program Shortlist ---
        shortlist_title = (
            "2. Approved University & Program Shortlist"
            if is_certified
            else "2. Recommended University & Program Shortlist"
        )
        elements.append(Paragraph(shortlist_title, section_heading))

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
                _campus_city = getattr(uni, "city", None) or "Central"
                _m_branch_city = re.search(
                    r"\(\s*(Portland,\s*Maine|Portland|Seattle|Arlington|Miami|Oakland|Vancouver|Toronto|Silicon\s*Valley|San\s*Jose|Charlotte|Nahant|Burlington|Sydney|Melbourne|Brisbane|Perth|Adelaide|London|Birmingham|Dubai|Singapore)\s*\)\s*$",
                    str(course.course_name or ""),
                    re.I,
                )
                if _m_branch_city:
                    _campus_city = _m_branch_city.group(1).split(",")[0].strip()
                acc_bench = AccommodationService.get_live_accommodation_benchmark(
                    country=uni.country or "United Kingdom",
                    city=_campus_city,
                    university_name=uni.name or "",
                )
                raw_living_inr = float(acc_bench.get("total_living_annual_inr") or 1200000.0)
                floor_local = get_visa_floor_annual_local(uni.country or "", _campus_city)
                floor_inr = (
                    CurrencyService.convert(floor_local, getattr(course, "tuition_fee_currency", None) or "USD", "INR")
                    if floor_local > 0
                    else 0.0
                )
                yr1_living_inr = max(raw_living_inr, floor_inr)
                yr1_coa_inr = live_inr + yr1_living_inr
                dur_months = int(getattr(course, "duration_months", None) or 12)
                dur_years = max(1.0, dur_months / 12.0)
                full_coa_inr = yr1_coa_inr * dur_years

                inr_str = "Fee TBD" if (live_inr <= 0 and (uni.country or "").strip().lower() != "germany") else _format_inr(live_inr)
                local_curr = (getattr(course, "tuition_fee_currency", None) or "").strip()
                local_amt = getattr(course, "annual_tuition_fee", None)
                fee_yr_raw = str(getattr(course, "fee_academic_year", "") or "").strip()
                target_cycle_yr = f"{getattr(prefs, 'target_intake_year', 2027) or 2027}-{str((int(getattr(prefs, 'target_intake_year', 2027) or 2027) + 1))[-2:]}"
                from app.services.dynamic_rules import classify_fee_freshness_and_loan, format_money
                fee_cls = classify_fee_freshness_and_loan(
                    fee_academic_year=fee_yr_raw,
                    target_cycle=target_cycle_yr,
                    yr1_total_inr=yr1_coa_inr,
                    full_total_inr=full_coa_inr,
                    self_budget_inr=budget_inr,
                )
                provisional_note = " ref" if fee_cls["fee_flag"].startswith("PROVISIONAL_") else ""
                yr_tag = f"({_clean_text(f'{fee_yr_raw}{provisional_note}')})" if fee_yr_raw else "(prior-year ref)"
                local_note = f"<br/><font color='#78716c'>{_clean_text(format_money(local_curr, float(local_amt)))}/yr{' ' + yr_tag if yr_tag else ''}</font>" if (local_curr and local_amt) else ""

                # Never leave loan/budget label blank; label <INR 1.0L gap as Self-Budget Buffer; always show full-program total for >12m
                if budget_inr > 0:
                    yr1_gap = max(0.0, yr1_coa_inr - budget_inr)
                    full_gap = max(0.0, full_coa_inr - budget_inr)
                    lbl_key = fee_cls["loan_label"]
                    if has_collat and loan_req and full_gap > LOAN_CAP_SECURED_MAX_INR:
                        over_sec_l = (full_gap - LOAN_CAP_SECURED_MAX_INR) / 100000.0
                        budget_flag = f"<br/><font color='#b45309'><b>Over Secured Cap (+INR {over_sec_l:.1f}L)</b></font>"
                    elif yr1_coa_inr > effective_cap_inr and has_collat and loan_req:
                        loan_need_l = yr1_gap / 100000.0
                        budget_flag = f"<br/><font color='#b45309'>Est. Loan Yr-1: INR {loan_need_l:.1f}L (High Tuition)</font>"
                    elif yr1_coa_inr > effective_cap_inr:
                        over_l = (yr1_coa_inr - effective_cap_inr) / 100000.0
                        budget_flag = f"<br/><font color='#b45309'><b>Over Budget (+INR {over_l:.1f}L above cap)</b></font>"
                    elif lbl_key == "WITHIN_SELF_BUDGET":
                        budget_flag = "<br/><font color='#0f766e'>Within Self-Budget</font>"
                    elif lbl_key == "SELF_BUDGET_BUFFER_YR1":
                        budget_flag = (
                            "<br/><font color='#0f766e'>Within Yr-1 Self-Budget</font>"
                            if yr1_gap < 5000.0
                            else f"<br/><font color='#0f766e'>Self-Budget Buffer Yr-1 (~INR {yr1_gap/100000.0:.1f}L)</font>"
                        )
                    elif lbl_key == "SELF_BUDGET_BUFFER":
                        budget_flag = f"<br/><font color='#0f766e'>Self-Budget Buffer (~INR {full_gap/100000.0:.1f}L)</font>"
                    elif lbl_key == "WITHIN_YR1_SELF_BUDGET":
                        budget_flag = "<br/><font color='#0f766e'>Within Yr-1 Self-Budget</font>"
                    else:
                        loan_need_l = yr1_gap / 100000.0
                        collat_note = " (Collateral Req.)" if not has_collat and full_coa_inr > 5000000.0 else ""
                        budget_flag = f"<br/><font color='#b45309'>Est. Loan Yr-1: INR {loan_need_l:.1f}L{collat_note}</font>"
                else:
                    budget_flag = "<br/><font color='#78716c'>Budget Not Specified</font>"

                if dur_months > 12:
                    dur_lbl = f"{dur_months} mo" if dur_months % 12 else f"{dur_months // 12} yr"
                    budget_flag += f"<br/><font color='#57534e' size='7.0'>{dur_lbl} Total: ~INR {full_coa_inr/100000.0:.1f}L</font>"

                display_course_name = DomainTaxonomy.clean_program_title(
                    str(course.course_name or "").strip(),
                    uni.name or "",
                )
                display_course_name = re.sub(r"\bMeng\b", "MEng", display_course_name)
                if "germany" in (uni.country or "").lower() and re.search(r"\(\s*aps\s+waiver\s*\)", display_course_name, re.I):
                    display_course_name = re.sub(
                        r"\(\s*aps\s+waiver\s*\)",
                        "(verify APS — mandatory for Indian degrees)",
                        display_course_name,
                        flags=re.I,
                    )
                extra_notes = []
                if getattr(course, "priority_deadline", None):
                    extra_notes.append(f"Priority: {course.priority_deadline}")
                if getattr(course, "final_deadline", None):
                    extra_notes.append(f"Final: {course.final_deadline}")
                if getattr(course, "fee_lock_deadline", None):
                    extra_notes.append(f"Lock fee by: {course.fee_lock_deadline}")
                if getattr(course, "gre_advisory_note", None):
                    gn = str(course.gre_advisory_note).strip()
                    # Strip redundant clauses repeating the tuition figure or exact deadline already displayed
                    _parts_gn = [p.strip() for p in re.split(r"\s*;\s*", gn) if p.strip()]
                    _kept_gn = []
                    _loc_num = f"{int(round(float(local_amt))):,}" if local_amt else ""
                    _dl_check = str(getattr(course, "final_deadline", None) or getattr(course, "priority_deadline", None) or "")
                    for _p in _parts_gn:
                        _pl = _p.lower()
                        if _loc_num and local_curr and local_curr.lower() in _pl and _loc_num in _p and any(k in _pl for k in ("indicative", "non-eu", "per year", "/yr")):
                            continue
                        if _dl_check and ("deadline" in _pl) and re.search(r"202[6-8]", _p) and not any(k in _pl for k in ("gre", "gmat", "ielts", "toefl", "quant", "gpa")):
                            if _dl_check[:4] in _p and any(m in _pl for m in ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")):
                                continue
                        _kept_gn.append(_p)
                    gn = "; ".join(_kept_gn).strip()
                    if len(gn) > 165:
                        gn = gn[:162].rsplit(" ", 1)[0] + "..."
                    if gn:
                        extra_notes.append(gn)
                note_html = ""
                if extra_notes:
                    note_html = f"<br/><font color='#57534e' size='7.0'>{_clean_text(' | '.join(extra_notes))}</font>"
                cond_note_html = ""
                if tier_raw in {"POTENTIALLY_ELIGIBLE", "BOOST"}:
                    raw_miss = getattr(rec, "missing_requirements", None) or []
                    first_reason = EligibilityEngine.humanize_gap_message(raw_miss[0]) if raw_miss else ""
                    # Avoid redundant "Conditional: Conditional Review:" prefix
                    first_reason = re.sub(r"^Conditional(?:\s+Review)?:\s*", "", first_reason, flags=re.I).strip()
                    # Fix stale cached "IELTS score 6.0 is below required 6.0; sub-score 5.5..." wording
                    first_reason = re.sub(
                        r"IELTS\s+score\s+(\d+(?:\.\d+)?)\s+is\s+below\s+required\s+\1\s*;\s*",
                        "",
                        first_reason,
                        flags=re.I,
                    ).strip()
                    adv_low = str(getattr(course, "gre_advisory_note", "") or "").strip().lower()
                    # Always show WHY a row is Conditional, skipping only exact duplicates of gre_advisory_note
                    if first_reason and (not adv_low or first_reason.lower()[:32] not in adv_low):
                        if len(first_reason) > 175:
                            first_reason = first_reason[:172].rsplit(" ", 1)[0] + "..."
                        cond_note_html = f"<br/><font color='#b45309' size='7.0'><i>Conditional: {_clean_text(first_reason)}</i></font>"

                uni_rows.append([
                    Paragraph(f"<font color='{tier_fg}'><b>{_clean_text(tier_label)}</b></font>", body_text),
                    Paragraph(f"<b>{_clean_text(str(uni.name or '').replace('`', chr(39)))}</b><br/><font color='#78716c'>{_clean_text(uni.country)}</font>", body_text),
                    Paragraph(f"{_clean_text(display_course_name)}{note_html}{cond_note_html}", body_text),
                    Paragraph(f"<b>{_clean_text(inr_str)}</b>{local_note}{budget_flag}", body_text),
                ])
        else:
            uni_rows.append([
                Paragraph("-", body_text),
                Paragraph("No university recommendations finalised yet.", small_muted),
                Paragraph("-", body_text),
                Paragraph("-", body_text),
            ])

        uni_table = Table(uni_rows, colWidths=[64, 166, 198, 112], repeatRows=1, splitByRow=1)
        uni_style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#292524")),
            ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#D6CFC7")),
            ("INNERGRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#EAE2DA")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("NOSPLIT", (0, 0), (-1, 0)),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]
        for idx in range(1, len(uni_rows)):
            if idx % 2 == 0:
                uni_style.append(("BACKGROUND", (0, idx), (-1, idx), colors.HexColor("#FAF6F2")))
        uni_table.setStyle(TableStyle(uni_style))
        elements.append(uni_table)
        elements.append(Spacer(1, 14))

        # --- Section 3: Step-by-Step 20-Stage Admission & Visa Plan ---
        elements.append(Paragraph("3. Step-by-Step Admission & Visa Plan", section_heading))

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

        from app.services.dynamic_rules import compute_submission_window
        sub_win = compute_submission_window(
            [
                {
                    "category": getattr(r, "category", None),
                    "fee_lock_deadline": getattr(r.course, "fee_lock_deadline", None),
                    "priority_deadline": getattr(r.course, "priority_deadline", None),
                    "final_deadline": getattr(r.course, "final_deadline", None),
                }
                for r in (deduped_recs or [])
            ],
            as_of=datetime.now().date(),
        )
        step_num = 1
        if tasks_list:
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
                if sub_win.get("earliest_deadline"):
                    early_d = datetime.strptime(sub_win["earliest_deadline"], "%Y-%m-%d").date()
                    end_d = datetime.strptime(sub_win["end"], "%Y-%m-%d").date()
                    today_d = datetime.now().date()
                    if ("document collection" in combo_low) and eff_start and eff_start > end_d:
                        doc_end = max(today_d, end_d - timedelta(days=3))
                        window_str = f"{today_d.strftime('%d %b')} - {doc_end.strftime('%d %b %Y')} (Expedited)"
                    elif ("sop drafting" in combo_low or "essay" in combo_low) and eff_start and eff_start > end_d:
                        sop_end = max(today_d, end_d - timedelta(days=1))
                        window_str = f"{today_d.strftime('%d %b')} - {sop_end.strftime('%d %b %Y')} (Expedited)"
                    elif ("submit" in combo_low and "application" in combo_low) and eff_start and eff_start > early_d:
                        urg = " [URGENT]" if sub_win["urgency"] == "URGENT" else ""
                        window_str = f"Target by {end_d.strftime('%d %b %Y')} (First: {early_d.strftime('%d %b')}){urg}"
                    elif "scholarship" in combo_low and eff_start and eff_start > early_d:
                        urg = " [URGENT]" if sub_win["urgency"] == "URGENT" else ""
                        window_str = f"Target by {end_d.strftime('%d %b %Y')} (First: {early_d.strftime('%d %b')}){urg}"
                    elif "tracking" in combo_low and eff_start and eff_start > early_d + timedelta(days=35):
                        trk_start = end_d + timedelta(days=1)
                        window_str = f"{trk_start.strftime('%d %b')} - {(trk_start + timedelta(days=45)).strftime('%d %b %Y')}"
                    else:
                        window_str = f"{eff_start.strftime('%d %b %Y')} - {eff_due.strftime('%d %b %Y')}"
                else:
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

        # Append country-specific compliance milestones dynamically from matched rows (no hardcoded unrelated schools)
        country_extra_steps = []
        if "germany" in shortlisted_countries:
            de_locks = [
                f"{r.course.university.name} ({r.course.fee_lock_deadline})"
                for r in (deduped_recs or [])
                if "germany" in (getattr(r.course.university, "country", "") or "").lower() and getattr(r.course, "fee_lock_deadline", None)
            ]
            lock_txt = f" Fee-lock watch: {', '.join(de_locks[:2])}." if de_locks else ""
            country_extra_steps.append(("Germany APS & Blocked Account (Sperrkonto)", f"Start APS certificate immediately (mandatory for Indian degrees);{lock_txt} fund EUR 11,904/yr Sperrkonto post-offer.", "Student"))
        if "australia" in shortlisted_countries:
            au_dep_note = (
                " Note Oct 2, 2026 rule restricting most family dependants from being added to Subclass 500."
                if (getattr(student, "marital_status", None) or "").upper() == "MARRIED"
                else ""
            )
            country_extra_steps.append(("Australia Semester 2 (Jul/Aug) & Subclass 500", f"Align CoE & Subclass 500 filing ahead of July/Aug S2 intake (AUD 29,710/yr living + AUD 2,000 travel + AUD 2,500 visa fee).{au_dep_note}", "Shared"))
        if "ireland" in shortlisted_countries:
            country_extra_steps.append(("Ireland TrustEd / Deposit & AVATS", "Confirm active TrustEd Ireland/ILEP listing, pay >=EUR 6,000 tuition upfront, hold 6-mo bank history, and apply via AVATS (~8 wks).", "Shared"))
        if "canada" in shortlisted_countries:
            country_extra_steps.append(("Canada IRCC Funds & PAL Check", "Prepare CAD 23,448/yr proof of funds (outside Quebec, excl. tuition/transport); Master's at public DLIs are PAL-exempt in 2026-27.", "Shared"))
        if "united kingdom" in shortlisted_countries:
            country_extra_steps.append(("UK 28-Day Seasoning & Graduate Visa", "Hold £1,570/mo London (£14,130/9mo) or £1,203/mo outside (£10,827/9mo) for 28 days. Note: Graduate visa is 18 mo from Jan 1, 2027.", "Shared"))
        if "united states" in shortlisted_countries:
            us_dls = []
            for r in (deduped_recs or []):
                if "united states" in (getattr(r.course.university, "country", "") or "").lower():
                    dl = getattr(r.course, "priority_deadline", None) or getattr(r.course, "final_deadline", None)
                    if dl:
                        is_c_us = (getattr(r, "category", "") or "").upper() in {"POTENTIALLY_ELIGIBLE", "BOOST"}
                        lbl_us = f"{r.course.university.name} ({dl}, conditional)" if is_c_us else f"{r.course.university.name} ({dl})"
                        us_dls.append((1 if is_c_us else 0, str(dl), lbl_us))
            us_dls.sort(key=lambda x: (x[0], x[1]))
            dl_txt = f"Earliest matched deadlines: {', '.join(x[2] for x in us_dls[:2])}; " if us_dls else "Track matched university priority deadlines; "
            country_extra_steps.append(("US Priority Deadlines, I-20 & SEVIS", f"{dl_txt}request I-20 post-admit & pay SEVIS before F-1 slot.", "Student"))
        country_extra_steps.append(("Pre-Visa Booking Guardrail", "Book non-refundable flights and binding housing leases STRICTLY after official visa approval.", "Student"))
        for c_stage, c_desc, c_owner in country_extra_steps:
            task_rows.append([
                Paragraph(f"<b>{step_num}. {_clean_text(c_stage)}</b><br/><font color='#57534e'>{_clean_text(c_desc)}</font>", body_text),
                Paragraph(_clean_text(c_owner), body_text),
                Paragraph(_clean_text("Country-Specific"), small_muted),
                Paragraph("<font color='#78716c'><b>Scheduled</b></font>", body_text),
            ])
            step_num += 1

        task_vpad = 2.5 if len(task_rows) >= 21 else 3.5
        task_trail_gap = 5 if len(task_rows) >= 21 else 8
        task_table = Table(task_rows, colWidths=[275, 70, 122, 73], repeatRows=1)
        task_style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#FC7133")),
            ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#E5DCD4")),
            ("INNERGRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#EAE2DA")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), task_vpad),
            ("BOTTOMPADDING", (0, 0), (-1, -1), task_vpad),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ]
        for idx in range(1, len(task_rows)):
            if idx % 2 == 0:
                task_style.append(("BACKGROUND", (0, idx), (-1, idx), colors.HexColor("#FAF6F2")))
        task_table.setStyle(TableStyle(task_style))
        elements.append(task_table)
        elements.append(Spacer(1, task_trail_gap))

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
