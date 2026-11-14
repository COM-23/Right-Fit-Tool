from typing import List, Optional
from pydantic import BaseModel, Field


class EducationExpenses(BaseModel):
    annual_tuition_fee_inr: float
    total_course_tuition_inr: float
    initial_deposit_inr: float
    university_application_fees_inr: float = 15000.0
    examination_fees_inr: float = 25000.0
    certification_expenses_inr: float = 10000.0
    subtotal_education_inr: float


class LivingExpenses(BaseModel):
    monthly_rent_inr: float
    annual_accommodation_inr: float
    food_inr: float
    transportation_inr: float
    utilities_inr: float
    health_insurance_inr: float
    personal_expenses_inr: float
    subtotal_annual_living_inr: float


class TravelAndRelocationExpenses(BaseModel):
    flight_tickets_inr: float = 65000.0
    visa_fees_inr: float = 45000.0
    travel_insurance_inr: float = 12000.0
    initial_relocation_buffer_inr: float = 50000.0
    subtotal_travel_inr: float


class LoanOption(BaseModel):
    bank_name: str
    loan_type: str  # Secured / Unsecured / USD Non-cosigner
    indicative_interest_rate_percent: float
    interest_type: str  # Fixed / Floating
    max_loan_amount_inr: float
    tenure_years: int
    moratorium_months: int
    processing_fee_percent: float
    collateral_required: bool
    estimated_monthly_emi_inr: float
    required_documentation: List[str]


class FinancialFeasibilityReport(BaseModel):
    student_id: str
    course_name: str
    university_name: str
    country: str
    currency: str
    
    education_expenses: EducationExpenses
    living_expenses: LivingExpenses
    travel_expenses: TravelAndRelocationExpenses
    
    total_estimated_study_abroad_cost_inr: float
    available_family_contribution_inr: float
    expected_scholarship_inr: float = 0.0
    required_education_loan_inr: float
    funding_gap_inr: float
    initial_funds_required_before_departure_inr: float
    
    is_financially_feasible: bool
    feasibility_status: str  # FULLY_FUNDED, LOAN_ELIGIBLE, HIGH_FINANCIAL_STRETCH, CRITICAL_DEFICIT
    feasibility_notes: str
    
    matching_loan_options: List[LoanOption] = Field(default_factory=list)
