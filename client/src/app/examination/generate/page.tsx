'use client';

import { useState } from 'react';
import Link from 'next/link';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { FilePlus2, Download, Loader2, Sparkles, Play } from 'lucide-react';

export default function GenerateExamPage() {
  const [subjectName, setSubjectName] = useState('Algorithms');
  const [unit, setUnit] = useState('Unit 2');
  const [topic, setTopic] = useState('Dynamic Programming');
  const [duration, setDuration] = useState(45);
  const [totalMarks, setTotalMarks] = useState(30);
  const [difficulty, setDifficulty] = useState('Adaptive');
  const [selectedTypes, setSelectedTypes] = useState(['MCQ', 'True or False', 'Numerical', 'Short Answer']);
  const [exam, setExam] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const allTypes = ['MCQ', 'Multiple Select', 'True or False', 'Fill in the blanks', 'Numerical', 'Short Answer', 'Long Answer'];

  const toggleType = (t: string) => {
    setSelectedTypes((prev) => prev.includes(t) ? prev.filter((x) => x !== t) : [...prev, t]);
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post('/exams/generate', {
        subject_name: subjectName,
        unit,
        topics: [topic],
        duration_minutes: Number(duration),
        total_marks: Number(totalMarks),
        question_types: selectedTypes,
        difficulty
      });
      setExam(res.data);
    } finally {
      setLoading(false);
    }
  };

  const handleExport = () => {
    if (!exam) return;
    const lines = [
      `# ${exam.title}`,
      `Subject: ${exam.subject_name} | Duration: ${exam.duration_minutes} mins | Total Marks: ${exam.total_marks} | Difficulty: ${exam.difficulty}`,
      '',
      '## QUESTIONS',
      ...exam.questions.map((q: any) => `Q${q.question_order}. [${q.question_type} - ${q.marks}M] ${q.question_text}`),
      '',
      '## ANSWER KEY & EXPLANATIONS',
      ...exam.questions.map((q: any) => `Q${q.question_order} Answer: ${q.correct_answer}\nExplanation: ${q.explanation}`)
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${exam.subject_name.replace(/\s+/g, '_')}_Exam.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <FilePlus2 className="h-8 w-8 text-indigo-400" /> AI Question Paper Generator
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Generate configurable university question papers with adaptive difficulty and separate answer keys.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <form onSubmit={handleGenerate} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 h-fit space-y-4">
            <input value={subjectName} onChange={(e) => setSubjectName(e.target.value)} placeholder="Subject" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white" />
            <div className="grid grid-cols-2 gap-2">
              <input value={unit} onChange={(e) => setUnit(e.target.value)} placeholder="Unit" className="bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white" />
              <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white">
                <option>Adaptive</option>
                <option>Easy</option>
                <option>Medium</option>
                <option>Hard</option>
              </select>
            </div>
            <input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Topic" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white" />
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div><label className="text-zinc-400">Duration (mins)</label><input type="number" value={duration} onChange={(e) => setDuration(Number(e.target.value))} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2 text-white" /></div>
              <div><label className="text-zinc-400">Total Marks</label><input type="number" value={totalMarks} onChange={(e) => setTotalMarks(Number(e.target.value))} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2 text-white" /></div>
            </div>
            <div className="space-y-1.5">
              <span className="text-xs text-zinc-400">Question Types</span>
              <div className="flex flex-wrap gap-1.5">
                {allTypes.map((t) => (
                  <button type="button" key={t} onClick={() => toggleType(t)} className={`text-[11px] px-2.5 py-1 rounded-lg border ${selectedTypes.includes(t) ? 'bg-indigo-600/25 border-indigo-500 text-indigo-200' : 'bg-zinc-950 border-zinc-800 text-zinc-400'}`}>
                    {t}
                  </button>
                ))}
              </div>
            </div>
            <button type="submit" disabled={loading} className="w-full bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold py-3 rounded-xl flex items-center justify-center gap-2">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              Generate Paper
            </button>
          </form>

          <div className="lg:col-span-2 bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            {!exam ? (
              <p className="text-xs text-zinc-500 py-20 text-center">Configure options on the left and click Generate Paper to preview.</p>
            ) : (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-800 pb-4">
                  <div>
                    <h2 className="text-lg font-bold text-white">{exam.title}</h2>
                    <p className="text-xs text-zinc-400">Difficulty: {exam.difficulty} • {exam.total_marks} Marks • {exam.duration_minutes} mins</p>
                  </div>
                  <div className="flex gap-2">
                    <button onClick={handleExport} className="bg-zinc-800 hover:bg-zinc-700 text-xs text-white px-3 py-2 rounded-xl flex items-center gap-1.5">
                      <Download className="h-3.5 w-3.5" /> Export
                    </button>
                    <Link href={`/examination/mock-test?examId=${exam.id}`} className="bg-emerald-600 hover:bg-emerald-500 text-xs text-white px-3.5 py-2 rounded-xl flex items-center gap-1.5 font-semibold">
                      <Play className="h-3.5 w-3.5" /> Launch Mock Test
                    </Link>
                  </div>
                </div>
                <div className="space-y-3">
                  {exam.questions.map((q: any) => (
                    <div key={q.id} className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800 space-y-1.5">
                      <div className="flex justify-between text-[11px] font-mono text-indigo-400">
                        <span>Q{q.question_order} • {q.question_type}</span>
                        <span>{q.marks} Marks</span>
                      </div>
                      <p className="text-sm text-white font-medium">{q.question_text}</p>
                      <p className="text-xs text-emerald-400">Answer Key: {q.correct_answer}</p>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
