'use client';

import { useState } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { CheckCircle2, Sparkles, Loader2, AlertCircle } from 'lucide-react';

export default function ATSAnalyzerPage() {
  const [resumeText, setResumeText] = useState('B.Tech CSE student skilled in Python, FastAPI, SQL, Docker, and Git. Built ML and REST API projects.');
  const [jdText, setJdText] = useState('Seeking Software Engineer Intern with Python, FastAPI, PostgreSQL, Docker, Kubernetes, and React skills.');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const handleCheck = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post('/resume/ats-check', {
        resume_text: resumeText,
        job_description: jdText,
        job_title: 'Target Role'
      });
      setResult(res.data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <CheckCircle2 className="h-8 w-8 text-emerald-400" /> ATS Compatibility Analyzer
          </h1>
          <p className="text-zinc-400 text-sm mt-1">Compare your resume against any job description using keyword matching and TF-IDF similarity.</p>
        </div>

        <form onSubmit={handleCheck} className="grid grid-cols-1 md:grid-cols-2 gap-4 bg-zinc-900 border border-zinc-800 rounded-3xl p-6">
          <div className="space-y-1">
            <label className="text-xs text-zinc-400">Resume Text</label>
            <textarea required value={resumeText} onChange={(e) => setResumeText(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white min-h-[150px]" />
          </div>
          <div className="space-y-1">
            <label className="text-xs text-zinc-400">Job Description</label>
            <textarea required value={jdText} onChange={(e) => setJdText(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white min-h-[150px]" />
          </div>
          <div className="md:col-span-2">
            <button type="submit" disabled={loading} className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-6 py-3 rounded-xl flex items-center gap-2">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              Compute Estimated Compatibility
            </button>
          </div>
        </form>

        {result && (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-xs text-zinc-400">Estimated Compatibility</span>
                <p className="text-3xl font-extrabold text-emerald-400">{result.estimated_compatibility_score}%</p>
              </div>
              <span className="text-xs font-mono text-zinc-400">{result.score_breakdown?.formula}</span>
            </div>
            <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/20 text-[11px] text-amber-200 flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{result.disclaimer}</span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-emerald-300">
                <strong>Matching Skills:</strong> {(result.matching_skills || []).join(', ') || 'None'}
              </div>
              <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-rose-300">
                <strong>Missing Skills:</strong> {(result.missing_skills || []).join(', ') || 'None'}
              </div>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
