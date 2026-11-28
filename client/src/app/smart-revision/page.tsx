'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Clock, Calendar, CheckCircle2, Loader2, Plus } from 'lucide-react';

export default function SmartRevisionPage() {
  const [schedules, setSchedules] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [topicName, setTopicName] = useState('');
  const [difficulty, setDifficulty] = useState('Medium');
  const [score, setScore] = useState(75);
  const [overrideDate, setOverrideDate] = useState('');

  const loadSchedules = async () => {
    try {
      setLoading(true);
      const res = await api.get('/revision/schedule');
      setSchedules(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadSchedules(); }, []);

  const handleSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!topicName.trim()) return;
    await api.post('/revision/schedule', {
      topic_name: topicName.trim(),
      difficulty,
      performance_score: Number(score),
      override_next_revision_at: overrideDate ? new Date(overrideDate).toISOString() : null
    });
    setTopicName('');
    setOverrideDate('');
    await loadSchedules();
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <Clock className="h-8 w-8 text-purple-400" /> Smart Revision Engine
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Spaced repetition topic scheduling computed from performance, repetition count, and difficulty — with manual override.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 h-fit space-y-4">
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Plus className="h-4 w-4 text-purple-400" /> Schedule / Override Revision
            </h2>
            <form onSubmit={handleSchedule} className="space-y-3">
              <input
                type="text"
                required
                value={topicName}
                onChange={(e) => setTopicName(e.target.value)}
                placeholder="Topic e.g. Automata Pumping Lemma"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white"
              />
              <div className="grid grid-cols-2 gap-2">
                <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white">
                  <option>Easy</option>
                  <option>Medium</option>
                  <option>Hard</option>
                  <option>Critical</option>
                </select>
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={score}
                  onChange={(e) => setScore(Number(e.target.value))}
                  placeholder="Score %"
                  className="bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white"
                />
              </div>
              <div className="space-y-1">
                <label className="text-[11px] text-zinc-400">Manual Date Override (Optional)</label>
                <input
                  type="datetime-local"
                  value={overrideDate}
                  onChange={(e) => setOverrideDate(e.target.value)}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white"
                />
              </div>
              <button type="submit" className="w-full bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold py-2.5 rounded-xl">
                Save Revision Schedule
              </button>
            </form>
          </div>

          <div className="lg:col-span-2 space-y-3">
            {loading ? (
              <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-purple-500" /></div>
            ) : schedules.length === 0 ? (
              <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-12 text-center text-xs text-zinc-400">
                No revision schedules yet. Log a topic on the left to compute its spaced repetition date.
              </div>
            ) : (
              schedules.map((rev) => (
                <div key={rev.id} className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5 flex items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <h3 className="text-sm font-bold text-white">{rev.topic_name}</h3>
                      {rev.is_overridden && (
                        <span className="text-[10px] bg-amber-500/15 text-amber-300 px-2 py-0.5 rounded font-mono">Overridden</span>
                      )}
                    </div>
                    <div className="flex items-center gap-3 text-xs text-zinc-400">
                      <span className="flex items-center gap-1">
                        <Calendar className="h-3.5 w-3.5" /> Next: {new Date(rev.next_revision_at).toLocaleString()}
                      </span>
                      <span>• Reps: {rev.repetition_count}</span>
                      <span>• Last Score: {rev.last_performance_score}%</span>
                    </div>
                  </div>
                  <span className="text-xs bg-purple-500/10 text-purple-300 border border-purple-500/20 px-3 py-1 rounded-full font-semibold">
                    {rev.difficulty}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
