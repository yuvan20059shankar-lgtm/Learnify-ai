'use client';

import React, { useState, useEffect, useRef } from 'react';
import Link from 'next/link';
import api from '@/lib/api';
import {
  Target, Sparkles, CheckCircle2, Loader2, Clock,
  Flag, ChevronLeft, ChevronRight, Trophy, History, AlertTriangle, HelpCircle,
  BarChart3, Trash2, Wand2, ArrowUpRight, ArrowDownRight, ListChecks, X
} from 'lucide-react';

interface Question {
  id: string;
  question_type: string;
  difficulty: string;
  question_text: string;
  options: string[];
  hint?: string;
  marks?: number;
  correct_answer?: string;
  explanation?: string;
  topic?: string;
}

interface QuizSessionData {
  quiz_id: string;
  title: string;
  instructions: string;
  time_limit_minutes: number;
  total_marks: number;
  expires_at: string;
  questions: Question[];
}

interface QuizResultItem {
  question_id: string;
  question_text: string;
  student_answer: string;
  correct_answer: string;
  marks_obtained: number;
  max_marks: number;
  is_correct: boolean;
  explanation: string;
  improvement_tip: string;
}

interface QuizResult {
  quiz_id: string;
  title: string;
  score: number;
  total_marks: number;
  accuracy_percent: number;
  correct_count?: number;
  incorrect_count?: number;
  unanswered_count?: number;
  time_taken_seconds: number;
  suggested_revision_topics: string[];
  evaluations: QuizResultItem[];
}

interface QuizHistoryItem {
  quiz_id: string;
  title: string;
  subject: string;
  topic: string;
  question_type: string;
  difficulty: string;
  score: number;
  total_marks: number;
  accuracy_percent: number;
  time_taken_seconds: number;
  status: string;
  created_at: string;
}

interface PerformanceSummary {
  total_quizzes: number;
  completed_quizzes: number;
  average_accuracy: number;
  total_score: number;
  total_possible_marks: number;
  weak_topics: { topic: string; accuracy: number; attempts: number }[];
  strong_topics: { topic: string; accuracy: number; attempts: number }[];
}

interface DocumentItem {
  id: string;
  filename: string;
}

interface NoteItem {
  id: string;
  title: string;
}

interface SubjectItem {
  id: string;
  name: string;
}

const DEFAULT_SUBJECTS = [
  'Mathematics',
  'Physics',
  'Chemistry',
  'Biology',
  'Computer Science',
  'English',
  'History',
  'Geography',
  'General Studies',
];

const QUESTION_TYPES = [
  'MCQ',
  'True or False',
  'Fill in the blanks',
  'Short Answer',
  'Long Answer',
  'Numerical',
  'Programming',
  'Case-Based',
  'Assertion and Reason',
  'Descriptive',
  'Match the Following',
  'Conceptual',
];

const DIFFICULTIES = ['Easy', 'Medium', 'Hard', 'Adaptive', 'Beginner', 'Intermediate', 'Advanced', 'Expert'];

const EDUCATION_LEVELS = [
  'Primary school',
  'Middle school',
  'High school',
  'Higher secondary',
  'Diploma',
  'Undergraduate',
  'Postgraduate',
  'Competitive examinations',
  'Professional learning',
];

