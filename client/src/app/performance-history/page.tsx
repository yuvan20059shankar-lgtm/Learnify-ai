'use client';

import { useState, useEffect, useRef } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { History, Plus, Upload, CheckCircle2, Loader2 } from 'lucide-react';

export default function PerformanceHistoryPage() {
  const [records, setRecords] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [semester, setSemester] = useState(4);
  const [subjectName, setSubjectName] = useState('');
  const [credits, setCredits] = useState(4);
  const [internal, setInternal] = useState(80);
  const [midterm, setMidterm] = useState(75);
  const [endterm, setEndterm] = useState(82);
  const [quiz, setQuiz] = useState(78);
  const fileRef = useRef<HTMLInputElement>(null);

  const loadRecords = async () => {
    setLoading(true);
    try {
      const res = await api.get('/academic/results');
      setRecords(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadRecords(); }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!subjectName.trim()) return;
    await api.post('/academic/results', {
      semester: Number(semester),
      subject_name: subjectName.trim(),
      credits: Number(credits),
      internal_marks: Number(internal),
      midterm_marks: Number(midterm),
      endterm_marks: Number(endterm),
      quiz_marks: Number(quiz)
    });
    setSubjectName('');
    await loadRecords();
  };

  const handleCSV = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append('file', file);
    await api.post('/academic/results/import-csv', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
    await loadRecords();
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
              <History className="h-8 w-8 text-indigo-400" /> Academic Records &amp; History
            </h1>
            <p className="text-zinc-400 text-sm mt-1">Enter semester subject marks manually or import CSV to power ML predictions and CGPA tracking.</p>
          </div>
          <div>
            <input type="file" ref={fileRef} onChange={handleCSV} accept=".csv" className="hidden" />
            <button onClick={() => fileRef.current?.click()} className="bg-zinc-800 hover:bg-zinc-700 text-white text-xs font-semibold px-4 py-2.5 rounded-xl flex items-center gap-2">
              <Upload className="h-4 w-4" /> Import CSV
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <form onSubmit={handleAdd} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 h-fit space-y-3">
            <h2 className="text-base font-bold text-white flex items-center gap-2"><Plus className="h-4 w-4 text-indigo-400" /> Add Subject Record</h2>
            <div className="grid grid-cols-2 gap-2">
              <input type="number" min="1" max="12" value={semester} onChange={(e) => setSemester(Number(e.target.value))} placeholder="Sem" className="bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white" />
              <input type="number" step="0.5" min="1" max="10" value={credits} onChange={(e) => setCredits(Number(e.target.value))} placeholder="Credits" className="bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white" />
            </div>
            <input required value={subjectName} onChange={(e) => setSubjectName(e.target.value)} placeholder="Subject Name e.g. Algorithms" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white" />
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div><label className="text-zinc-400">Internal %</label><input type="number" value={internal} onChange={(e) => setInternal(Number(e.target.value))} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2 text-white" /></div>
              <div><label className="text-zinc-400">Midterm %</label><input type="number" value={midterm} onChange={(e) => setMidterm(Number(e.target.value))} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2 text-white" /></div>
              <div><label className="text-zinc-400">Endterm %</label><input type="number" value={endterm} onChange={(e) => setEndterm(Number(e.target.value))} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2 text-white" /></div>
              <div><label className="text-zinc-400">Quiz %</label><input type="number" value={quiz} onChange={(e) => setQuiz(Number(e.target.value))} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2 text-white" /></div>
            </div>
            <button type="submit" className="w-full bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold py-2.5 rounded-xl">Save Academic Record</button>
          </form>

          <div className="lg:col-span-2 space-y-3">
            {loading ? (
              <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>
            ) : records.length === 0 ? (
              <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-12 text-center text-xs text-zinc-400">
                No academic records yet. Add a semester result on the left or import a CSV.
              </div>
            ) : (
              records.map((r) => (
                <div key={r.id} className="bg-zinc-900 border border-zinc-800 rounded-2xl p-4 flex items-center justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] font-mono bg-zinc-800 px-2 py-0.5 rounded text-zinc-300">Sem {r.semester}</span>
                      <h3 className="text-sm font-bold text-white">{r.subject_name}</h3>
                      {r.verified_by_student && <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />}
                    </div>
                    <p className="text-xs text-zinc-400 mt-1">
                      Credits: {r.credits} • Total: {r.total_percentage}% • Grade: <strong className="text-indigo-300">{r.grade_letter} ({r.grade_point})</strong>
                    </p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
