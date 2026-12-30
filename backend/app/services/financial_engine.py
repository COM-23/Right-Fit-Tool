import math
from typing import Dict, Any, List, Optional
from app.models.student import Student, StudentFinancials
from app.models.university import Course, University
from app.schemas.financial import (
    EducationExpenses,
    LivingExpenses,
    TravelAndRelocationExpenses,
    LoanOption,
    FinancialFeasibilityReport
)
from app.services.currency_service import CurrencyService
from app.services.accommodation_service import AccommodationService
from app.services.application_fee_service import ApplicationFeeService


class FinancialEngine:
    # Official living cost benchmarks (Annual local and INR)
    COUNTRY_LIVING_BENCHMARKS = {
        "United Kingdom": {
            "monthly_rent_inner_london_gbp": 1050.0,
            "monthly_rent_outer_london_gbp": 750.0,
            "food_annual_gbp": 2400.0,
            "transport_annual_gbp": 1200.0,
            "utilities_annual_gbp": 900.0,
            "health_insurance_annual_gbp": 776.0,  # NHS Immigration Health Surcharge
            "personal_annual_gbp": 1500.0,
            "fx_rate_inr": 110.0,
            "currency": "GBP"
        },
        "Germany": {
            "monthly_rent_eur": 550.0,
            "food_annual_eur": 2400.0,
            "transport_annual_eur": 400.0,  # Semesterticket included in contribution
            "utilities_annual_eur": 1200.0,
            "health_insurance_annual_eur": 1500.0,  # TK / AOK public health insurance
            "personal_annual_eur": 1200.0,
            "fx_rate_inr": 90.0,
            "currency": "EUR"
        },
        "United States": {
            "monthly_rent_usd": 900.0,
            "food_annual_usd": 3600.0,
            "transport_annual_usd": 1200.0,
            "utilities_annual_usd": 1200.0,
            "health_insurance_annual_usd": 2400.0,  # University health plan
            "personal_annual_usd": 1800.0,
            "fx_rate_inr": 85.0,
            "currency": "USD"
        },
        "Ireland": {
            "monthly_rent_eur": 750.0,
            "food_annual_eur": 2600.0,
            "transport_annual_eur": 900.0,
            "utilities_annual_eur": 1100.0,
            "health_insurance_annual_eur": 650.0,
            "personal_annual_eur": 1500.0,
            "fx_rate_inr": 90.0,
            "currency": "EUR"
        },
        "Canada": {
            "monthly_rent_cad": 950.0,
            "food_annual_cad": 3600.0,
            "transport_annual_cad": 1200.0,
            "utilities_annual_cad": 1000.0,
            "health_insurance_annual_cad": 900.0,
            "personal_annual_cad": 1800.0,
            "fx_rate_inr": 62.0,
            "currency": "CAD"
        },
        "Australia": {
            "monthly_rent_aud": 1200.0,
            "food_annual_aud": 4200.0,
            "transport_annual_aud": 1500.0,
            "utilities_annual_aud": 1200.0,
            "health_insurance_annual_aud": 750.0,  # OSHC
            "personal_annual_aud": 2000.0,
            "fx_rate_inr": 55.0,
            "currency": "AUD"
        }
    }

    # Official Loan Partners (Loan Vidya Desk)
    BANKING_PARTNERS = [
        {
            "bank_name": "Loan Vidya — Secured Education Loan",
            "loan_type": "Secured Abroad Education Loan (Property / FD Collateral)",
            "indicative_interest_rate_percent": 9.25,
            "interest_type": "Floating (Indicative Partner Desk Rate)",
            "max_loan_amount_inr": 15000000.0,
            "tenure_years": 15,
            "moratorium_months": 18,
            "processing_fee_percent": 0.50,
            "collateral_required": True,
            "required_documentation": [
                "Property title deeds / collateral documents",
                "ITR filings of co-applicant (last 2–3 years)",
                "Bank statements of co-applicant (last 6 months)",
                "Student academic marksheets and entrance scores",
                "University offer letter and fee structure estimate"
            ]
        },
        {
            "bank_name": "Loan Vidya — Non-Collateral Education Loan",
            "loan_type": "Unsecured Abroad Education Loan (Co-Applicant Profile)",
            "indicative_interest_rate_percent": 10.75,
            "interest_type": "Floating (Indicative Partner Desk Rate)",
            "max_loan_amount_inr": 5000000.0,
            "tenure_years": 12,
            "moratorium_months": 12,
            "processing_fee_percent": 1.0,
            "collateral_required": False,
            "required_documentation": [
                "Salary slips / income proof of co-applicant (last 3 months)",
                "Form 16 and ITR (last 2 years)",
                "Bank statement showing income credits (last 6 months)",
                "KYC documents of student and co-applicant",
                "Admission letter / offer confirmation and fee breakdown"
            ]
        }
    ]

    @staticmethod
    def calculate_emi(principal_inr: float, annual_rate_percent: float, tenure_years: int) -> float:
        """Standard amortized EMI formula: E = P * r * (1+r)^n / ((1+r)^n - 1)"""
        if principal_inr <= 0:
            return 0.0
        monthly_r = (annual_rate_percent / 100.0) / 12.0
        n_months = tenure_years * 12
        emi = principal_inr * monthly_r * (math.pow(1 + monthly_r, n_months)) / (math.pow(1 + monthly_r, n_months) - 1)
        return round(emi, 2)

    @staticmethod
    def calculate_financial_feasibility(
        student: Student,
        course: Course,
        university: University
    ) -> FinancialFeasibilityReport:
        financials: Optional[StudentFinancials] = student.financials
        country = university.country
        curr = course.tuition_fee_currency or "USD"
        fx = CurrencyService.get_rate_to_inr(curr)
        acc = AccommodationService.get_live_accommodation_benchmark(
            country=country,
            city=university.city,
            university_name=university.name
        )

        # 1. Education Expenses (Calculated dynamically with real-time FX)
        annual_tuition_inr = CurrencyService.convert(course.annual_tuition_fee, curr, "INR") if course.annual_tuition_fee > 0 else (course.annual_tuition_fee_inr or 0.0)
        duration_years = max(1.0, (course.duration_months or 12) / 12.0)
        total_course_tuition_inr = round(annual_tuition_inr * duration_years, 2)
        deposit_local = course.initial_deposit_required if course.initial_deposit_required is not None else round(course.annual_tuition_fee * 0.10, 2)
        initial_deposit_inr = round(CurrencyService.convert(deposit_local, curr, "INR"), 2)
        app_fee_info = ApplicationFeeService.get_fee_for_university(
            university_name=university.name,
            country=country,
            course_name=course.course_name or "",
            db_fee=getattr(course, "application_fee_amount", None),
            db_currency=getattr(course, "application_fee_currency", None),
            db_waiver=bool(getattr(course, "app_fee_waiver_available", False)),
        )
        app_fees_inr = float(app_fee_info["amount_inr"] or 0.0)
        exam_fees_inr = 25000.0
        cert_fees_inr = 10000.0
        subtotal_edu_inr = annual_tuition_inr + initial_deposit_inr + app_fees_inr + exam_fees_inr + cert_fees_inr

        edu_exp = EducationExpenses(
            annual_tuition_fee_inr=annual_tuition_inr,
            total_course_tuition_inr=total_course_tuition_inr,
            initial_deposit_inr=initial_deposit_inr,
            university_application_fees_inr=app_fees_inr,
            examination_fees_inr=exam_fees_inr,
            certification_expenses_inr=cert_fees_inr,
            subtotal_education_inr=subtotal_edu_inr
        )

        # 2. Living Expenses (Annual) - Derived from AccommodationService benchmarks and real forex
        monthly_rent_inr = acc["monthly_accommodation_inr"]
        annual_rent_inr = acc["annual_accommodation_inr"]
        acc_fx = acc["live_fx_rate_to_inr"]
        food_inr = round(200.0 * 12.0 * acc_fx, 2)
        transport_inr = round(100.0 * 12.0 * acc_fx, 2)
        utilities_inr = round(80.0 * 12.0 * acc_fx, 2)
        health_inr = round(776.0 * fx if country == "United Kingdom" else 1200.0 * acc_fx, 2)
        personal_inr = round(1500.0 * fx, 2)
        subtotal_living_inr = annual_rent_inr + food_inr + transport_inr + utilities_inr + health_inr + personal_inr

        living_exp = LivingExpenses(
            monthly_rent_inr=monthly_rent_inr,
            annual_accommodation_inr=annual_rent_inr,
            food_inr=food_inr,
            transportation_inr=transport_inr,
            utilities_inr=utilities_inr,
            health_insurance_inr=health_inr,
            personal_expenses_inr=personal_inr,
            subtotal_annual_living_inr=subtotal_living_inr
        )

        # 3. Travel & Relocation Expenses
        travel_exp = TravelAndRelocationExpenses(
            flight_tickets_inr=65000.0,
            visa_fees_inr=45000.0,
            travel_insurance_inr=12000.0,
            initial_relocation_buffer_inr=50000.0,
            subtotal_travel_inr=172000.0
        )

        # 4. Total Year 1 Cost of Attendance
        total_first_year_inr = round(annual_tuition_inr + subtotal_living_inr + travel_exp.subtotal_travel_inr, 2)

        # Available funds
        family_contribution_inr = financials.total_family_budget_inr if financials else 0.0
        annual_available_inr = financials.annual_budget_inr if financials else 0.0
        has_collateral = financials.has_property_collateral if financials else False
        effective_budget = max(annual_available_inr, family_contribution_inr)

        # Loan requirement
        loan_needed = max(0.0, total_first_year_inr - annual_available_inr)
        funding_gap = max(0.0, total_first_year_inr - family_contribution_inr)

        # Initial liquid funds required before departure (Tuition deposit + visa + flight + health + 2 months living)
        initial_pre_departure = initial_deposit_inr + travel_exp.subtotal_travel_inr + health_inr + (monthly_rent_inr * 2)

        # Determine Feasibility Status
        if effective_budget >= total_first_year_inr:
            status = "FULLY_FUNDED"
            notes = "Family budget fully satisfies the estimated year-1 cost of attendance without requiring loans."
            is_feasible = True
        elif has_collateral or (financials and financials.loan_eligibility_status in ["PRE_APPROVED", "ELIGIBLE"]):
            status = "LOAN_ELIGIBLE"
            notes = f"Annual shortfall of ₹{loan_needed:,.0f} is within borrowing eligibility limits for partner banks."
            is_feasible = True
        elif funding_gap <= 1000000.0:
            status = "HIGH_FINANCIAL_STRETCH"
            notes = f"Funding gap of ₹{funding_gap:,.0f} requires unsecured education loan sanction or additional sponsor."
            is_feasible = True
        else:
            status = "CRITICAL_DEFICIT"
            notes = f"Significant funding shortfall of ₹{funding_gap:,.0f}. Strongly recommend exploring lower-tuition public alternatives or secured education loan."
            is_feasible = False

        # Matching Loan Options
        matching_loans: List[LoanOption] = []
        for partner in FinancialEngine.BANKING_PARTNERS:
            if not has_collateral and partner["collateral_required"]:
                continue  # Skip secured loans if no property collateral
            emi = FinancialEngine.calculate_emi(
                principal_inr=min(loan_needed, partner["max_loan_amount_inr"]) if loan_needed > 0 else 1000000.0,
                annual_rate_percent=partner["indicative_interest_rate_percent"],
                tenure_years=partner["tenure_years"]
            )
            matching_loans.append(LoanOption(
                bank_name=partner["bank_name"],
                loan_type=partner["loan_type"],
                indicative_interest_rate_percent=partner["indicative_interest_rate_percent"],
                interest_type=partner["interest_type"],
                max_loan_amount_inr=partner["max_loan_amount_inr"],
                tenure_years=partner["tenure_years"],
                moratorium_months=partner["moratorium_months"],
                processing_fee_percent=partner["processing_fee_percent"],
                collateral_required=partner["collateral_required"],
                estimated_monthly_emi_inr=emi,
                required_documentation=partner["required_documentation"]
            ))

        return FinancialFeasibilityReport(
            student_id=student.id,
            course_name=course.course_name,
            university_name=university.name,
            country=university.country,
            currency=course.tuition_fee_currency,
            education_expenses=edu_exp,
            living_expenses=living_exp,
            travel_expenses=travel_exp,
            total_estimated_study_abroad_cost_inr=total_first_year_inr,
            available_family_contribution_inr=family_contribution_inr,
            expected_scholarship_inr=0.0,
            required_education_loan_inr=round(loan_needed, 2),
            funding_gap_inr=round(funding_gap, 2),
            initial_funds_required_before_departure_inr=round(initial_pre_departure, 2),
            is_financially_feasible=is_feasible,
            feasibility_status=status,
            feasibility_notes=notes,
            matching_loan_options=matching_loans
        )
