"use client";

import React, { useState } from 'react';
import CounsellorDashboard from '../components/CounsellorDashboard';
import QuestionnaireForm from '../components/QuestionnaireForm';
import StudentAssessmentView, { AssessmentData } from '../components/StudentAssessmentView';
import RecommendationManager, { RecommendationItem } from '../components/RecommendationManager';
import FinancialFeasibilityCard, { FinancialData } from '../components/FinancialFeasibilityCard';
import InteractiveRoadmap, { TaskItem } from '../components/InteractiveRoadmap';

export default function Home() {
  const [activeTab, setActiveTab] = useState<'dashboard' | 'intake' | 'assessment' | 'financial' | 'roadmap'>('dashboard');
  const [selectedStudentId, setSelectedStudentId] = useState<string>('LEAD-2027-DISHIK-01');

  const demoAssessment: AssessmentData = {
    student_overview: "Dishik Kumar holds a B.Tech in Computer Science & AI (78.5%) with IELTS 7.0. Seeking Fall 2027 MSc Data Science.",
    approval_status: "APPROVED",
    swot: {
      strengths: [
        "Undergraduate score 78.5% exceeds published minimums across Russell Group & Tier 1 institutions.",
        "IELTS 7.0 (all sub-bands >=6.5) fulfills direct unconditional entry language requirements.",
        "18 months of relevant AI/ML software engineering industry experience."
      ],
      weaknesses: [
        "German public research universities require GRE Quant (min 160) for direct admission."
      ],
      opportunities: [
        "Qualifies for 2-year post-study UK Graduate Route and 18-month German stay-back.",
        "Eligible for international merit scholarship consideration (10-20% fee waiver)."
      ],
      risks: [
        "Tuition fee deposit required within 30 days of conditional offer receipt."
      ]
    },
    prioritized_next_steps: [
      "1. Finalize shortlisted target programs (Manchester, Leeds, TUM).",
      "2. Procure official sealed academic transcripts and 2 academic letters of recommendation.",
      "3. Initiate partner bank education loan pre-sanction file with SBI / HDFC Credila.",
      "4. Submit Statement of Purpose (SOP) draft for counsellor editorial review."
    ]
  };

  const demoRecommendations: RecommendationItem[] = [
    {
      id: "rec-1",
      course_name: "MSc Advanced Computer Science",
      university_name: "University of Manchester",
      country: "United Kingdom",
      city: "Manchester",
      qs_ranking: 32,
      category: "MODERATE",
      annual_tuition_fee_inr: 3795000,
      confidence_level: "VERIFIED_OFFICIAL",
      source_url: "https://www.manchester.ac.uk",
      eligibility_explanation: "UG % 78.5% exceeds required 70.0% (+8.5%). IELTS 7.0 satisfies direct entry. 0 backlogs.",
      is_counsellor_approved: true
    },
    {
      id: "rec-2",
      course_name: "MSc Data Science and Analytics",
      university_name: "University of Leeds",
      country: "United Kingdom",
      city: "Leeds",
      qs_ranking: 82,
      category: "SAFE",
      annual_tuition_fee_inr: 3465000,
      confidence_level: "VERIFIED_OFFICIAL",
      source_url: "https://www.leeds.ac.uk",
      eligibility_explanation: "UG % 78.5% exceeds required 65.0% (+13.5%). IELTS 7.0 exceeds 6.5 cutoff. Safe match.",
      is_counsellor_approved: true
    },
    {
      id: "rec-3",
      course_name: "MSc Computing (AI & Machine Learning)",
      university_name: "Imperial College London",
      country: "United Kingdom",
      city: "London",
      qs_ranking: 6,
      category: "COMPETITIVE",
      annual_tuition_fee_inr: 4592500,
      confidence_level: "VERIFIED_OFFICIAL",
      source_url: "https://www.imperial.ac.uk",
      eligibility_explanation: "Meets academic cutoff (75%). High selective pool. QS World Rank #6.",
      is_counsellor_approved: false
    }
  ];

  const demoFinancials: FinancialData = {
    annual_tuition: 3465000,
    living_cost: 1150000,
    health_insurance: 85360,
    visa_flight: 110000,
    total_first_year: 4810360,
    family_budget: 4500000,
    loan_needed: 310360,
    feasibility_status: "FULLY / LOAN ELIGIBLE"
  };

  const demoTasks: TaskItem[] = [
    { id: "1", stage_name: "1. Student Profiling", task_title: "Intake Consultation & Strategy", description: "Review transcripts and goals", owner_type: "SHARED", priority: "HIGH", start_date: "2026-11-14", due_date: "2026-11-17", status: "COMPLETED", required_documents: ["Transcripts", "Resume"] },
    { id: "2", stage_name: "2. University Shortlisting", task_title: "Curate 3-Tier Program Matrix", description: "Counsellor approves target courses", owner_type: "COUNSELLOR", priority: "CRITICAL", start_date: "2026-11-18", due_date: "2026-11-25", status: "COMPLETED", required_documents: ["Recommendation Pack"] },
    { id: "3", stage_name: "3. Examination Preparation", task_title: "Official Score Dispatch", description: "Send IELTS 7.0 score to universities", owner_type: "STUDENT", priority: "HIGH", start_date: "2026-11-26", due_date: "2026-12-05", status: "IN_PROGRESS", required_documents: ["IELTS TRF"] },
    { id: "4", stage_name: "5. Document Collection", task_title: "Transcripts & 2 Letters of Recommendation", description: "Collect signed letters on college letterhead", owner_type: "STUDENT", priority: "CRITICAL", start_date: "2026-12-01", due_date: "2026-12-20", status: "PENDING", required_documents: ["LORs", "Official Transcripts"] },
    { id: "5", stage_name: "6. SOP Drafting & Review", task_title: "Statement of Purpose Editorial Audit", description: "Align candidate motivation with university research", owner_type: "SHARED", priority: "CRITICAL", start_date: "2026-12-15", due_date: "2027-01-05", status: "PENDING", required_documents: ["SOP Draft"] },
    { id: "6", stage_name: "7. Application Submission", task_title: "Submit Round 1 University Applications", description: "Pay app fees and upload files", owner_type: "COUNSELLOR", priority: "CRITICAL", start_date: "2027-01-10", due_date: "2027-01-20", status: "PENDING", required_documents: ["Application Acknowledgment"] },
    { id: "7", stage_name: "11. Education Loan Processing", task_title: "Partner Bank Sanction Letter", description: "Execute file with SBI Global Ed-Vantage desk", owner_type: "SHARED", priority: "HIGH", start_date: "2027-03-01", due_date: "2027-03-25", status: "PENDING", required_documents: ["Sanction Letter"] },
    { id: "8", stage_name: "13. Deposit & CAS / I-20", task_title: "Tuition Deposit & CAS Request", description: "Pay deposit to secure unconditional offer", owner_type: "SHARED", priority: "CRITICAL", start_date: "2027-04-15", due_date: "2027-04-30", status: "PENDING", required_documents: ["Official CAS Statement"] },
    { id: "9", stage_name: "15. Visa Application", task_title: "Visa Filing & VFS Biometrics", description: "Submit UKVI application and attend biometric appointment", owner_type: "STUDENT", priority: "CRITICAL", start_date: "2027-06-01", due_date: "2027-06-15", status: "PENDING", required_documents: ["Passport", "VFS Appointment"] },
    { id: "10", stage_name: "20. Departure & Enrolment", task_title: "Campus Registration & Enrolment", description: "Arrive at destination and register", owner_type: "STUDENT", priority: "CRITICAL", start_date: "2027-09-01", due_date: "2027-09-08", status: "PENDING", required_documents: ["University ID Card"] }
  ];

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      {/* Header */}
      <header className="bg-slate-900 border-b border-slate-800 text-white sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-9 h-9 bg-sky-500 rounded-lg flex items-center justify-center font-bold text-white shadow-md">LO</div>
            <div>
              <span className="text-base font-bold tracking-tight">Learn Overseas</span>
              <span className="text-xs text-sky-400 font-medium block">Right Fit AI Decision-Support Platform</span>
            </div>
          </div>
          <div className="text-xs bg-slate-800 text-slate-300 px-3 py-1 rounded-full border border-slate-700">
            Counsellor Call-sign: <strong className="text-sky-400">Priya Sharma</strong>
          </div>
        </div>
      </header>

      {/* Tabs */}
      <div className="bg-white border-b border-slate-200 shadow-sm sticky top-16 z-40">
        <div className="max-w-7xl mx-auto px-4 flex space-x-8">
          {(['dashboard', 'intake', 'assessment', 'financial', 'roadmap'] as const).map(tab => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`py-4 text-sm capitalize border-b-2 transition ${
                activeTab === tab
                  ? 'border-sky-600 text-sky-600 font-semibold'
                  : 'border-transparent text-slate-500 font-medium hover:text-slate-700'
              }`}
            >
              {tab === 'intake' ? 'Student Questionnaire' : tab}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <main className="flex-1 max-w-7xl mx-auto px-4 py-8 w-full">
        {activeTab === 'dashboard' && (
          <CounsellorDashboard onSelectStudent={(id) => { setSelectedStudentId(id); setActiveTab('assessment'); }} />
        )}
        {activeTab === 'intake' && (
          <QuestionnaireForm onSubmitted={(id) => { setSelectedStudentId(id); setActiveTab('assessment'); }} />
        )}
        {activeTab === 'assessment' && (
          <div className="space-y-8">
            <StudentAssessmentView
              studentName="Dishik Kumar"
              leadId="LEAD-2027-DISHIK-01"
              qualification="B.Tech Computer Science & AI"
              ugPercentage={78.5}
              assessment={demoAssessment}
              onSignOff={() => { alert("Assessment Approved! Roadmap is now unlocked."); setActiveTab('roadmap'); }}
            />
            <RecommendationManager
              recommendations={demoRecommendations}
              onApprove={(id) => alert(`Approved recommendation ${id}`)}
            />
          </div>
        )}
        {activeTab === 'financial' && (
          <FinancialFeasibilityCard data={demoFinancials} />
        )}
        {activeTab === 'roadmap' && (
          <InteractiveRoadmap
            studentId="LEAD-2027-DISHIK-01"
            targetIntake="Fall 2027"
            tasks={demoTasks}
            onTaskToggle={(id, status) => alert(`Updated task ${id} status: ${status}`)}
          />
        )}
      </main>
    </div>
  );
}
