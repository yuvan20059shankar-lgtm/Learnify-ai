'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { ShieldCheck, AlertCircle, Loader2 } from 'lucide-react';

export default function ExamReadinessPage() {
  const [readiness, setReadiness] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/exams/readiness')
      .then((res) => setReadiness(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <ShieldCheck className="h-8 w-8 text-emerald-400" /> Exam Readiness Analyzer
          </h1>
          <p className="text-zinc-400 text-sm mt-1">Aggregates syllabus completion, mock exam scores, mastery, and revision consistency.</p>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-emerald-400" /></div>
        ) : (
          <div className="space-y-6">
            <div className="p-3 rounded-2xl bg-indigo-500/10 border border-indigo-500/20 text-xs text-indigo-200 flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{readiness?.disclaimer}</span>
            </div>

            <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
              <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
                <span className="text-xs text-zinc-400">Overall Readiness</span>
                <p className="text-3xl font-extrabold text-emerald-400">{readiness?.overall_readiness_score}%</p>
              </div>
              <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
                <span className="text-xs text-zinc-400">Syllabus</span>
                <p className="text-2xl font-bold text-white">{readiness?.syllabus_score}%</p>
              </div>
              <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
                <span className="text-xs text-zinc-400">Mock Exams</span>
                <p className="text-2xl font-bold text-indigo-400">{readiness?.mock_exam_score}%</p>
              </div>
              <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
                <span className="text-xs text-zinc-400">Mastery</span>
                <p className="text-2xl font-bold text-cyan-400">{readiness?.mastery_score}%</p>
              </div>
              <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
                <span className="text-xs text-zinc-400">Consistency</span>
                <p className="text-2xl font-bold text-amber-400">{readiness?.consistency_score}%</p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
                <h2 className="text-base font-bold text-white">Subject Readiness Breakdown</h2>
                {(readiness?.subject_readiness || []).map((s: any, i: number) => (
                  <div key={i} className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 flex justify-between text-xs">
                    <span className="text-white font-semibold">{s.code}: {s.subject}</span>
                    <span className="text-emerald-400 font-bold">{s.readiness}%</span>
                  </div>
                ))}
              </div>

              <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
                <h2 className="text-base font-bold text-white">Weak Topics &amp; Revision Priorities</h2>
                {(readiness?.weak_topics || []).length === 0 ? (
                  <p className="text-xs text-zinc-500">No urgent weak topics flagged.</p>
                ) : (
                  readiness.weak_topics.map((t: string, i: number) => (
                    <div key={i} className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-rose-300 font-medium">
                      • {t}
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
