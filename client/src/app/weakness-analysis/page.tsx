'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { AlertTriangle, CheckCircle2, Loader2, ArrowRight } from 'lucide-react';
import Link from 'next/link';

export default function WeaknessAnalysisPage() {
  const [weaknesses, setWeaknesses] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/learning-brain/weaknesses')
      .then((res) => setWeaknesses(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const badgeClass = (level: string) => {
    if (level === 'Critical') return 'bg-rose-500/20 text-rose-300 border-rose-500/30';
    if (level === 'High') return 'bg-amber-500/20 text-amber-300 border-amber-500/30';
    if (level === 'Moderate') return 'bg-yellow-500/20 text-yellow-300 border-yellow-500/30';
    return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30';
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
              <AlertTriangle className="h-8 w-8 text-rose-400" /> Smart Weakness Detector
            </h1>
            <p className="text-zinc-400 text-sm mt-1">
              Identifies low-performing subjects, repeated errors, and overdue coursework from actual performance records.
            </p>
          </div>
          <Link href="/knowledge-gaps" className="text-xs bg-zinc-800 hover:bg-zinc-700 text-white px-4 py-2 rounded-xl font-semibold flex items-center gap-1.5">
            View Knowledge Gaps <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>
        ) : weaknesses.length === 0 ? (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-12 text-center space-y-2">
            <CheckCircle2 className="h-10 w-10 text-emerald-400 mx-auto" />
            <h3 className="text-lg font-bold text-white">No Critical Weaknesses Detected</h3>
            <p className="text-xs text-zinc-400">Your current subjects and topic accuracies are in healthy standing.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {weaknesses.map((w) => (
              <div key={w.id} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-bold text-white">{w.topic_name}</h3>
                  <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full border ${badgeClass(w.weakness_level)}`}>
                    {w.weakness_level}
                  </span>
                </div>
                <p className="text-xs text-zinc-300 leading-relaxed">{w.reason}</p>
                <div className="p-3 rounded-2xl bg-zinc-950 border border-zinc-800 text-xs text-indigo-300">
                  <strong>Recommended Action:</strong> {w.recommended_action}
                </div>
                <div className="flex justify-between text-[11px] text-zinc-500 font-mono">
                  <span>Measured Score/Completion: {w.accuracy_rate}%</span>
                  <span>Errors/Overdue: {w.error_count}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
