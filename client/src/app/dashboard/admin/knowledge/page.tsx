'use client';

import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { useAuthStore } from '@/store/authStore';
import {
  Activity, AlertTriangle, BookOpen, CheckCircle2, Database, FileText,
  Loader2, Play, RefreshCw, ShieldAlert, ThumbsUp, Trash2, Upload, XCircle
} from 'lucide-react';

interface KnowledgeDoc {
  id: string;
  title: string;
  filename: string;
  file_type: string;
  education_level: string;
  subject: string;
  topic?: string;
  source?: string;
  is_approved: boolean;
  indexing_status: string;
  error_message?: string | null;
  total_pages: number;
  chunk_count: number;
  created_at: string;
}

interface FeedbackItem {
  id: string;
  message_id: string;
  feedback_type: string;
  rating: number;
  comment?: string;
  reviewed: boolean;
  message_excerpt: string;
  created_at: string;
}

interface EvalRun {
  id: string;
  dataset_size: number;
  retrieval_accuracy: number;
  citation_accuracy: number;
  relevance_score: number;
  avg_latency_ms: number;
  provider_used?: string;
  created_at: string;
}

interface DashboardData {
  documents: {
    total: number;
    indexed: number;
    failed: number;
    approved: number;
    items: KnowledgeDoc[];
  };
  categories: string[];
  category_counts: Record<string, number>;
  ai_status: {
    active_provider: string | null;
    active_model: string | null;
  };
  usage: {
    total_requests: number;
    total_tokens: number;
  };
  feedback: {
    total: number;
    helpful_rate_percent: number | null;
    by_type: Record<string, number>;
  };
  evaluations: EvalRun[];
}

