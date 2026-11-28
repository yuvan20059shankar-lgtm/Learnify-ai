'use client';

import { useState, useRef } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { FileSearch, Upload, Loader2 } from 'lucide-react';

export default function ResumeAnalyzerPage() {
  const [analysis, setAnalysis] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      const res = await api.post('/resume/analyze', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
      setAnalysis(res.data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-5xl mx-auto pb-16">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
              <FileSearch className="h-8 w-8 text-cyan-400" /> AI Resume Analyzer
            </h1>
            <p className="text-zinc-400 text-sm mt-1">Upload PDF, DOCX, or TXT resumes to audit structure, skills, readability, and missing sections.</p>
          </div>
          <div>
            <input type="file" ref={fileRef} onChange={handleUpload} accept=".pdf,.docx,.txt" className="hidden" />
            <button onClick={() => fileRef.current?.click()} disabled={loading} className="bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold px-4 py-2.5 rounded-xl flex items-center gap-2">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
              Upload Resume
            </button>
          </div>
        </div>

        {analysis && (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            <div className="grid grid-cols-3 gap-4">
              <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800">
                <span className="text-xs text-zinc-400">Structure Score</span>
                <p className="text-2xl font-extrabold text-cyan-400">{analysis.structure_score}%</p>
              </div>
              <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800">
                <span className="text-xs text-zinc-400">Word Count</span>
                <p className="text-2xl font-extrabold text-white">{analysis.word_count}</p>
              </div>
              <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800">
                <span className="text-xs text-zinc-400">Readability</span>
                <p className="text-lg font-bold text-emerald-400 mt-1">{analysis.readability}</p>
              </div>
            </div>
            <div className="space-y-2 text-xs">
              <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-zinc-300">
                <strong>Detected Skills:</strong> {(analysis.detected_skills || []).join(', ') || 'None'}
              </div>
              <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-amber-300">
                <strong>Suggestions:</strong> {(analysis.suggestions || []).join(' ')}
              </div>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
