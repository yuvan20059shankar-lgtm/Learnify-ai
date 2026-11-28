'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import {
  Target, FilePlus2, Play, BarChart3, Database, CheckSquare,
  Mic, FileSearch, Code2, ShieldCheck, Loader2, ArrowRight
} from 'lucide-react';

export default function ExaminationHubPage() {
  const [exams, setExams] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/exams')
      .then((res) => setExams(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const modules = [
    { label: 'Question Paper Generator', href: '/examination/generate', icon: FilePlus2, desc: 'Configurable patterns & export' },
    { label: 'Mock Examination', href: '/examination/mock-test', icon: Play, desc: 'Timed runner with auto-save' },
    { label: 'Results & History', href: '/examination/results', icon: BarChart3, desc: 'Deterministic + AI estimates' },
    { label: 'Question Bank', href: '/examination/question-bank', icon: Database, desc: 'Search, filter & practice' },
    { label: 'Answer Evaluator', href: '/examination/answer-evaluator', icon: CheckSquare, desc: 'Rubric-based descriptive grading' },
    { label: 'AI Viva Simulator', href: '/examination/viva', icon: Mic, desc: 'Adaptive oral examination' },
    { label: 'Previous Paper Analyzer', href: '/examination/paper-analyzer', icon: FileSearch, desc: 'Extract topics & frequencies' },
    { label: 'Coding Sandbox', href: '/examination/coding', icon: Code2, desc: 'Isolated Python/C++/Java tests' },
    { label: 'Exam Readiness', href: '/examination/readiness', icon: ShieldCheck, desc: 'Syllabus & mock readiness' }
  ];

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-7xl mx-auto pb-16">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
              <Target className="h-8 w-8 text-indigo-400" /> AI Examination Centre
            </h1>
            <p className="text-zinc-400 text-sm mt-1">
              Generate university question papers, take timed mock exams, practice adaptive viva, and run isolated coding assessments.
            </p>
          </div>
          <Link href="/examination/generate" className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold px-5 py-2.5 rounded-xl flex items-center gap-2 shrink-0">
            <FilePlus2 className="h-4 w-4" /> Create Question Paper
          </Link>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {modules.map((m) => (
            <Link key={m.href} href={m.href}>
              <div className="bg-zinc-900 hover:bg-zinc-800/80 border border-zinc-800 hover:border-indigo-500/40 rounded-2xl p-5 flex items-center justify-between gap-3 transition-all cursor-pointer">
                <div className="flex items-center gap-3.5">
                  <div className="p-2.5 rounded-xl bg-indigo-500/10 text-indigo-400">
                    <m.icon className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-white">{m.label}</h3>
                    <p className="text-xs text-zinc-400">{m.desc}</p>
                  </div>
                </div>
                <ArrowRight className="h-4 w-4 text-zinc-500" />
              </div>
            </Link>
          ))}
        </div>

        <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
          <h2 className="text-base font-bold text-white">Your Generated Examinations ({exams.length})</h2>
          {loading ? (
            <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-indigo-500" /></div>
          ) : exams.length === 0 ? (
            <p className="text-xs text-zinc-500 py-8 text-center">No examinations created yet. Click &quot;Create Question Paper&quot; to begin.</p>
          ) : (
            <div className="space-y-3">
              {exams.map((e) => (
                <div key={e.id} className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800 flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <h3 className="text-sm font-bold text-white">{e.title}</h3>
                    <p className="text-xs text-zinc-400">
                      {e.subject_name} • {e.question_count} Questions • {e.total_marks} Marks • {e.duration_minutes} mins • Difficulty: {e.difficulty}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Link href={`/examination/mock-test?examId=${e.id}`} className="bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold px-3.5 py-1.5 rounded-xl">
                      Start Mock Test
                    </Link>
                    <Link href={`/examination/results?examId=${e.id}`} className="bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs font-semibold px-3.5 py-1.5 rounded-xl">
                      Results ({e.attempts_count})
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
}
