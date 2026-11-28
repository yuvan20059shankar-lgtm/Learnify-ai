'use client';

import { useState } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { ClipboardList, Sparkles, Loader2 } from 'lucide-react';

export default function JobAnalyzerPage() {
  const [jobTitle, setJobTitle] = useState('Full-Stack Software Engineer');
  const [jd, setJd] = useState('Required skills: TypeScript, React, Next.js, Python, FastAPI, PostgreSQL. Bachelor degree in Computer Science.');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post('/jobs/analyze', { job_title: jobTitle, job_description: jd });
      setResult(res.data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-5xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <ClipboardList className="h-8 w-8 text-indigo-400" /> Job Description Analyzer
          </h1>
          <p className="text-zinc-400 text-sm mt-1">Extract required skills, education, and tailored preparation activities from real job descriptions.</p>
        </div>

        <form onSubmit={handleAnalyze} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
          <input required value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white" />
          <textarea required value={jd} onChange={(e) => setJd(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white min-h-[140px]" />
          <button type="submit" disabled={loading} className="bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold px-6 py-3 rounded-xl flex items-center gap-2">
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Extract Requirements &amp; Match
          </button>
        </form>

        {result && (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3 text-xs">
            <h2 className="text-lg font-bold text-white">{result.job_title} — {result.estimated_compatibility_score}% Match</h2>
            <p className="text-zinc-300"><strong>Required Skills:</strong> {(result.required_skills || []).join(', ')}</p>
            <p className="text-rose-300"><strong>Missing Skills:</strong> {(result.missing_skills || []).join(', ') || 'None'}</p>
            <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-indigo-300">
              <strong>Preparation Activities:</strong> {(result.prep_activities || []).join(' ')}
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
