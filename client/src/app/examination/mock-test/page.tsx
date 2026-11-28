'use client';

import { useState, useEffect, Suspense } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Clock, Flag, ChevronLeft, ChevronRight, Send, Loader2 } from 'lucide-react';

function MockTestRunnerInner() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const examIdParam = searchParams.get('examId');

  const [exams, setExams] = useState<any[]>([]);
  const [selectedExamId, setSelectedExamId] = useState(examIdParam || '');
  const [attemptId, setAttemptId] = useState<string | null>(null);
  const [questions, setQuestions] = useState<any[]>([]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState<Record<string, { text: string; review: boolean }>>({});
  const [secondsLeft, setSecondsLeft] = useState(1800);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get('/exams').then((res) => {
      setExams(res.data);
      if (!selectedExamId && res.data.length > 0) setSelectedExamId(res.data[0].id);
    });
  }, []);

  useEffect(() => {
    if (!attemptId) return;
    const timer = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          handleSubmit(true);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [attemptId]);

  const handleStart = async () => {
    if (!selectedExamId) return;
    setLoading(true);
    try {
      const res = await api.post(`/exams/${selectedExamId}/start`);
      setAttemptId(res.data.attempt_id);
      setQuestions(res.data.questions);
      setSecondsLeft((res.data.duration_minutes || 30) * 60);
    } finally {
      setLoading(false);
    }
  };

  const updateAnswer = async (qId: string, text: string, review: boolean) => {
    setAnswers((prev) => ({ ...prev, [qId]: { text, review } }));
    if (attemptId) {
      api.post(`/exams/${selectedExamId}/autosave?attempt_id=${attemptId}`, {
        question_id: qId,
        answer_text: text,
        is_marked_for_review: review
      }).catch(() => {});
    }
  };

  const handleSubmit = async (isAuto = false) => {
    if (!attemptId) return;
    await api.post(`/exams/${selectedExamId}/submit`, {
      attempt_id: attemptId,
      is_auto_submitted: isAuto,
      answers: questions.map((q) => ({
        question_id: q.id,
        answer_text: answers[q.id]?.text || '',
        is_marked_for_review: answers[q.id]?.review || false
      }))
    });
    router.push(`/examination/results?examId=${selectedExamId}`);
  };

  const currentQ = questions[currentIdx];
  const mins = Math.floor(secondsLeft / 60);
  const secs = secondsLeft % 60;

  return (
    <DashboardLayout>
      <div className="space-y-6 max-w-5xl mx-auto pb-16">
        {!attemptId ? (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-8 space-y-5">
            <h1 className="text-2xl font-extrabold text-white">Mock Examination Runner</h1>
            <p className="text-xs text-zinc-400">Instructions: Answers auto-save on change. Objective questions are deterministically scored; descriptive answers receive rubric estimates.</p>
            <select value={selectedExamId} onChange={(e) => setSelectedExamId(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white">
              {exams.map((e) => <option key={e.id} value={e.id}>{e.title} ({e.total_marks}M)</option>)}
            </select>
            <button onClick={handleStart} disabled={loading || !selectedExamId} className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold px-6 py-3 rounded-xl">
              {loading ? 'Starting...' : 'Start Timed Mock Examination'}
            </button>
          </div>
        ) : currentQ && (
          <div className="space-y-6">
            <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-4 flex items-center justify-between">
              <span className="text-sm font-bold text-white">Question {currentIdx + 1} of {questions.length}</span>
              <div className="flex items-center gap-4">
                <span className="flex items-center gap-1.5 text-sm font-mono text-amber-400 font-bold">
                  <Clock className="h-4 w-4" /> {String(mins).padStart(2, '0')}:{String(secs).padStart(2, '0')}
                </span>
                <button onClick={() => handleSubmit(false)} className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-4 py-2 rounded-xl flex items-center gap-1.5">
                  <Send className="h-3.5 w-3.5" /> Submit Exam
                </button>
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              {questions.map((q, idx) => {
                const st = answers[q.id];
                return (
                  <button key={q.id} onClick={() => setCurrentIdx(idx)} className={`w-9 h-9 rounded-xl text-xs font-bold border ${idx === currentIdx ? 'border-indigo-500 bg-indigo-600 text-white' : st?.review ? 'border-amber-500 bg-amber-500/20 text-amber-300' : st?.text ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300' : 'border-zinc-800 bg-zinc-900 text-zinc-400'}`}>
                    {idx + 1}
                  </button>
                );
              })}
            </div>

            <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-5">
              <div className="flex justify-between text-xs text-zinc-400">
                <span>{currentQ.question_type} • {currentQ.marks} Marks</span>
                <button onClick={() => updateAnswer(currentQ.id, answers[currentQ.id]?.text || '', !answers[currentQ.id]?.review)} className={`flex items-center gap-1 ${answers[currentQ.id]?.review ? 'text-amber-400' : 'text-zinc-500'}`}>
                  <Flag className="h-3.5 w-3.5" /> Mark for Review
                </button>
              </div>
              <h2 className="text-lg font-semibold text-white">{currentQ.question_text}</h2>

              {currentQ.options && currentQ.options.length > 0 ? (
                <div className="space-y-2">
                  {currentQ.options.map((opt: string, i: number) => (
                    <button key={i} onClick={() => updateAnswer(currentQ.id, opt, answers[currentQ.id]?.review || false)} className={`w-full text-left p-3.5 rounded-2xl border text-xs ${answers[currentQ.id]?.text === opt ? 'bg-indigo-600/20 border-indigo-500 text-white' : 'bg-zinc-950 border-zinc-800 text-zinc-300'}`}>
                      {opt}
                    </button>
                  ))}
                </div>
              ) : (
                <textarea
                  value={answers[currentQ.id]?.text || ''}
                  onChange={(e) => updateAnswer(currentQ.id, e.target.value, answers[currentQ.id]?.review || false)}
                  placeholder="Type your answer here..."
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-2xl p-4 text-sm text-white min-h-[140px]"
                />
              )}

              <div className="flex justify-between pt-2">
                <button disabled={currentIdx === 0} onClick={() => setCurrentIdx((i) => i - 1)} className="bg-zinc-800 disabled:opacity-40 text-white text-xs px-4 py-2 rounded-xl flex items-center gap-1">
                  <ChevronLeft className="h-4 w-4" /> Previous
                </button>
                <button disabled={currentIdx === questions.length - 1} onClick={() => setCurrentIdx((i) => i + 1)} className="bg-zinc-800 disabled:opacity-40 text-white text-xs px-4 py-2 rounded-xl flex items-center gap-1">
                  Next <ChevronRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}

export default function MockTestPage() {
  return (
    <Suspense fallback={<div className="p-10 text-zinc-400">Loading Mock Exam...</div>}>
      <MockTestRunnerInner />
    </Suspense>
  );
}
