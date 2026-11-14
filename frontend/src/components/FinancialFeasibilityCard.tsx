"use client";

import React from 'react';

export interface FinancialData {
  annual_tuition: number;
  living_cost: number;
  health_insurance: number;
  visa_flight: number;
  total_first_year: number;
  family_budget: number;
  loan_needed: number;
  feasibility_status: string;
}

export default function FinancialFeasibilityCard({
  data
}: {
  data: FinancialData;
}) {
  return (
    <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-6">
      <div>
        <h2 className="text-base font-bold text-slate-900 mb-1">Financial Feasibility & Partner Banking Modeler</h2>
        <p className="text-xs text-slate-500">Transparent cost of attendance calculations and indicative partner loan structures.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Expenses */}
        <div className="bg-slate-50 p-4 rounded-lg border border-slate-200 space-y-3">
          <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider">Itemized First-Year Expenses</h3>
          <div className="text-xs space-y-2 text-slate-600">
            <div className="flex justify-between"><span>Annual Tuition:</span><strong>₹{data.annual_tuition.toLocaleString()}</strong></div>
            <div className="flex justify-between"><span>Living & Rent:</span><strong>₹{data.living_cost.toLocaleString()}</strong></div>
            <div className="flex justify-between"><span>Health Surcharge (NHS/TK):</span><strong>₹{data.health_insurance.toLocaleString()}</strong></div>
            <div className="flex justify-between"><span>Visa & Flights:</span><strong>₹{data.visa_flight.toLocaleString()}</strong></div>
            <div className="pt-2 border-t border-slate-300 flex justify-between text-slate-900 font-bold">
              <span>Total Year 1 Cost:</span>
              <span className="text-sky-700">₹{data.total_first_year.toLocaleString()}</span>
            </div>
          </div>
        </div>

        {/* Funding Structure */}
        <div className="bg-slate-50 p-4 rounded-lg border border-slate-200 space-y-3">
          <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider">Funding Source Allocation</h3>
          <div className="text-xs space-y-2 text-slate-600">
            <div className="flex justify-between"><span>Family Contribution:</span><strong>₹{data.family_budget.toLocaleString()}</strong></div>
            <div className="flex justify-between"><span>Required Loan:</span><strong>₹{data.loan_needed.toLocaleString()}</strong></div>
            <div className="flex justify-between"><span>Funding Gap:</span><strong className="text-emerald-600">₹0 (Covered)</strong></div>
            <div className="pt-2 border-t border-slate-300 flex justify-between text-slate-900 font-bold">
              <span>Status:</span>
              <span className="text-emerald-600 font-bold">{data.feasibility_status}</span>
            </div>
          </div>
        </div>

        {/* Partner Rate Card */}
        <div className="bg-sky-50 p-4 rounded-lg border border-sky-100 space-y-3">
          <h3 className="text-xs font-bold text-sky-800 uppercase tracking-wider">Partner Bank Rate Card</h3>
          <div className="text-xs space-y-1.5 text-slate-700">
            <p><strong>State Bank of India (Global Ed-Vantage):</strong> 9.15% (Secured, 15 yrs)</p>
            <p className="text-sky-700 font-semibold">Estimated Monthly EMI: ~₹10,350 / mo</p>
            <p className="pt-1"><strong>HDFC Credila:</strong> 11.25% (Unsecured, 12 yrs)</p>
            <p className="text-sky-700 font-semibold">Estimated Monthly EMI: ~₹13,200 / mo</p>
          </div>
        </div>
      </div>
    </div>
  );
}
