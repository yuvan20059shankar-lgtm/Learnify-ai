'use client';

import React, { useState, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import api from '@/lib/api';
import {
  Sparkles, Pin, FileText, Trash2, Download, Copy, Check,
  Edit3, Save, Loader2, Eye, Search, Calendar, Upload, AlertTriangle, Pencil
} from 'lucide-react';

interface GeneratedNote {
  id: string;
  title: string;
  style: string;
  unit?: string | null;
  topic?: string | null;
  difficulty: string;
  content_markdown: string;
  is_pinned: boolean;
  tags?: string | null;
  created_at: string;
  updated_at: string;
}

interface Subject {
  id: string;
  name: string;
  code: string;
}

interface ConversationSummary {
  id: string;
  title: string;
}

const NOTE_STYLES = [
  'Short revision notes',
  'Detailed study notes',
  'Beginner-friendly notes',
  'Exam-oriented notes',
  'Chapter-wise notes',
  'Point-wise notes',
  'Formula sheets',
  'Concept summaries',
  'Quick last-minute revision notes',
];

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

const IMPROVE_ACTIONS = [
  { id: 'simplify', label: 'Simplify' },
  { id: 'expand', label: 'Expand' },
  { id: 'add_examples', label: 'Add Examples' },
  { id: 'explain_terms', label: 'Explain Terms' },
  { id: 'summarize', label: 'Summarize' },
  { id: 'highlight', label: 'Highlight Key Points' },
  { id: 'to_table', label: 'Convert to Table' },
  { id: 'revision_material', label: 'Generate Revision' },
];

export default function SmartNotesPage() {
  const [notes, setNotes] = useState<GeneratedNote[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [selectedNote, setSelectedNote] = useState<GeneratedNote | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [improving, setImproving] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState('');
  const [noteFilter, setNoteFilter] = useState<'all' | 'favourites' | 'recent'>('all');
  const [copied, setCopied] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [editContent, setEditContent] = useState('');
  const [renamingTitle, setRenamingTitle] = useState(false);
  const [titleDraft, setTitleDraft] = useState('');

  // Generation Form State
  const [sourceMode, setSourceMode] = useState<'topic' | 'question' | 'file' | 'conversation'>('topic');
  const [subjectName, setSubjectName] = useState('General Studies');
  const [selectedSubjectId, setSelectedSubjectId] = useState('');
  const [topic, setTopic] = useState('');
  const [questionText, setQuestionText] = useState('');
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [selectedConvId, setSelectedConvId] = useState('');
  const [allowConvSource, setAllowConvSource] = useState(false);
  const [unit, setUnit] = useState('');
  const [style, setStyle] = useState('Detailed study notes');
  const [difficulty, setDifficulty] = useState('Medium');
  const [educationLevel, setEducationLevel] = useState('High school');

  const fetchNotes = useCallback(async (search = searchQuery) => {
    try {
      setLoading(true);
      const params: Record<string, string> = {};
      if (search.trim()) params.search = search.trim();
      const [notesRes, subjectsRes, convsRes] = await Promise.all([
        api.get('/notes', { params }),
        api.get('/subjects').catch(() => ({ data: [] })),
        api.get('/ai/conversations').catch(() => ({ data: [] })),
      ]);
      setNotes(notesRes.data || []);
      setSubjects(subjectsRes.data || []);
      setConversations(convsRes.data || []);
      if (notesRes.data?.length > 0 && !selectedNote) {
        setSelectedNote(notesRes.data[0]);
        setEditContent(notesRes.data[0].content_markdown);
        setTitleDraft(notesRes.data[0].title);
      }
    } catch (err) {
      console.warn('Failed to fetch notes:', err);
    } finally {
      setLoading(false);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchQuery]);

  useEffect(() => {
    const t = setTimeout(() => fetchNotes(searchQuery), 250);
    return () => clearTimeout(t);
  }, [searchQuery, fetchNotes]);

  const selectNote = (n: GeneratedNote) => {
    setSelectedNote(n);
    setEditContent(n.content_markdown);
    setTitleDraft(n.title);
    setIsEditing(false);
    setRenamingTitle(false);
  };

  const handleGenerateNote = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setStatusMsg(null);
    setGenerating(true);

    try {
      let res;
      if (sourceMode === 'file') {
        if (!uploadFile) {
          setErrorMsg('Please select a PDF, DOCX, PPTX, or TXT file.');
          setGenerating(false);
          return;
        }
        const fd = new FormData();
        fd.append('file', uploadFile);
        fd.append('subject', subjectName);
        fd.append('topic', topic.trim());
        fd.append('style', style);
        fd.append('difficulty', difficulty);
        fd.append('education_level', educationLevel);
        res = await api.post('/notes/generate-from-file', fd, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
      } else {
        if (sourceMode === 'conversation' && (!selectedConvId || !allowConvSource)) {
          setErrorMsg('Select a conversation and check the permission box to generate notes from it.');
          setGenerating(false);
          return;
        }
        res = await api.post('/notes/generate', {
          subject: subjectName,
          topic: topic.trim(),
          question: sourceMode === 'question' ? questionText.trim() : null,
          style,
          difficulty,
          education_level: educationLevel,
          unit: unit.trim() || null,
          subject_id: selectedSubjectId || null,
          conversation_id: sourceMode === 'conversation' ? selectedConvId : null,
          allow_conversation_source: sourceMode === 'conversation' ? allowConvSource : false,
        });
      }

      setNotes((prev) => [res.data, ...prev]);
      selectNote(res.data);
      setTopic('');
      setQuestionText('');
      setUploadFile(null);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setErrorMsg(detail || 'Failed to generate notes. Ensure an AI provider is configured.');
    } finally {
      setGenerating(false);
    }
  };

  const handleSaveEdit = async () => {
    if (!selectedNote) return;
    const res = await api.put(`/notes/${selectedNote.id}`, {
      title: titleDraft.trim() || selectedNote.title,
      content_markdown: editContent,
    });
    setNotes((prev) => prev.map((n) => (n.id === res.data.id ? res.data : n)));
    selectNote(res.data);
    setStatusMsg('Note saved.');
  };

  const handleRename = async () => {
    if (!selectedNote || !titleDraft.trim()) {
      setRenamingTitle(false);
      return;
    }
    const res = await api.put(`/notes/${selectedNote.id}`, { title: titleDraft.trim() });
    setNotes((prev) => prev.map((n) => (n.id === res.data.id ? res.data : n)));
    selectNote(res.data);
  };

  const handleTogglePin = async (note: GeneratedNote) => {
    const res = await api.put(`/notes/${note.id}`, { is_pinned: !note.is_pinned });
    setNotes((prev) => prev.map((n) => (n.id === res.data.id ? res.data : n)));
    if (selectedNote?.id === note.id) setSelectedNote(res.data);
  };

  const handleDeleteNote = async (id: string) => {
    await api.delete(`/notes/${id}`);
    const remaining = notes.filter((n) => n.id !== id);
    setNotes(remaining);
    if (selectedNote?.id === id) {
      if (remaining.length > 0) selectNote(remaining[0]);
      else setSelectedNote(null);
    }
  };

  const handleImprove = async (action: string) => {
    if (!selectedNote || improving) return;
    setImproving(true);
    setErrorMsg(null);
    try {
      const res = await api.post(`/notes/${selectedNote.id}/improve`, { action });
      setNotes((prev) => prev.map((n) => (n.id === res.data.id ? res.data : n)));
      selectNote(res.data);
      setStatusMsg(`Applied AI improvement: ${action.replace('_', ' ')}`);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setErrorMsg(detail || 'Failed to improve note.');
    } finally {
      setImproving(false);
    }
  };

  const handleExportPdf = async () => {
    if (!selectedNote) return;
    const res = await api.get(`/notes/${selectedNote.id}/export-pdf`, { responseType: 'blob' });
    const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = `${selectedNote.title.replace(/[^a-z0-9]/gi, '_')}.pdf`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const handleScheduleRevision = async () => {
    if (!selectedNote) return;
    const res = await api.post(`/notes/${selectedNote.id}/schedule-revision`);
    setStatusMsg(`Scheduled revision in Study Planner for ${res.data.scheduled_date}.`);
  };

  const handleCopy = () => {
    if (!selectedNote) return;
    navigator.clipboard.writeText(selectedNote.content_markdown);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="space-y-6 text-slate-100 max-w-7xl mx-auto pb-12">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-indigo-400" />
            AI Smart Notes Generator
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Generate structured, level-adapted study notes from topics, questions, PDF/DOCX/PPTX files, or AI Tutor chats.
          </p>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-200 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-rose-400 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}
      {statusMsg && (
        <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-200">
          {statusMsg}
        </div>
      )}

      {/* Generator Form */}
      <form onSubmit={handleGenerateNote} className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap gap-2">
          {([
            { id: 'topic', label: 'From Topic / Syllabus' },
            { id: 'question', label: 'From Question' },
            { id: 'file', label: 'From PDF / DOCX / PPTX' },
            { id: 'conversation', label: 'From AI Tutor Chat' },
          ] as const).map((m) => (
            <button
              key={m.id}
              type="button"
              onClick={() => setSourceMode(m.id)}
              className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition-colors ${
                sourceMode === m.id
                  ? 'bg-indigo-600 border-indigo-500 text-white'
                  : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white'
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          <div>
            <label className="block text-slate-400 mb-1">Subject</label>
            <input
              type="text"
              value={subjectName}
              onChange={(e) => setSubjectName(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Education Level</label>
            <select
              value={educationLevel}
              onChange={(e) => setEducationLevel(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
            >
              {EDUCATION_LEVELS.map((lvl) => (
                <option key={lvl} value={lvl}>{lvl}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Note Style</label>
            <select
              value={style}
              onChange={(e) => setStyle(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
            >
              {NOTE_STYLES.map((st) => (
                <option key={st} value={st}>{st}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Saved Subject (Optional)</label>
            <select
              value={selectedSubjectId}
              onChange={(e) => {
                setSelectedSubjectId(e.target.value);
                const found = subjects.find((s) => s.id === e.target.value);
                if (found) setSubjectName(found.name);
              }}
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
            >
              <option value="">None</option>
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          <input
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Topic / Chapter (e.g. Photosynthesis, Quadratic Equations)"
            className="md:col-span-2 bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
          />
          <input
            type="text"
            value={unit}
            onChange={(e) => setUnit(e.target.value)}
            placeholder="Unit / Chapter # (optional)"
            className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
          />
        </div>

        {sourceMode === 'question' && (
          <textarea
            rows={2}
            value={questionText}
            onChange={(e) => setQuestionText(e.target.value)}
            placeholder="Enter the specific question to build study notes around..."
            className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white"
          />
        )}

        {sourceMode === 'file' && (
          <div className="flex items-center gap-3 text-xs">
            <Upload className="w-4 h-4 text-indigo-400" />
            <input
              type="file"
              accept=".pdf,.docx,.doc,.pptx,.ppt,.txt,.md"
              onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
              className="text-slate-300"
            />
          </div>
        )}

        {sourceMode === 'conversation' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 items-center text-xs">
            <select
              value={selectedConvId}
              onChange={(e) => setSelectedConvId(e.target.value)}
              className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
            >
              <option value="">Select AI Tutor Conversation...</option>
              {conversations.map((c) => (
                <option key={c.id} value={c.id}>{c.title}</option>
              ))}
            </select>
            <label className="flex items-center gap-2 text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={allowConvSource}
                onChange={(e) => setAllowConvSource(e.target.checked)}
              />
              <span>I grant permission to use this conversation to generate study notes.</span>
            </label>
          </div>
        )}

        <div className="flex items-center justify-between">
          <select
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value)}
            className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-1.5 text-xs text-slate-300"
          >
            <option value="Beginner">Beginner</option>
            <option value="Medium">Intermediate</option>
            <option value="Advanced">Advanced</option>
          </select>
          <button
            type="submit"
            disabled={generating}
            className="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-xs font-semibold flex items-center gap-2"
          >
            {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            Generate AI Notes
          </button>
        </div>
      </form>

      {/* Main Split View: Saved Notes List + Editor/Preview */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <aside className="lg:col-span-4 bg-slate-900/80 border border-slate-800 rounded-2xl p-4 space-y-3 h-fit">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search saved notes..."
              className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-8 pr-3 py-2 text-xs text-white"
            />
          </div>

          <div className="grid grid-cols-3 gap-1 bg-slate-950 p-1 rounded-xl border border-slate-800 text-[11px]">
            {(
              [
                { id: 'all', label: 'All' },
                { id: 'favourites', label: 'Favourites' },
                { id: 'recent', label: 'Recent' },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setNoteFilter(tab.id)}
                className={`py-1 rounded-lg font-medium transition-colors ${
                  noteFilter === tab.id ? 'bg-[#FF6B5E] text-white' : 'text-slate-400 hover:text-white'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {loading ? (
            <div className="py-8 text-center text-xs text-slate-400">Loading notes...</div>
          ) : notes.length === 0 ? (
            <div className="py-8 text-center text-xs text-slate-500">No saved notes yet. Generate your first note above!</div>
          ) : (
            <div className="space-y-1.5 max-h-[540px] overflow-y-auto">
              {(noteFilter === 'favourites'
                ? notes.filter((n) => n.is_pinned)
                : noteFilter === 'recent'
                ? [...notes].sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()).slice(0, 10)
                : notes
              ).map((n) => (
                <div
                  key={n.id}
                  onClick={() => selectNote(n)}
                  className={`p-3 rounded-xl cursor-pointer border transition-colors ${
                    selectedNote?.id === n.id
                      ? 'bg-indigo-600/20 border-indigo-500/40'
                      : 'bg-slate-950/60 border-slate-800 hover:bg-slate-800/60'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="text-xs font-semibold text-white truncate">{n.title}</div>
                      <div className="text-[11px] text-slate-400 mt-0.5">{n.style} • {n.difficulty}</div>
                    </div>
                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={(e) => { e.stopPropagation(); handleTogglePin(n); }}
                        className={`p-1 rounded ${n.is_pinned ? 'text-amber-400' : 'text-slate-500 hover:text-white'}`}
                      >
                        <Pin className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={(e) => { e.stopPropagation(); handleDeleteNote(n.id); }}
                        className="p-1 rounded text-slate-500 hover:text-rose-400"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </aside>

        <section className="lg:col-span-8 bg-slate-900/80 border border-slate-800 rounded-2xl p-5 space-y-4">
          {!selectedNote ? (
            <div className="py-20 text-center text-sm text-slate-500 flex flex-col items-center gap-2">
              <FileText className="w-8 h-8 text-slate-600" />
              Select or generate a study note to view, edit, or export.
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-800">
                <div className="flex items-center gap-2 min-w-0 flex-1">
                  {renamingTitle ? (
                    <input
                      autoFocus
                      value={titleDraft}
                      onChange={(e) => setTitleDraft(e.target.value)}
                      onBlur={handleRename}
                      onKeyDown={(e) => e.key === 'Enter' && handleRename()}
                      className="bg-slate-950 border border-indigo-500 rounded-lg px-2.5 py-1 text-sm text-white w-full"
                    />
                  ) : (
                    <>
                      <h2 className="text-lg font-bold text-white truncate">{selectedNote.title}</h2>
                      <button onClick={() => setRenamingTitle(true)} title="Rename" className="text-slate-400 hover:text-white">
                        <Pencil className="w-3.5 h-3.5" />
                      </button>
                    </>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-1.5 text-xs">
                  <button
                    onClick={() => setIsEditing((v) => !v)}
                    className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 flex items-center gap-1"
                  >
                    {isEditing ? <Eye className="w-3.5 h-3.5" /> : <Edit3 className="w-3.5 h-3.5" />}
                    {isEditing ? 'Preview' : 'Edit'}
                  </button>
                  {isEditing && (
                    <button
                      onClick={handleSaveEdit}
                      className="px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white flex items-center gap-1"
                    >
                      <Save className="w-3.5 h-3.5" /> Save
                    </button>
                  )}
                  <button onClick={handleCopy} className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 flex items-center gap-1">
                    {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                    {copied ? 'Copied' : 'Copy'}
                  </button>
                  <button onClick={handleExportPdf} className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 flex items-center gap-1">
                    <Download className="w-3.5 h-3.5" /> PDF
                  </button>
                  <button onClick={handleScheduleRevision} className="px-2.5 py-1.5 rounded-lg bg-indigo-600/20 border border-indigo-500/30 text-indigo-300 hover:bg-indigo-600/30 flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5" /> Schedule Revision
                  </button>
                </div>
              </div>

              {/* AI Note Improvement Toolbar */}
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-[11px] text-slate-400 mr-1">AI Improve:</span>
                {IMPROVE_ACTIONS.map((act) => (
                  <button
                    key={act.id}
                    disabled={improving}
                    onClick={() => handleImprove(act.id)}
                    className="px-2.5 py-1 rounded-full bg-slate-950 hover:bg-slate-800 border border-slate-800 hover:border-indigo-500/40 text-[11px] text-slate-300 hover:text-white disabled:opacity-50"
                  >
                    {act.label}
                  </button>
                ))}
                {improving && <Loader2 className="w-3.5 h-3.5 animate-spin text-indigo-400 ml-1" />}
              </div>

              {isEditing ? (
                <textarea
                  rows={18}
                  value={editContent}
                  onChange={(e) => setEditContent(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl p-4 text-sm font-mono text-slate-100 focus:outline-none focus:border-indigo-500"
                />
              ) : (
                <div className="prose prose-invert prose-sm max-w-none leading-relaxed">
                  <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
                    {selectedNote.content_markdown}
                  </ReactMarkdown>
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
