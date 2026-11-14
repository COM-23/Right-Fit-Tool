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

    # Partner Banking Profiles
    BANKING_PARTNERS = [
        {
            "bank_name": "State Bank of India (Global Ed-Vantage)",
            "loan_type": "Secured Education Loan",
            "indicative_interest_rate_percent": 9.15,
            "interest_type": "Floating (EBLR linked)",
            "max_loan_amount_inr": 15000000.0,
            "tenure_years": 15,
            "moratorium_months": 18,
            "processing_fee_percent": 0.50,
            "collateral_required": True,
            "required_documentation": [
                "Property title deeds and municipal tax receipts",
                "ITR filings of parents / co-applicant (last 3 years)",
                "Bank statements of co-applicant (last 6 months)",
                "Student academic marksheets and entrance scores",
                "University offer letter and fee structure estimate"
            ]
        },
        {
            "bank_name": "HDFC Credila",
            "loan_type": "Customised Education Loan (Secured / Unsecured)",
            "indicative_interest_rate_percent": 11.25,
            "interest_type": "Floating",
            "max_loan_amount_inr": 7500000.0,
            "tenure_years": 12,
            "moratorium_months": 12,
            "processing_fee_percent": 1.0,
            "collateral_required": False,
            "required_documentation": [
                "Salary slips of co-borrower (last 3 months)",
                "Form 16 and ITR (last 2 years)",
                "Bank statement showing salary credits (last 6 months)",
                "KYC documents of student and co-borrower",
                "Admission letter and cost breakdown"
            ]
        },
        {
            "bank_name": "Avanse Financial Services",
            "loan_type": "Unsecured Education Loan",
            "indicative_interest_rate_percent": 12.50,
            "interest_type": "Floating",
            "max_loan_amount_inr": 5000000.0,
            "tenure_years": 10,
            "moratorium_months": 6,
            "processing_fee_percent": 1.25,
            "collateral_required": False,
            "required_documentation": [
                "Co-borrower income documents (ITR + Form 16)",
                "Electricity bill / proof of residence",
                "Admission confirmation and I-20 / CAS statement",
                "Academic transcripts"
            ]
        },
        {
            "bank_name": "Prodigy Finance",
            "loan_type": "USD Non-Cosigner / No Collateral Loan",
            "indicative_interest_rate_percent": 13.20,
            "interest_type": "Variable (30-day SOFR + margin)",
            "max_loan_amount_inr": 8000000.0,
            "tenure_years": 10,
            "moratorium_months": 6,
            "processing_fee_percent": 2.5,
            "collateral_required": False,
            "required_documentation": [
                "Valid Indian passport",
                "Official university acceptance letter",
                "Credit report (CIBIL / Experian)",
                "Undergraduate degree certificate and transcripts"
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
        bench = FinancialEngine.COUNTRY_LIVING_BENCHMARKS.get(country, FinancialEngine.COUNTRY_LIVING_BENCHMARKS["United Kingdom"])
        fx = bench["fx_rate_inr"]

        # 1. Education Expenses
        annual_tuition_inr = course.annual_tuition_fee_inr
        duration_years = max(1.0, course.duration_months / 12.0)
        total_course_tuition_inr = round(annual_tuition_inr * duration_years, 2)
        initial_deposit_inr = round(course.initial_deposit_required * fx, 2)
        app_fees_inr = 15000.0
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

        # 2. Living Expenses (Annual)
        is_london = "London" in university.city and country == "United Kingdom"
        if is_london:
            rent_local = bench.get("monthly_rent_inner_london_gbp", 1050.0)
        else:
            rent_local = bench.get("monthly_rent_outer_london_gbp", bench.get("monthly_rent_eur", bench.get("monthly_rent_usd", 800.0)))
        
        monthly_rent_inr = round(rent_local * fx, 2)
        annual_rent_inr = round(monthly_rent_inr * 12, 2)
        food_inr = round(bench.get("food_annual_gbp", bench.get("food_annual_eur", bench.get("food_annual_usd", 2500.0))) * fx, 2)
        transport_inr = round(bench.get("transport_annual_gbp", bench.get("transport_annual_eur", bench.get("transport_annual_usd", 1000.0))) * fx, 2)
        utilities_inr = round(bench.get("utilities_annual_gbp", bench.get("utilities_annual_eur", bench.get("utilities_annual_usd", 1000.0))) * fx, 2)
        health_inr = round(bench.get("health_insurance_annual_gbp", bench.get("health_insurance_annual_eur", bench.get("health_insurance_annual_usd", 1000.0))) * fx, 2)
        personal_inr = round(bench.get("personal_annual_gbp", bench.get("personal_annual_eur", bench.get("personal_annual_usd", 1500.0))) * fx, 2)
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

        # Loan requirement
        loan_needed = max(0.0, total_first_year_inr - annual_available_inr)
        funding_gap = max(0.0, total_first_year_inr - family_contribution_inr)

        # Initial liquid funds required before departure (Tuition deposit + visa + flight + health + 2 months living)
        initial_pre_departure = initial_deposit_inr + travel_exp.subtotal_travel_inr + health_inr + (monthly_rent_inr * 2)

        # Determine Feasibility Status
        if annual_available_inr >= total_first_year_inr:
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
