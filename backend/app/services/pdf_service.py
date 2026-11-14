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
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#1c1917")
        )
        sub_title = ParagraphStyle(
            'SubTitle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#FC7133")
        )
        section_heading = ParagraphStyle(
            'SectionHeading',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=15,
            textColor=colors.HexColor("#1c1917")
        )
        body_text = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor("#44403c")
        )
        disclaimer_text = ParagraphStyle(
            'Disclaimer',
            parent=styles['Normal'],
            fontName='Helvetica-Oblique',
            fontSize=7.0,
            leading=9.5,
            textColor=colors.HexColor("#78716c")
        )

        elements = []

        # Header
        elements.append(Paragraph("LEARN OVERSEAS — RIGHT FIT ADVISORY", sub_title))
        elements.append(Paragraph("Personalised Study-Abroad Execution Roadmap", header_title))
        elements.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y')} | CRM Lead ID: {student.crm_lead_id} | Counsellor: Priya Sharma", body_text))
        elements.append(Spacer(1, 8))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#FC7133"), spaceAfter=12))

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
                Paragraph(f"<b>Admissions Certification:</b> {assessment.approval_status}", body_text)
            ]
        ]
        student_table = Table(student_data, colWidths=[270, 270])
        student_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#FAF6F2")),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#E5DCD4")),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#F0E8DF")),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(student_table)
        elements.append(Spacer(1, 12))

        # 2. Counsellor SWOT & Strategic Profile Synthesis
        if assessment:
            elements.append(Paragraph("1. Counsellor Intelligence & Profile Evaluation", section_heading))
            elements.append(Spacer(1, 4))
            
            str_items = assessment.strengths_analysis if isinstance(assessment.strengths_analysis, list) else []
            opp_items = assessment.opportunities_analysis if isinstance(assessment.opportunities_analysis, list) else []
            risk_items = assessment.risks_analysis if isinstance(assessment.risks_analysis, list) else []
            
            swot_text = ""
            if str_items:
                swot_text += "<b>Key Candidate Strengths:</b><br/>" + "<br/>".join([f"• {s}" for s in str_items[:3]]) + "<br/><br/>"
            if opp_items:
                swot_text += "<b>Strategic Opportunities:</b><br/>" + "<br/>".join([f"• {o}" for o in opp_items[:2]]) + "<br/><br/>"
            if risk_items:
                swot_text += "<b>Risk Factors & Mitigation:</b><br/>" + "<br/>".join([f"• {r}" for r in risk_items[:2]])
            
            if swot_text:
                swot_table = Table([[Paragraph(swot_text, body_text)]], colWidths=[540])
                swot_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#FAF6F2")),
                    ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#7DC1B1")),
                    ('TOPPADDING', (0, 0), (-1, -1), 6),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                    ('LEFTPADDING', (0, 0), (-1, -1), 10),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 10),
                ]))
                elements.append(swot_table)
                elements.append(Spacer(1, 12))

        # 3. Confirmed University Recommendations
        elements.append(Paragraph("2. Approved University & Program Shortlist", section_heading))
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
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F0DECD")),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#E5DCD4")),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E5DCD4")),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        elements.append(uni_table)
        elements.append(Spacer(1, 15))

        # 3. 20-Stage Graphical Timeline Table
        elements.append(Paragraph("2. Strategic 20-Stage Action Timeline", section_heading))
        elements.append(Spacer(1, 6))

        task_headers = [
            Paragraph("<font color='white'><b>Stage & Task</b></font>", body_text),
            Paragraph("<font color='white'><b>Owner</b></font>", body_text),
            Paragraph("<font color='white'><b>Start</b></font>", body_text),
            Paragraph("<font color='white'><b>Deadline</b></font>", body_text),
            Paragraph("<font color='white'><b>Status</b></font>", body_text)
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
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#FC7133")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#E5DCD4")),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E5DCD4")),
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
