'use client';

import React, { useEffect, useMemo, useState } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api, { getApiErrorMessage } from '@/lib/api';
import Link from 'next/link';
import {
  Sparkles, CheckCircle2, Clock, RefreshCw, Loader2, Bookmark, X,
  ThumbsUp, ThumbsDown, ExternalLink, ShieldCheck, AlertTriangle, ArrowRight
} from 'lucide-react';

interface RecommendationItem {
  id: string;
  title: string;
  subject_name?: string;
  topic: string;
  category: string;
  resource_type: string;
  resource_url?: string | null;
  resource_provider?: string | null;
  is_verified_resource?: boolean;
  strategy_used: string;
  reason: string;
  difficulty_level: string;
  estimated_minutes: number;
  priority: string;
  ml_rank_score: number;
  action_route?: string | null;
  is_saved: boolean;
  is_dismissed: boolean;
  is_completed: boolean;
}

const CATEGORY_TABS = [
  { id: 'all', label: 'All' },
  { id: 'continue_learning', label: 'Continue Learning' },
  { id: 'weak_areas', label: 'Improve Weak Areas' },
  { id: 'revision', label: 'Revision' },
  { id: 'practice', label: 'Practice' },
  { id: 'resources', label: 'Learning Resources' },
  { id: 'goals', label: 'Learning Goals' },
  { id: 'saved', label: 'Saved' },
];

const CATEGORY_LABELS: Record<string, string> = {
  continue_learning: 'Continue Learning',
  weak_areas: 'Improve Weak Areas',
  revision: 'Revision',
  practice: 'Practice',
  resources: 'Learning Resource',
  goals: 'Learning Goal',
};

