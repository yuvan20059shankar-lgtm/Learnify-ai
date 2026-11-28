'use client';

import React, { useState, useEffect, useRef, useMemo } from 'react';
import Link from 'next/link';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import api from '@/lib/api';
import {
  Upload, FileText, Send, Trash2, CheckCircle2, AlertCircle,
  Sparkles, Loader2, Eye, Pencil, RefreshCw, BookmarkPlus, GitCompare, X,
  Search, ChevronLeft, ChevronRight, ZoomIn, ZoomOut, BookOpen
} from 'lucide-react';

interface AcademicDocument {
  id: string;
  filename: string;
  file_type: string;
  file_size: number;
  total_pages: number;
  status: string;
  summary?: string;
  created_at: string;
}

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  pages_cited?: number[];
}

interface PreviewChunk {
  chunk_index: number;
  page_number: number;
  content: string;
}

const ALLOWED_EXTS = ['.pdf', '.pptx', '.ppt', '.docx', '.doc', '.txt', '.md'];
const MAX_FILE_BYTES = 25 * 1024 * 1024;

const AI_TOOLS: { type: string; label: string }[] = [
  { type: 'complete', label: 'Summary' },
  { type: 'key_points', label: 'Key Points' },
  { type: 'definitions', label: 'Definitions' },
  { type: 'formulas', label: 'Formulas' },
  { type: 'revision', label: 'Revision Notes' },
  { type: 'questions', label: 'Practice Qs' },
  { type: 'flashcards', label: 'Flashcards' },
];

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<AcademicDocument[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<AcademicDocument | null>(null);
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState('');
  const [asking, setAsking] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [statusNotice, setStatusNotice] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  // Library search & filter
  const [docSearch, setDocSearch] = useState('');
  const [docFilter, setDocFilter] = useState<'all' | 'recent' | 'processed'>('all');

  // Rename state
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameDraft, setRenameDraft] = useState('');

  // Document Viewer & In-Doc Search state
  const [showPreview, setShowPreview] = useState(false);
  const [previewChunks, setPreviewChunks] = useState<PreviewChunk[]>([]);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [viewerPage, setViewerPage] = useState(1);
  const [viewerZoom, setViewerZoom] = useState(100);
  const [inDocSearch, setInDocSearch] = useState('');
  const [inDocMatches, setInDocMatches] = useState<PreviewChunk[] | null>(null);
  const [searchingDoc, setSearchingDoc] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const fetchDocuments = async () => {
    try {
      setLoading(true);
      const res = await api.get('/documents');
      const list: AcademicDocument[] = res.data || [];
      setDocuments(list);
      if (list.length > 0 && !selectedDoc) {
        setSelectedDoc(list[0]);
      }
    } catch (err) {
      console.error('Failed to load documents:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, asking]);

  const filteredDocuments = useMemo(() => {
    const q = docSearch.trim().toLowerCase();
    let list = documents;
    if (docFilter === 'processed') {
      list = list.filter((d) => d.status === 'indexed');
    } else if (docFilter === 'recent') {
      list = [...list].sort(
        (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
      ).slice(0, 8);
    }
    if (q) {
      list = list.filter(
        (d) =>
          d.filename.toLowerCase().includes(q) ||
          d.file_type.toLowerCase().includes(q)
      );
    }
    return list;
  }, [documents, docSearch, docFilter]);

  const formatFileSize = (bytes: number) => {
    if (!bytes) return '0 B';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const uploadFiles = async (files: FileList | File[]) => {
    const fileArr = Array.from(files);
    if (fileArr.length === 0) return;

    setUploadError(null);
    setStatusNotice(null);

    for (const f of fileArr) {
      const ext = f.name.includes('.') ? `.${f.name.split('.').pop()?.toLowerCase()}` : '';
      if (!ALLOWED_EXTS.includes(ext)) {
        setUploadError(`Unsupported file "${f.name}". Allowed: PDF, DOCX, PPTX, TXT, MD.`);
        return;
      }
      if (f.size === 0) {
        setUploadError(`File "${f.name}" is empty.`);
        return;
      }
      if (f.size > MAX_FILE_BYTES) {
        setUploadError(`File "${f.name}" exceeds the 25 MB limit.`);
        return;
      }
    }

    setUploading(true);
    const uploaded: AcademicDocument[] = [];
    try {
      for (let i = 0; i < fileArr.length; i++) {
        const f = fileArr[i];
        setUploadProgress(`Uploading & indexing ${i + 1}/${fileArr.length}: ${f.name}`);
        const fd = new FormData();
        fd.append('file', f);
        const res = await api.post('/documents/upload', fd, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
        uploaded.push(res.data);
      }
      setDocuments((prev) => [...uploaded, ...prev]);
      if (uploaded[0]) {
        setSelectedDoc(uploaded[0]);
        setMessages([
          {
            id: `init-${Date.now()}`,
            role: 'assistant',
            content: `Uploaded **${uploaded[0].filename}** (${uploaded[0].total_pages} page(s), status: \`${uploaded[0].status}\`). Ask any question or choose an AI tool above.`,
          },
        ]);
      }
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setUploadError(detail || 'Failed to upload document.');
    } finally {
      setUploading(false);
      setUploadProgress('');
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) await uploadFiles(e.target.files);
  };

  const handleDrop = async (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files?.length) {
      await uploadFiles(e.dataTransfer.files);
    }
  };

  const handleRename = async (id: string) => {
    if (!renameDraft.trim()) {
      setRenamingId(null);
      return;
    }
    try {
      const res = await api.patch(`/documents/${id}`, { filename: renameDraft.trim() });
      setDocuments((prev) => prev.map((d) => (d.id === id ? res.data : d)));
      if (selectedDoc?.id === id) setSelectedDoc(res.data);
    } finally {
      setRenamingId(null);
    }
  };

  const handleRetry = async (id: string) => {
    const res = await api.post(`/documents/${id}/retry`);
    setDocuments((prev) => prev.map((d) => (d.id === id ? res.data : d)));
    if (selectedDoc?.id === id) setSelectedDoc(res.data);
  };

  const handleDelete = async (id: string) => {
    await api.delete(`/documents/${id}`);
    const rem = documents.filter((d) => d.id !== id);
    setDocuments(rem);
    setCompareIds((prev) => prev.filter((x) => x !== id));
    if (selectedDoc?.id === id) {
      setSelectedDoc(rem[0] || null);
      setMessages([]);
    }
  };

  const handleOpenPreview = async (targetPage = 1) => {
    if (!selectedDoc) return;
    setShowPreview(true);
    setPreviewLoading(true);
    setViewerPage(targetPage);
    setInDocSearch('');
    setInDocMatches(null);
    try {
      const res = await api.get(`/documents/${selectedDoc.id}/preview`, { params: { limit: 200 } });
      setPreviewChunks(res.data?.chunks || []);
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleInDocSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!selectedDoc) return;
    const term = inDocSearch.trim();
    if (!term) {
      setInDocMatches(null);
      return;
    }
    setSearchingDoc(true);
    try {
      const res = await api.get(`/documents/${selectedDoc.id}/search`, { params: { q: term } });
      setInDocMatches(res.data?.matches || []);
    } finally {
      setSearchingDoc(false);
    }
  };

  const handleAskQuestion = async (customPrompt?: string) => {
    const q = (customPrompt ?? query).trim();
    if (!q || !selectedDoc || asking) return;
    if (!customPrompt) setQuery('');

    setMessages((prev) => [...prev, { id: `u-${Date.now()}`, role: 'user', content: q }]);
    setAsking(true);
    try {
      const res = await api.post(`/documents/${selectedDoc.id}/chat`, { query: q });
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          content: res.data.answer,
          pages_cited: res.data.pages_cited || [],
        },
      ]);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: `⚠️ ${detail || 'Failed to answer from document. Ensure an AI provider is configured.'}`,
        },
      ]);
    } finally {
      setAsking(false);
    }
  };

  const handleSummarize = async (summaryType: string, label?: string) => {
    if (!selectedDoc || asking) return;
    setAsking(true);
    setMessages((prev) => [
      ...prev,
      { id: `u-${Date.now()}`, role: 'user', content: `Generate ${label || summaryType}` },
    ]);
    try {
      const res = await api.post(`/documents/${selectedDoc.id}/summarize`, { summary_type: summaryType });
      setMessages((prev) => [...prev, { id: `a-${Date.now()}`, role: 'assistant', content: res.data.summary }]);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setMessages((prev) => [
        ...prev,
        { id: `err-${Date.now()}`, role: 'assistant', content: `⚠️ ${detail || 'Summarization failed.'}` },
      ]);
    } finally {
      setAsking(false);
    }
  };

  const handleCompare = async () => {
    if (compareIds.length < 2 || asking) return;
    setAsking(true);
    setMessages((prev) => [
      ...prev,
      { id: `u-${Date.now()}`, role: 'user', content: `Compare ${compareIds.length} selected documents` },
    ]);
    try {
      const res = await api.post('/documents/compare', { document_ids: compareIds });
      setMessages((prev) => [...prev, { id: `a-${Date.now()}`, role: 'assistant', content: res.data.comparison }]);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setMessages((prev) => [
        ...prev,
        { id: `err-${Date.now()}`, role: 'assistant', content: `⚠️ ${detail || 'Comparison failed.'}` },
      ]);
    } finally {
      setAsking(false);
    }
  };

  const handleSaveAsNote = async (content: string) => {
    if (!selectedDoc) return;
    const res = await api.post(`/documents/${selectedDoc.id}/save-as-note`, {
      title: `Notes from ${selectedDoc.filename}`,
      content_markdown: content,
    });
    setStatusNotice(`Saved to AI Notes Generator: "${res.data.title}"`);
  };

  const currentPageChunks = useMemo(
    () => previewChunks.filter((c) => c.page_number === viewerPage),
    [previewChunks, viewerPage]
  );

  const totalViewerPages = selectedDoc?.total_pages || 1;

  return (
    <div className="space-y-5 pb-8" style={{ color: 'var(--foreground)' }}>
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2.5" style={{ color: 'var(--foreground)' }}>
            <BookOpen className="w-6 h-6" style={{ color: 'var(--accent)' }} />
            AI PDF & Document Assistant
          </h1>
          <p className="text-sm mt-1" style={{ color: 'var(--muted)' }}>
            Upload PDF, DOCX, PPTX, or TXT files, search pages, generate summaries & flashcards, and ask citation-grounded questions.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <input
            type="file"
            multiple
            ref={fileInputRef}
            onChange={handleFileUpload}
            accept=".pdf,.pptx,.ppt,.docx,.doc,.txt,.md"
            className="hidden"
          />
          {compareIds.length >= 2 && (
            <button
              onClick={handleCompare}
              disabled={asking}
              className="px-4 py-2.5 rounded-xl text-xs font-semibold flex items-center gap-1.5 border transition-colors"
              style={{
                background: 'var(--accent-soft)',
                color: 'var(--accent)',
                borderColor: 'var(--accent)',
              }}
            >
              <GitCompare className="w-4 h-4" /> Compare ({compareIds.length})
            </button>
          )}
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="px-4 py-2.5 rounded-xl flex items-center gap-2 text-xs font-semibold text-white transition-opacity disabled:opacity-50"
            style={{ background: 'var(--accent)' }}
          >
            {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
            <span>{uploading ? uploadProgress || 'Indexing...' : 'Upload Document'}</span>
          </button>
        </div>
      </div>

      {/* Drag & Drop Upload Strip */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        onClick={() => !uploading && fileInputRef.current?.click()}
        className="rounded-2xl border-2 border-dashed px-4 py-3.5 flex flex-wrap items-center justify-between gap-3 cursor-pointer transition-colors"
        style={{
          background: isDragging ? 'var(--accent-soft)' : 'var(--surface)',
          borderColor: isDragging ? 'var(--accent)' : 'var(--border)',
        }}
      >
        <div className="flex items-center gap-3 text-xs">
          <div
            className="w-9 h-9 rounded-xl flex items-center justify-center"
            style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
          >
            <Upload className="w-4 h-4" />
          </div>
          <div>
            <p className="font-semibold" style={{ color: 'var(--foreground)' }}>
              {uploading ? uploadProgress : 'Drag & drop PDF, DOCX, PPTX, or TXT files here, or click to browse'}
            </p>
            <p style={{ color: 'var(--muted)' }}>Max 25 MB per file • Page numbers preserved for verified citations</p>
          </div>
        </div>
        <span
          className="text-[11px] font-medium px-2.5 py-1 rounded-lg"
          style={{ background: 'var(--surface-elevated)', color: 'var(--muted)' }}
        >
          PDF • DOCX • PPTX • TXT
        </span>
      </div>

      {uploadError && (
        <div className="p-3 rounded-xl border border-red-500/30 bg-red-500/10 flex items-center gap-2 text-red-500 text-xs">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{uploadError}</span>
        </div>
      )}
      {statusNotice && (
        <div className="p-3 rounded-xl border border-emerald-500/30 bg-emerald-500/10 flex items-center justify-between text-emerald-600 dark:text-emerald-400 text-xs">
          <span>{statusNotice}</span>
          <button onClick={() => setStatusNotice(null)} className="opacity-70 hover:opacity-100">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Main Split Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 h-[calc(100vh-19rem)] min-h-[520px]">
        {/* Document Library */}
        <aside
          className="lg:col-span-4 rounded-2xl border p-4 flex flex-col overflow-hidden"
          style={{
            background: 'var(--surface)',
            borderColor: 'var(--border)',
            boxShadow: 'var(--card-shadow)',
          }}
        >
          <div
            className="flex items-center justify-between pb-3 border-b text-xs font-semibold"
            style={{ borderColor: 'var(--border)', color: 'var(--foreground)' }}
          >
            <span className="flex items-center gap-1.5">
              <FileText className="w-4 h-4" style={{ color: 'var(--accent)' }} />
              My Documents ({filteredDocuments.length})
            </span>
            <span className="text-[11px] font-normal" style={{ color: 'var(--muted)' }}>
              Check 2+ to compare
            </span>
          </div>

          {/* Search + Filter */}
          <div className="pt-3 space-y-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2" style={{ color: 'var(--muted)' }} />
              <input
                type="text"
                value={docSearch}
                onChange={(e) => setDocSearch(e.target.value)}
                placeholder="Search documents..."
                className="w-full rounded-xl border pl-8 pr-3 py-1.5 text-xs focus:outline-none"
                style={{
                  background: 'var(--surface-elevated)',
                  borderColor: 'var(--border)',
                  color: 'var(--foreground)',
                }}
              />
            </div>
            <div className="flex gap-1.5 text-[11px]">
              {(['all', 'recent', 'processed'] as const).map((tab) => {
                const active = docFilter === tab;
                return (
                  <button
                    key={tab}
                    onClick={() => setDocFilter(tab)}
                    className="px-2.5 py-1 rounded-lg capitalize font-medium transition-colors"
                    style={{
                      background: active ? 'var(--accent)' : 'var(--surface-elevated)',
                      color: active ? '#FFFFFF' : 'var(--muted)',
                    }}
                  >
                    {tab}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="flex-1 overflow-y-auto space-y-2 pt-3 pr-0.5">
            {loading ? (
              <div className="py-10 text-center text-xs" style={{ color: 'var(--muted)' }}>
                Loading documents...
              </div>
            ) : filteredDocuments.length === 0 ? (
              <div className="py-10 text-center text-xs" style={{ color: 'var(--muted)' }}>
                No matching documents found.
              </div>
            ) : (
              filteredDocuments.map((doc) => {
                const isSelected = selectedDoc?.id === doc.id;
                const isChecked = compareIds.includes(doc.id);
                return (
                  <div
                    key={doc.id}
                    onClick={() => {
                      setSelectedDoc(doc);
                      setMessages([]);
                    }}
                    className="p-3 rounded-xl border cursor-pointer transition-all"
                    style={{
                      background: isSelected ? 'var(--accent-soft)' : 'var(--surface-elevated)',
                      borderColor: isSelected ? 'var(--accent)' : 'var(--border)',
                    }}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2 min-w-0 flex-1">
                        <input
                          type="checkbox"
                          checked={isChecked}
                          onClick={(e) => e.stopPropagation()}
                          onChange={() =>
                            setCompareIds((prev) =>
                              prev.includes(doc.id) ? prev.filter((x) => x !== doc.id) : [...prev, doc.id]
                            )
                          }
                          className="accent-[#FF6B5E]"
                        />
                        {renamingId === doc.id ? (
                          <input
                            autoFocus
                            value={renameDraft}
                            onChange={(e) => setRenameDraft(e.target.value)}
                            onBlur={() => handleRename(doc.id)}
                            onKeyDown={(e) => e.key === 'Enter' && handleRename(doc.id)}
                            onClick={(e) => e.stopPropagation()}
                            className="rounded px-1.5 py-0.5 text-xs w-full border focus:outline-none"
                            style={{
                              background: 'var(--surface)',
                              borderColor: 'var(--accent)',
                              color: 'var(--foreground)',
                            }}
                          />
                        ) : (
                          <span className="text-xs font-semibold truncate" style={{ color: 'var(--foreground)' }}>
                            {doc.filename}
                          </span>
                        )}
                      </div>
                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            setRenamingId(doc.id);
                            setRenameDraft(doc.filename);
                          }}
                          title="Rename"
                          className="p-1 opacity-70 hover:opacity-100"
                          style={{ color: 'var(--muted)' }}
                        >
                          <Pencil className="w-3 h-3" />
                        </button>
                        {doc.status === 'failed' && (
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleRetry(doc.id);
                            }}
                            title="Retry processing"
                            className="p-1 text-amber-500 hover:text-amber-400"
                          >
                            <RefreshCw className="w-3 h-3" />
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDelete(doc.id);
                          }}
                          title="Delete"
                          className="p-1 opacity-70 hover:text-red-500"
                          style={{ color: 'var(--muted)' }}
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                      </div>
                    </div>
                    <div className="mt-1.5 flex items-center gap-2 text-[11px]" style={{ color: 'var(--muted)' }}>
                      <span className="uppercase font-medium">{doc.file_type}</span> •
                      <span>{doc.total_pages}p</span> •
                      <span>{formatFileSize(doc.file_size)}</span> •
                      <span className={doc.status === 'indexed' ? 'text-emerald-500 font-medium' : 'text-amber-500 font-medium'}>
                        {doc.status}
                      </span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </aside>

        {/* Grounded RAG Chat & AI Document Tools */}
        <section
          className="lg:col-span-8 rounded-2xl border flex flex-col overflow-hidden"
          style={{
            background: 'var(--surface)',
            borderColor: 'var(--border)',
            boxShadow: 'var(--card-shadow)',
          }}
        >
          {selectedDoc && (
            <div
              className="px-4 py-3 border-b space-y-2.5"
              style={{ borderColor: 'var(--border)', background: 'var(--surface-elevated)' }}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 min-w-0">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0" />
                  <span className="text-xs font-semibold truncate" style={{ color: 'var(--foreground)' }}>
                    {selectedDoc.filename}
                  </span>
                  <span className="text-[11px]" style={{ color: 'var(--muted)' }}>
                    ({selectedDoc.total_pages} page{selectedDoc.total_pages === 1 ? '' : 's'})
                  </span>
                </div>
                <div className="flex items-center gap-1.5 text-[11px]">
                  <button
                    onClick={() => handleOpenPreview(1)}
                    className="px-2.5 py-1 rounded-lg border font-medium flex items-center gap-1 transition-colors"
                    style={{
                      background: 'var(--surface)',
                      borderColor: 'var(--border)',
                      color: 'var(--foreground)',
                    }}
                  >
                    <Eye className="w-3 h-3" style={{ color: 'var(--accent)' }} /> View & Search Pages
                  </button>
                  <Link
                    href="/dashboard/questions"
                    className="px-2.5 py-1 rounded-lg font-medium transition-colors"
                    style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
                  >
                    Question Generator →
                  </Link>
                </div>
              </div>

              {/* AI Document Tools */}
              <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                {AI_TOOLS.map((tool) => (
                  <button
                    key={tool.type}
                    onClick={() => handleSummarize(tool.type, tool.label)}
                    disabled={asking}
                    className="px-2.5 py-1 rounded-lg border font-medium transition-colors hover:border-[#FF6B5E] disabled:opacity-50"
                    style={{
                      background: 'var(--surface)',
                      borderColor: 'var(--border)',
                      color: 'var(--foreground)',
                    }}
                  >
                    {tool.label}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Chat Messages */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto space-y-4">
                <div
                  className="w-12 h-12 rounded-2xl flex items-center justify-center"
                  style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
                >
                  <Sparkles className="w-6 h-6" />
                </div>
                <div>
                  <h3 className="text-base font-semibold" style={{ color: 'var(--foreground)' }}>
                    Ask anything about this document
                  </h3>
                  <p className="text-xs mt-1" style={{ color: 'var(--muted)' }}>
                    Answers are grounded in your uploaded material with verified page citations.
                  </p>
                </div>
                <div className="flex flex-wrap justify-center gap-2 text-xs">
                  {[
                    'Explain this document simply',
                    'What are the important topics?',
                    'Explain page 1',
                    'Give examples from this material',
                  ].map((q) => (
                    <button
                      key={q}
                      onClick={() => handleAskQuestion(q)}
                      disabled={!selectedDoc}
                      className="px-3 py-1.5 rounded-full border transition-colors hover:border-[#FF6B5E]"
                      style={{
                        background: 'var(--surface-elevated)',
                        borderColor: 'var(--border)',
                        color: 'var(--foreground)',
                      }}
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div
                    className="max-w-[85%] rounded-2xl px-4 py-3 text-sm"
                    style={
                      m.role === 'user'
                        ? { background: 'var(--accent)', color: '#FFFFFF' }
                        : {
                            background: 'var(--surface-elevated)',
                            border: '1px solid var(--border)',
                            color: 'var(--foreground)',
                          }
                    }
                  >
                    {m.role === 'assistant' ? (
                      <div className="prose prose-sm dark:prose-invert max-w-none">
                        <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
                          {m.content}
                        </ReactMarkdown>
                        {m.pages_cited && m.pages_cited.length > 0 && (
                          <div
                            className="mt-2.5 pt-2 border-t flex flex-wrap items-center gap-1.5 text-[11px]"
                            style={{ borderColor: 'var(--border)' }}
                          >
                            <span className="font-semibold" style={{ color: 'var(--accent)' }}>
                              Pages Cited:
                            </span>
                            {m.pages_cited.map((p) => (
                              <button
                                key={p}
                                onClick={() => handleOpenPreview(p)}
                                className="px-2 py-0.5 rounded font-medium transition-opacity hover:opacity-80"
                                style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
                              >
                                Page {p}
                              </button>
                            ))}
                          </div>
                        )}
                        <div
                          className="mt-2 pt-1.5 border-t flex justify-end"
                          style={{ borderColor: 'var(--border)' }}
                        >
                          <button
                            onClick={() => handleSaveAsNote(m.content)}
                            className="text-[11px] font-medium flex items-center gap-1 hover:underline"
                            style={{ color: 'var(--accent)' }}
                          >
                            <BookmarkPlus className="w-3.5 h-3.5" /> Save as Note
                          </button>
                        </div>
                      </div>
                    ) : (
                      <p className="whitespace-pre-wrap">{m.content}</p>
                    )}
                  </div>
                </div>
              ))
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Question Input */}
          <div
            className="p-3.5 border-t flex gap-2"
            style={{ borderColor: 'var(--border)', background: 'var(--surface-elevated)' }}
          >
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleAskQuestion()}
              placeholder={selectedDoc ? `Ask about ${selectedDoc.filename}...` : 'Select a document first...'}
              disabled={!selectedDoc || asking}
              className="flex-1 rounded-xl border px-4 py-2.5 text-sm focus:outline-none focus:border-[#FF6B5E]"
              style={{
                background: 'var(--surface)',
                borderColor: 'var(--border)',
                color: 'var(--foreground)',
              }}
            />
            <button
              onClick={() => handleAskQuestion()}
              disabled={!selectedDoc || !query.trim() || asking}
              className="px-4 py-2.5 rounded-xl text-white flex items-center gap-1.5 text-sm font-medium disabled:opacity-40"
              style={{ background: 'var(--accent)' }}
            >
              {asking ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              Ask
            </button>
          </div>
        </section>
      </div>

      {/* Document Viewer Modal (Page Navigation, Zoom, Search Within Document) */}
      {showPreview && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div
            className="w-full max-w-3xl rounded-2xl border p-5 max-h-[85vh] flex flex-col gap-4"
            style={{
              background: 'var(--surface)',
              borderColor: 'var(--border)',
              color: 'var(--foreground)',
            }}
          >
            <div className="flex flex-wrap items-center justify-between gap-2 border-b pb-3" style={{ borderColor: 'var(--border)' }}>
              <h3 className="font-semibold text-sm flex items-center gap-2">
                <FileText className="w-4 h-4" style={{ color: 'var(--accent)' }} />
                {selectedDoc?.filename}
              </h3>

              {/* Page & Zoom Controls */}
              <div className="flex items-center gap-2 text-xs">
                <button
                  onClick={() => setViewerPage((p) => Math.max(1, p - 1))}
                  disabled={viewerPage <= 1}
                  className="p-1.5 rounded-lg border disabled:opacity-40"
                  style={{ borderColor: 'var(--border)', background: 'var(--surface-elevated)' }}
                >
                  <ChevronLeft className="w-3.5 h-3.5" />
                </button>
                <span className="font-medium">
                  Page {viewerPage} / {totalViewerPages}
                </span>
                <button
                  onClick={() => setViewerPage((p) => Math.min(totalViewerPages, p + 1))}
                  disabled={viewerPage >= totalViewerPages}
                  className="p-1.5 rounded-lg border disabled:opacity-40"
                  style={{ borderColor: 'var(--border)', background: 'var(--surface-elevated)' }}
                >
                  <ChevronRight className="w-3.5 h-3.5" />
                </button>

                <span className="mx-1 opacity-30">|</span>

                <button
                  onClick={() => setViewerZoom((z) => Math.max(80, z - 10))}
                  className="p-1.5 rounded-lg border"
                  style={{ borderColor: 'var(--border)', background: 'var(--surface-elevated)' }}
                  title="Zoom out"
                >
                  <ZoomOut className="w-3.5 h-3.5" />
                </button>
                <span className="w-10 text-center">{viewerZoom}%</span>
                <button
                  onClick={() => setViewerZoom((z) => Math.min(150, z + 10))}
                  className="p-1.5 rounded-lg border"
                  style={{ borderColor: 'var(--border)', background: 'var(--surface-elevated)' }}
                  title="Zoom in"
                >
                  <ZoomIn className="w-3.5 h-3.5" />
                </button>

                <button
                  onClick={() => setShowPreview(false)}
                  className="p-1.5 rounded-lg ml-2 opacity-70 hover:opacity-100"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>

            {/* Search within document */}
            <form onSubmit={handleInDocSearch} className="flex gap-2">
              <div className="relative flex-1">
                <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2" style={{ color: 'var(--muted)' }} />
                <input
                  type="text"
                  value={inDocSearch}
                  onChange={(e) => {
                    setInDocSearch(e.target.value);
                    if (!e.target.value.trim()) setInDocMatches(null);
                  }}
                  placeholder="Search inside this document..."
                  className="w-full rounded-xl border pl-8 pr-3 py-1.5 text-xs focus:outline-none focus:border-[#FF6B5E]"
                  style={{
                    background: 'var(--surface-elevated)',
                    borderColor: 'var(--border)',
                    color: 'var(--foreground)',
                  }}
                />
              </div>
              <button
                type="submit"
                disabled={searchingDoc}
                className="px-3 py-1.5 rounded-xl text-xs font-medium text-white"
                style={{ background: 'var(--accent)' }}
              >
                {searchingDoc ? 'Searching...' : 'Find'}
              </button>
            </form>

            {/* Viewer Content */}
            <div className="overflow-y-auto space-y-3 pr-1 flex-1" style={{ fontSize: `${viewerZoom}%` }}>
              {previewLoading ? (
                <p className="text-xs py-6 text-center" style={{ color: 'var(--muted)' }}>
                  Loading document pages...
                </p>
              ) : inDocMatches !== null ? (
                inDocMatches.length === 0 ? (
                  <p className="text-xs py-6 text-center" style={{ color: 'var(--muted)' }}>
                    No matches found for &ldquo;{inDocSearch}&rdquo;.
                  </p>
                ) : (
                  inDocMatches.map((c) => (
                    <div
                      key={c.chunk_index}
                      onClick={() => {
                        setViewerPage(c.page_number);
                        setInDocMatches(null);
                      }}
                      className="p-3 rounded-xl border cursor-pointer hover:border-[#FF6B5E]"
                      style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                    >
                      <div className="font-semibold text-xs mb-1" style={{ color: 'var(--accent)' }}>
                        Page {c.page_number} (Click to view page)
                      </div>
                      <p className="text-xs leading-relaxed">{c.content}</p>
                    </div>
                  ))
                )
              ) : currentPageChunks.length === 0 ? (
                <p className="text-xs py-6 text-center" style={{ color: 'var(--muted)' }}>
                  No extracted text on Page {viewerPage}.
                </p>
              ) : (
                currentPageChunks.map((c) => (
                  <div
                    key={c.chunk_index}
                    className="p-3.5 rounded-xl border"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                  >
                    <div className="font-semibold text-xs mb-1.5" style={{ color: 'var(--accent)' }}>
                      Page {c.page_number}
                    </div>
                    <p className="text-xs leading-relaxed whitespace-pre-wrap">{c.content}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