export default function QuestionsPage() {
  const [tab, setTab] = useState<'quiz' | 'bank' | 'history'>('quiz');
  const [bankQuestions, setBankQuestions] = useState<Question[]>([]);
  const [history, setHistory] = useState<QuizHistoryItem[]>([]);
  const [performance, setPerformance] = useState<PerformanceSummary | null>(null);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [notes, setNotes] = useState<NoteItem[]>([]);
  const [enrolledSubjects, setEnrolledSubjects] = useState<SubjectItem[]>([]);

  // Generator form
  const [subjectName, setSubjectName] = useState('Mathematics');
  const [customSubject, setCustomSubject] = useState('');
  const [topic, setTopic] = useState('');
  const [chapter, setChapter] = useState('');
  const [questionType, setQuestionType] = useState('MCQ');
  const [difficulty, setDifficulty] = useState('Adaptive');
  const [educationLevel, setEducationLevel] = useState('High school');
  const [count, setCount] = useState(5);
  const [timeLimit, setTimeLimit] = useState(15);
  const [marksPerQ, setMarksPerQ] = useState(1);
  const [selectedDocId, setSelectedDocId] = useState('');
  const [selectedNoteId, setSelectedNoteId] = useState('');

  const [generating, setGenerating] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [noticeMsg, setNoticeMsg] = useState<string | null>(null);

  // Active Quiz Runner State
  const [activeQuiz, setActiveQuiz] = useState<QuizSessionData | null>(null);
  const [quizResult, setQuizResult] = useState<QuizResult | null>(null);
  const [quizViewMode, setQuizViewMode] = useState<'single' | 'all'>('single');
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [markedReview, setMarkedReview] = useState<Record<string, boolean>>({});
  const [revealedHints, setRevealedHints] = useState<Record<string, boolean>>({});
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [confirmSubmitOpen, setConfirmSubmitOpen] = useState(false);
  const [autosaveStatus, setAutosaveStatus] = useState<string>('');

  // Question Bank AI Improvement state
  const [improvingId, setImprovingId] = useState<string | null>(null);
  const [aiNoteByQ, setAiNoteByQ] = useState<Record<string, string>>({});

  const autosaveTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const loadData = async () => {
    try {
      const [qRes, hRes, pRes, dRes, nRes, sRes] = await Promise.all([
        api.get('/questions').catch(() => ({ data: [] })),
        api.get('/questions/quizzes/history').catch(() => ({ data: [] })),
        api.get('/quizzes/performance').catch(() => ({ data: null })),
        api.get('/documents').catch(() => ({ data: [] })),
        api.get('/notes').catch(() => ({ data: [] })),
        api.get('/subjects').catch(() => ({ data: [] })),
      ]);
      setBankQuestions(qRes.data || []);
      setHistory(hRes.data || []);
      setPerformance(pRes.data || null);
      setDocuments(dRes.data || []);
      setNotes(nRes.data || []);
      setEnrolledSubjects(Array.isArray(sRes.data) ? sRes.data : []);
    } catch (err) {
      console.error('Failed to load question data:', err);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (!activeQuiz || quizResult || secondsLeft <= 0) return;
    const timer = setInterval(() => {
      setSecondsLeft((s) => (s > 0 ? s - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [activeQuiz, quizResult, secondsLeft]);

  // Debounced auto-save for active quiz answers
  useEffect(() => {
    if (!activeQuiz || quizResult || Object.keys(answers).length === 0) return;
    if (autosaveTimerRef.current) clearTimeout(autosaveTimerRef.current);
    autosaveTimerRef.current = setTimeout(async () => {
      try {
        setAutosaveStatus('Saving...');
        await api.patch(`/quizzes/${activeQuiz.quiz_id}/answers`, { answers });
        setAutosaveStatus('Saved');
      } catch {
        setAutosaveStatus('');
      }
    }, 900);
    return () => {
      if (autosaveTimerRef.current) clearTimeout(autosaveTimerRef.current);
    };
  }, [answers, activeQuiz, quizResult]);

  const effectiveSubject = subjectName === 'Other' ? (customSubject.trim() || 'General Studies') : subjectName;

  const handleStartQuiz = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!topic.trim()) return;
    setGenerating(true);
    setErrorMsg(null);
    setNoticeMsg(null);
    setQuizResult(null);
    try {
      const res = await api.post('/quizzes', {
        subject: effectiveSubject,
        topic: topic.trim(),
        chapter: chapter.trim() || null,
        question_type: questionType,
        difficulty,
        education_level: educationLevel,
        count: Number(count),
        time_limit_minutes: Number(timeLimit),
        marks_per_question: Number(marksPerQ),
        document_id: selectedDocId || null,
        note_id: selectedNoteId || null,
      });
      setActiveQuiz(res.data);
      setAnswers({});
      setMarkedReview({});
      setRevealedHints({});
      setAutosaveStatus('');
      setCurrentIdx(0);
      setSecondsLeft((res.data.time_limit_minutes || 15) * 60);
      setTab('quiz');
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setErrorMsg(detail || 'Failed to generate quiz. Ensure an AI provider is configured.');
    } finally {
      setGenerating(false);
    }
  };

  const handleGenerateBank = async () => {
    if (!topic.trim()) return;
    setGenerating(true);
    setErrorMsg(null);
    setNoticeMsg(null);
    try {
      const res = await api.post('/questions/generate', {
        subject: effectiveSubject,
        topic: topic.trim(),
        chapter: chapter.trim() || null,
        question_type: questionType,
        difficulty,
        education_level: educationLevel,
        count: Number(count),
        document_id: selectedDocId || null,
        note_id: selectedNoteId || null,
      });
      setBankQuestions((prev) => [...res.data, ...prev]);
      setNoticeMsg(`Generated ${res.data.length} ${questionType} question(s) and saved to your bank.`);
      setTab('bank');
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setErrorMsg(detail || 'Failed to generate questions.');
    } finally {
      setGenerating(false);
    }
  };

  const handleSubmitQuiz = async () => {
    if (!activeQuiz || submitting) return;
    setSubmitting(true);
    setConfirmSubmitOpen(false);
    try {
      const res = await api.post(`/quizzes/${activeQuiz.quiz_id}/submit`, { answers });
      setQuizResult(res.data);
      await loadData();
    } catch (err) {
      console.error('Submit failed:', err);
    } finally {
      setSubmitting(false);
    }
  };

  const handleReviewAttempt = async (quizId: string) => {
    try {
      const res = await api.get(`/quizzes/${quizId}`);
      if (res.data?.evaluations) {
        setActiveQuiz({
          quiz_id: quizId,
          title: res.data.title || 'Quiz Review',
          instructions: '',
          time_limit_minutes: 0,
          total_marks: res.data.total_marks || 0,
          expires_at: '',
          questions: [],
        });
        setQuizResult(res.data);
        setTab('quiz');
      }
    } catch (err) {
      console.error('Failed to load quiz attempt:', err);
    }
  };

  const handleImproveQuestion = async (qId: string, action: 'explain' | 'step_by_step' | 'similar' | 'harder' | 'easier') => {
    setImprovingId(qId);
    setErrorMsg(null);
    try {
      const res = await api.post(`/questions/${qId}/improve`, { action });
      if (res.data?.question) {
        setBankQuestions((prev) => [res.data.question, ...prev]);
        setNoticeMsg(`Added new ${action} question to your bank.`);
      } else if (res.data?.content) {
        setAiNoteByQ((prev) => ({ ...prev, [qId]: res.data.content }));
      }
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setErrorMsg(detail || 'Failed to improve question.');
    } finally {
      setImprovingId(null);
    }
  };

  const handleDeleteQuestion = async (qId: string) => {
    await api.delete(`/questions/${qId}`);
    setBankQuestions((prev) => prev.filter((q) => q.id !== qId));
  };

  const formatTimer = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  };

  const allSubjectOptions = Array.from(
    new Set([...enrolledSubjects.map((s) => s.name), ...DEFAULT_SUBJECTS, 'Other'])
  );

  const answeredCount = activeQuiz
    ? activeQuiz.questions.filter((q) => (answers[q.id] || '').trim().length > 0).length
    : 0;
  const totalQCount = activeQuiz ? activeQuiz.questions.length : 0;

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12" style={{ color: 'var(--foreground)' }}>
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2.5" style={{ color: 'var(--foreground)' }}>
            <Target className="w-6 h-6" style={{ color: 'var(--accent)' }} />
            AI Question &amp; Quiz Generator
          </h1>
          <p className="text-sm mt-1" style={{ color: 'var(--muted)' }}>
            Generate personalized questions, timed quizzes, and AI-evaluated mock tests adapted to your education level and weak topics.
          </p>
        </div>

        <div
          className="flex rounded-xl p-1 text-xs border"
          style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
        >
          {[
            { id: 'quiz', label: 'Quiz & Generator' },
            { id: 'bank', label: `Saved Questions (${bankQuestions.length})` },
            { id: 'history', label: `Attempts & Stats (${history.length})` },
          ].map((t) => {
            const active = tab === t.id;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id as 'quiz' | 'bank' | 'history')}
                className="px-3.5 py-1.5 rounded-lg font-medium transition-colors"
                style={{
                  background: active ? 'var(--accent)' : 'transparent',
                  color: active ? '#FFFFFF' : 'var(--muted)',
                }}
              >
                {t.label}
              </button>
            );
          })}
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-xs text-red-500 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}
      {noticeMsg && (
        <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-600 dark:text-emerald-400 flex items-center justify-between">
          <span>{noticeMsg}</span>
          <button onClick={() => setNoticeMsg(null)}>
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Generator Config Card */}
      <form
        onSubmit={handleStartQuiz}
        className="rounded-2xl border p-5 space-y-4"
        style={{
          background: 'var(--surface)',
          borderColor: 'var(--border)',
          boxShadow: 'var(--card-shadow)',
        }}
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          <div>
            <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
              Subject
            </label>
            <select
              value={subjectName}
              onChange={(e) => setSubjectName(e.target.value)}
              className="w-full rounded-xl border px-3 py-2 focus:outline-none focus:border-[#FF6B5E]"
              style={{
                background: 'var(--surface-elevated)',
                borderColor: 'var(--border)',
                color: 'var(--foreground)',
              }}
            >
              {allSubjectOptions.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            {subjectName === 'Other' && (
              <input
                type="text"
                value={customSubject}
                onChange={(e) => setCustomSubject(e.target.value)}
                placeholder="Enter subject name..."
                className="mt-2 w-full rounded-xl border px-3 py-1.5 text-xs focus:outline-none focus:border-[#FF6B5E]"
                style={{
                  background: 'var(--surface-elevated)',
                  borderColor: 'var(--border)',
                  color: 'var(--foreground)',
                }}
              />
            )}
          </div>

          <div>
            <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
              Topic *
            </label>
            <input
              type="text"
              required
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g. Quadratic Equations, Thermodynamics"
              className="w-full rounded-xl border px-3 py-2 focus:outline-none focus:border-[#FF6B5E]"
              style={{
                background: 'var(--surface-elevated)',
                borderColor: 'var(--border)',
                color: 'var(--foreground)',
              }}
            />
          </div>

          <div>
            <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
              Question Type
            </label>
            <select
              value={questionType}
              onChange={(e) => setQuestionType(e.target.value)}
              className="w-full rounded-xl border px-3 py-2 focus:outline-none focus:border-[#FF6B5E]"
              style={{
                background: 'var(--surface-elevated)',
                borderColor: 'var(--border)',
                color: 'var(--foreground)',
              }}
            >
              {QUESTION_TYPES.map((qt) => (
                <option key={qt} value={qt}>
                  {qt}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
              Difficulty
            </label>
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
              className="w-full rounded-xl border px-3 py-2 focus:outline-none focus:border-[#FF6B5E]"
              style={{
                background: 'var(--surface-elevated)',
                borderColor: 'var(--border)',
                color: 'var(--foreground)',
              }}
            >
              {DIFFICULTIES.map((d) => (
                <option key={d} value={d}>
                  {d === 'Adaptive' ? 'Adaptive (Personalized)' : d}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
          <div>
            <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
              Education Level
            </label>
            <select
              value={educationLevel}
              onChange={(e) => setEducationLevel(e.target.value)}
              className="w-full rounded-xl border px-2.5 py-2 focus:outline-none focus:border-[#FF6B5E]"
              style={{
                background: 'var(--surface-elevated)',
                borderColor: 'var(--border)',
                color: 'var(--foreground)',
              }}
            >
              {EDUCATION_LEVELS.map((lvl) => (
                <option key={lvl} value={lvl}>
                  {lvl}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
              Question Count
            </label>
            <div className="flex items-center gap-1">
              {[5, 10, 15, 20].map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => setCount(n)}
                  className="px-2 py-1.5 rounded-lg border text-[11px] font-semibold"
                  style={{
                    background: count === n ? 'var(--accent)' : 'var(--surface-elevated)',
                    color: count === n ? '#FFFFFF' : 'var(--muted)',
                    borderColor: count === n ? 'var(--accent)' : 'var(--border)',
                  }}
                >
                  {n}
                </button>
              ))}
              <input
                type="number"
                min={1}
                max={20}
                value={count}
                onChange={(e) => setCount(Math.max(1, Math.min(20, Number(e.target.value))))}
                className="w-12 rounded-lg border px-1.5 py-1.5 text-center text-xs focus:outline-none focus:border-[#FF6B5E]"
                style={{
                  background: 'var(--surface-elevated)',
                  borderColor: 'var(--border)',
                  color: 'var(--foreground)',
                }}
              />
            </div>
          </div>

          <div>
            <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
              Duration (min)
            </label>
            <input
              type="number"
              min={1}
              max={180}
              value={timeLimit}
              onChange={(e) => setTimeLimit(Number(e.target.value))}
              className="w-full rounded-xl border px-3 py-2 focus:outline-none focus:border-[#FF6B5E]"
              style={{
                background: 'var(--surface-elevated)',
                borderColor: 'var(--border)',
                color: 'var(--foreground)',
              }}
            />
          </div>

          <div>
            <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
              Marks / Question
            </label>
            <input
              type="number"
              step="0.5"
              min={0.5}
              max={20}
              value={marksPerQ}
              onChange={(e) => setMarksPerQ(Number(e.target.value))}
              className="w-full rounded-xl border px-3 py-2 focus:outline-none focus:border-[#FF6B5E]"
              style={{
                background: 'var(--surface-elevated)',
                borderColor: 'var(--border)',
                color: 'var(--foreground)',
              }}
            />
          </div>

          <div>
            <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
              Reference Source
            </label>
            <select
              value={selectedDocId ? `doc:${selectedDocId}` : selectedNoteId ? `note:${selectedNoteId}` : ''}
              onChange={(e) => {
                const v = e.target.value;
                if (v.startsWith('doc:')) {
                  setSelectedDocId(v.slice(4));
                  setSelectedNoteId('');
                } else if (v.startsWith('note:')) {
                  setSelectedNoteId(v.slice(5));
                  setSelectedDocId('');
                } else {
                  setSelectedDocId('');
                  setSelectedNoteId('');
                }
              }}
              className="w-full rounded-xl border px-2.5 py-2 focus:outline-none focus:border-[#FF6B5E]"
              style={{
                background: 'var(--surface-elevated)',
                borderColor: 'var(--border)',
                color: 'var(--foreground)',
              }}
            >
              <option value="">Topic Only</option>
              {documents.map((d) => (
                <option key={d.id} value={`doc:${d.id}`}>
                  Doc: {d.filename}
                </option>
              ))}
              {notes.map((n) => (
                <option key={n.id} value={`note:${n.id}`}>
                  Note: {n.title}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex flex-wrap justify-between items-center gap-2 pt-1">
          <input
            type="text"
            value={chapter}
            onChange={(e) => setChapter(e.target.value)}
            placeholder="Optional Chapter / Syllabus Unit..."
            className="rounded-xl border px-3 py-2 text-xs w-64 focus:outline-none focus:border-[#FF6B5E]"
            style={{
              background: 'var(--surface-elevated)',
              borderColor: 'var(--border)',
              color: 'var(--foreground)',
            }}
          />
          <div className="flex gap-2.5">
            <button
              type="button"
              disabled={generating || !topic.trim()}
              onClick={handleGenerateBank}
              className="px-4 py-2 rounded-xl border text-xs font-semibold disabled:opacity-40 transition-colors"
              style={{
                background: 'var(--surface-elevated)',
                borderColor: 'var(--border)',
                color: 'var(--foreground)',
              }}
            >
              Generate Questions
            </button>
            <button
              type="submit"
              disabled={generating || !topic.trim()}
              className="px-5 py-2 rounded-xl text-white text-xs font-semibold flex items-center gap-2 disabled:opacity-40"
              style={{ background: 'var(--accent)' }}
            >
              {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              Create &amp; Start Quiz
            </button>
          </div>
        </div>
      </form>

      {/* TAB 1: Interactive Quiz */}
      {tab === 'quiz' && (
        <div className="space-y-4">
          {!activeQuiz ? (
            <div
              className="rounded-2xl border p-10 text-center text-sm"
              style={{
                background: 'var(--surface)',
                borderColor: 'var(--border)',
                color: 'var(--muted)',
              }}
            >
              Configure a subject and topic above, then click <strong>Create &amp; Start Quiz</strong> to begin an interactive timed test or <strong>Generate Questions</strong> to build your revision bank.
            </div>
          ) : quizResult ? (
            /* Results Screen */
            <div
              className="rounded-2xl border p-6 space-y-5"
              style={{
                background: 'var(--surface)',
                borderColor: 'var(--border)',
                boxShadow: 'var(--card-shadow)',
              }}
            >
              <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b" style={{ borderColor: 'var(--border)' }}>
                <div>
                  <h2 className="text-xl font-bold flex items-center gap-2" style={{ color: 'var(--foreground)' }}>
                    <Trophy className="w-6 h-6" style={{ color: 'var(--accent)' }} />
                    {quizResult.title} — Evaluation Report
                  </h2>
                  <p className="text-xs mt-1" style={{ color: 'var(--muted)' }}>
                    Time Taken: {quizResult.time_taken_seconds}s • Accuracy: {quizResult.accuracy_percent}%
                  </p>
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-right">
                    <div className="text-2xl font-extrabold" style={{ color: 'var(--accent)' }}>
                      {quizResult.score} / {quizResult.total_marks}
                    </div>
                    <div className="text-xs" style={{ color: 'var(--muted)' }}>
                      Total Score
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      setActiveQuiz(null);
                      setQuizResult(null);
                    }}
                    className="px-4 py-2 rounded-xl text-xs font-semibold text-white"
                    style={{ background: 'var(--accent)' }}
                  >
                    Create Another Quiz
                  </button>
                </div>
              </div>

              {/* Summary Stats */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                {[
                  {
                    label: 'Correct',
                    value:
                      quizResult.correct_count ??
                      quizResult.evaluations.filter((e) => e.is_correct).length,
                    cls: 'text-emerald-500',
                  },
                  {
                    label: 'Incorrect',
                    value:
                      quizResult.incorrect_count ??
                      quizResult.evaluations.filter((e) => !e.is_correct && e.student_answer).length,
                    cls: 'text-red-500',
                  },
                  {
                    label: 'Unanswered',
                    value:
                      quizResult.unanswered_count ??
                      quizResult.evaluations.filter((e) => !e.student_answer).length,
                    cls: 'text-amber-500',
                  },
                  {
                    label: 'Accuracy',
                    value: `${quizResult.accuracy_percent}%`,
                    cls: '',
                  },
                ].map((stat) => (
                  <div
                    key={stat.label}
                    className="p-3 rounded-xl border"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                  >
                    <div className={`text-lg font-bold ${stat.cls}`}>{stat.value}</div>
                    <div style={{ color: 'var(--muted)' }}>{stat.label}</div>
                  </div>
                ))}
              </div>

              {quizResult.suggested_revision_topics?.length > 0 && (
                <div
                  className="p-3.5 rounded-xl border text-xs flex flex-wrap items-center justify-between gap-2"
                  style={{
                    background: 'var(--accent-soft)',
                    borderColor: 'var(--accent)',
                    color: 'var(--foreground)',
                  }}
                >
                  <span>
                    Areas Requiring Improvement: <strong>{quizResult.suggested_revision_topics.join(', ')}</strong>
                  </span>
                  <div className="flex gap-3 font-semibold" style={{ color: 'var(--accent)' }}>
                    <Link href="/dashboard/chat" className="underline">
                      Ask AI Tutor →
                    </Link>
                    <Link href="/dashboard/tasks" className="underline">
                      Schedule Revision →
                    </Link>
                  </div>
                </div>
              )}

              <div className="space-y-3">
                {quizResult.evaluations.map((ev, idx) => (
                  <div
                    key={ev.question_id}
                    className="p-4 rounded-xl border space-y-2 text-xs"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="font-semibold" style={{ color: 'var(--foreground)' }}>
                        Q{idx + 1}. {ev.question_text}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded font-semibold shrink-0 ${
                          ev.is_correct
                            ? 'bg-emerald-500/15 text-emerald-500'
                            : 'bg-red-500/15 text-red-500'
                        }`}
                      >
                        {ev.marks_obtained} / {ev.max_marks}
                      </span>
                    </div>
                    <div>
                      <span style={{ color: 'var(--muted)' }}>Your Answer: </span>
                      <strong>{ev.student_answer || 'Unanswered'}</strong>
                    </div>
                    <div className="text-emerald-600 dark:text-emerald-400">
                      Reference Answer: <strong>{ev.correct_answer}</strong>
                    </div>
                    <div style={{ color: 'var(--muted)' }}>{ev.explanation}</div>
                    {ev.improvement_tip && (
                      <div className="font-medium" style={{ color: 'var(--accent)' }}>
                        Feedback: {ev.improvement_tip}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ) : (
            /* Active Quiz Runner */
            <div
              className="rounded-2xl border p-5 space-y-5"
              style={{
                background: 'var(--surface)',
                borderColor: 'var(--border)',
                boxShadow: 'var(--card-shadow)',
              }}
            >
              <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b" style={{ borderColor: 'var(--border)' }}>
                <div>
                  <h2 className="font-bold" style={{ color: 'var(--foreground)' }}>
                    {activeQuiz.title}
                  </h2>
                  <p className="text-xs" style={{ color: 'var(--muted)' }}>
                    {activeQuiz.instructions} {autosaveStatus && `• ${autosaveStatus}`}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <div
                    className="px-3 py-1.5 rounded-xl border text-xs font-mono font-semibold flex items-center gap-1.5"
                    style={{
                      background: secondsLeft <= 60 ? 'rgba(239,68,68,0.12)' : 'var(--accent-soft)',
                      borderColor: secondsLeft <= 60 ? '#EF4444' : 'var(--accent)',
                      color: secondsLeft <= 60 ? '#EF4444' : 'var(--accent)',
                    }}
                  >
                    <Clock className="w-3.5 h-3.5" /> {formatTimer(secondsLeft)}
                  </div>
                  <button
                    type="button"
                    onClick={() => setQuizViewMode((m) => (m === 'single' ? 'all' : 'single'))}
                    className="px-3 py-1.5 rounded-xl border text-xs font-medium"
                    style={{
                      background: 'var(--surface-elevated)',
                      borderColor: 'var(--border)',
                      color: 'var(--foreground)',
                    }}
                  >
                    {quizViewMode === 'single' ? 'Show All Questions' : 'One-by-One Mode'}
                  </button>
                </div>
              </div>

              {/* Question Navigation Palette */}
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap gap-1.5">
                  {activeQuiz.questions.map((q, idx) => {
                    const isCurrent = currentIdx === idx && quizViewMode === 'single';
                    const isMarked = markedReview[q.id];
                    const isAnswered = Boolean((answers[q.id] || '').trim());
                    return (
                      <button
                        key={q.id}
                        onClick={() => {
                          setCurrentIdx(idx);
                          setQuizViewMode('single');
                        }}
                        className="w-8 h-8 rounded-lg text-xs font-semibold border transition-colors"
                        style={
                          isCurrent
                            ? { background: 'var(--accent)', borderColor: 'var(--accent)', color: '#FFFFFF' }
                            : isMarked
                            ? { background: 'rgba(245, 158, 11, 0.16)', borderColor: '#F59E0B', color: '#D97706' }
                            : isAnswered
                            ? { background: 'rgba(16, 185, 129, 0.14)', borderColor: '#10B981', color: '#059669' }
                            : { background: 'var(--surface-elevated)', borderColor: 'var(--border)', color: 'var(--muted)' }
                        }
                      >
                        {idx + 1}
                      </button>
                    );
                  })}
                </div>
                <span className="text-xs" style={{ color: 'var(--muted)' }}>
                  Answered {answeredCount} / {totalQCount}
                </span>
              </div>

              {(quizViewMode === 'single' ? [activeQuiz.questions[currentIdx]] : activeQuiz.questions).map((q) => {
                if (!q) return null;
                return (
                  <div
                    key={q.id}
                    className="p-4 rounded-xl border space-y-3"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="text-sm font-semibold" style={{ color: 'var(--foreground)' }}>
                        <span className="mr-1.5" style={{ color: 'var(--accent)' }}>
                          Q{q.id}.
                        </span>
                        {q.question_text}
                      </div>
                      <div className="flex items-center gap-1.5 shrink-0">
                        {q.hint && (
                          <button
                            type="button"
                            onClick={() => setRevealedHints((p) => ({ ...p, [q.id]: !p[q.id] }))}
                            className="px-2 py-1 rounded border text-[11px] flex items-center gap-1"
                            style={{ background: 'var(--surface)', borderColor: 'var(--border)', color: 'var(--muted)' }}
                          >
                            <HelpCircle className="w-3 h-3" /> Hint
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => setMarkedReview((p) => ({ ...p, [q.id]: !p[q.id] }))}
                          className="px-2 py-1 rounded border text-[11px] flex items-center gap-1"
                          style={
                            markedReview[q.id]
                              ? { background: 'rgba(245,158,11,0.18)', borderColor: '#F59E0B', color: '#D97706' }
                              : { background: 'var(--surface)', borderColor: 'var(--border)', color: 'var(--muted)' }
                          }
                        >
                          <Flag className="w-3 h-3" /> Review
                        </button>
                      </div>
                    </div>

                    {revealedHints[q.id] && q.hint && (
                      <div
                        className="text-xs rounded-lg px-3 py-2 border"
                        style={{
                          background: 'var(--accent-soft)',
                          borderColor: 'var(--accent)',
                          color: 'var(--foreground)',
                        }}
                      >
                        Hint: {q.hint}
                      </div>
                    )}

                    {q.options && q.options.length > 0 ? (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                        {q.options.map((opt) => {
                          const selected = answers[q.id] === opt;
                          return (
                            <button
                              key={opt}
                              type="button"
                              onClick={() => setAnswers((p) => ({ ...p, [q.id]: opt }))}
                              className="text-left px-3.5 py-2.5 rounded-xl border text-xs transition-colors font-medium"
                              style={
                                selected
                                  ? { background: 'var(--accent)', borderColor: 'var(--accent)', color: '#FFFFFF' }
                                  : { background: 'var(--surface)', borderColor: 'var(--border)', color: 'var(--foreground)' }
                              }
                            >
                              {opt}
                            </button>
                          );
                        })}
                      </div>
                    ) : (
                      <textarea
                        rows={3}
                        value={answers[q.id] || ''}
                        onChange={(e) => setAnswers((p) => ({ ...p, [q.id]: e.target.value }))}
                        placeholder="Write your answer here..."
                        className="w-full rounded-xl border p-3 text-xs focus:outline-none focus:border-[#FF6B5E]"
                        style={{
                          background: 'var(--surface)',
                          borderColor: 'var(--border)',
                          color: 'var(--foreground)',
                        }}
                      />
                    )}
                  </div>
                );
              })}

              <div className="flex items-center justify-between pt-2">
                {quizViewMode === 'single' ? (
                  <div className="flex gap-2">
                    <button
                      type="button"
                      disabled={currentIdx === 0}
                      onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
                      className="px-3 py-1.5 rounded-lg border text-xs font-medium disabled:opacity-40 flex items-center gap-1"
                      style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                    >
                      <ChevronLeft className="w-4 h-4" /> Previous
                    </button>
                    <button
                      type="button"
                      disabled={currentIdx >= activeQuiz.questions.length - 1}
                      onClick={() => setCurrentIdx((i) => Math.min(activeQuiz.questions.length - 1, i + 1))}
                      className="px-3 py-1.5 rounded-lg border text-xs font-medium disabled:opacity-40 flex items-center gap-1"
                      style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                    >
                      Next <ChevronRight className="w-4 h-4" />
                    </button>
                  </div>
                ) : (
                  <div />
                )}

                <button
                  type="button"
                  onClick={() => setConfirmSubmitOpen(true)}
                  disabled={submitting}
                  className="px-5 py-2 rounded-xl text-white text-xs font-semibold flex items-center gap-2"
                  style={{ background: 'var(--accent)' }}
                >
                  {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
                  Submit Quiz
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: Saved Questions Bank with AI Improvements */}
      {tab === 'bank' && (
        <div className="space-y-3">
          {bankQuestions.length === 0 ? (
            <div
              className="rounded-2xl border p-8 text-center text-sm"
              style={{ background: 'var(--surface)', borderColor: 'var(--border)', color: 'var(--muted)' }}
            >
              No saved questions yet. Use <strong>Generate Questions</strong> above to create and save practice questions.
            </div>
          ) : (
            bankQuestions.map((q) => (
              <div
                key={q.id}
                className="rounded-2xl border p-4 space-y-2.5 text-xs"
                style={{
                  background: 'var(--surface)',
                  borderColor: 'var(--border)',
                  boxShadow: 'var(--card-shadow)',
                }}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span
                      className="px-2.5 py-0.5 rounded-full font-semibold"
                      style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
                    >
                      {q.question_type} • {q.difficulty}
                    </span>
                    <span style={{ color: 'var(--muted)' }}>{q.topic}</span>
                  </div>
                  <button
                    onClick={() => handleDeleteQuestion(q.id)}
                    className="p-1 opacity-70 hover:text-red-500"
                    title="Delete question"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>

                <div className="text-sm font-semibold" style={{ color: 'var(--foreground)' }}>
                  {q.question_text}
                </div>
                {q.options && q.options.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {q.options.map((opt) => (
                      <span
                        key={opt}
                        className="px-2.5 py-1 rounded-lg border"
                        style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                      >
                        {opt}
                      </span>
                    ))}
                  </div>
                )}
                <div className="text-emerald-600 dark:text-emerald-400 font-medium">
                  Answer: {q.correct_answer}
                </div>
                <div style={{ color: 'var(--muted)' }}>{q.explanation}</div>

                {/* AI Question Improvements */}
                <div className="pt-2 border-t flex flex-wrap items-center gap-1.5" style={{ borderColor: 'var(--border)' }}>
                  {[
                    { action: 'explain' as const, label: 'Explain Answer', icon: Wand2 },
                    { action: 'step_by_step' as const, label: 'Step-by-Step', icon: ListChecks },
                    { action: 'similar' as const, label: 'Similar Question', icon: Sparkles },
                    { action: 'harder' as const, label: 'Harder', icon: ArrowUpRight },
                    { action: 'easier' as const, label: 'Easier', icon: ArrowDownRight },
                  ].map((btn) => {
                    const Icon = btn.icon;
                    return (
                      <button
                        key={btn.action}
                        disabled={improvingId === q.id}
                        onClick={() => handleImproveQuestion(q.id, btn.action)}
                        className="px-2.5 py-1 rounded-lg border font-medium flex items-center gap-1 hover:border-[#FF6B5E] disabled:opacity-50"
                        style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                      >
                        <Icon className="w-3 h-3" style={{ color: 'var(--accent)' }} />
                        {btn.label}
                      </button>
                    );
                  })}
                </div>

                {aiNoteByQ[q.id] && (
                  <div
                    className="p-3 rounded-xl border text-xs whitespace-pre-wrap"
                    style={{
                      background: 'var(--accent-soft)',
                      borderColor: 'var(--accent)',
                      color: 'var(--foreground)',
                    }}
                  >
                    {aiNoteByQ[q.id]}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {/* TAB 3: Attempts & Performance Summary */}
      {tab === 'history' && (
        <div className="space-y-4">
          {performance && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              {[
                { label: 'Total Quizzes', value: performance.total_quizzes },
                { label: 'Completed', value: performance.completed_quizzes },
                { label: 'Average Accuracy', value: `${performance.average_accuracy}%` },
                {
                  label: 'Total Score',
                  value: `${performance.total_score} / ${performance.total_possible_marks}`,
                },
              ].map((card) => (
                <div
                  key={card.label}
                  className="p-4 rounded-2xl border"
                  style={{
                    background: 'var(--surface)',
                    borderColor: 'var(--border)',
                    boxShadow: 'var(--card-shadow)',
                  }}
                >
                  <div className="text-xl font-bold" style={{ color: 'var(--accent)' }}>
                    {card.value}
                  </div>
                  <div className="mt-0.5" style={{ color: 'var(--muted)' }}>
                    {card.label}
                  </div>
                </div>
              ))}
            </div>
          )}

          {performance && (performance.weak_topics.length > 0 || performance.strong_topics.length > 0) && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              <div
                className="p-4 rounded-2xl border space-y-2"
                style={{ background: 'var(--surface)', borderColor: 'var(--border)' }}
              >
                <div className="font-semibold flex items-center gap-1.5">
                  <BarChart3 className="w-4 h-4 text-amber-500" /> Topics Needing Practice
                </div>
                {performance.weak_topics.length === 0 ? (
                  <p style={{ color: 'var(--muted)' }}>No weak topics detected yet.</p>
                ) : (
                  performance.weak_topics.map((wt) => (
                    <div key={wt.topic} className="flex justify-between">
                      <span>{wt.topic}</span>
                      <span className="font-semibold text-amber-500">{wt.accuracy}%</span>
                    </div>
                  ))
                )}
              </div>
              <div
                className="p-4 rounded-2xl border space-y-2"
                style={{ background: 'var(--surface)', borderColor: 'var(--border)' }}
              >
                <div className="font-semibold flex items-center gap-1.5">
                  <Trophy className="w-4 h-4 text-emerald-500" /> Strong Topics
                </div>
                {performance.strong_topics.length === 0 ? (
                  <p style={{ color: 'var(--muted)' }}>Complete more quizzes to unlock strong topics.</p>
                ) : (
                  performance.strong_topics.map((st) => (
                    <div key={st.topic} className="flex justify-between">
                      <span>{st.topic}</span>
                      <span className="font-semibold text-emerald-500">{st.accuracy}%</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          <div
            className="rounded-2xl border overflow-hidden"
            style={{
              background: 'var(--surface)',
              borderColor: 'var(--border)',
              boxShadow: 'var(--card-shadow)',
            }}
          >
            <div
              className="px-5 py-3.5 border-b font-semibold text-sm flex items-center gap-2"
              style={{ borderColor: 'var(--border)' }}
            >
              <History className="w-4 h-4" style={{ color: 'var(--accent)' }} /> Previous Quiz Attempts
            </div>
            {history.length === 0 ? (
              <div className="p-6 text-xs" style={{ color: 'var(--muted)' }}>
                No quiz attempts recorded yet.
              </div>
            ) : (
              <div className="divide-y text-xs" style={{ borderColor: 'var(--border)' }}>
                {history.map((h) => (
                  <div key={h.quiz_id} className="p-4 flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="font-semibold" style={{ color: 'var(--foreground)' }}>
                        {h.title}
                      </div>
                      <div className="mt-0.5" style={{ color: 'var(--muted)' }}>
                        {h.subject} • {h.question_type} • {h.difficulty} • {h.time_taken_seconds}s
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="font-bold text-emerald-500">
                        {h.score} / {h.total_marks} ({h.accuracy_percent}%)
                      </span>
                      {h.status === 'submitted' ? (
                        <button
                          onClick={() => handleReviewAttempt(h.quiz_id)}
                          className="px-2.5 py-1 rounded-lg font-medium"
                          style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
                        >
                          Review
                        </button>
                      ) : (
                        <span
                          className="px-2 py-0.5 rounded"
                          style={{ background: 'var(--surface-elevated)', color: 'var(--muted)' }}
                        >
                          {h.status}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Submit Quiz Confirmation Modal */}
      {confirmSubmitOpen && activeQuiz && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div
            className="w-full max-w-md rounded-2xl border p-5 space-y-4"
            style={{
              background: 'var(--surface)',
              borderColor: 'var(--border)',
              color: 'var(--foreground)',
            }}
          >
            <h3 className="font-bold text-base">Submit Quiz?</h3>
            <p className="text-xs" style={{ color: 'var(--muted)' }}>
              You have answered <strong>{answeredCount}</strong> of <strong>{totalQCount}</strong> questions
              {totalQCount - answeredCount > 0
                ? ` (${totalQCount - answeredCount} unanswered).`
                : '.'}{' '}
              Once submitted, your answers will be evaluated and explanations revealed.
            </p>
            <div className="flex justify-end gap-2 text-xs">
              <button
                onClick={() => setConfirmSubmitOpen(false)}
                className="px-4 py-2 rounded-xl border font-medium"
                style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
              >
                Continue Quiz
              </button>
              <button
                onClick={handleSubmitQuiz}
                disabled={submitting}
                className="px-4 py-2 rounded-xl text-white font-semibold"
                style={{ background: 'var(--accent)' }}
              >
                {submitting ? 'Submitting...' : 'Confirm Submit'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
