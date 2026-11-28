'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { HeartHandshake, Flame, CheckCircle2, Loader2, Award } from 'lucide-react';

export default function StudyBuddyPage() {
  const [buddy, setBuddy] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [minutes, setMinutes] = useState(45);
  const [note, setNote] = useState('');
  const [quizDone, setQuizDone] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const loadBuddy = async () => {
    try {
      setLoading(true);
      const res = await api.get('/study-buddy/daily-goals');
      setBuddy(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadBuddy(); }, []);

  const handleCheckIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    await api.post('/study-buddy/check-in', {
      completed_minutes: Number(minutes),
      daily_quiz_completed: quizDone,
      check_in_note: note
    });
    setNote('');
    await loadBuddy();
    setSubmitting(false);
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-5xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <HeartHandshake className="h-8 w-8 text-pink-400" /> AI Study Buddy
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Daily learning goals, pending task reminders, streak tracking, and weekly summaries built from your actual progress.
          </p>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-pink-500" /></div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 space-y-6">
              <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="text-xs text-zinc-400">Today&apos;s Goal ({buddy?.date})</span>
                    <h2 className="text-2xl font-extrabold text-white">
                      {buddy?.completed_minutes} / {buddy?.daily_goal_minutes} mins
                    </h2>
                  </div>
                  <div className="flex items-center gap-2 bg-orange-500/15 text-orange-300 border border-orange-500/30 px-3 py-1.5 rounded-2xl text-xs font-bold">
                    <Flame className="h-4 w-4" /> {buddy?.streak} Day Streak
                  </div>
                </div>

                <div className="w-full bg-zinc-800 rounded-full h-3 overflow-hidden">
                  <div
                    className="bg-gradient-to-r from-pink-500 to-indigo-500 h-3 rounded-full transition-all"
                    style={{ width: `${buddy?.progress_percentage || 0}%` }}
                  />
                </div>

                <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-200">
                  💬 <strong>Study Buddy:</strong> {buddy?.motivation_message}
                </div>
              </div>

              <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
                <h3 className="text-sm font-bold text-white">Top Pending Tasks ({buddy?.pending_tasks_count})</h3>
                {(buddy?.top_pending_tasks || []).length === 0 ? (
                  <p className="text-xs text-zinc-500">All tasks completed! Great work.</p>
                ) : (
                  buddy.top_pending_tasks.map((t: any) => (
                    <div key={t.id} className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 flex justify-between text-xs">
                      <span className="text-white font-medium">{t.title}</span>
                      <span className="text-amber-400 font-semibold">{t.priority}</span>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 h-fit space-y-4">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Award className="h-4 w-4 text-amber-400" /> Daily Check-In (+20 XP)
              </h3>
              <form onSubmit={handleCheckIn} className="space-y-3">
                <div className="space-y-1">
                  <label className="text-xs text-zinc-400">Study Minutes Logged</label>
                  <input
                    type="number"
                    min="5"
                    max="600"
                    value={minutes}
                    onChange={(e) => setMinutes(Number(e.target.value))}
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white"
                  />
                </div>
                <label className="flex items-center gap-2 text-xs text-zinc-300 cursor-pointer">
                  <input type="checkbox" checked={quizDone} onChange={(e) => setQuizDone(e.target.checked)} />
                  Completed today&apos;s daily practice quiz
                </label>
                <textarea
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  placeholder="What did you accomplish today?"
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white min-h-[80px]"
                />
                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full bg-pink-600 hover:bg-pink-500 text-white text-xs font-semibold py-2.5 rounded-xl flex items-center justify-center gap-1.5"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  {submitting ? 'Saving...' : 'Complete Check-In'}
                </button>
              </form>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
