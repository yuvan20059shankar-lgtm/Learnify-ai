'use client';

import React, { useEffect, useState } from 'react';
import api, { getApiErrorMessage } from '@/lib/api';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Sliders, Save, Sparkles, Loader2, CheckCircle2, AlertCircle } from 'lucide-react';

const EDUCATION_LEVELS = [
  'Primary School',
  'Middle School',
  'High School',
  'Higher Secondary',
  'Diploma',
  'Undergraduate',
  'Postgraduate',
  'Competitive Examination Preparation',
  'Professional Certification',
  'Independent Learning',
];

const DIFFICULTIES = ['Very Easy', 'Beginner Level', 'Intermediate', 'Advanced Level', 'Expert'];
const STYLES = ['Adaptive', 'Step-by-Step', 'Practical Examples', 'Simple Explanation', 'Exam Preparation'];
const LANGUAGES = ['English', 'Hindi', 'Spanish', 'French', 'German'];

export default function PersonalizedLearningPage() {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<{ text: string; ok: boolean } | null>(null);

  const [educationCategory, setEducationCategory] = useState('High School');
  const [preferredLanguage, setPreferredLanguage] = useState('English');
  const [difficulty, setDifficulty] = useState('Intermediate');
  const [learningStyle, setLearningStyle] = useState('Adaptive');
  const [learningGoals, setLearningGoals] = useState('Concept Mastery, Exam Readiness');
  const [subjects, setSubjects] = useState<{ id: string; name: string; code: string }[]>([]);

  const [topicPrompt, setTopicPrompt] = useState('');
  const [testingAI, setTestingAI] = useState(false);
  const [aiPreview, setAiPreview] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const [profRes, prefRes, subRes] = await Promise.all([
          api.get('/students/profile'),
          api.get('/ai/preferences'),
          api.get('/subjects').catch(() => ({ data: [] })),
        ]);
        if (profRes.data) {
          setEducationCategory(profRes.data.education_category || 'High School');
          setPreferredLanguage(profRes.data.medium || 'English');
          const goals = profRes.data.learning_goals;
          if (Array.isArray(goals)) setLearningGoals(goals.join(', '));
        }
        if (prefRes.data) {
          setDifficulty(prefRes.data.explanation_difficulty || 'Intermediate');
          setLearningStyle(prefRes.data.learning_style || 'Adaptive');
          if (prefRes.data.preferred_language) setPreferredLanguage(prefRes.data.preferred_language);
        }
        setSubjects(Array.isArray(subRes.data) ? subRes.data : []);
      } catch (err) {
        setStatusMsg({ text: getApiErrorMessage(err, 'Failed to load learning preferences.'), ok: false });
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setStatusMsg(null);
    try {
      const goalsList = learningGoals
        .split(',')
        .map((g) => g.trim())
        .filter(Boolean);
      await Promise.all([
        api.put('/users/profile', {
          education_category: educationCategory,
          medium: preferredLanguage,
          preparation_level: difficulty,
          preferred_learning_style: learningStyle,
          learning_goals: goalsList,
        }),
        api.put('/ai/preferences', {
          explanation_difficulty: difficulty,
          preferred_language: preferredLanguage,
          learning_style: learningStyle,
        }),
      ]);
      setStatusMsg({ text: 'Personalized learning preferences saved!', ok: true });
    } catch (err) {
      setStatusMsg({ text: getApiErrorMessage(err, 'Failed to save preferences.'), ok: false });
    } finally {
      setSaving(false);
    }
  };

  const handlePreviewExplanation = async () => {
    if (!topicPrompt.trim()) return;
    setTestingAI(true);
    setAiPreview(null);
    try {
      const res = await api.post('/ai/chat', {
        message: `Explain "${topicPrompt.trim()}" tailored to ${educationCategory} level in ${preferredLanguage} using ${learningStyle} style.`,
        mode: difficulty,
        use_memory: true,
        response_mode: 'balanced',
      });
      setAiPreview(res.data?.content || '');
    } catch (err) {
      setStatusMsg({ text: getApiErrorMessage(err, 'Could not generate adaptive explanation.'), ok: false });
    } finally {
      setTestingAI(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto p-6 space-y-4 animate-pulse">
        <div className="h-10 w-64 rounded-xl bg-neutral-200 dark:bg-neutral-800" />
        <div className="h-64 rounded-2xl bg-neutral-200 dark:bg-neutral-800" />
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-12">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2.5 text-[var(--foreground)]">
          <Sliders className="w-6 h-6 text-[#FF6B5E]" />
          Personalized Learning Engine
        </h1>
        <p className="text-sm text-[var(--muted)] mt-1">
          Configure your education level, adaptive difficulty, preferred language, and learning goals across Learnify AI.
        </p>
      </div>

      {statusMsg && (
        <div
          className={`p-3 rounded-xl border text-xs flex items-center gap-2 ${
            statusMsg.ok
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-600 dark:text-emerald-300'
              : 'bg-rose-500/10 border-rose-500/30 text-rose-600 dark:text-rose-300'
          }`}
        >
          {statusMsg.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
          <span>{statusMsg.text}</span>
        </div>
      )}

      <form onSubmit={handleSave} className="glass-card rounded-2xl p-6 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-[var(--muted)] mb-1.5">Education Level</label>
            <select
              value={educationCategory}
              onChange={(e) => setEducationCategory(e.target.value)}
              className="w-full rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2.5 text-sm text-[var(--foreground)]"
            >
              {EDUCATION_LEVELS.map((lvl) => (
                <option key={lvl} value={lvl}>{lvl}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[var(--muted)] mb-1.5">Preferred Language</label>
            <select
              value={preferredLanguage}
              onChange={(e) => setPreferredLanguage(e.target.value)}
              className="w-full rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2.5 text-sm text-[var(--foreground)]"
            >
              {LANGUAGES.map((lang) => (
                <option key={lang} value={lang}>{lang}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[var(--muted)] mb-1.5">Adaptive Difficulty</label>
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
              className="w-full rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2.5 text-sm text-[var(--foreground)]"
            >
              {DIFFICULTIES.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[var(--muted)] mb-1.5">Explanation Style</label>
            <select
              value={learningStyle}
              onChange={(e) => setLearningStyle(e.target.value)}
              className="w-full rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2.5 text-sm text-[var(--foreground)]"
            >
              {STYLES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-[var(--muted)] mb-1.5">Learning Goals (comma-separated)</label>
          <input
            type="text"
            value={learningGoals}
            onChange={(e) => setLearningGoals(e.target.value)}
            className="w-full rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-2.5 text-sm text-[var(--foreground)]"
          />
        </div>

        {subjects.length > 0 && (
          <div>
            <div className="text-xs font-semibold text-[var(--muted)] mb-1.5">Enrolled Subjects</div>
            <div className="flex flex-wrap gap-2">
              {subjects.map((s) => (
                <span key={s.id} className="px-2.5 py-1 rounded-full text-xs border border-[var(--border)] bg-[var(--surface-elevated)] text-[var(--foreground)]">
                  {s.code ? `${s.code}: ` : ''}{s.name}
                </span>
              ))}
            </div>
          </div>
        )}

        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2.5 rounded-xl bg-[#FF6B5E] hover:bg-[#E9544F] text-white text-sm font-semibold inline-flex items-center gap-2 transition-colors disabled:opacity-50"
        >
          {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
          Save Adaptive Profile
        </button>
      </form>

      <div className="glass-card rounded-2xl p-6 space-y-4">
        <h2 className="text-base font-bold text-[var(--foreground)] flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-[#FF6B5E]" />
          Test Personalized Explanation
        </h2>
        <div className="flex gap-2">
          <input
            type="text"
            value={topicPrompt}
            onChange={(e) => setTopicPrompt(e.target.value)}
            placeholder="Enter any topic (e.g. Photosynthesis, Recursion, Supply & Demand)..."
            className="flex-1 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3.5 py-2.5 text-sm text-[var(--foreground)]"
          />
          <button
            type="button"
            disabled={testingAI || !topicPrompt.trim()}
            onClick={handlePreviewExplanation}
            className="px-4 py-2.5 rounded-xl bg-[#FF6B5E] hover:bg-[#E9544F] text-white text-sm font-semibold inline-flex items-center gap-2 disabled:opacity-50"
          >
            {testingAI ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            Explain
          </button>
        </div>
        {aiPreview && (
          <div className="p-4 rounded-xl border border-[var(--border)] bg-[var(--surface-elevated)] prose prose-neutral dark:prose-invert prose-sm max-w-none">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{aiPreview}</ReactMarkdown>
          </div>
        )}
      </div>
    </div>
  );
}
