'use client';

import { useState, useRef } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { FileSearch, Upload, Loader2, AlertCircle } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';

export default function PaperAnalyzerPage() {
  const [subjectName, setSubjectName] = useState('Theory of Computation');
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
      fd.append('subject_name', subjectName);
      const res = await api.post('/exams/analyze-paper', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
      setAnalysis(res.data);
    } finally {
      setLoading(false);
    }
  };

  const chartData = analysis ? Object.entries(analysis.topic_distribution || {}).map(([topic, count]) => ({ topic, count })) : [];

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
              <FileSearch className="h-8 w-8 text-amber-400" /> Previous Question Paper Analyzer
            </h1>
            <p className="text-zinc-400 text-sm mt-1">Upload PDF, DOCX, TXT, or Image question papers to extract questions, marks, and historical topic distributions.</p>
          </div>
          <div className="flex items-center gap-2">
            <input value={subjectName} onChange={(e) => setSubjectName(e.target.value)} className="bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-white" />
            <input type="file" ref={fileRef} onChange={handleUpload} accept=".pdf,.docx,.txt,.png,.jpg,.jpeg" className="hidden" />
            <button onClick={() => fileRef.current?.click()} disabled={loading} className="bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold px-4 py-2.5 rounded-xl flex items-center gap-2">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
              Upload Paper
            </button>
          </div>
        </div>

        {analysis && (
          <div className="space-y-6">
            <div className="p-3 rounded-2xl bg-amber-500/10 border border-amber-500/20 text-xs text-amber-200 flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{analysis.disclaimer}</span>
            </div>

            <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
              <h2 className="text-base font-bold text-white">Topic-Wise Question Distribution</h2>
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                    <XAxis dataKey="topic" stroke="#a1a1aa" fontSize={12} />
                    <YAxis stroke="#a1a1aa" fontSize={12} />
                    <Tooltip contentStyle={{ backgroundColor: '#18181b', borderColor: '#27272a', borderRadius: '12px' }} />
                    <Bar dataKey="count" fill="#f59e0b" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
              <h2 className="text-base font-bold text-white">Extracted Questions ({analysis.extracted_questions.length})</h2>
              {analysis.extracted_questions.map((q: any) => (
                <div key={q.question_number} className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800 space-y-1 text-xs">
                  <div className="flex justify-between font-mono text-amber-400">
                    <span>Q{q.question_number} • {q.topic} • {q.unit}</span>
                    <span>{q.marks} Marks</span>
                  </div>
                  <p className="text-white text-sm">{q.question_text}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
