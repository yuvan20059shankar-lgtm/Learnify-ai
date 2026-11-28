'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Lightbulb, Database, Loader2, TrendingUp } from 'lucide-react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';

export default function LearningInsightsPage() {
  const [overview, setOverview] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/learning-brain/overview')
      .then((res) => setOverview(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <Lightbulb className="h-8 w-8 text-yellow-400" /> Intelligent Learning Insights
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Personalized academic observations paired with the exact underlying database evidence.
          </p>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {(overview?.insights || []).map((ins: any) => (
                <div key={ins.id} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full ${
                      ins.is_positive ? 'bg-emerald-500/10 text-emerald-400' : 'bg-amber-500/10 text-amber-400'
                    }`}>
                      {ins.category}
                    </span>
                    <span className="text-[11px] text-zinc-500 font-mono">
                      {new Date(ins.created_at).toLocaleDateString()}
                    </span>
                  </div>
                  <p className="text-sm font-medium text-white leading-relaxed">{ins.insight_text}</p>
                  <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-[11px] text-zinc-400 font-mono flex items-start gap-2">
                    <Database className="h-3.5 w-3.5 text-indigo-400 shrink-0 mt-0.5" />
                    <span>Supporting Data: {JSON.stringify(ins.supporting_data)}</span>
                  </div>
                </div>
              ))}
            </div>

            <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
              <h2 className="text-base font-bold text-white flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-indigo-400" /> Weekly Consistency &amp; Completion Trend
              </h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={overview?.metrics_history || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                    <XAxis dataKey="period" stroke="#a1a1aa" fontSize={12} />
                    <YAxis stroke="#a1a1aa" fontSize={12} />
                    <Tooltip contentStyle={{ backgroundColor: '#18181b', borderColor: '#27272a', borderRadius: '12px' }} />
                    <Line type="monotone" dataKey="completion_rate" name="Completion %" stroke="#6366f1" strokeWidth={2.5} />
                    <Line type="monotone" dataKey="quiz_accuracy" name="Quiz Accuracy %" stroke="#10b981" strokeWidth={2.5} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </>
        )}
      </div>
    </DashboardLayout>
  );
}
