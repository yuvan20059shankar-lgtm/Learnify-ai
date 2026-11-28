'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Award, AlertCircle, Loader2 } from 'lucide-react';

export default function PlacementReadinessPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/placement/readiness')
      .then((res) => setData(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <Award className="h-8 w-8 text-amber-400" /> Placement Readiness Dashboard
          </h1>
          <p className="text-zinc-400 text-sm mt-1">Transparent preparation metrics across resume, skills, coding, interviews, and portfolio.</p>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-amber-400" /></div>
        ) : (
          <div className="space-y-6">
            <div className="p-3 rounded-2xl bg-amber-500/10 border border-amber-500/20 text-xs text-amber-200 flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{data?.disclaimer}</span>
            </div>

            <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-2">
              <span className="text-xs text-zinc-400">Overall Estimated Readiness</span>
              <p className="text-4xl font-extrabold text-emerald-400">{data?.overall_score}%</p>
              <p className="text-[11px] text-zinc-400 font-mono">{data?.criteria_explanation}</p>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
              {[
                { label: 'Resume', val: data?.resume_score },
                { label: 'Skills', val: data?.skill_score },
                { label: 'Coding', val: data?.coding_score },
                { label: 'Interviews', val: data?.interview_score },
                { label: 'GitHub', val: data?.portfolio_score },
                { label: 'Roadmap', val: data?.roadmap_score }
              ].map((m) => (
                <div key={m.label} className="bg-zinc-900 border border-zinc-800 rounded-2xl p-4">
                  <span className="text-xs text-zinc-400">{m.label}</span>
                  <p className="text-2xl font-bold text-white mt-1">{m.val ?? 0}%</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
