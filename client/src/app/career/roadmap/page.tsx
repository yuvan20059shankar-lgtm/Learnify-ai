'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Compass, Sparkles, CheckCircle2, Circle, Loader2 } from 'lucide-react';

const ROLES = ['Software Developer', 'AI/ML Engineer', 'Full-Stack Developer', 'Data Scientist', 'Data Analyst', 'Cybersecurity Engineer', 'Cloud Engineer'];

export default function CareerRoadmapPage() {
  const [role, setRole] = useState('AI/ML Engineer');
  const [roadmaps, setRoadmaps] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const load = async () => {
    setLoading(true);
    const res = await api.get('/career/roadmap');
    setRoadmaps(res.data);
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const handleGenerate = async () => {
    setGenerating(true);
    const res = await api.post('/career/roadmap/generate', { target_role: role });
    setRoadmaps([res.data, ...roadmaps]);
    setGenerating(false);
  };

  const active = roadmaps[0];

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
              <Compass className="h-8 w-8 text-indigo-400" /> AI Career Roadmap
            </h1>
            <p className="text-zinc-400 text-sm mt-1">Select a target role to generate required skills, certifications, and milestones.</p>
          </div>
          <div className="flex gap-2">
            <select value={role} onChange={(e) => setRole(e.target.value)} className="bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-white">
              {ROLES.map((r) => <option key={r}>{r}</option>)}
            </select>
            <button onClick={handleGenerate} disabled={generating} className="bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold px-4 py-2.5 rounded-xl flex items-center gap-1.5">
              {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              Generate Roadmap
            </button>
          </div>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>
        ) : !active ? (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-12 text-center text-xs text-zinc-400">
            Select a career goal above and click Generate Roadmap.
          </div>
        ) : (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-5">
            <div className="flex justify-between items-center border-b border-zinc-800 pb-4">
              <div>
                <h2 className="text-xl font-bold text-white">{active.target_role}</h2>
                <p className="text-xs text-zinc-400">Certifications: {(active.certifications || []).join(', ')}</p>
              </div>
              <span className="bg-indigo-500/15 text-indigo-300 px-3 py-1 rounded-full text-xs font-bold">{active.completion_percentage}% Covered</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {(active.milestones || []).map((m: any, i: number) => (
                <div key={i} className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800 flex items-center gap-3 text-xs">
                  {m.status === 'Completed' ? <CheckCircle2 className="h-4 w-4 text-emerald-400" /> : <Circle className="h-4 w-4 text-zinc-600" />}
                  <div>
                    <span className="text-zinc-500 font-mono">{m.phase}</span>
                    <p className="text-white font-semibold">{m.title}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
