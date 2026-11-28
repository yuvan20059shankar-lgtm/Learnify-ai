'use client';

import React, { useEffect, useRef, useState } from 'react';
import api, { getApiErrorMessage } from '@/lib/api';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import {
  Calculator, Image as ImageIcon, Loader2, Sparkles, CheckCircle2, AlertCircle,
  Bookmark, BookmarkPlus, Copy, Check, Code2, FileText, History, Search, Trash2,
  Send, Wand2, X, MessageSquare
} from 'lucide-react';

interface FollowUpItem {
  role: 'user' | 'assistant';
  content: string;
  created_at?: string;
}

interface SolvedProblemRecord {
  id: string;
  problem_id?: string;
  subject: string;
  topic?: string;
  input_type: string;
  programming_language?: string;
  education_level?: string;
  problem_text: string;
  code_snippet?: string;
  solution: string;
  verification?: { verified?: boolean; method?: string; computed_value?: number; balanced?: boolean };
  follow_ups?: FollowUpItem[];
  is_saved: boolean;
  created_at: string;
}

const SUBJECT_TOPICS: Record<string, string[]> = {
  Mathematics: ['Algebra', 'Calculus', 'Trigonometry', 'Geometry', 'Statistics', 'Probability', 'Linear Algebra'],
  Physics: ['Mechanics', 'Thermodynamics', 'Electricity', 'Magnetism', 'Optics', 'Modern Physics'],
  Chemistry: ['Organic Chemistry', 'Inorganic Chemistry', 'Physical Chemistry', 'Chemical Equations', 'Numerical Problems'],
  Biology: ['Cell Biology', 'Genetics', 'Human Physiology', 'Botany', 'Zoology', 'Ecology'],
  'Computer Science': ['Programming', 'Data Structures', 'Algorithms', 'Operating Systems', 'Database Management', 'Computer Networks', 'Software Engineering'],
  Other: [],
};

const CODE_LANGUAGES = ['Python', 'Java', 'C', 'C++', 'JavaScript', 'SQL'];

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

