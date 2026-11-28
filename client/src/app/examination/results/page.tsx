'use client';

import { useState, useEffect, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { BarChart3, CheckCircle2, Loader2 } from 'lucide-react';

function ExamResultsInner() {
  const searchParams = useSearchParams();
  const examIdParam = searchParams.get('examId');
  const [exams, setExams] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState(examIdParam || '');
  const [results, setResults] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/exams').then((res) => {
      setExams(res.data);
      const idToFetch = examIdParam || (res.data[0]?.id ?? '');
      setSelectedId(idToFetch);
      if (idToFetch) {
        api.get(`/exams/${idToFetch}/results`).then((r) => setResults(r.data)).finally(() => setLoading(false));
      } else {
        setLoading(false);
      }
    });
  }, [examIdParam]);

  const handleSelectExam = async (id: string) => {
    setSelectedId(id);
    setLoading(true);
    const res = await api.get(`/exams/${id}/results`);
    setResults(res.data);
    setLoading(false);
  };

  return (
    <DashboardLayout>
      <div className="space-y-6 max-w-6xl mx-auto pb-16">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <BarChart3 className="h-8 w-8 text-emerald-400" /> Examination Results &amp; History
          </h1>
          <select value={selectedId} onChange={(e) => handleSelectExam(e.target.value)} className="bg-zinc-900 border border-zinc-800 rounded-xl p-2.5 text-xs text-white">
            {exams.map((e) => <option key={e.id} value={e.id}>{e.title}</option>)}
          </select>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>
        ) : !results || (results.attempts || []).length === 0 ? (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-12 text-center text-xs text-zinc-400">
            No completed attempts for this examination yet.
          </div>
        ) : (
          results.attempts.map((att: any) => (
            <div key={att.attempt_id} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-4 border-b border-zinc-800 pb-4">
                <div>
                  <span className="text-xs text-zinc-400">Status: {att.status}</span>
                  <h2 className="text-2xl font-extrabold text-white">{att.total_score} / {att.max_score} ({att.percentage}%)</h2>
                </div>
                <span className="text-xs bg-indigo-500/15 text-indigo-300 px-3 py-1.5 rounded-xl">{att.adaptive_feedback}</span>
              </div>

              <div className="space-y-3">
                {att.answers.map((a: any, i: number) => (
                  <div key={i} className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800 space-y-1.5 text-xs">
                    <div className="flex justify-between font-mono">
                      <span className="text-indigo-400">{a.question_type}</span>
                      <span className="text-emerald-400">
                        {a.marks_awarded}/{a.max_marks} {a.is_ai_estimate ? '(AI Estimate)' : '(Deterministic)'}
                      </span>
                    </div>
                    <p className="text-sm text-white font-medium">{a.question_text}</p>
                    <p className="text-zinc-400">Your Answer: {a.student_answer || '—'}</p>
                    <p className="text-emerald-400">Correct/Model: {a.correct_answer}</p>
                  </div>
                ))}
              </div>
            </div>
          ))
        )}
      </div>
    </DashboardLayout>
  );
}

export default function ExamResultsPage() {
  return (
    <Suspense fallback={<div className="p-10 text-zinc-400">Loading Results...</div>}>
      <ExamResultsInner />
    </Suspense>
  );
}