export default function AdminKnowledgeDashboardPage() {
  const { user, openAuthModal } = useAuthStore();
  const [data, setData] = useState<DashboardData | null>(null);
  const [feedbackItems, setFeedbackItems] = useState<FeedbackItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Upload form
  const [title, setTitle] = useState('');
  const [educationLevel, setEducationLevel] = useState('Secondary education');
  const [subject, setSubject] = useState('');
  const [topic, setTopic] = useState('');
  const [source, setSource] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [evaluating, setEvaluating] = useState(false);

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [dashRes, fbRes] = await Promise.all([
        api.get('/knowledge/dashboard'),
        api.get('/knowledge/feedback'),
      ]);
      setData(dashRes.data);
      setFeedbackItems(fbRes.data?.items || []);
    } catch (err: unknown) {
      const status = (err as { response?: { status?: number } })?.response?.status;
      if (status === 403) {
        setError('Administrator access is required to manage the Educational Knowledge Base.');
      } else {
        setError('Failed to load Admin Knowledge Dashboard.');
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [user?.role]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !title.trim()) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('title', title.trim());
      fd.append('education_level', educationLevel);
      fd.append('subject', subject.trim() || 'General');
      if (topic.trim()) fd.append('topic', topic.trim());
      if (source.trim()) fd.append('source', source.trim());
      await api.post('/knowledge/documents/upload', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setTitle('');
      setSubject('');
      setTopic('');
      setSource('');
      setFile(null);
      await loadAll();
    } catch (err) {
      console.error('Upload failed:', err);
    } finally {
      setUploading(false);
    }
  };

  const handleToggleApprove = async (doc: KnowledgeDoc) => {
    await api.post(`/knowledge/documents/${doc.id}/approve`, { is_approved: !doc.is_approved });
    await loadAll();
  };

  const handleReprocess = async (id: string) => {
    await api.post(`/knowledge/documents/${id}/reprocess`);
    await loadAll();
  };

  const handleDelete = async (id: string) => {
    await api.delete(`/knowledge/documents/${id}`);
    await loadAll();
  };

  const handleReviewFeedback = async (id: string) => {
    await api.post(`/knowledge/feedback/${id}/review`, { reviewed: true });
    await loadAll();
  };

  const handleRunEvaluation = async () => {
    setEvaluating(true);
    try {
      await api.post('/knowledge/evaluate', { run_llm: false });
      await loadAll();
    } finally {
      setEvaluating(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96 text-slate-300 gap-3">
        <Loader2 className="w-6 h-6 animate-spin text-indigo-400" />
        <span>Loading Knowledge &amp; Quality Dashboard...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-xl mx-auto mt-16 p-6 rounded-2xl bg-rose-950/30 border border-rose-500/40 text-rose-100 space-y-4">
        <div className="flex items-center gap-3">
          <ShieldAlert className="w-6 h-6 text-rose-400" />
          <h2 className="text-lg font-semibold">Access Restricted</h2>
        </div>
        <p className="text-sm text-rose-200/90">{error}</p>
        <button
          onClick={openAuthModal}
          className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium"
        >
          Sign in as Administrator
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6 text-slate-100 max-w-6xl mx-auto pb-12">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
            <Database className="w-6 h-6 text-indigo-400" />
            Admin Knowledge &amp; Quality Dashboard
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Manage approved educational materials, RAG indexing status, student feedback quality reports, and measurable evaluations.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleRunEvaluation}
            disabled={evaluating}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-xs font-medium flex items-center gap-2"
          >
            {evaluating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            Run Evaluation
          </button>
          <button
            onClick={loadAll}
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium flex items-center gap-2"
          >
            <RefreshCw className="w-4 h-4" /> Refresh
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400 flex items-center gap-1.5">
            <FileText className="w-3.5 h-3.5 text-indigo-400" /> Knowledge Documents
          </div>
          <div className="text-2xl font-bold text-white mt-1.5">{data?.documents.total || 0}</div>
          <div className="text-xs text-slate-400 mt-0.5">
            {data?.documents.indexed || 0} indexed • {data?.documents.approved || 0} approved • {data?.documents.failed || 0} failed
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400 flex items-center gap-1.5">
            <Activity className="w-3.5 h-3.5 text-emerald-400" /> Active AI Provider
          </div>
          <div className="text-xl font-bold text-white mt-1.5 uppercase">
            {data?.ai_status.active_provider || 'None'}
          </div>
          <div className="text-xs text-slate-400 mt-0.5 truncate">
            Model: {data?.ai_status.active_model || 'Not configured'}
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400 flex items-center gap-1.5">
            <ThumbsUp className="w-3.5 h-3.5 text-amber-400" /> Response Quality
          </div>
          <div className="text-2xl font-bold text-white mt-1.5">
            {data?.feedback.helpful_rate_percent !== null && data?.feedback.helpful_rate_percent !== undefined
              ? `${data.feedback.helpful_rate_percent}%`
              : 'No Feedback'}
          </div>
          <div className="text-xs text-slate-400 mt-0.5">
            {data?.feedback.total || 0} student ratings recorded
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400 flex items-center gap-1.5">
            <BookOpen className="w-3.5 h-3.5 text-purple-400" /> AI Usage
          </div>
          <div className="text-2xl font-bold text-white mt-1.5">
            {(data?.usage.total_tokens || 0).toLocaleString()}
          </div>
          <div className="text-xs text-slate-400 mt-0.5">
            Tokens across {data?.usage.total_requests || 0} requests
          </div>
        </div>
      </div>

      {/* Upload Educational Material */}
      <form onSubmit={handleUpload} className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 space-y-4">
        <h2 className="font-semibold text-white flex items-center gap-2 text-sm">
          <Upload className="w-4 h-4 text-indigo-400" />
          Upload Approved Educational Material (PDF, DOCX, PPTX, TXT)
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
          <input
            type="text"
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Document Title (e.g. NCERT Class 10 Science)"
            className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
          />
          <select
            value={educationLevel}
            onChange={(e) => setEducationLevel(e.target.value)}
            className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
          >
            {(data?.categories || []).map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
          <input
            type="text"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            placeholder="Subject (e.g. Physics, Math)"
            className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
          />
          <input
            type="text"
            value={source}
            onChange={(e) => setSource(e.target.value)}
            placeholder="Source / Author (optional)"
            className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white"
          />
          <input
            type="file"
            required
            accept=".pdf,.docx,.doc,.pptx,.ppt,.txt,.md"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="bg-slate-950 border border-slate-800 rounded-xl px-2.5 py-1.5 text-slate-300"
          />
        </div>
        <div className="flex justify-between items-center">
          <span className="text-[11px] text-slate-400">
            Uploaded documents remain unverified until explicitly approved by an administrator.
          </span>
          <button
            type="submit"
            disabled={uploading || !file || !title.trim()}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white text-xs font-medium flex items-center gap-2"
          >
            {uploading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Upload className="w-3.5 h-3.5" />}
            Upload &amp; Index
          </button>
        </div>
      </form>

      {/* Documents List */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-800 font-semibold text-sm text-white">
          Knowledge Library Documents
        </div>
        {(!data?.documents.items || data.documents.items.length === 0) ? (
          <div className="p-6 text-sm text-slate-400">No educational documents uploaded yet.</div>
        ) : (
          <div className="divide-y divide-slate-800">
            {data.documents.items.map((doc) => (
              <div key={doc.id} className="p-4 flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs">
                <div className="space-y-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-white text-sm">{doc.title}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">{doc.education_level}</span>
                    <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300">{doc.subject}</span>
                    {doc.is_approved ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300">
                        <CheckCircle2 className="w-3 h-3" /> Approved
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300">
                        <AlertTriangle className="w-3 h-3" /> Pending Approval
                      </span>
                    )}
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-400">
                      Status: {doc.indexing_status} ({doc.chunk_count} chunks)
                    </span>
                  </div>
                  {doc.error_message && (
                    <div className="text-rose-400 flex items-center gap-1">
                      <XCircle className="w-3.5 h-3.5" /> {doc.error_message}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleToggleApprove(doc)}
                    className={`px-3 py-1.5 rounded-lg font-medium ${
                      doc.is_approved ? 'bg-slate-800 text-slate-300 hover:bg-slate-700' : 'bg-emerald-600 text-white hover:bg-emerald-500'
                    }`}
                  >
                    {doc.is_approved ? 'Unapprove' : 'Approve'}
                  </button>
                  <button
                    onClick={() => handleReprocess(doc.id)}
                    className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200"
                  >
                    Reprocess
                  </button>
                  <button
                    onClick={() => handleDelete(doc.id)}
                    className="p-1.5 rounded-lg bg-slate-800 hover:bg-rose-600/30 text-rose-400"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Evaluation Runs & Student Feedback */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-800 font-semibold text-sm text-white">
            Measured Quality Evaluations
          </div>
          {(!data?.evaluations || data.evaluations.length === 0) ? (
            <div className="p-5 text-xs text-slate-400">Click &quot;Run Evaluation&quot; above to measure retrieval, citation accuracy, and latency.</div>
          ) : (
            <div className="divide-y divide-slate-800 text-xs">
              {data.evaluations.map((ev) => (
                <div key={ev.id} className="p-4 flex items-center justify-between gap-2">
                  <div>
                    <div className="font-semibold text-white">
                      Retrieval: {ev.retrieval_accuracy}% • Citations: {ev.citation_accuracy}% • Relevance: {ev.relevance_score}%
                    </div>
                    <div className="text-slate-400 mt-0.5">
                      {ev.dataset_size} test items • Avg {ev.avg_latency_ms} ms • {ev.provider_used}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-800 font-semibold text-sm text-white">
            Student Feedback Queue (Reviewed Before Use)
          </div>
          {feedbackItems.length === 0 ? (
            <div className="p-5 text-xs text-slate-400">No student feedback submitted yet.</div>
          ) : (
            <div className="divide-y divide-slate-800 text-xs max-h-72 overflow-y-auto">
              {feedbackItems.map((fb) => (
                <div key={fb.id} className="p-4 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="px-2 py-0.5 rounded bg-slate-800 font-mono text-indigo-300">{fb.feedback_type}</span>
                      {fb.reviewed && <span className="text-emerald-400">Reviewed</span>}
                    </div>
                    <div className="text-slate-300 truncate mt-1">{fb.message_excerpt}</div>
                  </div>
                  {!fb.reviewed && (
                    <button
                      onClick={() => handleReviewFeedback(fb.id)}
                      className="px-2.5 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white flex-shrink-0"
                    >
                      Mark Reviewed
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
