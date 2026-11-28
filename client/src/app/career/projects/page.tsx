'use client';

import { useState } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { FolderGit2, Sparkles, Loader2 } from 'lucide-react';

export default function ProjectRecommendationsPage() {
  const [role, setRole] = useState('Full-Stack Developer');
  const [projects, setProjects] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  const handleRecommend = async () => {
    setLoading(true);
    try {
      const res = await api.post('/career/projects/recommend', { target_role: role });
      setProjects(res.data);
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
              <FolderGit2 className="h-8 w-8 text-emerald-400" /> AI Project Recommendation Engine
            </h1>
            <p className="text-zinc-400 text-sm mt-1">Portfolio project ideas tailored to your target career and technology stack.</p>
          </div>
          <div className="flex gap-2">
            <input value={role} onChange={(e) => setRole(e.target.value)} className="bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-white" />
            <button onClick={handleRecommend} disabled={loading} className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-4 py-2.5 rounded-xl flex items-center gap-1.5">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              Recommend Projects
            </button>
          </div>
        </div>

        <div className="space-y-4">
          {projects.map((p) => (
            <div key={p.id} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
              <div className="flex justify-between items-center">
                <h2 className="text-lg font-bold text-white">{p.title}</h2>
                <span className="text-xs bg-emerald-500/15 text-emerald-300 px-3 py-1 rounded-full">{p.difficulty}</span>
              </div>
              <p className="text-xs text-zinc-300">{p.problem_statement}</p>
              <div className="flex flex-wrap gap-1.5">
                {(p.tech_stack || []).map((t: string) => (
                  <span key={t} className="text-[11px] bg-zinc-950 border border-zinc-800 px-2.5 py-0.5 rounded font-mono text-indigo-300">{t}</span>
                ))}
              </div>
              <p className="text-xs text-zinc-400"><strong>Expected Outcome:</strong> {p.expected_outcome}</p>
            </div>
          ))}
        </div>
      </div>
    </DashboardLayout>
  );
}
