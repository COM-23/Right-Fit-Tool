"use client";

import React from 'react';

export interface AssessmentData {
  student_overview: string;
  approval_status: string;
  swot: {
    strengths: string[];
    weaknesses: string[];
    opportunities: string[];
    risks: string[];
  };
  prioritized_next_steps: string[];
}

export default function StudentAssessmentView({
  studentName,
  leadId,
  qualification,
  ugPercentage,
  assessment,
  onSignOff
}: {
  studentName: string;
  leadId: string;
  qualification: string;
  ugPercentage: number;
  assessment: AssessmentData;
  onSignOff: () => void;
}) {
  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-slate-900 text-white p-6 rounded-xl shadow-md flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <span className="text-xs font-semibold text-sky-400 uppercase tracking-wider">Active Candidate Decision Pack</span>
          <h2 className="text-xl font-bold mt-0.5">{studentName} ({leadId})</h2>
          <p className="text-xs text-slate-300 mt-1">
            {qualification} ({ugPercentage ? ugPercentage.toFixed(1) + '%' : 'N/A'}) | Status: {assessment.approval_status}
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={onSignOff}
            className="bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs px-5 py-2.5 rounded shadow transition"
          >
            Counsellor Formal Sign-Off
          </button>
        </div>
      </div>

      {/* SWOT Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white p-4 rounded-xl border border-emerald-100 shadow-sm">
          <h3 className="text-xs font-bold text-emerald-800 uppercase tracking-wider mb-2 flex items-center">
            <span className="w-2 h-2 rounded-full bg-emerald-500 mr-2"></span> Key Strengths
          </h3>
          <ul className="text-xs text-slate-600 space-y-1.5 list-disc pl-4">
            {assessment.swot.strengths.map((s, idx) => (
              <li key={idx}>{s}</li>
            ))}
          </ul>
        </div>

        <div className="bg-white p-4 rounded-xl border border-amber-100 shadow-sm">
          <h3 className="text-xs font-bold text-amber-800 uppercase tracking-wider mb-2 flex items-center">
            <span className="w-2 h-2 rounded-full bg-amber-500 mr-2"></span> Identified Gaps
          </h3>
          <ul className="text-xs text-slate-600 space-y-1.5 list-disc pl-4">
            {assessment.swot.weaknesses.map((w, idx) => (
              <li key={idx}>{w}</li>
            ))}
          </ul>
        </div>

        <div className="bg-white p-4 rounded-xl border border-sky-100 shadow-sm">
          <h3 className="text-xs font-bold text-sky-800 uppercase tracking-wider mb-2 flex items-center">
            <span className="w-2 h-2 rounded-full bg-sky-500 mr-2"></span> Opportunities
          </h3>
          <ul className="text-xs text-slate-600 space-y-1.5 list-disc pl-4">
            {assessment.swot.opportunities.map((o, idx) => (
              <li key={idx}>{o}</li>
            ))}
          </ul>
        </div>

        <div className="bg-white p-4 rounded-xl border border-rose-100 shadow-sm">
          <h3 className="text-xs font-bold text-rose-800 uppercase tracking-wider mb-2 flex items-center">
            <span className="w-2 h-2 rounded-full bg-rose-500 mr-2"></span> Strategic Risks
          </h3>
          <ul className="text-xs text-slate-600 space-y-1.5 list-disc pl-4">
            {assessment.swot.risks.map((r, idx) => (
              <li key={idx}>{r}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* Prioritized Action Steps */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
        <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider mb-3">Prioritized Counsellor Next Steps</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs text-slate-700">
          {assessment.prioritized_next_steps.map((step, idx) => (
            <div key={idx} className="p-3 bg-slate-50 border border-slate-200 rounded">
              {step}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
