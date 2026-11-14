"use client";

import React from 'react';

export interface RecommendationItem {
  id: string;
  course_name: string;
  university_name: string;
  country: string;
  city: string;
  qs_ranking?: number;
  category: 'SAFE' | 'MODERATE' | 'COMPETITIVE' | 'POTENTIALLY_ELIGIBLE';
  annual_tuition_fee_inr: number;
  confidence_level: string;
  source_url: string;
  eligibility_explanation: string;
  is_counsellor_approved: boolean;
  improvements_needed?: Array<{
    parameter_name: string;
    gap_description: string;
    recommended_action: string;
    estimated_time_weeks: number;
  }>;
}

export default function RecommendationManager({
  recommendations,
  onApprove
}: {
  recommendations: RecommendationItem[];
  onApprove: (recId: string) => void;
}) {
  const getBadgeClass = (category: string) => {
    switch (category) {
      case 'SAFE': return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'MODERATE': return 'bg-blue-50 text-blue-700 border-blue-200';
      case 'COMPETITIVE': return 'bg-amber-50 text-amber-700 border-amber-200';
      case 'POTENTIALLY_ELIGIBLE': return 'bg-purple-50 text-purple-700 border-purple-200';
      default: return 'bg-slate-50 text-slate-700 border-slate-200';
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-slate-900">Categorized Course Matches (Explainable Criteria)</h2>
          <p className="text-xs text-slate-500">Evaluated against published admissions cutoffs, language matrices, and backlog tolerances.</p>
        </div>
        <div className="flex space-x-2 text-xs">
          <span className="px-2.5 py-1 rounded border bg-emerald-50 text-emerald-700 border-emerald-200 font-medium">Safe Match</span>
          <span className="px-2.5 py-1 rounded border bg-blue-50 text-blue-700 border-blue-200 font-medium">Moderate Match</span>
          <span className="px-2.5 py-1 rounded border bg-amber-50 text-amber-700 border-amber-200 font-medium">Competitive Match</span>
          <span className="px-2.5 py-1 rounded border bg-purple-50 text-purple-700 border-purple-200 font-medium">Potentially Eligible</span>
        </div>
      </div>

      <div className="space-y-4">
        {recommendations.map((r) => (
          <div key={r.id} className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center space-x-2">
                <span className={`px-2 py-0.5 rounded border text-[11px] font-bold ${getBadgeClass(r.category)}`}>
                  {r.category.replace('_', ' ')}
                </span>
                <span className="text-xs text-slate-500 font-medium">QS Rank: #{r.qs_ranking || 'N/A'}</span>
                <span className="text-xs text-slate-400">• {r.country} ({r.city})</span>
              </div>
              <h3 className="text-sm font-bold text-slate-900">
                {r.course_name} — <span className="text-slate-600 font-normal">{r.university_name}</span>
              </h3>
              <p className="text-xs text-slate-600">{r.eligibility_explanation}</p>
              
              {r.improvements_needed && r.improvements_needed.length > 0 && (
                <div className="mt-2 bg-purple-50 p-2.5 rounded border border-purple-100 text-xs text-purple-900">
                  <strong className="block font-semibold mb-0.5">Required Profile Intervention:</strong>
                  {r.improvements_needed.map((imp, idx) => (
                    <p key={idx}>• {imp.recommended_action} (Estimated time: {imp.estimated_time_weeks} weeks)</p>
                  ))}
                </div>
              )}

              <div className="text-[11px] text-slate-500 pt-1">
                Annual Tuition: <strong>₹{Number(r.annual_tuition_fee_inr).toLocaleString()}</strong> |
                Confidence: <span className="text-emerald-700 font-medium">{r.confidence_level}</span> |
                <a href={r.source_url} target="_blank" rel="noreferrer" className="text-sky-600 hover:underline">
                  Official Admission Page
                </a>
              </div>
            </div>

            <div className="flex items-center space-x-2 shrink-0">
              <button
                onClick={() => onApprove(r.id)}
                className={`text-xs px-3.5 py-1.5 rounded font-semibold border transition ${
                  r.is_counsellor_approved
                    ? 'bg-emerald-600 text-white border-emerald-700'
                    : 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100 border-emerald-200'
                }`}
              >
                {r.is_counsellor_approved ? 'Approved ✓' : 'Approve Match'}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
