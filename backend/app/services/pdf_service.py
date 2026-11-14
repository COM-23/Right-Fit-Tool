import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

from app.models.student import Student
from app.models.roadmap import Roadmap
from app.models.assessment import CounsellorAssessment
from app.models.recommendation import Recommendation


class PDFService:
    @staticmethod
    def generate_roadmap_pdf(
        student: Student,
        roadmap: Roadmap,
        assessment: CounsellorAssessment,
        approved_recommendations: list
    ) -> bytes:
        """
        Generates a formal, printable PDF Study Abroad Action Plan & Execution Roadmap.
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()
        
        # Custom styles
        header_title = ParagraphStyle(
            'HeaderTitle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#0f172a")
        )
        sub_title = ParagraphStyle(
            'SubTitle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#0284c7")
        )
        section_heading = ParagraphStyle(
            'SectionHeading',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#1e293b")
        )
        body_text = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#334155")
        )
        disclaimer_text = ParagraphStyle(
            'Disclaimer',
            parent=styles['Normal'],
            fontName='Helvetica-Oblique',
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor("#64748b")
        )

        elements = []

        # Header
        elements.append(Paragraph("LEARN OVERSEAS — RIGHT FIT ADVISORY", sub_title))
        elements.append(Paragraph("Personalised Study-Abroad Execution Roadmap", header_title))
        elements.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y')} | CRM Lead ID: {student.crm_lead_id}", body_text))
        elements.append(Spacer(1, 10))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0284c7"), spaceAfter=15))

        # 1. Student Summary Box
        acad = student.academics
        prefs = student.preferences
        fin = student.financials
        student_data = [
            [
                Paragraph(f"<b>Student Name:</b> {student.first_name} {student.last_name}", body_text),
                Paragraph(f"<b>Target Intake:</b> {roadmap.target_intake}", body_text)
            ],
            [
                Paragraph(f"<b>Current Qualification:</b> {acad.highest_qualification if acad else 'N/A'} ({acad.undergraduate_percentage if acad else 0:.1f}%)", body_text),
                Paragraph(f"<b>Target Departure:</b> {roadmap.target_departure_date.strftime('%B %Y')}", body_text)
            ],
            [
                Paragraph(f"<b>Preferred Course:</b> {prefs.preferred_course if prefs else 'N/A'}", body_text),
                Paragraph(f"<b>Declared Budget:</b> ₹{fin.total_family_budget_inr:,.0f}" if fin else "N/A", body_text)
            ],
            [
                Paragraph(f"<b>Assigned Counsellor:</b> Priya Sharma (Senior Advisor)", body_text),
                Paragraph(f"<b>Approval Status:</b> {assessment.approval_status}", body_text)
            ]
        ]
        student_table = Table(student_data, colWidths=[270, 270])
        student_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#f1f5f9")),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ]))
        elements.append(student_table)
        elements.append(Spacer(1, 15))

        # 2. Confirmed University Recommendations
        elements.append(Paragraph("1. Approved University & Program Shortlist", section_heading))
        elements.append(Spacer(1, 6))

        uni_headers = [
            Paragraph("<b>Tier</b>", body_text),
            Paragraph("<b>University</b>", body_text),
            Paragraph("<b>Course</b>", body_text),
            Paragraph("<b>Country</b>", body_text),
            Paragraph("<b>Annual Tuition</b>", body_text)
        ]
        uni_rows = [uni_headers]
        for rec in approved_recommendations:
            course = rec.course
            uni = course.university
            uni_rows.append([
                Paragraph(f"<b>{rec.category}</b>", body_text),
                Paragraph(uni.name, body_text),
                Paragraph(course.course_name, body_text),
                Paragraph(uni.country, body_text),
                Paragraph(f"₹{course.annual_tuition_fee_inr:,.0f}", body_text)
            ])

        uni_table = Table(uni_rows, colWidths=[80, 140, 160, 75, 85])
        uni_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#94a3b8")),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        elements.append(uni_table)
        elements.append(Spacer(1, 15))

        # 3. 20-Stage Graphical Timeline Table
        elements.append(Paragraph("2. Strategic 20-Stage Action Timeline", section_heading))
        elements.append(Spacer(1, 6))

        task_headers = [
            Paragraph("<b>Stage & Task</b>", body_text),
            Paragraph("<b>Owner</b>", body_text),
            Paragraph("<b>Start</b>", body_text),
            Paragraph("<b>Deadline</b>", body_text),
            Paragraph("<b>Status</b>", body_text)
        ]
        task_rows = [task_headers]
        for t in (roadmap.tasks or []):
            task_rows.append([
                Paragraph(f"<b>{t.stage_name}</b><br/>{t.task_title}", body_text),
                Paragraph(t.owner_type, body_text),
                Paragraph(t.start_date.strftime("%d %b %Y"), body_text),
                Paragraph(t.due_date.strftime("%d %b %Y"), body_text),
                Paragraph(f"<b>{t.status}</b>", body_text)
            ])

        task_table = Table(task_rows, colWidths=[220, 80, 80, 80, 80])
        task_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0f172a")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#64748b")),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(task_table)
        elements.append(Spacer(1, 15))

        # 4. Mandatory Legal and Educational Disclaimers
        elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#94a3b8"), spaceAfter=10))
        disclaimer_para = (
            "<b>IMPORTANT NOTICE & COMPLIANCE DISCLAIMER:</b><br/>"
            "This document is an evidence-based academic and financial planning roadmap compiled by Learn Overseas "
            "using published minimum institutional admission requirements and student-declared credentials. "
            "Neither university admission nor visa approval is guaranteed. Final admissions decisions rest entirely with "
            "the respective university admissions committees, and visa decisions rest exclusively with the respective "
            "sovereign immigration authorities. Loan rates, living expenses, and currency exchange rates are subject to change."
        )
        elements.append(Paragraph(disclaimer_para, disclaimer_text))

        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()
