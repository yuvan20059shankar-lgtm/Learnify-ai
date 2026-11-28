'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import api, { getApiErrorMessage } from '@/lib/api';
import {
  TrendingUp, Sparkles, Clock, Award, Flame, BookOpen, CheckCircle2,
  AlertCircle, Loader2, RefreshCw, Target, Brain, FileText, Calculator, MessageSquare
} from 'lucide-react';
import {
  ResponsiveContainer, BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid
} from 'recharts';

interface TopicMasteryItem {
  topic_name: string;
  subject_name: string;
  attempts: number;
  quiz_accuracy: number;
  completion_percentage: number;
  mastery_level: 'Beginner' | 'Developing' | 'Intermediate' | 'Advanced' | 'Mastered';
  last_studied_at: string | null;
  revision_status: string;
}

interface SubjectProgressItem {
  id: string;
  name: string;
  code: string;
  completion_percentage: number;
  total_tasks: number;
  completed_tasks: number;
  study_hours: number;
  quiz_count: number;
  avg_quiz_accuracy: number | null;
}

interface SmartProgressPayload {
  filters: { days: number; subject: string };
  overview: {
    overall_progress_percent: number;
    has_progress_data: boolean;
    total_topics_studied: number;
    topics_completed: number;
    topics_remaining: number;
    total_study_hours: number;
    weekly_study_hours: number;
    monthly_study_hours: number;
    quiz_attempts: number;
    completed_quizzes: number;
    average_quiz_score: number | null;
    study_streak_days: number;
    active_days_in_range: number;
    consistency_percent: number;
    completed_tasks: number;
    total_tasks: number;
  };
  feature_activity: {
    ai_tutor_sessions: number;
    notes_created: number;
    documents_indexed: number;
    questions_generated: number;
    quizzes_completed: number;
    problems_solved: number;
    study_tasks_completed: number;
  };
  topic_mastery: TopicMasteryItem[];
  subject_progress: SubjectProgressItem[];
  study_trend: { date: string; label: string; hours: number }[];
  quiz_trend: { date: string; title: string; subject: string; accuracy: number; score: number; total_marks: number }[];
  strong_topics: TopicMasteryItem[];
  weak_topics: TopicMasteryItem[];
  available_subjects: string[];
}

interface AIProgressInsights {
  summary: string;
  improving_areas: string[];
  revision_priorities: string[];
  next_goals: string[];
  consistency_note: string;
}

