'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { GitBranch, ArrowDown, AlertCircle, Loader2, CheckCircle2 } from 'lucide-react';

export default function KnowledgeGapsPage() {
  const [gaps, setGaps] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/learning-brain/knowledge-gaps')
      .then((res) => setGaps(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <GitBranch className="h-8 w-8 text-amber-400" /> Knowledge Gap Analyzer
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Visualizes syllabus prerequisite dependency chains and highlights foundational concepts to revise first.
          </p>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>
        ) : gaps.length === 0 ? (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-12 text-center space-y-2">
            <CheckCircle2 className="h-10 w-10 text-emerald-400 mx-auto" />
            <h3 className="text-lg font-bold text-white">No Missing Prerequisites Detected</h3>
            <p className="text-xs text-zinc-400">Your syllabus progression has no blocking dependency gaps.</p>
          </div>
        ) : (
          <div className="space-y-6">
            {gaps.map((g) => (
              <div key={g.id} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-lg font-bold text-white">{g.target_topic}</h2>
                    <p className="text-xs text-zinc-400 mt-0.5">{g.explanation}</p>
                  </div>
                  <span className="text-xs bg-amber-500/20 text-amber-300 border border-amber-500/30 px-3 py-1 rounded-full font-bold">
                    Missing Prerequisite: {g.missing_prerequisite}
                  </span>
                </div>

                {/* Prerequisite Dependency Chain Visualization */}
                <div className="bg-zinc-950 border border-zinc-800 rounded-2xl p-5 flex flex-col items-center space-y-2">
                  {(g.prerequisite_chain || []).map((step: string, idx: number) => {
                    const isMissing = step === g.missing_prerequisite;
                    return (
                      <div key={idx} className="flex flex-col items-center w-full max-w-md">
                        <div className={`w-full text-center px-4 py-2.5 rounded-xl border text-xs font-semibold flex items-center justify-center gap-2 ${
                          isMissing
                            ? 'bg-rose-500/15 border-rose-500 text-rose-300'
                            : 'bg-zinc-900 border-zinc-700 text-zinc-200'
                        }`}>
                          {isMissing && <AlertCircle className="h-4 w-4 text-rose-400" />}
                          <span>{step}</span>
                        </div>
                        {idx < g.prerequisite_chain.length - 1 && (
                          <ArrowDown className="h-4 w-4 text-zinc-600 my-1" />
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
