'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Brain, CheckCircle2, AlertTriangle, RefreshCw, Loader2, ShieldCheck } from 'lucide-react';
import { ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, Tooltip } from 'recharts';

export default function LearningDNAPage() {
  const [dna, setDna] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);

  const loadProfile = async () => {
    try {
      setLoading(true);
      const res = await api.get('/learning-brain/profile');
      setDna(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadProfile(); }, []);

  const handleReanalyze = async () => {
    setAnalyzing(true);
    await api.post('/learning-brain/analyze');
    await loadProfile();
    setAnalyzing(false);
  };

  const measured = dna?.measured_metrics || {};
  const estimated = dna?.estimated_characteristics || {};

  const radarData = [
    { metric: 'Understanding', value: dna?.concept_understanding_score || 0 },
    { metric: 'Consistency', value: dna?.consistency_score || 0 },
    { metric: 'Syllabus Progress', value: measured.avg_syllabus_completion || 0 },
    { metric: 'Task Completion', value: measured.task_completion_rate || 0 },
    { metric: 'Flashcard Mastery', value: measured.flashcards_total ? Math.round((measured.flashcards_mastered / measured.flashcards_total) * 100) : 0 }
  ];

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-7xl mx-auto pb-16">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
              <Brain className="h-8 w-8 text-indigo-400" /> AI Learning DNA Profile
            </h1>
            <p className="text-zinc-400 text-sm mt-1">
              Transparent academic profile separating measured database metrics from estimated learning characteristics.
            </p>
          </div>
          <button
            onClick={handleReanalyze}
            disabled={analyzing}
            className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold px-4 py-2.5 rounded-xl flex items-center gap-2"
          >
            <RefreshCw className={`h-4 w-4 ${analyzing ? 'animate-spin' : ''}`} />
            Refresh DNA
          </button>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>
        ) : (
          <>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
                <h2 className="text-base font-bold text-white">Learning DNA Radar (Measured Metrics)</h2>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart data={radarData}>
                      <PolarGrid stroke="#27272a" />
                      <PolarAngleAxis dataKey="metric" stroke="#a1a1aa" fontSize={12} />
                      <PolarRadiusAxis domain={[0, 100]} stroke="#52525b" fontSize={10} />
                      <Radar name="Score %" dataKey="value" stroke="#6366f1" fill="#6366f1" fillOpacity={0.35} />
                      <Tooltip contentStyle={{ backgroundColor: '#18181b', borderColor: '#27272a', borderRadius: '12px' }} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-5">
                <h2 className="text-base font-bold text-white flex items-center gap-2">
                  <ShieldCheck className="h-5 w-5 text-emerald-400" /> Measured vs. Estimated Transparency
                </h2>
                <div className="space-y-3">
                  <div className="p-4 rounded-2xl bg-zinc-950 border border-emerald-500/20 space-y-2">
                    <span className="text-[11px] font-bold uppercase text-emerald-400">Measured Directly From Database</span>
                    <div className="grid grid-cols-2 gap-2 text-xs text-zinc-300">
                      <div>Subjects Enrolled: <strong className="text-white">{measured.total_subjects ?? 0}</strong></div>
                      <div>Tasks Completed: <strong className="text-white">{measured.completed_tasks ?? 0}/{measured.total_tasks ?? 0}</strong></div>
                      <div>Assessments Recorded: <strong className="text-white">{measured.total_assessments ?? 0}</strong></div>
                      <div>7-Day Study Time: <strong className="text-white">{measured.recent_7d_study_minutes ?? 0} mins</strong></div>
                    </div>
                  </div>

                  <div className="p-4 rounded-2xl bg-zinc-950 border border-amber-500/20 space-y-2">
                    <span className="text-[11px] font-bold uppercase text-amber-400">Estimated Characteristics (Derived Heuristics)</span>
                    <div className="space-y-1 text-xs text-zinc-300">
                      <div>Preferred Style: <strong className="text-white">{estimated.learning_style_preference}</strong></div>
                      <div>Consistency Tier: <strong className="text-white">{estimated.consistency_tier}</strong></div>
                      <div>Revision Urgency Tier: <strong className="text-white">{estimated.revision_urgency_tier}</strong></div>
                      <p className="text-[11px] text-zinc-500 pt-1">{estimated.data_sufficiency_note}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
                <h3 className="text-sm font-bold text-emerald-400 flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4" /> Strong Subjects ({dna?.strong_subjects?.length || 0})
                </h3>
                {(dna?.strong_subjects || []).length === 0 ? (
                  <p className="text-xs text-zinc-500">No subjects above 70% mastery threshold yet.</p>
                ) : (
                  dna.strong_subjects.map((s: any) => (
                    <div key={s.subject_id} className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 flex justify-between text-xs">
                      <span className="font-semibold text-white">{s.code}: {s.name}</span>
                      <span className="text-emerald-400 font-bold">{s.completion_percentage}%</span>
                    </div>
                  ))
                )}
              </div>

              <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
                <h3 className="text-sm font-bold text-rose-400 flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4" /> Weak Subjects ({dna?.weak_subjects?.length || 0})
                </h3>
                {(dna?.weak_subjects || []).length === 0 ? (
                  <p className="text-xs text-zinc-500">No weak subjects detected based on current records.</p>
                ) : (
                  dna.weak_subjects.map((s: any) => (
                    <div key={s.subject_id} className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 flex justify-between text-xs">
                      <span className="font-semibold text-white">{s.code}: {s.name}</span>
                      <span className="text-rose-400 font-bold">{s.completion_percentage}%</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </DashboardLayout>
  );
}
