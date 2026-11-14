"use client";

import React, { useState } from 'react';

export default function QuestionnaireForm({ onSubmitted }: { onSubmitted?: (studentId: string) => void }) {
  const [formData, setFormData] = useState({
    crm_lead_id: 'LEAD-2027-LIVE-01',
    first_name: 'Dishik',
    last_name: 'Kumar',
    email: 'dishik.kumar@example.com',
    phone: '+919876543210',
    highest_qualification: 'B.Tech Computer Science',
    completion_year: 2025,
    ug_percentage: 78.5,
    backlogs: 0,
    work_exp_months: 18,
    ielts_overall: 7.0,
    ielts_sub: 6.5,
    gre_quant: 162,
    preferred_course: 'MSc Data Science & Artificial Intelligence',
    preferred_country: 'United Kingdom',
    annual_budget: 2800000,
    total_budget: 4500000,
    loan_required: true
  });

  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    const payload = {
      crm_lead_id: formData.crm_lead_id,
      student: {
        first_name: formData.first_name,
        last_name: formData.last_name,
        email: formData.email,
        phone: formData.phone,
        nationality: "Indian"
      },
      academics: {
        highest_qualification: formData.highest_qualification,
        completion_year: Number(formData.completion_year),
        stream_specialisation: "Computer Science",
        undergraduate_percentage: Number(formData.ug_percentage),
        total_backlogs_history: Number(formData.backlogs),
        work_experience_months: Number(formData.work_exp_months)
      },
      examinations: [
        {
          exam_type: "IELTS",
          status: "COMPLETED",
          overall_score: Number(formData.ielts_overall),
          score_sub_reading: Number(formData.ielts_sub),
          score_sub_writing: Number(formData.ielts_sub),
          score_sub_listening: Number(formData.ielts_sub),
          score_sub_speaking: Number(formData.ielts_sub)
        }
      ],
      preferences: {
        preferred_course: formData.preferred_course,
        preferred_countries: [formData.preferred_country],
        target_intake_season: "FALL",
        target_intake_year: 2027
      },
      financials: {
        total_family_budget_inr: Number(formData.total_budget),
        annual_budget_inr: Number(formData.annual_budget),
        loan_required: formData.loan_required,
        loan_eligibility_status: "PRE_APPROVED"
      }
    };

    try {
      const res = await fetch('http://localhost:8000/api/v1/webhooks/superleap', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Superleap-Signature': 'sha256=bypass_signature' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (res.ok) {
        alert(`Intake registered successfully! Student ID: ${data.student_id}`);
        if (onSubmitted) onSubmitted(data.student_id);
      } else {
        alert(`Failed: ${JSON.stringify(data)}`);
      }
    } catch (err) {
      alert(`Network error: ${err}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
      <div className="border-b border-slate-100 pb-4 mb-6">
        <h2 className="text-lg font-bold text-slate-900">Student Consultation Questionnaire (15 Key Vectors)</h2>
        <p className="text-xs text-slate-500">Transmits structured consultation data to Superleap CRM webhook ingestion pipeline.</p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div>
          <h3 className="text-xs font-bold text-sky-700 uppercase tracking-wider mb-3">1. Identification & Contact</h3>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">CRM Lead ID *</label>
              <input type="text" value={formData.crm_lead_id} onChange={e => setFormData({...formData, crm_lead_id: e.target.value})} required className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">First Name *</label>
              <input type="text" value={formData.first_name} onChange={e => setFormData({...formData, first_name: e.target.value})} required className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Last Name *</label>
              <input type="text" value={formData.last_name} onChange={e => setFormData({...formData, last_name: e.target.value})} required className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Email Address *</label>
              <input type="email" value={formData.email} onChange={e => setFormData({...formData, email: e.target.value})} required className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
          </div>
        </div>

        <div>
          <h3 className="text-xs font-bold text-sky-700 uppercase tracking-wider mb-3">2. Academics & Transcripts</h3>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Highest Qualification *</label>
              <input type="text" value={formData.highest_qualification} onChange={e => setFormData({...formData, highest_qualification: e.target.value})} required className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Graduation Year *</label>
              <input type="number" value={formData.completion_year} onChange={e => setFormData({...formData, completion_year: Number(e.target.value)})} required className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Undergraduate % *</label>
              <input type="number" step="0.1" value={formData.ug_percentage} onChange={e => setFormData({...formData, ug_percentage: Number(e.target.value)})} required className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Historical Backlogs</label>
              <input type="number" value={formData.backlogs} onChange={e => setFormData({...formData, backlogs: Number(e.target.value)})} className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
          </div>
        </div>

        <div>
          <h3 className="text-xs font-bold text-sky-700 uppercase tracking-wider mb-3">3. Standardized Tests & Experience</h3>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">IELTS Overall</label>
              <input type="number" step="0.5" value={formData.ielts_overall} onChange={e => setFormData({...formData, ielts_overall: Number(e.target.value)})} className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">IELTS Min Sub-band</label>
              <input type="number" step="0.5" value={formData.ielts_sub} onChange={e => setFormData({...formData, ielts_sub: Number(e.target.value)})} className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">GRE Quant (Optional)</label>
              <input type="number" value={formData.gre_quant} onChange={e => setFormData({...formData, gre_quant: Number(e.target.value)})} className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Work Experience (Months)</label>
              <input type="number" value={formData.work_exp_months} onChange={e => setFormData({...formData, work_exp_months: Number(e.target.value)})} className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
          </div>
        </div>

        <div>
          <h3 className="text-xs font-bold text-sky-700 uppercase tracking-wider mb-3">4. Course Preferences & Financials</h3>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Target Course *</label>
              <input type="text" value={formData.preferred_course} onChange={e => setFormData({...formData, preferred_course: e.target.value})} required className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Preferred Country *</label>
              <select value={formData.preferred_country} onChange={e => setFormData({...formData, preferred_country: e.target.value})} className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none">
                <option value="United Kingdom">United Kingdom</option>
                <option value="Germany">Germany</option>
                <option value="Ireland">Ireland</option>
                <option value="United States">United States</option>
                <option value="Canada">Canada</option>
                <option value="Australia">Australia</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Annual Budget (INR) *</label>
              <input type="number" value={formData.annual_budget} onChange={e => setFormData({...formData, annual_budget: Number(e.target.value)})} required className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Total Family Budget (INR) *</label>
              <input type="number" value={formData.total_budget} onChange={e => setFormData({...formData, total_budget: Number(e.target.value)})} required className="w-full text-xs p-2.5 border border-slate-300 rounded focus:border-sky-500 outline-none" />
            </div>
          </div>
        </div>

        <div className="pt-4 border-t border-slate-100 flex items-center justify-between">
          <label className="flex items-center space-x-2 text-xs text-slate-600">
            <input type="checkbox" defaultChecked className="rounded border-slate-300 text-sky-600" />
            <span>Digital Personal Data Protection (DPDP) Act 2023 Consent Recorded</span>
          </label>
          <button type="submit" disabled={loading} className="bg-sky-600 hover:bg-sky-700 text-white font-semibold text-xs px-6 py-2.5 rounded shadow transition disabled:opacity-50">
            {loading ? 'Transmitting...' : 'Submit to Superleap Webhook Engine'}
          </button>
        </div>
      </form>
    </div>
  );
}