export default function RecommendationsPage() {
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [activeCategory, setActiveCategory] = useState('all');
  const [subjectFilter, setSubjectFilter] = useState('All');
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [feedbackSent, setFeedbackSent] = useState<Record<string, 'up' | 'down'>>({});

  const loadRecs = async () => {
    try {
      setLoading(true);
      setErrorMsg(null);
      const res = await api.get('/recommendations');
      setRecs(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'Failed to load recommendations.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRecs();
  }, []);

  const handleGenerate = async () => {
    setGenerating(true);
    setErrorMsg(null);
    try {
      const res = await api.post('/recommendations/generate');
      setRecs(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'Failed to refresh recommendations.'));
    } finally {
      setGenerating(false);
    }
  };

  const handleComplete = async (id: string) => {
    const res = await api.post(`/recommendations/${id}/complete`);
    setRecs((prev) => prev.map((r) => (r.id === id ? res.data : r)));
  };

  const handleSave = async (id: string) => {
    const res = await api.post(`/recommendations/${id}/save`);
    setRecs((prev) => prev.map((r) => (r.id === id ? res.data : r)));
  };

  const handleDismiss = async (id: string) => {
    await api.post(`/recommendations/${id}/dismiss`);
    setRecs((prev) => prev.filter((r) => r.id !== id));
  };

  const handleFeedback = async (id: string, helpful: boolean) => {
    await api.post(`/recommendations/${id}/feedback`, {
      rating: helpful ? 5 : 1,
      helpful,
    });
    setFeedbackSent((prev) => ({ ...prev, [id]: helpful ? 'up' : 'down' }));
  };

  const availableSubjects = useMemo(
    () => ['All', ...Array.from(new Set(recs.map((r) => r.subject_name).filter(Boolean) as string[]))],
    [recs]
  );

  const filteredRecs = useMemo(() => {
    return recs.filter((r) => {
      if (activeCategory === 'saved' && !r.is_saved) return false;
      if (activeCategory !== 'all' && activeCategory !== 'saved' && r.category !== activeCategory) return false;
      if (subjectFilter !== 'All' && r.subject_name !== subjectFilter) return false;
      return true;
    });
  }, [recs, activeCategory, subjectFilter]);

  const completedCount = recs.filter((r) => r.is_completed).length;
  const savedCount = recs.filter((r) => r.is_saved).length;

  return (
    <DashboardLayout>
      <div className="space-y-6 max-w-7xl mx-auto pb-16" style={{ color: 'var(--foreground)' }}>
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold flex items-center gap-2.5">
              <Sparkles className="h-6 w-6" style={{ color: 'var(--accent)' }} />
              AI Learning Recommendations
            </h1>
            <p className="text-sm mt-1" style={{ color: 'var(--muted)' }}>
              Personalized next steps, weak-area practice, revision priorities, and verified resources tailored to your progress.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 text-xs">
            <select
              aria-label="Filter by subject"
              value={subjectFilter}
              onChange={(e) => setSubjectFilter(e.target.value)}
              className="rounded-xl border px-3 py-2 font-medium focus:outline-none focus:border-[#FF6B5E]"
              style={{
                background: 'var(--surface)',
                borderColor: 'var(--border)',
                color: 'var(--foreground)',
              }}
            >
              {availableSubjects.map((s) => (
                <option key={s} value={s}>
                  {s === 'All' ? 'All Subjects' : s}
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={handleGenerate}
              disabled={generating}
              className="text-white font-semibold px-4 py-2 rounded-xl flex items-center gap-2 shrink-0 disabled:opacity-50"
              style={{ background: 'var(--accent)' }}
            >
              <RefreshCw className={`h-4 w-4 ${generating ? 'animate-spin' : ''}`} />
              {generating ? 'Refreshing...' : 'Refresh Recommendations'}
            </button>
          </div>
        </div>

        {/* Summary Strip */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          {[
            { label: 'Active Recommendations', value: recs.filter((r) => !r.is_completed).length },
            { label: 'Saved for Later', value: savedCount },
            { label: 'Completed (+15 XP each)', value: completedCount },
          ].map((stat) => (
            <div
              key={stat.label}
              className="rounded-2xl border p-4 flex items-center justify-between"
              style={{
                background: 'var(--surface)',
                borderColor: 'var(--border)',
                boxShadow: 'var(--card-shadow)',
              }}
            >
              <span style={{ color: 'var(--muted)' }}>{stat.label}</span>
              <span className="text-lg font-extrabold" style={{ color: 'var(--accent)' }}>
                {stat.value}
              </span>
            </div>
          ))}
        </div>

        {/* Category Filter Tabs */}
        <div className="flex flex-wrap gap-1.5 text-xs">
          {CATEGORY_TABS.map((t) => {
            const active = activeCategory === t.id;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setActiveCategory(t.id)}
                className="px-3.5 py-1.5 rounded-full border font-semibold transition-colors"
                style={{
                  background: active ? 'var(--accent)' : 'var(--surface)',
                  borderColor: active ? 'var(--accent)' : 'var(--border)',
                  color: active ? '#FFFFFF' : 'var(--muted)',
                }}
              >
                {t.label}
              </button>
            );
          })}
        </div>

        {errorMsg && (
          <div className="p-3.5 rounded-xl bg-red-500/10 border border-red-500/30 text-xs text-red-500 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Recommendation Cards */}
        {loading ? (
          <div className="flex justify-center py-20">
            <Loader2 className="h-8 w-8 animate-spin" style={{ color: 'var(--accent)' }} />
          </div>
        ) : filteredRecs.length === 0 ? (
          <div
            className="rounded-2xl border p-10 text-center text-sm space-y-3"
            style={{ background: 'var(--surface)', borderColor: 'var(--border)', color: 'var(--muted)' }}
          >
            <p>No recommendations match this filter yet.</p>
            <button
              type="button"
              onClick={handleGenerate}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-white"
              style={{ background: 'var(--accent)' }}
            >
              Generate Personalized Recommendations
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {filteredRecs.map((r) => (
              <div
                key={r.id}
                className={`rounded-2xl border p-5 space-y-3.5 transition-opacity ${r.is_completed ? 'opacity-70' : ''}`}
                style={{
                  background: 'var(--surface)',
                  borderColor: r.is_completed ? '#10B981' : 'var(--border)',
                  boxShadow: 'var(--card-shadow)',
                }}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                      <span
                        className="px-2.5 py-0.5 rounded-full font-semibold"
                        style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
                      >
                        {CATEGORY_LABELS[r.category] || r.resource_type}
                      </span>
                      {r.subject_name && (
                        <span
                          className="px-2 py-0.5 rounded-full border font-medium"
                          style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                        >
                          {r.subject_name}
                        </span>
                      )}
                      <span style={{ color: 'var(--muted)' }}>{r.priority} Priority</span>
                    </div>
                    <h3 className="text-base font-bold">{r.title}</h3>
                  </div>

                  <button
                    type="button"
                    onClick={() => handleDismiss(r.id)}
                    title="Dismiss recommendation"
                    className="p-1 opacity-60 hover:text-red-500 shrink-0"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>

                <p className="text-xs leading-relaxed" style={{ color: 'var(--muted)' }}>
                  <strong style={{ color: 'var(--foreground)' }}>Why recommended:</strong> {r.reason}
                </p>

                {r.resource_url && (
                  <div
                    className="p-2.5 rounded-xl border flex flex-wrap items-center justify-between gap-2 text-xs"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                  >
                    <a
                      href={r.resource_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="font-semibold inline-flex items-center gap-1.5 hover:underline truncate"
                      style={{ color: 'var(--accent)' }}
                    >
                      <ExternalLink className="w-3.5 h-3.5 shrink-0" />
                      {r.resource_provider || 'Open External Resource'}
                    </a>
                    {r.is_verified_resource ? (
                      <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-500">
                        <ShieldCheck className="w-3.5 h-3.5" /> Verified Source
                      </span>
                    ) : (
                      <span className="text-[11px] text-amber-500 font-medium">Unverified external link</span>
                    )}
                  </div>
                )}

                <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t text-xs" style={{ borderColor: 'var(--border)' }}>
                  <div className="flex items-center gap-3" style={{ color: 'var(--muted)' }}>
                    <span className="inline-flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5" /> {r.estimated_minutes}m
                    </span>
                    <span>• {r.difficulty_level}</span>
                    <span className="text-[10px] font-mono">{r.strategy_used}</span>
                  </div>

                  <div className="flex flex-wrap items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => handleFeedback(r.id, true)}
                      title="Helpful"
                      className="p-1.5 rounded-lg border"
                      style={{
                        background: feedbackSent[r.id] === 'up' ? 'var(--accent-soft)' : 'var(--surface-elevated)',
                        borderColor: feedbackSent[r.id] === 'up' ? 'var(--accent)' : 'var(--border)',
                        color: feedbackSent[r.id] === 'up' ? 'var(--accent)' : 'var(--muted)',
                      }}
                    >
                      <ThumbsUp className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleFeedback(r.id, false)}
                      title="Not helpful"
                      className="p-1.5 rounded-lg border"
                      style={{
                        background: feedbackSent[r.id] === 'down' ? 'rgba(239,68,68,0.12)' : 'var(--surface-elevated)',
                        borderColor: feedbackSent[r.id] === 'down' ? '#EF4444' : 'var(--border)',
                        color: feedbackSent[r.id] === 'down' ? '#EF4444' : 'var(--muted)',
                      }}
                    >
                      <ThumbsDown className="w-3.5 h-3.5" />
                    </button>

                    <button
                      type="button"
                      onClick={() => handleSave(r.id)}
                      className="px-2.5 py-1.5 rounded-lg border font-medium inline-flex items-center gap-1"
                      style={
                        r.is_saved
                          ? { background: 'var(--accent-soft)', borderColor: 'var(--accent)', color: 'var(--accent)' }
                          : { background: 'var(--surface-elevated)', borderColor: 'var(--border)' }
                      }
                    >
                      <Bookmark className="w-3.5 h-3.5" />
                      {r.is_saved ? 'Saved' : 'Save'}
                    </button>

                    {r.action_route && (
                      <Link
                        href={r.action_route}
                        className="px-3 py-1.5 rounded-lg font-semibold text-white inline-flex items-center gap-1"
                        style={{ background: 'var(--accent)' }}
                      >
                        Start <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    )}

                    {!r.is_completed ? (
                      <button
                        type="button"
                        onClick={() => handleComplete(r.id)}
                        className="px-3 py-1.5 rounded-lg border font-semibold text-emerald-600 dark:text-emerald-400 border-emerald-500/40 bg-emerald-500/10"
                      >
                        Complete
                      </button>
                    ) : (
                      <span className="text-emerald-500 font-semibold inline-flex items-center gap-1 px-2">
                        <CheckCircle2 className="h-4 w-4" /> Done
                      </span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
