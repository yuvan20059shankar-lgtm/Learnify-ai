'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { ShieldAlert, CheckCircle2, Database, Loader2 } from 'lucide-react';

export default function AcademicRiskPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/academic/risk-analysis')
      .then((res) => setData(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const badge = (lvl: string) => {
    if (lvl === 'Critical') return 'bg-rose-500/20 text-rose-300 border-rose-500/30';
    if (lvl === 'High') return 'bg-amber-500/20 text-amber-300 border-amber-500/30';
    return 'bg-yellow-500/20 text-yellow-300 border-yellow-500/30';
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <ShieldAlert className="h-8 w-8 text-rose-400" /> Academic Risk Early-Warning System
          </h1>
          <p className="text-zinc-400 text-sm mt-1">{data?.note || 'Detects declining scores, overdue tasks, and consistency risks.'}</p>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-rose-400" /></div>
        ) : (data?.risks || []).length === 0 ? (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-12 text-center space-y-2">
            <CheckCircle2 className="h-10 w-10 text-emerald-400 mx-auto" />
            <h3 className="text-lg font-bold text-white">No Academic Risks Detected</h3>
            <p className="text-xs text-zinc-400">All recorded marks, tasks, and consistency metrics are healthy.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {data.risks.map((r: any) => (
              <div key={r.id} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-zinc-300">{r.category}</span>
                  <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full border ${badge(r.risk_level)}`}>
                    {r.risk_level} ({r.risk_score}/100)
                  </span>
                </div>
                <p className="text-sm text-white font-medium">{r.warning_message}</p>
                <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-[11px] font-mono text-zinc-400 flex items-start gap-2">
                  <Database className="h-3.5 w-3.5 text-indigo-400 shrink-0 mt-0.5" />
                  <span>{JSON.stringify(r.supporting_data)}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
