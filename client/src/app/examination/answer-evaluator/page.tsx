'use client';

import { useState } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { CheckSquare, Sparkles, Loader2, AlertCircle } from 'lucide-react';

export default function AnswerEvaluatorPage() {
  const [questionText, setQuestionText] = useState("Explain Dijkstra's shortest path algorithm and its time complexity.");
  const [modelAnswer, setModelAnswer] = useState("Dijkstra's algorithm uses a min-heap priority queue to greedily relax non-negative weighted edges in O((V+E) log V) time.");
  const [studentAnswer, setStudentAnswer] = useState('');
  const [maxMarks, setMaxMarks] = useState(10);
  const [evaluation, setEvaluation] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const handleEvaluate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post('/exams/evaluate-answer', {
        question_text: questionText,
        student_answer: studentAnswer,
        model_answer: modelAnswer,
        max_marks: Number(maxMarks)
      });
      setEvaluation(res.data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <CheckSquare className="h-8 w-8 text-emerald-400" /> AI Descriptive Answer Evaluator
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Rubric-based evaluation inspecting conceptual accuracy, keywords, completeness, and examples.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form onSubmit={handleEvaluate} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            <div className="space-y-1">
              <label className="text-xs text-zinc-400">Question</label>
              <textarea value={questionText} onChange={(e) => setQuestionText(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white min-h-[70px]" />
            </div>
            <div className="space-y-1">
              <label className="text-xs text-zinc-400">Model Answer / Rubric Reference</label>
              <textarea value={modelAnswer} onChange={(e) => setModelAnswer(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white min-h-[70px]" />
            </div>
            <div className="space-y-1">
              <label className="text-xs text-zinc-400">Your Descriptive Answer</label>
              <textarea required value={studentAnswer} onChange={(e) => setStudentAnswer(e.target.value)} placeholder="Write your full answer here..." className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white min-h-[140px]" />
            </div>
            <div className="flex items-center justify-between gap-4">
              <div className="flex items-center gap-2 text-xs text-zinc-400">
                <span>Max Marks:</span>
                <input type="number" min="1" max="50" value={maxMarks} onChange={(e) => setMaxMarks(Number(e.target.value))} className="w-16 bg-zinc-950 border border-zinc-800 rounded-lg p-1.5 text-white" />
              </div>
              <button type="submit" disabled={loading} className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-5 py-2.5 rounded-xl flex items-center gap-2">
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                Evaluate Answer
              </button>
            </div>
          </form>

          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            <h2 className="text-base font-bold text-white">Evaluation &amp; Marking Rationale</h2>
            {!evaluation ? (
              <p className="text-xs text-zinc-500 py-16 text-center">Submit an answer on the left to view rubric breakdown and missing concepts.</p>
            ) : (
              <div className="space-y-4">
                <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800 flex items-center justify-between">
                  <div>
                    <span className="text-xs text-zinc-400">Estimated Score</span>
                    <p className="text-3xl font-extrabold text-emerald-400">{evaluation.marks_obtained} / {evaluation.max_marks}</p>
                  </div>
                  <span className="text-[10px] bg-amber-500/15 text-amber-300 border border-amber-500/30 px-2.5 py-1 rounded-full font-bold">
                    AI Practice Estimate
                  </span>
                </div>

                <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/20 text-[11px] text-amber-200 flex items-start gap-2">
                  <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                  <span>{evaluation.disclaimer}</span>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs">
                  {Object.entries(evaluation.rubric_breakdown || {}).map(([k, v]: any) => (
                    <div key={k} className="p-2.5 rounded-xl bg-zinc-950 border border-zinc-800 flex justify-between">
                      <span className="text-zinc-400 capitalize">{k.replace(/_/g, ' ')}</span>
                      <span className="text-white font-bold">{v}%</span>
                    </div>
                  ))}
                </div>

                <div className="text-xs space-y-2">
                  <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-rose-300">
                    <strong>Missing Concepts:</strong> {(evaluation.missing_concepts || []).join(', ') || 'None'}
                  </div>
                  <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-indigo-300">
                    <strong>Suggested Improvements:</strong> {evaluation.suggested_improvements}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
