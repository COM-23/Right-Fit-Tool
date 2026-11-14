from typing import Dict, Any, List


class AdditionalIntelligenceService:
    IMMIGRATION_DATA = {
        "United Kingdom": {
            "visa_category": "Student Visa (Subclass formerly Tier 4)",
            "post_study_work_permit": "Graduate Route Visa",
            "stay_back_duration": "2 Years for Master's graduates (3 Years for PhD)",
            "work_permit_eligibility": "Must have completed an eligible course from an approved UK Higher Education Provider with a track record of compliance.",
            "dependent_policy": "Dependents allowed only for postgraduate research programs or government-sponsored courses.",
            "official_source": "https://www.gov.uk/graduate-visa"
        },
        "Germany": {
            "visa_category": "National Visa for Study (Aufenthaltserlaubnis zur Ausbildung)",
            "post_study_work_permit": "18-Month Job-Seeking Residence Permit (Section 20 (3) No. 1 AufenthG)",
            "stay_back_duration": "18 Months",
            "work_permit_eligibility": "Graduates of state or state-recognized German universities; can work full-time in any employment while searching for qualified role.",
            "dependent_policy": "Spouse and children permitted to join under standard family reunification regulations.",
            "official_source": "https://www.make-it-in-germany.com/en/study-training/studies-in-germany/job-after-studies"
        },
        "United States": {
            "visa_category": "F-1 Student Visa",
            "post_study_work_permit": "Optional Practical Training (OPT)",
            "stay_back_duration": "12 Months Initial OPT + 24 Months STEM OPT Extension (Total 36 Months for STEM degrees)",
            "work_permit_eligibility": "Directly related to major field of study; requires employer enrolled in E-Verify for STEM extension.",
            "dependent_policy": "F-2 visa dependents cannot engage in employment.",
            "official_source": "https://www.uscis.gov/working-in-the-united-states/students-and-exchange-visitors/optional-practical-training-opt-for-f-1-students"
        },
        "Ireland": {
            "visa_category": "Stamp 2 Student Permission",
            "post_study_work_permit": "Third Level Graduate Programme (Stamp 1G)",
            "stay_back_duration": "24 Months for Master's degree holders (Level 9)",
            "work_permit_eligibility": "Graduates of recognized Irish higher education institutions.",
            "dependent_policy": "Dependents permitted under general employment permit rules.",
            "official_source": "https://www.irishimmigration.ie/my-situation-has-changed-since-i-arrived-in-ireland/third-level-graduate-programme/"
        },
        "Canada": {
            "visa_category": "Study Permit",
            "post_study_work_permit": "Post-Graduation Work Permit (PGWP)",
            "stay_back_duration": "Up to 3 Years depending on program duration",
            "work_permit_eligibility": "Must graduate from a designated learning institution (DLI) and meet field-of-study alignment criteria.",
            "dependent_policy": "Open work permits for spouses of students in master's or doctoral programs.",
            "official_source": "https://www.canada.ca/en/immigration-refugees-citizenship/services/study-canada/work/after-graduation.html"
        },
        "Australia": {
            "visa_category": "Student Visa (Subclass 500)",
            "post_study_work_permit": "Temporary Graduate Visa (Subclass 485)",
            "stay_back_duration": "2 Years for Master's (Coursework), 3 Years for Master's (Research)",
            "work_permit_eligibility": "Requires completion of eligible Australian degree under Australian Study Requirement.",
            "dependent_policy": "Dependents included in visa with work rights.",
            "official_source": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/temporary-graduate-485"
        }
    }

    PART_TIME_EMPLOYMENT_DATA = {
        "United Kingdom": {
            "permitted_hours_term_time": 20,
            "permitted_hours_vacation": 40,
            "national_minimum_wage_local": "£11.44 / hour (National Living Wage for age 21+)",
            "indicative_monthly_earnings_inr": "₹75,000 - ₹95,000 / month (approx. 20 hrs/week)",
            "common_roles": "Campus student ambassador, retail assistant, barista, tutoring, warehouse logistics",
            "employment_restrictions": "Self-employment, freelance work, and professional sports/entertainment strictly forbidden.",
            "market_reality_disclaimer": "Legal permission to work 20 hours does not guarantee employment. Students must not rely on part-time wages to pay foundational tuition or visa maintenance requirements."
        },
        "Germany": {
            "permitted_hours_term_time": "140 full days or 280 half days per calendar year (or up to 20 hrs/week)",
            "permitted_hours_vacation": "Full-time within annual day allowance",
            "national_minimum_wage_local": "€12.41 / hour",
            "indicative_monthly_earnings_inr": "₹60,000 - ₹80,000 / month (Minijob basis up to €538 tax-free)",
            "common_roles": "Working Student (Werkstudent) in tech/engineering, campus HiWi (research assistant), food retail",
            "employment_restrictions": "Freelance work generally prohibited without Foreigners Authority approval.",
            "market_reality_disclaimer": "German language proficiency (B1/B2) significantly improves student employment prospects, especially for Werkstudent positions."
        },
        "United States": {
            "permitted_hours_term_time": 20,
            "permitted_hours_vacation": 40,
            "national_minimum_wage_local": "$15.00 - $18.00 / hour (varies by state and campus)",
            "indicative_monthly_earnings_inr": "₹65,000 - ₹90,000 / month",
            "common_roles": "On-campus dining, library assistant, teaching assistant (TA), graduate research assistant (RA)",
            "employment_restrictions": "Off-campus employment strictly illegal during Year 1 without explicit USCIS severe economic hardship authorization.",
            "market_reality_disclaimer": "On-campus jobs are highly competitive and cannot be used as primary proof of funds for F-1 visa interview."
        },
        "Ireland": {
            "permitted_hours_term_time": 20,
            "permitted_hours_vacation": "40 (during June, July, August, September and Dec 15 - Jan 15)",
            "national_minimum_wage_local": "€12.70 / hour",
            "indicative_monthly_earnings_inr": "₹65,000 - ₹85,000 / month",
            "common_roles": "Hospitality, retail, call centres, campus administration",
            "employment_restrictions": "Must hold valid Irish Residence Permit (IRP) card and PPS number.",
            "market_reality_disclaimer": "Living accommodation costs in Dublin are high; part-time income primarily offsets daily living costs rather than tuition."
        }
    }

    GOVERNMENT_SCHEMES_INDIA = [
        {
            "scheme_name": "Central Scheme for Interest Subsidy (CSIS) during Moratorium",
            "sponsor": "Ministry of Education, Government of India",
            "eligibility_summary": "Economically Weaker Section (EWS) students with parental annual income up to ₹4.5 Lakhs pursuing technical/professional degrees abroad.",
            "benefit": "Full interest subsidy on education loans during the course period + 1 year moratorium under IBA model scheme.",
            "sensitive_category": "Income-based (EWS)",
            "verification_requirement": "Income certificate issued by designated state authority."
        },
        {
            "scheme_name": "National Overseas Scholarship (NOS) for SC and ST Students",
            "sponsor": "Ministry of Social Justice and Empowerment / Tribal Affairs",
            "eligibility_summary": "SC/ST candidates with >=60% in qualifying degree and family annual income below ₹8 Lakhs.",
            "benefit": "Covers full tuition fees, annual maintenance allowance (USD 15,400 / GBP 9,900), visa fees, and airfare.",
            "sensitive_category": "Category-based (SC/ST)",
            "verification_requirement": "Caste certificate, income certificate, and unconditional offer letter from top 500 QS university."
        },
        {
            "scheme_name": "Telangana Chief Minister's Overseas Scholarship (Ambedkar Vidya Nidhi)",
            "sponsor": "Government of Telangana",
            "eligibility_summary": "SC/ST/BC/Minority students of Telangana domicile with family income < ₹5 Lakhs.",
            "benefit": "Grant of up to ₹20 Lakhs or actual fees whichever is less, plus one-way airfare.",
            "sensitive_category": "Domicile & Category-based",
            "verification_requirement": "State domicile certificate, income certificate, caste certificate."
        }
    ]

    @staticmethod
    def get_immigration_intelligence(country: str) -> Dict[str, Any]:
        return AdditionalIntelligenceService.IMMIGRATION_DATA.get(
            country,
            {
                "visa_category": "Standard Student Visa",
                "post_study_work_permit": "Country-specific post-study work authorization",
                "stay_back_duration": "1 - 2 Years",
                "work_permit_eligibility": "Subject to national immigration policies.",
                "dependent_policy": "Consult official consulate guidelines.",
                "official_source": "Official national immigration service"
            }
        )

    @staticmethod
    def get_part_time_employment_intelligence(country: str) -> Dict[str, Any]:
        return AdditionalIntelligenceService.PART_TIME_EMPLOYMENT_DATA.get(
            country,
            {
                "permitted_hours_term_time": 20,
                "permitted_hours_vacation": 40,
                "national_minimum_wage_local": "Competitive local hourly wage",
                "indicative_monthly_earnings_inr": "₹50,000 - ₹75,000 / month",
                "common_roles": "Service and student campus positions",
                "employment_restrictions": "Must comply with student visa conditions.",
                "market_reality_disclaimer": "Job market conditions vary; part-time work cannot be treated as guaranteed income."
            }
        )

    @staticmethod
    def get_applicable_government_schemes(student: Student) -> List[Dict[str, Any]]:
        # Returns public schemes with conditional disclaimers
        schemes = []
        for s in AdditionalIntelligenceService.GOVERNMENT_SCHEMES_INDIA:
            schemes.append({
                "scheme_name": s["scheme_name"],
                "sponsor": s["sponsor"],
                "eligibility_summary": s["eligibility_summary"],
                "benefit": s["benefit"],
                "notice": "Eligibility is subject to formal verification of income/category documents and annual government budgetary allocation. No benefit is guaranteed."
            })
        return schemes