export default function SmartProgressTrackerPage() {
  const [days, setDays] = useState<number>(30);
  const [subject, setSubject] = useState<string>('All');
  const [data, setData] = useState<SmartProgressPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [insights, setInsights] = useState<AIProgressInsights | null>(null);
  const [loadingInsights, setLoadingInsights] = useState(false);
  const [insightsError, setInsightsError] = useState<string | null>(null);

  const fetchProgress = async () => {
    try {
      setLoading(true);
      setErrorMsg(null);
      const res = await api.get('/analytics/smart-progress', {
        params: {
          days,
          subject: subject !== 'All' ? subject : undefined,
        },
      });
      setData(res.data);
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'Failed to load Smart Progress Tracker data.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProgress();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [days, subject]);

  const handleGenerateInsights = async () => {
    setLoadingInsights(true);
    setInsightsError(null);
    try {
      const res = await api.post('/analytics/smart-progress/insights', {
        days,
        subject: subject !== 'All' ? subject : null,
      });
      setInsights(res.data?.insights || null);
    } catch (err) {
      setInsightsError(getApiErrorMessage(err, 'Unable to generate AI progress insights.'));
    } finally {
      setLoadingInsights(false);
    }
  };

  if (loading && !data) {
    return (
      <div className="flex flex-col items-center justify-center h-[60vh] gap-3" style={{ color: 'var(--muted)' }}>
        <Loader2 className="h-8 w-8 animate-spin" style={{ color: 'var(--accent)' }} />
        <span className="text-sm font-medium">Loading your Smart Progress Tracker...</span>
      </div>
    );
  }

  const ov = data?.overview;
  const fa = data?.feature_activity;

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-14" style={{ color: 'var(--foreground)' }}>
      {/* Header & Filters */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2.5">
            <TrendingUp className="w-6 h-6" style={{ color: 'var(--accent)' }} />
            Smart Progress Tracker
          </h1>
          <p className="text-sm mt-1" style={{ color: 'var(--muted)' }}>
            Real-time topic mastery, study consistency, assessment trends, and AI insights across all Learnify tools.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <div
            className="flex rounded-xl border p-1"
            style={{ background: 'var(--surface)', borderColor: 'var(--border)' }}
          >
            {[7, 30, 90].map((d) => (
              <button
                key={d}
                type="button"
                onClick={() => setDays(d)}
                className="px-3 py-1 rounded-lg font-semibold transition-colors"
                style={{
                  background: days === d ? 'var(--accent)' : 'transparent',
                  color: days === d ? '#FFFFFF' : 'var(--muted)',
                }}
              >
                {d}D
              </button>
            ))}
          </div>

          <select
            aria-label="Filter by subject"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            className="rounded-xl border px-3 py-2 font-medium focus:outline-none focus:border-[#FF6B5E]"
            style={{
              background: 'var(--surface)',
              borderColor: 'var(--border)',
              color: 'var(--foreground)',
            }}
          >
            <option value="All">All Subjects</option>
            {(data?.available_subjects || []).map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={fetchProgress}
            disabled={loading}
            className="px-3.5 py-2 rounded-xl border font-semibold inline-flex items-center gap-1.5"
            style={{ background: 'var(--surface)', borderColor: 'var(--border)' }}
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} style={{ color: 'var(--accent)' }} />
            Refresh
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3.5 rounded-xl bg-red-500/10 border border-red-500/30 text-xs text-red-500 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Top KPI Cards */}
      {ov && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          <div
            className="rounded-2xl border p-4 space-y-1.5"
            style={{ background: 'var(--surface)', borderColor: 'var(--border)', boxShadow: 'var(--card-shadow)' }}
          >
            <div className="flex items-center justify-between text-xs" style={{ color: 'var(--muted)' }}>
              <span>Overall Progress</span>
              <Target className="w-4 h-4" style={{ color: 'var(--accent)' }} />
            </div>
            <div className="text-2xl font-extrabold" style={{ color: 'var(--accent)' }}>
              {ov.has_progress_data ? `${ov.overall_progress_percent}%` : 'No data yet'}
            </div>
            <div className="text-[11px]" style={{ color: 'var(--muted)' }}>
              {ov.completed_tasks}/{ov.total_tasks} study tasks completed
            </div>
          </div>

          <div
            className="rounded-2xl border p-4 space-y-1.5"
            style={{ background: 'var(--surface)', borderColor: 'var(--border)', boxShadow: 'var(--card-shadow)' }}
          >
            <div className="flex items-center justify-between text-xs" style={{ color: 'var(--muted)' }}>
              <span>Topics Mastery</span>
              <Brain className="w-4 h-4" style={{ color: 'var(--accent)' }} />
            </div>
            <div className="text-2xl font-extrabold">{ov.total_topics_studied}</div>
            <div className="text-[11px]" style={{ color: 'var(--muted)' }}>
              {ov.topics_completed} completed • {ov.topics_remaining} remaining
            </div>
          </div>

          <div
            className="rounded-2xl border p-4 space-y-1.5"
            style={{ background: 'var(--surface)', borderColor: 'var(--border)', boxShadow: 'var(--card-shadow)' }}
          >
            <div className="flex items-center justify-between text-xs" style={{ color: 'var(--muted)' }}>
              <span>Study Hours</span>
              <Clock className="w-4 h-4" style={{ color: 'var(--accent)' }} />
            </div>
            <div className="text-2xl font-extrabold">{ov.total_study_hours}h</div>
            <div className="text-[11px]" style={{ color: 'var(--muted)' }}>
              {ov.weekly_study_hours}h this week • {ov.monthly_study_hours}h (30d)
            </div>
          </div>

          <div
            className="rounded-2xl border p-4 space-y-1.5"
            style={{ background: 'var(--surface)', borderColor: 'var(--border)', boxShadow: 'var(--card-shadow)' }}
          >
            <div className="flex items-center justify-between text-xs" style={{ color: 'var(--muted)' }}>
              <span>Quiz Performance</span>
              <Award className="w-4 h-4" style={{ color: 'var(--accent)' }} />
            </div>
            <div className="text-2xl font-extrabold">
              {ov.average_quiz_score !== null ? `${ov.average_quiz_score}%` : 'No quizzes'}
            </div>
            <div className="text-[11px]" style={{ color: 'var(--muted)' }}>
              {ov.completed_quizzes} submitted ({ov.quiz_attempts} total)
            </div>
          </div>

          <div
            className="rounded-2xl border p-4 space-y-1.5"
            style={{ background: 'var(--surface)', borderColor: 'var(--border)', boxShadow: 'var(--card-shadow)' }}
          >
            <div className="flex items-center justify-between text-xs" style={{ color: 'var(--muted)' }}>
              <span>Consistency &amp; Streak</span>
              <Flame className="w-4 h-4" style={{ color: 'var(--accent)' }} />
            </div>
            <div className="text-2xl font-extrabold">{ov.study_streak_days}d streak</div>
            <div className="text-[11px]" style={{ color: 'var(--muted)' }}>
              {ov.consistency_percent}% ({ov.active_days_in_range} active days)
            </div>
          </div>
        </div>
      )}

      {/* Charts Row: Study Time Trend & Quiz Performance Trend */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div
          className="rounded-2xl border p-5 space-y-4"
          style={{ background: 'var(--surface)', borderColor: 'var(--border)', boxShadow: 'var(--card-shadow)' }}
        >
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold">Daily Study Hours Trend</h2>
              <p className="text-xs" style={{ color: 'var(--muted)' }}>
                Logged study sessions over the last {Math.min(days, 14)} days
              </p>
            </div>
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.study_trend || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis dataKey="label" stroke="var(--muted)" fontSize={11} />
                <YAxis stroke="var(--muted)" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'var(--surface)',
                    borderColor: 'var(--border)',
                    borderRadius: '12px',
                    color: 'var(--foreground)',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="hours" name="Hours" fill="#FF6B5E" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div
          className="rounded-2xl border p-5 space-y-4"
          style={{ background: 'var(--surface)', borderColor: 'var(--border)', boxShadow: 'var(--card-shadow)' }}
        >
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold">Quiz Accuracy Trend</h2>
              <p className="text-xs" style={{ color: 'var(--muted)' }}>
                Accuracy progression across submitted quizzes
              </p>
            </div>
          </div>
          {!data?.quiz_trend || data.quiz_trend.length === 0 ? (
            <div className="h-56 flex flex-col items-center justify-center text-center text-xs space-y-2" style={{ color: 'var(--muted)' }}>
              <p>No submitted quizzes in this period yet.</p>
              <Link href="/dashboard/questions" className="font-semibold underline" style={{ color: 'var(--accent)' }}>
                Take a Quiz in AI Question Generator →
              </Link>
            </div>
          ) : (
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.quiz_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis dataKey="date" stroke="var(--muted)" fontSize={11} />
                  <YAxis stroke="var(--muted)" fontSize={11} domain={[0, 100]} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--surface)',
                      borderColor: 'var(--border)',
                      borderRadius: '12px',
                      color: 'var(--foreground)',
                      fontSize: '12px',
                    }}
                  />
                  <Line type="monotone" dataKey="accuracy" name="Accuracy %" stroke="#FF6B5E" strokeWidth={2.5} dot={{ r: 4, fill: '#FF6B5E' }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* AI-Powered Progress Insights */}
      <div
        className="rounded-2xl border p-5 space-y-4"
        style={{ background: 'var(--surface)', borderColor: 'var(--border)', boxShadow: 'var(--card-shadow)' }}
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold flex items-center gap-2">
              <Sparkles className="w-4 h-4" style={{ color: 'var(--accent)' }} />
              AI-Powered Progress Insights
            </h2>
            <p className="text-xs" style={{ color: 'var(--muted)' }}>
              Personalized coaching generated strictly from your recorded quizzes, study hours, and topic mastery.
            </p>
          </div>
          <button
            type="button"
            onClick={handleGenerateInsights}
            disabled={loadingInsights}
            className="px-4 py-2 rounded-xl text-white text-xs font-semibold inline-flex items-center gap-2 disabled:opacity-50"
            style={{ background: 'var(--accent)' }}
          >
            {loadingInsights ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
            {loadingInsights ? 'Analyzing Records...' : 'Generate AI Insights'}
          </button>
        </div>

        {insightsError && (
          <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-xs text-red-500">
            {insightsError}
          </div>
        )}

        {insights ? (
          <div className="space-y-3 text-xs">
            <p className="p-3.5 rounded-xl border leading-relaxed" style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}>
              {insights.summary}
            </p>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div className="p-3.5 rounded-xl border space-y-1.5" style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}>
                <div className="font-semibold text-emerald-500">Improving Areas</div>
                {(insights.improving_areas || []).length === 0 ? (
                  <p style={{ color: 'var(--muted)' }}>Keep practicing to unlock trends.</p>
                ) : (
                  <ul className="list-disc pl-4 space-y-1">
                    {insights.improving_areas.map((item, i) => <li key={i}>{item}</li>)}
                  </ul>
                )}
              </div>
              <div className="p-3.5 rounded-xl border space-y-1.5" style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}>
                <div className="font-semibold text-amber-500">Topics Requiring Revision</div>
                {(insights.revision_priorities || []).length === 0 ? (
                  <p style={{ color: 'var(--muted)' }}>No urgent revision flags.</p>
                ) : (
                  <ul className="list-disc pl-4 space-y-1">
                    {insights.revision_priorities.map((item, i) => <li key={i}>{item}</li>)}
                  </ul>
                )}
              </div>
              <div className="p-3.5 rounded-xl border space-y-1.5" style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}>
                <div className="font-semibold" style={{ color: 'var(--accent)' }}>Suggested Next Goals</div>
                {(insights.next_goals || []).length === 0 ? (
                  <p style={{ color: 'var(--muted)' }}>Set a study goal in the Study Planner.</p>
                ) : (
                  <ul className="list-disc pl-4 space-y-1">
                    {insights.next_goals.map((item, i) => <li key={i}>{item}</li>)}
                  </ul>
                )}
              </div>
            </div>
            {insights.consistency_note && (
              <div className="text-xs" style={{ color: 'var(--muted)' }}>
                <strong>Consistency:</strong> {insights.consistency_note}
              </div>
            )}
          </div>
        ) : (
          <p className="text-xs" style={{ color: 'var(--muted)' }}>
            Click <strong>Generate AI Insights</strong> to receive personalized analysis of your real performance data.
          </p>
        )}
      </div>

      {/* Subject-Wise Progress */}
      <div className="space-y-3">
        <h2 className="text-base font-bold flex items-center gap-2">
          <BookOpen className="w-4 h-4" style={{ color: 'var(--accent)' }} />
          Subject-Wise Progress
        </h2>
        {!data?.subject_progress || data.subject_progress.length === 0 ? (
          <div
            className="rounded-2xl border p-6 text-xs text-center"
            style={{ background: 'var(--surface)', borderColor: 'var(--border)', color: 'var(--muted)' }}
          >
            No enrolled subjects found yet. Add subjects in <Link href="/dashboard/subjects" className="underline font-semibold" style={{ color: 'var(--accent)' }}>Subjects</Link> or <Link href="/dashboard/tasks" className="underline font-semibold" style={{ color: 'var(--accent)' }}>Study Planner</Link>.
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {data.subject_progress.map((sub) => (
              <div
                key={sub.id}
                className="rounded-2xl border p-4 space-y-3"
                style={{ background: 'var(--surface)', borderColor: 'var(--border)', boxShadow: 'var(--card-shadow)' }}
              >
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <div className="text-sm font-bold">{sub.name}</div>
                    <div className="text-[11px]" style={{ color: 'var(--muted)' }}>{sub.code}</div>
                  </div>
                  <span className="text-sm font-extrabold" style={{ color: 'var(--accent)' }}>
                    {sub.completion_percentage}%
                  </span>
                </div>
                <div className="w-full h-2 rounded-full overflow-hidden" style={{ background: 'var(--surface-elevated)' }}>
                  <div
                    className="h-full rounded-full"
                    style={{ width: `${Math.min(100, sub.completion_percentage)}%`, background: 'var(--accent)' }}
                  />
                </div>
                <div className="flex flex-wrap justify-between text-[11px]" style={{ color: 'var(--muted)' }}>
                  <span>Tasks: {sub.completed_tasks}/{sub.total_tasks}</span>
                  <span>Study: {sub.study_hours}h</span>
                  <span>Quiz Avg: {sub.avg_quiz_accuracy !== null ? `${sub.avg_quiz_accuracy}%` : 'N/A'}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Topic Mastery Table */}
      <div
        className="rounded-2xl border overflow-hidden"
        style={{ background: 'var(--surface)', borderColor: 'var(--border)', boxShadow: 'var(--card-shadow)' }}
      >
        <div className="px-5 py-4 border-b flex flex-wrap items-center justify-between gap-2" style={{ borderColor: 'var(--border)' }}>
          <div>
            <h2 className="text-base font-bold">Topic Mastery Tracking</h2>
            <p className="text-xs" style={{ color: 'var(--muted)' }}>
              Calculated from actual quiz attempts and accuracy (never marked Mastered just for opening a topic).
            </p>
          </div>
        </div>

        {!data?.topic_mastery || data.topic_mastery.length === 0 ? (
          <div className="p-8 text-center text-xs" style={{ color: 'var(--muted)' }}>
            No topic assessments recorded yet. Complete a quiz in{' '}
            <Link href="/dashboard/questions" className="underline font-semibold" style={{ color: 'var(--accent)' }}>
              AI Question Generator
            </Link>{' '}
            to populate topic mastery.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead style={{ background: 'var(--surface-elevated)', color: 'var(--muted)' }}>
                <tr>
                  <th className="px-4 py-3 font-semibold">Topic</th>
                  <th className="px-4 py-3 font-semibold">Subject</th>
                  <th className="px-4 py-3 font-semibold">Completion</th>
                  <th className="px-4 py-3 font-semibold">Mastery Level</th>
                  <th className="px-4 py-3 font-semibold">Quiz Accuracy</th>
                  <th className="px-4 py-3 font-semibold">Last Studied</th>
                  <th className="px-4 py-3 font-semibold">Revision Status</th>
                </tr>
              </thead>
              <tbody className="divide-y" style={{ borderColor: 'var(--border)' }}>
                {data.topic_mastery.map((t) => (
                  <tr key={`${t.subject_name}-${t.topic_name}`}>
                    <td className="px-4 py-3 font-semibold">{t.topic_name}</td>
                    <td className="px-4 py-3" style={{ color: 'var(--muted)' }}>{t.subject_name}</td>
                    <td className="px-4 py-3">{t.completion_percentage}%</td>
                    <td className="px-4 py-3">
                      <span
                        className="px-2.5 py-0.5 rounded-full font-semibold"
                        style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
                      >
                        {t.mastery_level}
                      </span>
                    </td>
                    <td className="px-4 py-3">{t.quiz_accuracy}% ({t.attempts} tries)</td>
                    <td className="px-4 py-3" style={{ color: 'var(--muted)' }}>
                      {t.last_studied_at ? new Date(t.last_studied_at).toLocaleDateString() : '—'}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={
                          t.revision_status === 'Needs Revision'
                            ? 'text-amber-500 font-semibold'
                            : t.revision_status === 'On Track'
                            ? 'text-emerald-500 font-semibold'
                            : 'font-semibold'
                        }
                      >
                        {t.revision_status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Cross-Feature Activity Integration */}
      {fa && (
        <div
          className="rounded-2xl border p-5 space-y-3"
          style={{ background: 'var(--surface)', borderColor: 'var(--border)', boxShadow: 'var(--card-shadow)' }}
        >
          <h2 className="text-sm font-bold">Integrated Platform Activity</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3 text-xs">
            {[
              { label: 'AI Tutor Chats', value: fa.ai_tutor_sessions, icon: MessageSquare, href: '/dashboard/chat' },
              { label: 'Planner Tasks', value: fa.study_tasks_completed, icon: CheckCircle2, href: '/dashboard/tasks' },
              { label: 'Notes Created', value: fa.notes_created, icon: FileText, href: '/dashboard/notes' },
              { label: 'PDFs Indexed', value: fa.documents_indexed, icon: BookOpen, href: '/dashboard/documents' },
              { label: 'Questions Gen', value: fa.questions_generated, icon: Target, href: '/dashboard/questions' },
              { label: 'Quizzes Done', value: fa.quizzes_completed, icon: Award, href: '/dashboard/questions' },
              { label: 'Problems Solved', value: fa.problems_solved, icon: Calculator, href: '/dashboard/problem-solver' },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <Link
                  key={item.label}
                  href={item.href}
                  className="p-3 rounded-xl border hover:border-[#FF6B5E] transition-colors space-y-1"
                  style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                >
                  <Icon className="w-4 h-4" style={{ color: 'var(--accent)' }} />
                  <div className="text-lg font-bold">{item.value}</div>
                  <div className="text-[11px]" style={{ color: 'var(--muted)' }}>{item.label}</div>
                </Link>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
