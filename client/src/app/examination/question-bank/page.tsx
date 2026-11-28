'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Database, Search, Sparkles, Loader2 } from 'lucide-react';

export default function QuestionBankPage() {
  const [items, setItems] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [difficulty, setDifficulty] = useState('');
  const [loading, setLoading] = useState(true);

  const loadBank = async () => {
    setLoading(true);
    try {
      const res = await api.get('/exams/question-bank', {
        params: {
          search: search || undefined,
          difficulty: difficulty || undefined
        }
      });
      setItems(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadBank(); }, []);

  const handleQuickGenerate = async () => {
    await api.post('/exams/generate-questions', {
      subject_name: 'Algorithms',
      unit: 'Unit 1',
      topic: 'Asymptotic Complexity',
      difficulty: 'Medium',
      question_types: ['MCQ', 'Short Answer']
    });
    await loadBank();
  };

  return (
    <DashboardLayout>
      <div className="space-y-6 max-w-6xl mx-auto pb-16">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <Database className="h-8 w-8 text-indigo-400" /> Centralized Question Bank
          </h1>
          <button onClick={handleQuickGenerate} className="bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold px-4 py-2.5 rounded-xl flex items-center gap-1.5">
            <Sparkles className="h-4 w-4" /> Add Practice Questions
          </button>
        </div>

        <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-4 flex flex-wrap gap-3">
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search question text..." className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-2 text-xs text-white" />
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-white">
            <option value="">All Difficulties</option>
            <option value="Easy">Easy</option>
            <option value="Medium">Medium</option>
            <option value="Hard">Hard</option>
          </select>
          <button onClick={loadBank} className="bg-zinc-800 hover:bg-zinc-700 text-white text-xs px-4 py-2 rounded-xl flex items-center gap-1.5">
            <Search className="h-3.5 w-3.5" /> Filter
          </button>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>
        ) : items.length === 0 ? (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-12 text-center text-xs text-zinc-400">
            No questions in bank yet. Generate an exam paper or click &quot;Add Practice Questions&quot;.
          </div>
        ) : (
          <div className="space-y-3">
            {items.map((q) => (
              <div key={q.id} className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5 space-y-2">
                <div className="flex items-center gap-2 text-[11px] font-mono text-indigo-300">
                  <span>{q.subject_name}</span> • <span>{q.question_type}</span> • <span>{q.difficulty}</span> • <span>{q.marks}M</span>
                </div>
                <p className="text-sm font-semibold text-white">{q.question_text}</p>
                <p className="text-xs text-emerald-400">Answer: {q.correct_answer}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
