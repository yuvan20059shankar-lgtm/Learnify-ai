'use client';

import { useState } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Sliders, Sparkles, Loader2 } from 'lucide-react';

export default function WhatIfSimulatorPage() {
  const [scenarioName, setScenarioName] = useState('Endsem Target Scenario');
  const [targetCGPA, setTargetCGPA] = useState(9.0);
  const [courses, setCourses] = useState([
    { subject_name: 'Algorithms', credits: 4, internal_marks: 85, midterm_marks: 80, endterm_marks: 85, assignment_marks: 90, quiz_marks: 85 },
    { subject_name: 'Operating Systems', credits: 4, internal_marks: 78, midterm_marks: 75, endterm_marks: 80, assignment_marks: 85, quiz_marks: 76 }
  ]);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runSim = async () => {
    setLoading(true);
    try {
      const res = await api.post('/academic/simulator', {
        scenario_name: scenarioName,
        target_cgpa: Number(targetCGPA),
        courses
      });
      setResult(res.data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <Sliders className="h-8 w-8 text-indigo-400" /> What-If Academic Simulator
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Adjust hypothetical internal, midterm, endterm marks, and credits to calculate instant SGPA &amp; CGPA projections.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-5">
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <label className="text-xs text-zinc-400">Scenario Name</label>
                <input value={scenarioName} onChange={(e) => setScenarioName(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white" />
              </div>
              <div className="space-y-1">
                <label className="text-xs text-zinc-400">Target CGPA</label>
                <input type="number" step="0.1" max="10" value={targetCGPA} onChange={(e) => setTargetCGPA(Number(e.target.value))} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white" />
              </div>
            </div>

            {courses.map((c, idx) => (
              <div key={idx} className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800 space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-sm font-bold text-white">{c.subject_name} ({c.credits} Credits)</span>
                </div>
                <div className="grid grid-cols-3 gap-3 text-xs">
                  <div>
                    <label className="text-zinc-400">Internal: {c.internal_marks}%</label>
                    <input type="range" min="0" max="100" value={c.internal_marks} onChange={(e) => {
                      const next = [...courses]; next[idx].internal_marks = Number(e.target.value); setCourses(next);
                    }} className="w-full accent-indigo-500" />
                  </div>
                  <div>
                    <label className="text-zinc-400">Midterm: {c.midterm_marks}%</label>
                    <input type="range" min="0" max="100" value={c.midterm_marks} onChange={(e) => {
                      const next = [...courses]; next[idx].midterm_marks = Number(e.target.value); setCourses(next);
                    }} className="w-full accent-indigo-500" />
                  </div>
                  <div>
                    <label className="text-zinc-400">Endterm: {c.endterm_marks}%</label>
                    <input type="range" min="0" max="100" value={c.endterm_marks} onChange={(e) => {
                      const next = [...courses]; next[idx].endterm_marks = Number(e.target.value); setCourses(next);
                    }} className="w-full accent-indigo-500" />
                  </div>
                </div>
              </div>
            ))}

            <button onClick={runSim} disabled={loading} className="bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold px-6 py-3 rounded-xl flex items-center gap-2">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              Run Simulation
            </button>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 h-fit space-y-4">
            <h2 className="text-base font-bold text-white">Simulation Output</h2>
            {!result ? (
              <p className="text-xs text-zinc-500 py-8">Adjust sliders and click Run Simulation to view projected SGPA &amp; CGPA.</p>
            ) : (
              <div className="space-y-3">
                <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800">
                  <span className="text-xs text-zinc-400">Estimated Semester GPA</span>
                  <p className="text-3xl font-extrabold text-indigo-400">{result.estimated_semester_gpa}</p>
                </div>
                <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800">
                  <span className="text-xs text-zinc-400">Projected Cumulative CGPA</span>
                  <p className="text-3xl font-extrabold text-emerald-400">{result.projected_cgpa}</p>
                </div>
                <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-xs flex justify-between">
                  <span className="text-zinc-400">Target Delta</span>
                  <span className="font-bold text-white">{result.difference_from_target >= 0 ? `+${result.difference_from_target}` : result.difference_from_target}</span>
                </div>
                <div className="space-y-1.5 pt-2">
                  {result.courses.map((c: any, i: number) => (
                    <div key={i} className="text-xs flex justify-between text-zinc-300 bg-zinc-950 p-2 rounded-lg border border-zinc-800">
                      <span>{c.subject_name}</span>
                      <span className="font-mono text-indigo-300">{c.estimated_grade_letter} ({c.estimated_percentage}%)</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
