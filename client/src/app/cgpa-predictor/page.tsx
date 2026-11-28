'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { TrendingUp, Calculator, Plus, Trash2, Loader2 } from 'lucide-react';

export default function CGPAPredictorPage() {
  const [forecast, setForecast] = useState<any>(null);
  const [targetCGPA, setTargetCGPA] = useState(9.0);
  const [courses, setCourses] = useState([
    { subject_name: 'Machine Learning', credits: 4, grade_point: 9 },
    { subject_name: 'Algorithms', credits: 4, grade_point: 8 }
  ]);
  const [loading, setLoading] = useState(true);

  const runForecast = async (customCourses = courses, customTarget = targetCGPA) => {
    setLoading(true);
    try {
      const res = await api.post('/academic/predict/cgpa', {
        hypothetical_courses: customCourses,
        target_cgpa: Number(customTarget)
      });
      setForecast(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { runForecast(); }, []);

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <TrendingUp className="h-8 w-8 text-emerald-400" /> CGPA &amp; Semester Forecasting Engine
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Clearly distinguishes exact credit-weighted mathematical projections from trained ML predictions.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-white flex items-center gap-2">
                <Calculator className="h-4 w-4 text-indigo-400" /> Hypothetical Upcoming Semester Grades
              </h2>
              <button
                onClick={() => setCourses([...courses, { subject_name: 'New Elective', credits: 3, grade_point: 8 }])}
                className="text-xs bg-zinc-800 hover:bg-zinc-700 text-white px-3 py-1.5 rounded-xl flex items-center gap-1"
              >
                <Plus className="h-3.5 w-3.5" /> Add Course
              </button>
            </div>

            <div className="space-y-2.5">
              {courses.map((c, idx) => (
                <div key={idx} className="grid grid-cols-12 gap-2 items-center bg-zinc-950 p-3 rounded-2xl border border-zinc-800">
                  <input
                    value={c.subject_name}
                    onChange={(e) => {
                      const next = [...courses];
                      next[idx].subject_name = e.target.value;
                      setCourses(next);
                    }}
                    className="col-span-6 bg-zinc-900 border border-zinc-800 rounded-xl p-2 text-xs text-white"
                  />
                  <input
                    type="number"
                    min="1"
                    max="6"
                    value={c.credits}
                    onChange={(e) => {
                      const next = [...courses];
                      next[idx].credits = Number(e.target.value);
                      setCourses(next);
                    }}
                    className="col-span-2 bg-zinc-900 border border-zinc-800 rounded-xl p-2 text-xs text-white"
                  />
                  <input
                    type="number"
                    min="0"
                    max="10"
                    step="0.5"
                    value={c.grade_point}
                    onChange={(e) => {
                      const next = [...courses];
                      next[idx].grade_point = Number(e.target.value);
                      setCourses(next);
                    }}
                    className="col-span-3 bg-zinc-900 border border-zinc-800 rounded-xl p-2 text-xs text-white"
                  />
                  <button onClick={() => setCourses(courses.filter((_, i) => i !== idx))} className="col-span-1 text-zinc-500 hover:text-rose-400 flex justify-center">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>

            <div className="flex items-center gap-4 pt-2">
              <div className="flex items-center gap-2 text-xs text-zinc-400">
                <span>Target CGPA:</span>
                <input
                  type="number"
                  step="0.1"
                  max="10"
                  value={targetCGPA}
                  onChange={(e) => setTargetCGPA(Number(e.target.value))}
                  className="w-20 bg-zinc-950 border border-zinc-800 rounded-xl p-2 text-xs text-white"
                />
              </div>
              <button
                onClick={() => runForecast(courses, targetCGPA)}
                className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-5 py-2.5 rounded-xl"
              >
                Calculate Forecast
              </button>
            </div>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            <h2 className="text-base font-bold text-white">Forecast Summary</h2>
            {loading ? (
              <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-emerald-400" /></div>
            ) : (
              <div className="space-y-3">
                <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800">
                  <span className="text-[11px] text-zinc-400">Mathematical Projected CGPA</span>
                  <p className="text-3xl font-extrabold text-emerald-400">{forecast?.mathematical_projected_cgpa}</p>
                  <span className="text-[11px] text-zinc-500">Projected Sem SGPA: {forecast?.projected_semester_gpa}</span>
                </div>
                <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800">
                  <span className="text-[11px] text-zinc-400">ML Predicted CGPA (Random Forest)</span>
                  <p className="text-2xl font-extrabold text-indigo-400">
                    {forecast?.ml_predicted_cgpa !== null ? forecast?.ml_predicted_cgpa : 'Insufficient Data'}
                  </p>
                  <p className="text-[11px] text-zinc-500 mt-1">{forecast?.explanation}</p>
                </div>
                <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-xs flex justify-between">
                  <span className="text-zinc-400">Difference vs Target ({forecast?.target_cgpa})</span>
                  <span className={`font-bold ${forecast?.difference_from_target >= 0 ? 'text-emerald-400' : 'text-amber-400'}`}>
                    {forecast?.difference_from_target >= 0 ? `+${forecast?.difference_from_target}` : forecast?.difference_from_target}
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