export default function ProblemSolverPage() {
  const [inputMode, setInputMode] = useState<'text' | 'math' | 'code' | 'upload'>('text');
  const [subject, setSubject] = useState('Mathematics');
  const [customSubject, setCustomSubject] = useState('');
  const [topic, setTopic] = useState('Algebra');
  const [educationLevel, setEducationLevel] = useState('High school');
  const [progLang, setProgLang] = useState('Python');

  const [problem, setProblem] = useState('');
  const [codeSnippet, setCodeSnippet] = useState('');
  const [attachmentIds, setAttachmentIds] = useState<string[]>([]);
  const [uploadedFiles, setUploadedFiles] = useState<{ id: string; filename: string; ocrText?: string | null }[]>([]);

  const [uploading, setUploading] = useState(false);
  const [solving, setSolving] = useState(false);
  const [activeRecord, setActiveRecord] = useState<SolvedProblemRecord | null>(null);
  const [followUpInput, setFollowUpInput] = useState('');
  const [followingUp, setFollowingUp] = useState(false);
  const [copied, setCopied] = useState(false);

  // History & Saved sidebar state
  const [historyTab, setHistoryTab] = useState<'recent' | 'saved'>('recent');
  const [historySearch, setHistorySearch] = useState('');
  const [historySubject, setHistorySubject] = useState('All');
  const [historyList, setHistoryList] = useState<SolvedProblemRecord[]>([]);
  const [savedList, setSavedList] = useState<SolvedProblemRecord[]>([]);

  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [noticeMsg, setNoticeMsg] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);

  const loadHistory = async () => {
    try {
      const [hRes, sRes] = await Promise.all([
        api.get('/problems/history', {
          params: {
            q: historySearch.trim() || undefined,
            subject: historySubject !== 'All' ? historySubject : undefined,
          },
        }),
        api.get('/problems/saved'),
      ]);
      setHistoryList(hRes.data || []);
      setSavedList(sRes.data || []);
    } catch (err) {
      console.error('Failed to load problem history:', err);
    }
  };

  useEffect(() => {
    loadHistory();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [historySearch, historySubject]);

  const effectiveSubject = subject === 'Other' ? (customSubject.trim() || 'General') : subject;

  const handleSubjectChange = (next: string) => {
    setSubject(next);
    const topics = SUBJECT_TOPICS[next] || [];
    setTopic(topics[0] || '');
    if (next === 'Computer Science' && inputMode === 'text') {
      setInputMode('code');
    }
  };

  const handleUploadFile = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setUploading(true);
    setErrorMsg(null);
    try {
      for (const f of Array.from(files)) {
        const fd = new FormData();
        fd.append('file', f);
        const res = await api.post('/problems/upload', fd, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
        setAttachmentIds((prev) => [...prev, res.data.id]);
        setUploadedFiles((prev) => [
          ...prev,
          { id: res.data.id, filename: res.data.filename, ocrText: res.data.extracted_text },
        ]);
      }
      setInputMode('upload');
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'File upload failed.'));
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleSolve = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!problem.trim() && !codeSnippet.trim() && attachmentIds.length === 0) return;
    setSolving(true);
    setErrorMsg(null);
    setNoticeMsg(null);
    try {
      const res = await api.post('/problems/solve', {
        problem:
          problem.trim() ||
          (codeSnippet.trim()
            ? `Analyze, debug, and explain this ${progLang} code.`
            : 'Solve the problem shown in the uploaded file step by step.'),
        subject: effectiveSubject,
        topic: topic.trim() || undefined,
        input_type: inputMode === 'upload' ? 'image' : inputMode,
        programming_language: inputMode === 'code' || subject === 'Computer Science' ? progLang : undefined,
        education_level: educationLevel,
        code_snippet: codeSnippet.trim() || undefined,
        attachment_ids: attachmentIds,
      });
      setActiveRecord(res.data);
      await loadHistory();
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'Failed to solve problem.'));
    } finally {
      setSolving(false);
    }
  };

  const handleFollowUp = async (action: 'custom' | 'simpler' | 'alternative' | 'similar' | 'why_step', customQ?: string) => {
    if (!activeRecord || followingUp) return;
    const q = (customQ ?? followUpInput).trim();
    if (action === 'custom' && !q) return;
    if (action === 'custom') setFollowUpInput('');

    setFollowingUp(true);
    setErrorMsg(null);
    try {
      const res = await api.post('/problems/follow-up', {
        problem_id: activeRecord.id,
        question: q,
        action,
      });
      setActiveRecord((prev) => (prev ? { ...prev, follow_ups: res.data.follow_ups || [] } : prev));
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'Follow-up request failed.'));
    } finally {
      setFollowingUp(false);
    }
  };

  const handleSaveSolution = async (saveAsNote = false) => {
    if (!activeRecord) return;
    try {
      const nextSaved = saveAsNote ? true : !activeRecord.is_saved;
      const res = await api.post('/problems/save', {
        problem_id: activeRecord.id,
        is_saved: nextSaved,
        save_as_note: saveAsNote,
      });
      setActiveRecord((prev) => (prev ? { ...prev, is_saved: res.data.is_saved } : prev));
      setNoticeMsg(
        saveAsNote
          ? 'Solution saved to Saved Solutions & AI Notes Generator.'
          : res.data.is_saved
          ? 'Solution saved to Saved Solutions.'
          : 'Removed from Saved Solutions.'
      );
      await loadHistory();
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'Could not update saved state.'));
    }
  };

  const handleDeleteHistory = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    await api.delete(`/problems/${id}`);
    if (activeRecord?.id === id) setActiveRecord(null);
    await loadHistory();
  };

  const handleCopy = async () => {
    if (!activeRecord?.solution) return;
    await navigator.clipboard.writeText(activeRecord.solution);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const displayedList = historyTab === 'saved' ? savedList : historyList;

  return (
    <div className="max-w-7xl mx-auto space-y-5 pb-12" style={{ color: 'var(--foreground)' }}>
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2.5">
            <Calculator className="w-6 h-6" style={{ color: 'var(--accent)' }} />
            AI Problem Solver
          </h1>
          <p className="text-sm mt-1" style={{ color: 'var(--muted)' }}>
            Step-by-step solutions with LaTeX math, programming debugging, image/PDF OCR, and interactive follow-ups.
          </p>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-xs text-red-500 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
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

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* Left / Main Solver Workspace */}
        <div className="lg:col-span-8 space-y-5">
          <form
            onSubmit={handleSolve}
            className="rounded-2xl border p-5 space-y-4"
            style={{
              background: 'var(--surface)',
              borderColor: 'var(--border)',
              boxShadow: 'var(--card-shadow)',
            }}
          >
            {/* Input Mode Tabs */}
            <div className="flex flex-wrap gap-2 text-xs">
              {[
                { id: 'text', label: 'Ask a Question', icon: MessageSquare },
                { id: 'math', label: 'Math Expression', icon: Calculator },
                { id: 'code', label: 'Programming Code', icon: Code2 },
                { id: 'upload', label: 'Image / PDF Upload', icon: ImageIcon },
              ].map((m) => {
                const Icon = m.icon;
                const active = inputMode === m.id;
                return (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => setInputMode(m.id as 'text' | 'math' | 'code' | 'upload')}
                    className="px-3.5 py-2 rounded-xl border font-semibold flex items-center gap-1.5 transition-colors"
                    style={{
                      background: active ? 'var(--accent)' : 'var(--surface-elevated)',
                      borderColor: active ? 'var(--accent)' : 'var(--border)',
                      color: active ? '#FFFFFF' : 'var(--foreground)',
                    }}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    {m.label}
                  </button>
                );
              })}
            </div>

            {/* Subject, Topic, Education Level */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <div>
                <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
                  Subject
                </label>
                <select
                  value={subject}
                  onChange={(e) => handleSubjectChange(e.target.value)}
                  className="w-full rounded-xl border px-3 py-2 focus:outline-none focus:border-[#FF6B5E]"
                  style={{
                    background: 'var(--surface-elevated)',
                    borderColor: 'var(--border)',
                    color: 'var(--foreground)',
                  }}
                >
                  {Object.keys(SUBJECT_TOPICS).map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
                {subject === 'Other' && (
                  <input
                    type="text"
                    value={customSubject}
                    onChange={(e) => setCustomSubject(e.target.value)}
                    placeholder="Enter subject..."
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
                  Topic / Chapter
                </label>
                {SUBJECT_TOPICS[subject]?.length ? (
                  <select
                    value={topic}
                    onChange={(e) => setTopic(e.target.value)}
                    className="w-full rounded-xl border px-3 py-2 focus:outline-none focus:border-[#FF6B5E]"
                    style={{
                      background: 'var(--surface-elevated)',
                      borderColor: 'var(--border)',
                      color: 'var(--foreground)',
                    }}
                  >
                    {SUBJECT_TOPICS[subject].map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="text"
                    value={topic}
                    onChange={(e) => setTopic(e.target.value)}
                    placeholder="Topic..."
                    className="w-full rounded-xl border px-3 py-2 focus:outline-none focus:border-[#FF6B5E]"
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
                  Education Level
                </label>
                <select
                  value={educationLevel}
                  onChange={(e) => setEducationLevel(e.target.value)}
                  className="w-full rounded-xl border px-3 py-2 focus:outline-none focus:border-[#FF6B5E]"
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
            </div>

            {/* Math quick symbol bar */}
            {inputMode === 'math' && (
              <div className="flex flex-wrap items-center gap-1.5 text-xs">
                <span style={{ color: 'var(--muted)' }}>Insert:</span>
                {['√(', 'π', '^2', '^', '∫ ', '∑ ', '÷', '×', '->'].map((sym) => (
                  <button
                    key={sym}
                    type="button"
                    onClick={() => setProblem((p) => `${p}${sym}`)}
                    className="px-2.5 py-1 rounded-lg border font-mono hover:border-[#FF6B5E]"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                  >
                    {sym}
                  </button>
                ))}
              </div>
            )}

            {/* Problem Statement */}
            <div>
              <label className="block text-xs font-medium mb-1.5" style={{ color: 'var(--muted)' }}>
                Problem Statement / Question
              </label>
              <textarea
                rows={4}
                value={problem}
                onChange={(e) => setProblem(e.target.value)}
                placeholder={
                  inputMode === 'math'
                    ? 'e.g. Solve 2x^2 - 5x + 3 = 0 or evaluate sqrt(144) + 2^3'
                    : inputMode === 'code'
                    ? 'Describe the bug, algorithm task, or SQL query goal...'
                    : 'Type your math, physics, chemistry, biology, or computer science problem...'
                }
                className="w-full rounded-xl border px-3.5 py-2.5 text-sm focus:outline-none focus:border-[#FF6B5E]"
                style={{
                  background: 'var(--surface-elevated)',
                  borderColor: 'var(--border)',
                  color: 'var(--foreground)',
                }}
              />
            </div>

            {/* Programming Code Input */}
            {(inputMode === 'code' || subject === 'Computer Science') && (
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <label className="text-xs font-medium" style={{ color: 'var(--muted)' }}>
                    Programming Code (optional)
                  </label>
                  <select
                    value={progLang}
                    onChange={(e) => setProgLang(e.target.value)}
                    className="rounded-lg border px-2.5 py-1 text-xs"
                    style={{
                      background: 'var(--surface-elevated)',
                      borderColor: 'var(--border)',
                      color: 'var(--foreground)',
                    }}
                  >
                    {CODE_LANGUAGES.map((lang) => (
                      <option key={lang} value={lang}>
                        {lang}
                      </option>
                    ))}
                  </select>
                </div>
                <textarea
                  rows={5}
                  value={codeSnippet}
                  onChange={(e) => setCodeSnippet(e.target.value)}
                  placeholder={`Paste your ${progLang} code here for explanation, debugging, and complexity analysis...`}
                  className="w-full rounded-xl border border-neutral-800 bg-[#0D1117] text-neutral-100 font-mono px-3.5 py-2.5 text-xs focus:outline-none focus:border-[#FF6B5E]"
                />
              </div>
            )}

            {/* Image / PDF Upload */}
            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <div className="flex items-center gap-2">
                <input
                  ref={fileInputRef}
                  type="file"
                  multiple
                  accept=".png,.jpg,.jpeg,.webp,.pdf,.docx,.txt,.md"
                  className="hidden"
                  onChange={(e) => handleUploadFile(e.target.files)}
                />
                <button
                  type="button"
                  disabled={uploading}
                  onClick={() => fileInputRef.current?.click()}
                  className="px-3.5 py-2 rounded-xl border text-xs font-semibold inline-flex items-center gap-2 hover:border-[#FF6B5E]"
                  style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                >
                  {uploading ? (
                    <Loader2 className="w-4 h-4 animate-spin" style={{ color: 'var(--accent)' }} />
                  ) : (
                    <ImageIcon className="w-4 h-4" style={{ color: 'var(--accent)' }} />
                  )}
                  {uploading ? 'Extracting...' : 'Upload Image / PDF'}
                </button>
              </div>

              <button
                type="submit"
                disabled={solving || (!problem.trim() && !codeSnippet.trim() && attachmentIds.length === 0)}
                className="px-5 py-2.5 rounded-xl text-white text-sm font-semibold inline-flex items-center gap-2 disabled:opacity-50"
                style={{ background: 'var(--accent)' }}
              >
                {solving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                {solving ? 'Solving Step-by-Step...' : 'Solve Step-by-Step'}
              </button>
            </div>

            {uploadedFiles.length > 0 && (
              <div className="space-y-2 pt-1">
                <div className="flex flex-wrap gap-2">
                  {uploadedFiles.map((f, idx) => (
                    <span
                      key={f.id}
                      className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium"
                      style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
                    >
                      <FileText className="w-3 h-3" />
                      {f.filename}
                      <button
                        type="button"
                        onClick={() => {
                          setAttachmentIds((prev) => prev.filter((_, i) => i !== idx));
                          setUploadedFiles((prev) => prev.filter((_, i) => i !== idx));
                        }}
                      >
                        <X className="w-3 h-3" />
                      </button>
                    </span>
                  ))}
                </div>
                {uploadedFiles.some((f) => f.ocrText) && (
                  <div
                    className="p-3 rounded-xl border text-xs"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                  >
                    <div className="font-semibold mb-1" style={{ color: 'var(--accent)' }}>
                      Extracted Text Preview
                    </div>
                    <p className="line-clamp-3 whitespace-pre-wrap" style={{ color: 'var(--muted)' }}>
                      {uploadedFiles.find((f) => f.ocrText)?.ocrText}
                    </p>
                  </div>
                )}
              </div>
            )}
          </form>

          {/* Solution Output Card */}
          {activeRecord && (
            <div
              className="rounded-2xl border p-6 space-y-5"
              style={{
                background: 'var(--surface)',
                borderColor: 'var(--border)',
                boxShadow: 'var(--card-shadow)',
              }}
            >
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b" style={{ borderColor: 'var(--border)' }}>
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-base font-bold">Step-by-Step Solution</h2>
                  <span
                    className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold"
                    style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
                  >
                    {activeRecord.subject}
                    {activeRecord.topic ? ` • ${activeRecord.topic}` : ''}
                  </span>
                  {activeRecord.verification?.verified && (
                    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-[11px] font-semibold text-emerald-600 dark:text-emerald-400">
                      <CheckCircle2 className="w-3 h-3" /> Verified ({activeRecord.verification.method})
                    </span>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-1.5 text-xs">
                  <button
                    type="button"
                    onClick={handleCopy}
                    className="px-2.5 py-1.5 rounded-lg border font-medium inline-flex items-center gap-1"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                  >
                    {copied ? <Check className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
                    {copied ? 'Copied' : 'Copy'}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleSaveSolution(false)}
                    className="px-2.5 py-1.5 rounded-lg border font-medium inline-flex items-center gap-1"
                    style={
                      activeRecord.is_saved
                        ? { background: 'var(--accent)', borderColor: 'var(--accent)', color: '#FFFFFF' }
                        : { background: 'var(--surface-elevated)', borderColor: 'var(--border)' }
                    }
                  >
                    <Bookmark className="w-3.5 h-3.5" />
                    {activeRecord.is_saved ? 'Saved' : 'Save'}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleSaveSolution(true)}
                    className="px-2.5 py-1.5 rounded-lg border font-medium inline-flex items-center gap-1"
                    style={{
                      background: 'var(--accent-soft)',
                      borderColor: 'var(--accent)',
                      color: 'var(--accent)',
                    }}
                  >
                    <BookmarkPlus className="w-3.5 h-3.5" /> Save as Note
                  </button>
                </div>
              </div>

              <div className="prose prose-neutral dark:prose-invert prose-sm max-w-none">
                <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
                  {activeRecord.solution}
                </ReactMarkdown>
              </div>

              {/* Follow-up Interaction Controls */}
              <div className="pt-4 border-t space-y-3" style={{ borderColor: 'var(--border)' }}>
                <div className="flex flex-wrap items-center gap-1.5 text-xs">
                  {[
                    { action: 'simpler' as const, label: 'Simpler Explanation' },
                    { action: 'alternative' as const, label: 'Alternative Solution' },
                    { action: 'similar' as const, label: 'Generate Similar Problem' },
                    { action: 'why_step' as const, label: 'Why was this step used?' },
                  ].map((btn) => (
                    <button
                      key={btn.action}
                      type="button"
                      disabled={followingUp}
                      onClick={() => handleFollowUp(btn.action, btn.label)}
                      className="px-3 py-1.5 rounded-lg border font-medium flex items-center gap-1 hover:border-[#FF6B5E] disabled:opacity-50"
                      style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                    >
                      <Wand2 className="w-3 h-3" style={{ color: 'var(--accent)' }} />
                      {btn.label}
                    </button>
                  ))}
                </div>

                {activeRecord.follow_ups && activeRecord.follow_ups.length > 0 && (
                  <div className="space-y-2.5 pt-1">
                    {activeRecord.follow_ups.map((fu, i) => (
                      <div
                        key={i}
                        className="p-3.5 rounded-xl border text-xs"
                        style={
                          fu.role === 'user'
                            ? { background: 'var(--accent-soft)', borderColor: 'var(--accent)' }
                            : { background: 'var(--surface-elevated)', borderColor: 'var(--border)' }
                        }
                      >
                        <div className="font-semibold mb-1" style={{ color: fu.role === 'user' ? 'var(--accent)' : 'var(--muted)' }}>
                          {fu.role === 'user' ? 'Your Follow-up' : 'AI Tutor Follow-up'}
                        </div>
                        <div className="prose prose-neutral dark:prose-invert prose-xs max-w-none">
                          <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
                            {fu.content}
                          </ReactMarkdown>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                <div className="flex gap-2">
                  <input
                    type="text"
                    value={followUpInput}
                    onChange={(e) => setFollowUpInput(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleFollowUp('custom')}
                    placeholder="Ask a follow-up question about any step..."
                    disabled={followingUp}
                    className="flex-1 rounded-xl border px-3.5 py-2 text-xs focus:outline-none focus:border-[#FF6B5E]"
                    style={{
                      background: 'var(--surface-elevated)',
                      borderColor: 'var(--border)',
                      color: 'var(--foreground)',
                    }}
                  />
                  <button
                    type="button"
                    onClick={() => handleFollowUp('custom')}
                    disabled={followingUp || !followUpInput.trim()}
                    className="px-4 py-2 rounded-xl text-white text-xs font-semibold flex items-center gap-1.5 disabled:opacity-40"
                    style={{ background: 'var(--accent)' }}
                  >
                    {followingUp ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
                    Ask
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Right Sidebar: Recent Problems & Saved Solutions */}
        <aside
          className="lg:col-span-4 rounded-2xl border p-4 space-y-3"
          style={{
            background: 'var(--surface)',
            borderColor: 'var(--border)',
            boxShadow: 'var(--card-shadow)',
          }}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold flex items-center gap-1.5">
              <History className="w-4 h-4" style={{ color: 'var(--accent)' }} />
              Solution History
            </span>
            <div className="flex gap-1 text-[11px]">
              {(['recent', 'saved'] as const).map((t) => (
                <button
                  key={t}
                  onClick={() => setHistoryTab(t)}
                  className="px-2.5 py-1 rounded-lg capitalize font-medium"
                  style={{
                    background: historyTab === t ? 'var(--accent)' : 'var(--surface-elevated)',
                    color: historyTab === t ? '#FFFFFF' : 'var(--muted)',
                  }}
                >
                  {t} ({t === 'recent' ? historyList.length : savedList.length})
                </button>
              ))}
            </div>
          </div>

          {historyTab === 'recent' && (
            <div className="space-y-2">
              <div className="relative">
                <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2" style={{ color: 'var(--muted)' }} />
                <input
                  type="text"
                  value={historySearch}
                  onChange={(e) => setHistorySearch(e.target.value)}
                  placeholder="Search solved problems..."
                  className="w-full rounded-xl border pl-8 pr-3 py-1.5 text-xs focus:outline-none focus:border-[#FF6B5E]"
                  style={{
                    background: 'var(--surface-elevated)',
                    borderColor: 'var(--border)',
                    color: 'var(--foreground)',
                  }}
                />
              </div>
              <select
                value={historySubject}
                onChange={(e) => setHistorySubject(e.target.value)}
                className="w-full rounded-xl border px-2.5 py-1.5 text-xs"
                style={{
                  background: 'var(--surface-elevated)',
                  borderColor: 'var(--border)',
                  color: 'var(--foreground)',
                }}
              >
                <option value="All">All Subjects</option>
                {Object.keys(SUBJECT_TOPICS)
                  .filter((s) => s !== 'Other')
                  .map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
              </select>
            </div>
          )}

          <div className="space-y-2 max-h-[540px] overflow-y-auto pr-0.5">
            {displayedList.length === 0 ? (
              <p className="text-xs py-8 text-center" style={{ color: 'var(--muted)' }}>
                {historyTab === 'saved' ? 'No saved solutions yet.' : 'No solved problems recorded yet.'}
              </p>
            ) : (
              displayedList.map((item) => {
                const isSelected = activeRecord?.id === item.id;
                return (
                  <div
                    key={item.id}
                    onClick={() => setActiveRecord(item)}
                    className="p-3 rounded-xl border cursor-pointer transition-colors"
                    style={{
                      background: isSelected ? 'var(--accent-soft)' : 'var(--surface-elevated)',
                      borderColor: isSelected ? 'var(--accent)' : 'var(--border)',
                    }}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-[11px] font-semibold" style={{ color: 'var(--accent)' }}>
                        {item.subject}
                        {item.topic ? ` • ${item.topic}` : ''}
                      </span>
                      <button
                        type="button"
                        onClick={(e) => handleDeleteHistory(item.id, e)}
                        className="opacity-60 hover:text-red-500"
                        title="Delete"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                    <p className="text-xs font-medium mt-1 line-clamp-2">{item.problem_text}</p>
                  </div>
                );
              })
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}
