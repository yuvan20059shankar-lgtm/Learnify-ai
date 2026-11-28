'use client';

import { useState } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Layers, Sparkles, Loader2, CheckCircle2 } from 'lucide-react';

export default function SkillGapPage() {
  const [role, setRole] = useState('AI/ML Engineer');
  const [gaps, setGaps] = useState<any[] | null>(null);
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async () => {
    setLoading(true);
    try {
      const res = await api.post('/career/skills/analyze', { target_role: role });
      setGaps(res.data.skill_gaps);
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
              <Layers className="h-8 w-8 text-amber-400" /> Career Skill Gap Analyzer
            </h1>
            <p className="text-zinc-400 text-sm mt-1">Compares your resume &amp; verified skills against target career requirements.</p>
          </div>
          <div className="flex gap-2">
            <input value={role} onChange={(e) => setRole(e.target.value)} className="bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-white" />
            <button onClick={handleAnalyze} disabled={loading} className="bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold px-4 py-2.5 rounded-xl flex items-center gap-1.5">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              Analyze Gaps
            </button>
          </div>
        </div>

        {gaps && (
          gaps.length === 0 ? (
            <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-12 text-center space-y-2">
              <CheckCircle2 className="h-10 w-10 text-emerald-400 mx-auto" />
              <p className="text-sm font-bold text-white">No Skill Gaps Detected for {role}</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {gaps.map((g: any) => (
                <div key={g.id} className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5 space-y-2">
                  <div className="flex justify-between items-center">
                    <h3 className="text-sm font-bold text-white">{g.missing_skill}</h3>
                    <span className="text-[10px] bg-rose-500/15 text-rose-300 px-2 py-0.5 rounded font-bold">{g.priority}</span>
                  </div>
                  <p className="text-xs text-zinc-400">{g.recommended_action}</p>
                </div>
              ))}
            </div>
          )
        )}
      </div>
    </DashboardLayout>
  );
}
