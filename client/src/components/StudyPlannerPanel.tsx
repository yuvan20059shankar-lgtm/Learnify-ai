'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import api from '@/lib/api';
import {
  AlertTriangle, Bell, Calendar, CheckCircle2, Clock, GripVertical,
  Loader2, Plus, RefreshCw, Sparkles, Target, Trash2, XCircle
} from 'lucide-react';

interface StudyGoal {
  id: string;
  title: string;
  subject: string;
  target_date?: string | null;
  daily_hours: number;
  priority: string;
  status: string;
}

interface ScheduleItem {
  id: string;
  period_type: string;
  scheduled_date: string;
  subject: string;
  topic: string;
  learning_objectives?: string;
  duration_minutes: number;
  break_minutes: number;
  priority: string;
  difficulty: string;
  recommended_activity: string;
  is_revision: boolean;
  status: 'Pending' | 'Completed' | 'Missed';
}

export default function StudyPlannerPanel() {
  const [periodView, setPeriodView] = useState<'daily' | 'weekly' | 'monthly'>('weekly');
  const [dailyHours, setDailyHours] = useState<number>(2.5);
  const [subjectsText, setSubjectsText] = useState<string>('');
  const [targetDate, setTargetDate] = useState<string>('');
  const [items, setItems] = useState<ScheduleItem[]>([]);
  const [goals, setGoals] = useState<StudyGoal[]>([]);
  const [warning, setWarning] = useState<string | null>(null);
  const [reminderNotice, setReminderNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [draggedItemId, setDraggedItemId] = useState<string | null>(null);
  const [stats, setStats] = useState<{
    today_total: number;
    today_completed: number;
    today_completion_percent: number;
    total_study_minutes: number;
    overall_completion_percent: number;
  } | null>(null);

  // Goal form
  const [goalTitle, setGoalTitle] = useState('');
  const [goalSubject, setGoalSubject] = useState('');

  const loadPlanner = async (period = periodView) => {
    try {
      const [schedRes, goalsRes, statsRes] = await Promise.all([
        api.get('/study-plans/schedule', { params: { period_type: period } }),
        api.get('/study-plans/goals'),
        api.get('/study-plans/stats').catch(() => ({ data: null })),
      ]);
      setItems(schedRes.data?.items || []);
      setGoals(goalsRes.data || []);
      if (statsRes.data) setStats(statsRes.data);
    } catch (err) {
      console.error('Failed to load planner:', err);
    }
  };

  useEffect(() => {
    loadPlanner(periodView);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [periodView]);

  const handleGenerate = async () => {
    setLoading(true);
    setWarning(null);
    try {
      const res = await api.post('/study-plans/generate', {
        period_type: periodView,
        daily_hours: Number(dailyHours) || 2.0,
        subjects: subjectsText.split(',').map((s) => s.trim()).filter(Boolean),
        target_date: targetDate || null,
      });
      setItems(res.data?.items || []);
      if (res.data?.workload_warning) setWarning(res.data.workload_warning);
    } finally {
      setLoading(false);
    }
  };

  const handleStatusChange = async (id: string, status: 'Pending' | 'Completed' | 'Missed') => {
    const res = await api.patch(`/study-plans/schedule/${id}`, { status });
    setItems((prev) => prev.map((it) => (it.id === id ? res.data : it)));
    api.get('/study-plans/stats').then((r) => setStats(r.data)).catch(() => {});
  };

  const handleDropOnDate = async (targetDateStr: string) => {
    if (!draggedItemId) return;
    const id = draggedItemId;
    setDraggedItemId(null);
    const res = await api.patch(`/study-plans/schedule/${id}`, { scheduled_date: targetDateStr });
    setItems((prev) => prev.map((it) => (it.id === id ? res.data : it)));
  };

  const handleDeleteGoal = async (goalId: string) => {
    await api.delete(`/study-plans/goals/${goalId}`);
    setGoals((prev) => prev.filter((g) => g.id !== goalId));
  };

  const handleRecalculate = async () => {
    setLoading(true);
    try {
      const res = await api.post('/study-plans/recalculate', { daily_hours: Number(dailyHours) || 2.0 });
      if (res.data?.workload_warning) setWarning(res.data.workload_warning);
      await loadPlanner(periodView);
    } finally {
      setLoading(false);
    }
  };

  const handleAddGoal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!goalTitle.trim()) return;
    await api.post('/study-plans/goals', {
      title: goalTitle.trim(),
      subject: goalSubject.trim() || 'General Studies',
      target_date: targetDate || null,
      daily_hours: Number(dailyHours) || 2.0,
    });
    setGoalTitle('');
    setGoalSubject('');
    await loadPlanner(periodView);
  };

  const handleSyncReminders = async () => {
    const res = await api.post('/study-plans/reminders/sync');
    if (res.data?.permission_granted === false) {
      setReminderNotice(res.data.message);
    } else {
      setReminderNotice(`Synced ${res.data?.created || 0} study reminder(s) for today.`);
    }
  };

  // Group items by scheduled_date for Calendar view
  const grouped = items.reduce<Record<string, ScheduleItem[]>>((acc, it) => {
    acc[it.scheduled_date] = acc[it.scheduled_date] || [];
    acc[it.scheduled_date].push(it);
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      {/* Study Goals + AI Generator */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-indigo-400" />
              AI Study Schedule Generator
            </h2>
            <div className="flex bg-zinc-950 border border-zinc-800 rounded-lg p-0.5 text-xs">
              {(['daily', 'weekly', 'monthly'] as const).map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setPeriodView(p)}
                  className={`px-2.5 py-1 rounded-md capitalize ${
                    periodView === p ? 'bg-indigo-600 text-white' : 'text-zinc-400 hover:text-white'
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <div>
              <label className="block text-zinc-400 mb-1">Daily Study Hours</label>
              <input
                type="number"
                step="0.5"
                min="0.5"
                max="16"
                value={dailyHours}
                onChange={(e) => setDailyHours(Number(e.target.value))}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="block text-zinc-400 mb-1">Target / Exam Date</label>
              <input
                type="date"
                value={targetDate}
                onChange={(e) => setTargetDate(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="block text-zinc-400 mb-1">Subjects (comma-sep)</label>
              <input
                type="text"
                value={subjectsText}
                onChange={(e) => setSubjectsText(e.target.value)}
                placeholder="Math, Physics, English"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-white"
              />
            </div>
          </div>

          {warning && (
            <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs text-amber-200 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0" />
              <span>{warning}</span>
            </div>
          )}

          {reminderNotice && (
            <div className="p-2.5 rounded-xl bg-indigo-500/10 border border-indigo-500/30 text-xs text-indigo-200">
              {reminderNotice}
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handleGenerate}
              disabled={loading}
              className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium flex items-center gap-1.5"
            >
              {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
              Generate {periodView} Plan
            </button>
            <button
              type="button"
              onClick={handleRecalculate}
              disabled={loading}
              className="px-3.5 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs font-medium flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Recalculate Missed
            </button>
            <button
              type="button"
              onClick={handleSyncReminders}
              className="px-3.5 py-2 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs font-medium flex items-center gap-1.5"
            >
              <Bell className="w-3.5 h-3.5" /> Sync Reminders
            </button>
          </div>
        </div>

        {/* Study Goals */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5 space-y-4">
          <h2 className="text-base font-semibold text-white flex items-center gap-2">
            <Target className="w-4 h-4 text-emerald-400" />
            Learning Goals
          </h2>
          <form onSubmit={handleAddGoal} className="flex flex-wrap gap-2 text-xs">
            <input
              type="text"
              value={goalTitle}
              onChange={(e) => setGoalTitle(e.target.value)}
              placeholder="Goal (e.g. Master Quadratic Equations)"
              className="flex-1 min-w-[160px] bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-white"
            />
            <input
              type="text"
              value={goalSubject}
              onChange={(e) => setGoalSubject(e.target.value)}
              placeholder="Subject"
              className="w-36 bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-white"
            />
            <button
              type="submit"
              className="px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-medium flex items-center gap-1"
            >
              <Plus className="w-3.5 h-3.5" /> Add Goal
            </button>
          </form>

          <div className="space-y-2 max-h-36 overflow-y-auto">
            {goals.length === 0 ? (
              <p className="text-xs text-zinc-500">No study goals added yet.</p>
            ) : (
              goals.map((g) => (
                <div key={g.id} className="flex items-center justify-between px-3 py-2 rounded-xl bg-zinc-950/70 border border-zinc-800 text-xs">
                  <div>
                    <span className="font-medium text-white">{g.title}</span>
                    <span className="ml-2 text-zinc-400">({g.subject})</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300">{g.status}</span>
                    <button
                      type="button"
                      onClick={() => handleDeleteGoal(g.id)}
                      title="Delete goal"
                      className="text-zinc-500 hover:text-rose-400"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Live DB Schedule Progress */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-3.5">
            <div className="text-[11px] text-zinc-400">Today&apos;s Study Plan</div>
            <div className="text-lg font-bold text-white mt-0.5">{stats.today_completed} / {stats.today_total}</div>
          </div>
          <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-3.5">
            <div className="text-[11px] text-zinc-400">Daily Completion</div>
            <div className="text-lg font-bold text-[#FF6B5E] mt-0.5">{stats.today_completion_percent}%</div>
          </div>
          <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-3.5">
            <div className="text-[11px] text-zinc-400">Completed Study Time</div>
            <div className="text-lg font-bold text-white mt-0.5">{Math.round(stats.total_study_minutes / 60 * 10) / 10} hrs</div>
          </div>
          <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-3.5">
            <div className="text-[11px] text-zinc-400">Overall Plan Progress</div>
            <div className="text-lg font-bold text-[#FF6B5E] mt-0.5">{stats.overall_completion_percent}%</div>
          </div>
        </div>
      )}

      {/* Calendar Schedule View */}
      <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-semibold text-white flex items-center gap-2 capitalize">
            <Calendar className="w-4 h-4 text-indigo-400" />
            {periodView} Calendar &amp; Sessions (Drag &amp; drop to reschedule)
          </h3>
          <span className="text-xs text-zinc-400">{items.length} scheduled sessions</span>
        </div>

        {Object.keys(grouped).length === 0 ? (
          <div className="text-center py-8 text-xs text-zinc-500">
            Click <strong>Generate {periodView} Plan</strong> above to create a personalized schedule.
          </div>
        ) : (
          <div className="space-y-4">
            {Object.entries(grouped).map(([dateKey, dayItems]) => (
              <div
                key={dateKey}
                onDragOver={(e) => e.preventDefault()}
                onDrop={() => handleDropOnDate(dateKey)}
                className="border border-zinc-800 rounded-xl overflow-hidden"
              >
                <div className="px-4 py-2 bg-zinc-950/80 border-b border-zinc-800 text-xs font-semibold text-indigo-300 flex items-center justify-between">
                  <span>{dateKey}</span>
                  <span className="text-[10px] text-zinc-500">{dayItems.length} session(s)</span>
                </div>
                <div className="divide-y divide-zinc-800">
                  {dayItems.map((it) => (
                    <div
                      key={it.id}
                      draggable
                      onDragStart={() => setDraggedItemId(it.id)}
                      className="p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs cursor-grab active:cursor-grabbing"
                    >
                      <div className="space-y-1 flex items-start gap-2">
                        <GripVertical className="w-3.5 h-3.5 text-zinc-500 mt-0.5 shrink-0" />
                        <div className="space-y-1">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="font-semibold text-white">{it.topic}</span>
                          <span className="px-2 py-0.5 rounded bg-zinc-800 text-zinc-300">{it.subject}</span>
                          {it.is_revision && (
                            <span className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-300">Revision</span>
                          )}
                          <span className="text-zinc-400 flex items-center gap-1">
                            <Clock className="w-3 h-3" /> {it.duration_minutes}m + {it.break_minutes}m break
                          </span>
                        </div>
                        <p className="text-zinc-400">{it.learning_objectives}</p>
                        <div className="flex items-center gap-3 text-[11px]">
                          <Link href="/dashboard/chat" className="text-indigo-400 hover:underline">
                            Open in AI Tutor →
                          </Link>
                          <Link href="/dashboard/questions" className="text-emerald-400 hover:underline">
                            Practice Questions →
                          </Link>
                        </div>
                        </div>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => handleStatusChange(it.id, 'Completed')}
                          className={`px-2.5 py-1 rounded-lg flex items-center gap-1 ${
                            it.status === 'Completed'
                              ? 'bg-emerald-600 text-white'
                              : 'bg-zinc-800 text-zinc-300 hover:bg-emerald-600/30'
                          }`}
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" /> Done
                        </button>
                        <button
                          type="button"
                          onClick={() => handleStatusChange(it.id, 'Missed')}
                          className={`px-2.5 py-1 rounded-lg flex items-center gap-1 ${
                            it.status === 'Missed'
                              ? 'bg-rose-600 text-white'
                              : 'bg-zinc-800 text-zinc-300 hover:bg-rose-600/30'
                          }`}
                        >
                          <XCircle className="w-3.5 h-3.5" /> Missed
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
