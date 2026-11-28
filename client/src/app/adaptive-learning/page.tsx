'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { TrendingUp, Sliders, CheckCircle2, Loader2 } from 'lucide-react';

export default function AdaptiveLearningPage() {
  const [adaptive, setAdaptive] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [topicName, setTopicName] = useState('Dynamic Programming');
  const [attempts, setAttempts] = useState(10);
  const [correct, setCorrect] = useState(6);
  const [submitting, setSubmitting] = useState(false);

  const loadAdaptive = async () => {
    try {
      setLoading(true);
      const res = await api.get('/adaptive-learning/next-steps');
      setAdaptive(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadAdaptive(); }, []);

  const handleUpdatePerformance = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await api.post('/adaptive-learning/update', {
        topic_name: topicName,
        attempts: Number(attempts),
        correct_answers: Number(correct),
        confidence_level: Math.round((Number(correct) / Math.max(1, Number(attempts))) * 100),
        difficulty: 'Medium'
      });
      setAdaptive(res.data.adaptive_plan);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <TrendingUp className="h-8 w-8 text-cyan-400" /> Adaptive Learning Engine
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Dynamically adjusts difficulty, explanations, and practice targets across multiple assessments and confidence levels.
          </p>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="text-xs text-zinc-400">Current Adaptive Tier</span>
                  <h2 className="text-2xl font-extrabold text-white">{adaptive?.adaptive_tier}</h2>
                </div>
                <div className="text-right">
                  <span className="text-xs bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 px-3 py-1 rounded-full font-bold">
                    Recommended Difficulty: {adaptive?.recommended_difficulty}
                  </span>
                  <p className="text-[11px] text-zinc-400 mt-1">{adaptive?.confidence_level}</p>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3 p-4 rounded-2xl bg-zinc-950 border border-zinc-800 text-center">
                <div>
                  <span className="text-[11px] text-zinc-500">Avg Score</span>
                  <p className="text-xl font-bold text-white">{adaptive?.current_average_score}%</p>
                </div>
                <div>
                  <span className="text-[11px] text-zinc-500">Assessments</span>
                  <p className="text-xl font-bold text-indigo-400">{adaptive?.assessment_count}</p>
                </div>
                <div>
                  <span className="text-[11px] text-zinc-500">Thresholds</span>
                  <p className="text-xs font-mono text-zinc-300 mt-1">
                    &lt;{adaptive?.thresholds?.beginner_max_score}% / {adaptive?.thresholds?.intermediate_max_score}%
                  </p>
                </div>
              </div>

              <div className="space-y-2.5">
                <h3 className="text-xs font-bold uppercase tracking-wider text-zinc-400">Adaptive Next Steps</h3>
                {(adaptive?.recommended_actions || []).map((act: string, i: number) => (
                  <div key={i} className="p-3.5 rounded-2xl bg-zinc-950/70 border border-zinc-800 flex items-center gap-3 text-xs text-zinc-200">
                    <CheckCircle2 className="h-4 w-4 text-cyan-400 shrink-0" />
                    <span>{act}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 h-fit space-y-4">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Sliders className="h-4 w-4 text-indigo-400" /> Log Topic Assessment
              </h3>
              <form onSubmit={handleUpdatePerformance} className="space-y-3">
                <div className="space-y-1">
                  <label className="text-xs text-zinc-400">Topic Name</label>
                  <input
                    type="text"
                    required
                    value={topicName}
                    onChange={(e) => setTopicName(e.target.value)}
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="space-y-1">
                    <label className="text-xs text-zinc-400">Attempts</label>
                    <input
                      type="number"
                      min="1"
                      value={attempts}
                      onChange={(e) => setAttempts(Number(e.target.value))}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs text-zinc-400">Correct</label>
                    <input
                      type="number"
                      min="0"
                      max={attempts}
                      value={correct}
                      onChange={(e) => setCorrect(Number(e.target.value))}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white"
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold py-2.5 rounded-xl"
                >
                  {submitting ? 'Updating...' : 'Record & Recalculate'}
                </button>
              </form>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
