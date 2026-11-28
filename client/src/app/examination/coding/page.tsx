'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Code2, Play, Loader2, Shield } from 'lucide-react';

export default function CodingAssessmentPage() {
  const [problems, setProblems] = useState<any[]>([]);
  const [selectedTitle, setSelectedTitle] = useState('Two Sum');
  const [language, setLanguage] = useState('python');
  const [code, setCode] = useState('');
  const [result, setResult] = useState<any>(null);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    api.get('/exams/coding/problems').then((res) => {
      setProblems(res.data);
      if (res.data[0]) {
        setSelectedTitle(res.data[0].title);
        setCode(res.data[0].starter_python);
      }
    });
  }, []);

  const currentProb = problems.find((p) => p.title === selectedTitle);

  const handleSubmit = async () => {
    setRunning(true);
    try {
      const res = await api.post('/exams/coding/submit', {
        problem_title: selectedTitle,
        language,
        source_code: code
      });
      setResult(res.data);
    } finally {
      setRunning(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6 max-w-6xl mx-auto pb-16">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
              <Code2 className="h-8 w-8 text-cyan-400" /> Coding Assessment Sandbox
            </h1>
            <p className="text-zinc-400 text-sm mt-1 flex items-center gap-1.5">
              <Shield className="h-3.5 w-3.5 text-emerald-400" /> Executed inside an isolated subprocess sandbox with 3s timeout.
            </p>
          </div>
          <div className="flex gap-2">
            <select value={selectedTitle} onChange={(e) => {
              const p = problems.find((x) => x.title === e.target.value);
              setSelectedTitle(e.target.value);
              if (p) setCode(p.starter_python);
            }} className="bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-white">
              {problems.map((p) => <option key={p.title}>{p.title}</option>)}
            </select>
            <select value={language} onChange={(e) => setLanguage(e.target.value)} className="bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-white">
              <option value="python">Python</option>
              <option value="cpp">C++</option>
              <option value="java">Java</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            <h2 className="text-lg font-bold text-white">{currentProb?.title} ({currentProb?.difficulty})</h2>
            <p className="text-xs text-zinc-300 leading-relaxed">{currentProb?.description}</p>
            <div className="space-y-2">
              <span className="text-xs font-bold text-zinc-400 uppercase">Sample Test Cases</span>
              {(currentProb?.sample_cases || []).map((tc: any, i: number) => (
                <div key={i} className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-xs font-mono text-zinc-300">
                  Input: {tc.input} → Expected: {tc.expected}
                </div>
              ))}
            </div>
            {result && (
              <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800 space-y-2 text-xs font-mono">
                <div className="flex justify-between font-bold">
                  <span className={result.status === 'Passed' ? 'text-emerald-400' : 'text-amber-400'}>Status: {result.status}</span>
                  <span className="text-zinc-400">{result.passed_cases}/{result.total_cases} Passed • {result.execution_time_ms}ms</span>
                </div>
                {result.stdout && <pre className="text-zinc-300 whitespace-pre-wrap">{result.stdout}</pre>}
                {result.stderr && <pre className="text-rose-400 whitespace-pre-wrap">{result.stderr}</pre>}
              </div>
            )}
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 flex flex-col justify-between space-y-4">
            <textarea
              value={code}
              onChange={(e) => setCode(e.target.value)}
              className="w-full h-80 bg-zinc-950 border border-zinc-800 rounded-2xl p-4 text-xs font-mono text-emerald-300 focus:outline-none focus:border-cyan-500"
            />
            <button onClick={handleSubmit} disabled={running} className="bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold py-3 rounded-xl flex items-center justify-center gap-2">
              {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              Run &amp; Submit Solution
            </button>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
