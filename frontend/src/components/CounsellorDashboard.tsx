"use client";

import React, { useEffect, useState } from 'react';

interface StudentSummary {
  id: string;
  crm_lead_id: string;
  full_name: string;
  email: string;
  highest_qualification: string;
  ug_percentage: number;
  preferred_course: string;
  target_intake: string;
  assessment_status: string;
}

export default function CounsellorDashboard({ onSelectStudent }: { onSelectStudent: (id: string) => void }) {
  const [students, setStudents] = useState<StudentSummary[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchRoster = async () => {
    try {
      const res = await fetch('http://localhost:8000/api/v1/students');
      if (res.ok) {
        const data = await res.json();
        setStudents(data);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRoster();
  }, []);

  const total = students.length;
  const pending = students.filter(s => s.assessment_status !== 'APPROVED').length;
  const approved = students.filter(s => s.assessment_status === 'APPROVED').length;

  return (
    <div className="space-y-6">
      {/* KPI Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Total Consultations</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{total}</p>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Pending Counsellor Review</p>
          <p className="text-2xl font-bold text-amber-600 mt-1">{pending}</p>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Counsellor Approved</p>
          <p className="text-2xl font-bold text-emerald-600 mt-1">{approved}</p>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <p className="text-xs font-medium text-slate-500">Target Intake Season</p>
          <p className="text-2xl font-bold text-sky-700 mt-1">Fall 2027</p>
        </div>
      </div>

      {/* Roster Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900">Active Candidate Roster</h2>
            <p className="text-xs text-slate-500">Real-time status of incoming Superleap CRM consultations</p>
          </div>
          <button onClick={fetchRoster} className="text-xs bg-slate-100 hover:bg-slate-200 text-slate-700 px-3 py-1.5 rounded transition">
            Refresh Candidates
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-600">
            <thead className="bg-slate-50 text-slate-700 font-semibold border-b border-slate-200 uppercase tracking-wider text-[11px]">
              <tr>
                <th className="py-3 px-4">CRM Lead ID</th>
                <th className="py-3 px-4">Student Name</th>
                <th className="py-3 px-4">Target Course</th>
                <th className="py-3 px-4">UG %</th>
                <th className="py-3 px-4">Target Intake</th>
                <th className="py-3 px-4">Assessment Status</th>
                <th className="py-3 px-4">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {students.map((s) => (
                <tr key={s.id} className="hover:bg-slate-50 transition">
                  <td className="py-3 px-4 font-mono font-medium text-sky-700">{s.crm_lead_id}</td>
                  <td className="py-3 px-4 font-semibold text-slate-900">{s.full_name}</td>
                  <td className="py-3 px-4">{s.preferred_course || 'Postgraduate'}</td>
                  <td className="py-3 px-4">{s.ug_percentage ? s.ug_percentage.toFixed(1) + '%' : 'N/A'}</td>
                  <td className="py-3 px-4">{s.target_intake || 'Fall 2027'}</td>
                  <td className="py-3 px-4">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${s.assessment_status === 'APPROVED' ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'}`}>
                      {s.assessment_status}
                    </span>
                  </td>
                  <td className="py-3 px-4">
                    <button onClick={() => onSelectStudent(s.id)} className="text-xs bg-sky-50 text-sky-700 hover:bg-sky-100 px-3 py-1 rounded font-semibold border border-sky-200 transition">
                      View Decision Pack
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
