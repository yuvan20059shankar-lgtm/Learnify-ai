'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Compass, CheckCircle2, Circle, Clock, Loader2, Sparkles } from 'lucide-react';

export default function LearningPathPage() {
  const [paths, setPaths] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [goalTitle, setGoalTitle] = useState('');
  const [generating, setGenerating] = useState(false);

  const loadPaths = async () => {
    try {
      setLoading(true);
      const res = await api.get('/learning-path');
      setPaths(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadPaths(); }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!goalTitle.trim()) return;
    setGenerating(true);
    const res = await api.post('/learning-path/generate', { goal_title: goalTitle.trim() });
    setPaths([res.data, ...paths]);
    setGoalTitle('');
    setGenerating(false);
  };

  const handleCompleteStep = async (stepId: string) => {
    await api.patch(`/learning-path/steps/${stepId}/complete`);
    await loadPaths();
  };

  const activePath = paths[0];

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <Compass className="h-8 w-8 text-blue-400" /> Personalized Learning Path
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Goal-driven, dependency-ordered study roadmaps with milestones and estimated completion hours.
          </p>
        </div>

        <form onSubmit={handleGenerate} className="bg-zinc-900 border border-zinc-800 rounded-2xl p-4 flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            required
            value={goalTitle}
            onChange={(e) => setGoalTitle(e.target.value)}
            placeholder="Enter a goal e.g. Master Machine Learning, Master Theory of Computation..."
            className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-2.5 text-xs text-white"
          />
          <button
            type="submit"
            disabled={generating}
            className="bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold px-5 py-2.5 rounded-xl flex items-center justify-center gap-1.5"
          >
            {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Generate Roadmap
          </button>
        </form>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-blue-500" /></div>
        ) : activePath && (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-zinc-800 pb-4">
              <div>
                <h2 className="text-xl font-bold text-white">{activePath.goal_title}</h2>
                <p className="text-xs text-zinc-400 mt-0.5">{activePath.description}</p>
              </div>
              <div className="flex items-center gap-4 text-xs">
                <span className="text-zinc-400">Est. {activePath.total_estimated_hours} hrs</span>
                <span className="bg-blue-500/15 text-blue-300 border border-blue-500/30 px-3 py-1 rounded-full font-bold">
                  {activePath.completion_percentage}% Complete
                </span>
              </div>
            </div>

            <div className="space-y-3">
              {(activePath.steps || []).map((step: any) => (
                <div key={step.id} className={`p-4 rounded-2xl border flex items-center justify-between gap-4 ${
                  step.status === 'Completed' ? 'bg-emerald-500/5 border-emerald-500/30' :
                  step.status === 'Current' ? 'bg-indigo-500/10 border-indigo-500' :
                  'bg-zinc-950/60 border-zinc-800'
                }`}>
                  <div className="flex items-center gap-3.5">
                    {step.status === 'Completed' ? (
                      <CheckCircle2 className="h-5 w-5 text-emerald-400 shrink-0" />
                    ) : (
                      <Circle className={`h-5 w-5 shrink-0 ${step.status === 'Current' ? 'text-indigo-400' : 'text-zinc-600'}`} />
                    )}
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-[10px] font-mono text-zinc-500">Step {step.step_order}</span>
                        <h3 className="text-sm font-bold text-white">{step.title}</h3>
                        <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-300">{step.status}</span>
                      </div>
                      <span className="text-xs text-zinc-400 flex items-center gap-2 mt-0.5">
                        <Clock className="h-3 w-3" /> {step.estimated_minutes}m • {step.difficulty}
                      </span>
                    </div>
                  </div>

                  {step.status !== 'Completed' && (
                    <button
                      onClick={() => handleCompleteStep(step.id)}
                      className="text-xs bg-indigo-600 hover:bg-indigo-500 text-white px-3 py-1.5 rounded-xl font-semibold"
                    >
                      Mark Done
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
