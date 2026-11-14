"use client";

import React, { useState } from 'react';

export interface TaskItem {
  id: string;
  stage_name: string;
  task_title: string;
  description: string;
  owner_type: 'COUNSELLOR' | 'STUDENT' | 'SHARED';
  priority: string;
  start_date: string;
  due_date: string;
  status: string;
  required_documents: string[];
}

export default function InteractiveRoadmap({
  studentId,
  targetIntake,
  tasks,
  onTaskToggle
}: {
  studentId: string;
  targetIntake: string;
  tasks: TaskItem[];
  onTaskToggle?: (taskId: string, currentStatus: string) => void;
}) {
  const [filter, setFilter] = useState<'ALL' | 'COUNSELLOR' | 'STUDENT' | 'SHARED'>('ALL');

  const filteredTasks = tasks.filter(t => filter === 'ALL' || t.owner_type === filter);

  const getOwnerBadge = (owner: string) => {
    switch (owner) {
      case 'COUNSELLOR': return 'bg-indigo-100 text-indigo-700';
      case 'STUDENT': return 'bg-amber-100 text-amber-700';
      case 'SHARED': return 'bg-slate-200 text-slate-700';
      default: return 'bg-slate-100 text-slate-600';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <span className="text-xs font-bold text-emerald-600 uppercase tracking-wider">Counsellor Approved Execution Plan</span>
          <h2 className="text-lg font-bold text-slate-900 mt-0.5">Dynamic 20-Stage Study-Abroad Roadmap</h2>
          <p className="text-xs text-slate-500">Intake Target: {targetIntake} | Milestone dependencies calculated dynamically.</p>
        </div>
        <div className="flex items-center space-x-3">
          <a
            href={`http://localhost:8000/api/v1/roadmaps/export/pdf/${studentId}`}
            download
            className="bg-slate-900 hover:bg-slate-800 text-white font-semibold text-xs px-5 py-2.5 rounded shadow transition"
          >
            Download Official PDF Action Plan
          </a>
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="flex items-center space-x-2 text-xs">
        <span className="text-slate-500 font-medium">Filter by Ownership:</span>
        {(['ALL', 'COUNSELLOR', 'STUDENT', 'SHARED'] as const).map(tab => (
          <button
            key={tab}
            onClick={() => setFilter(tab)}
            className={`px-3 py-1 rounded font-semibold border transition ${
              filter === tab ? 'bg-sky-600 text-white border-sky-700' : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Tasks List */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
        {filteredTasks.map((t) => (
          <div key={t.id} className="p-3.5 rounded-lg border border-slate-100 bg-slate-50 flex items-center justify-between gap-4 hover:bg-slate-100 transition">
            <div className="space-y-0.5">
              <div className="flex items-center space-x-2">
                <span className="text-[11px] font-bold text-sky-800">{t.stage_name}</span>
                <span className={`text-[10px] px-2 py-0.5 rounded font-semibold ${getOwnerBadge(t.owner_type)}`}>
                  {t.owner_type}
                </span>
                <span className="text-[10px] text-slate-400">Deadline: {t.due_date}</span>
              </div>
              <p className="text-xs font-semibold text-slate-900">{t.task_title}</p>
              <p className="text-xs text-slate-500">{t.description}</p>
              {t.required_documents && t.required_documents.length > 0 && (
                <p className="text-[10px] text-slate-400 pt-0.5">
                  Docs: {t.required_documents.join(', ')}
                </p>
              )}
            </div>

            <div className="shrink-0 flex items-center space-x-2">
              <button
                onClick={() => onTaskToggle && onTaskToggle(t.id, t.status)}
                className={`px-2.5 py-1 rounded text-xs font-bold border transition ${
                  t.status === 'COMPLETED'
                    ? 'bg-emerald-100 text-emerald-800 border-emerald-200'
                    : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
                }`}
              >
                {t.status === 'COMPLETED' ? 'Completed ✓' : 'Mark Done'}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
