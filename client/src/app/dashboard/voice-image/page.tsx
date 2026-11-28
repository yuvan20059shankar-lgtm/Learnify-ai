'use client';

import React, { useEffect, useRef, useState } from 'react';
import api, { getApiErrorMessage } from '@/lib/api';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import {
  Mic, MicOff, Image as ImageIcon, Volume2, Pause, Play, Square,
  Sparkles, Loader2, AlertTriangle, X, Trash2, History, Send, Plus
} from 'lucide-react';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  attachments?: { id: string; filename: string; file_type: string; is_image: boolean }[];
}

interface ConversationSummary {
  id: string;
  title: string;
  updated_at: string;
}

const EDUCATION_LEVELS = [
  'Primary School',
  'Middle School',
  'High School',
  'Higher Secondary',
  'Diploma',
  'Undergraduate',
  'Postgraduate',
  'Competitive Examinations',
  'Professional Learning',
];

const VISUAL_PROMPTS = [
  'Explain this diagram step-by-step',
  'Solve this handwritten / math question',
  'Break down key concepts into a structured table',
  'Generate 3 practice questions from this image',
];

export default function VoiceAndImageLearningPage() {
  const [question, setQuestion] = useState('');
  const [educationLevel, setEducationLevel] = useState('High School');

  // Voice Input state
  const [isRecording, setIsRecording] = useState(false);
  const [recordingMode, setRecordingMode] = useState<'speech' | 'whisper' | null>(null);
  const [transcribing, setTranscribing] = useState(false);

  // Voice Output (TTS) state
  const [ttsSpeed, setTtsSpeed] = useState(1);
  const [autoRead, setAutoRead] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isPaused, setIsPaused] = useState(false);

  // Image Upload state
  const [attachmentId, setAttachmentId] = useState<string | null>(null);
  const [attachmentName, setAttachmentName] = useState<string | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [isDragging, setIsDragging] = useState(false);

  // Multimodal Conversation state
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const fileRef = useRef<HTMLInputElement>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const recognitionRef = useRef<any>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const cancelledRef = useRef(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const loadConversations = async () => {
    try {
      const res = await api.get('/ai/conversations');
      setConversations(Array.isArray(res.data) ? res.data.slice(0, 20) : []);
    } catch {
      // Ignore if unauthenticated
    }
  };

  useEffect(() => {
    loadConversations();
    return () => {
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleStartRecording = async () => {
    setErrorMsg(null);
    cancelledRef.current = false;

    let stream: MediaStream | null = null;
    try {
      if (navigator.mediaDevices?.getUserMedia) {
        stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      }
    } catch {
      setErrorMsg('Microphone permission denied. Please allow microphone access in your browser settings.');
      return;
    }

    const SpeechRec =
      (window as unknown as { SpeechRecognition?: new () => unknown; webkitSpeechRecognition?: new () => unknown }).SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: new () => unknown }).webkitSpeechRecognition;

    if (SpeechRec) {
      if (stream) stream.getTracks().forEach((t) => t.stop());
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      const rec = new SpeechRec() as any;
      rec.lang = 'en-US';
      rec.interimResults = false;
      rec.continuous = false;
      recognitionRef.current = rec;
      setRecordingMode('speech');
      setIsRecording(true);
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      rec.onresult = (evt: any) => {
        if (cancelledRef.current) return;
        const text = evt.results?.[0]?.[0]?.transcript || '';
        if (text) setQuestion((prev) => (prev ? `${prev} ${text}` : text));
        setIsRecording(false);
        setRecordingMode(null);
      };
      rec.onerror = () => {
        setIsRecording(false);
        setRecordingMode(null);
      };
      rec.onend = () => {
        setIsRecording(false);
        setRecordingMode(null);
      };
      rec.start();
      return;
    }

    // Fallback: MediaRecorder -> backend Whisper transcription (/ai/voice/transcribe)
    if (!stream || typeof MediaRecorder === 'undefined') {
      setErrorMsg('Audio recording is not supported in this browser.');
      return;
    }
    const mr = new MediaRecorder(stream);
    mediaRecorderRef.current = mr;
    audioChunksRef.current = [];
    mr.ondataavailable = (e) => {
      if (e.data.size > 0) audioChunksRef.current.push(e.data);
    };
    mr.onstop = async () => {
      stream?.getTracks().forEach((t) => t.stop());
      setIsRecording(false);
      setRecordingMode(null);
      if (cancelledRef.current || audioChunksRef.current.length === 0) return;

      const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
      const fd = new FormData();
      fd.append('audio', blob, 'recording.webm');
      setTranscribing(true);
      try {
        const res = await api.post('/ai/voice/transcribe', fd, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
        const txt = res.data?.transcribed_text || '';
        if (txt) setQuestion((prev) => (prev ? `${prev} ${txt}` : txt));
      } catch (err) {
        setErrorMsg(getApiErrorMessage(err, 'Voice transcription failed.'));
      } finally {
        setTranscribing(false);
      }
    };
    setRecordingMode('whisper');
    setIsRecording(true);
    mr.start();
  };

  const handleStopRecording = () => {
    cancelledRef.current = false;
    if (recordingMode === 'speech' && recognitionRef.current) {
      recognitionRef.current.stop();
    } else if (recordingMode === 'whisper' && mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
    }
    setIsRecording(false);
  };

  const handleCancelRecording = () => {
    cancelledRef.current = true;
    if (recordingMode === 'speech' && recognitionRef.current) {
      recognitionRef.current.abort();
    } else if (recordingMode === 'whisper' && mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
    }
    setIsRecording(false);
    setRecordingMode(null);
  };

  const handleSpeak = (text: string) => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text.replace(/[#*`$_]/g, ''));
    u.rate = ttsSpeed;
    u.onend = () => {
      setIsSpeaking(false);
      setIsPaused(false);
    };
    setIsSpeaking(true);
    setIsPaused(false);
    window.speechSynthesis.speak(u);
  };

  const handlePauseResumeSpeak = () => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    if (isPaused) {
      window.speechSynthesis.resume();
      setIsPaused(false);
    } else {
      window.speechSynthesis.pause();
      setIsPaused(true);
    }
  };

  const handleStopSpeak = () => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeaking(false);
    setIsPaused(false);
  };

  const handleUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    const f = files[0];
    const ext = f.name.includes('.') ? `.${f.name.split('.').pop()?.toLowerCase()}` : '';
    if (!['.png', '.jpg', '.jpeg', '.webp'].includes(ext)) {
      setErrorMsg('Please upload a PNG, JPG, JPEG, or WEBP image.');
      return;
    }
    if (f.size > 15 * 1024 * 1024) {
      setErrorMsg('Image exceeds 15 MB limit.');
      return;
    }

    setUploading(true);
    setErrorMsg(null);
    try {
      const fd = new FormData();
      fd.append('file', f);
      const res = await api.post('/ai/attachments/upload', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setAttachmentId(res.data.id);
      setAttachmentName(res.data.filename);
      setPreviewUrl(URL.createObjectURL(f));
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'Failed to upload image.'));
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  const handleRemoveImage = async () => {
    if (attachmentId) {
      await api.delete(`/ai/attachments/${attachmentId}`).catch(() => {});
    }
    setAttachmentId(null);
    setAttachmentName(null);
    setPreviewUrl(null);
  };

  const handleAsk = async (promptOverride?: string) => {
    const raw = (promptOverride ?? question).trim();
    if (!raw && !attachmentId) return;
    if (!promptOverride) setQuestion('');

    const userDisplay = raw || 'Explain this image clearly step-by-step.';
    const adaptedMessage = `[Education Level: ${educationLevel}] ${userDisplay} (Only describe or use details visible in any attached image; do not invent unseen details.)`;

    setMessages((prev) => [
      ...prev,
      {
        id: `u-${Date.now()}`,
        role: 'user',
        content: userDisplay,
        attachments: attachmentId && attachmentName ? [{ id: attachmentId, filename: attachmentName, file_type: 'image', is_image: true }] : undefined,
      },
    ]);
    setLoading(true);
    setErrorMsg(null);

    try {
      const res = await api.post('/ai/chat', {
        message: adaptedMessage,
        conversation_id: conversationId,
        attachment_ids: attachmentId ? [attachmentId] : [],
        response_mode: 'balanced',
      });
      const reply = res.data?.content || '';
      if (res.data?.conversation_id) {
        setConversationId(res.data.conversation_id);
      }
      setMessages((prev) => [
        ...prev,
        { id: res.data?.message_id || `a-${Date.now()}`, role: 'assistant', content: reply },
      ]);
      if (autoRead && reply) handleSpeak(reply);
      await loadConversations();
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'AI request failed. Ensure an AI provider is configured.'));
    } finally {
      setLoading(false);
    }
  };

  const handleSelectConversation = async (id: string) => {
    try {
      const res = await api.get(`/ai/conversations/${id}`);
      setConversationId(id);
      setMessages(res.data?.messages || []);
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'Failed to load conversation.'));
    }
  };

  const handleDeleteConversation = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    await api.delete(`/ai/conversations/${id}`).catch(() => {});
    if (conversationId === id) {
      setConversationId(null);
      setMessages([]);
    }
    await loadConversations();
  };

  return (
    <div className="max-w-7xl mx-auto space-y-5 pb-12" style={{ color: 'var(--foreground)' }}>
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2.5">
            <Mic className="w-6 h-6" style={{ color: 'var(--accent)' }} />
            Voice &amp; Image Learning
          </h1>
          <p className="text-sm mt-1" style={{ color: 'var(--muted)' }}>
            Speak questions, upload textbook photos, equations, or diagrams, and learn through multimodal text and audio.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          <select
            aria-label="Education Level"
            value={educationLevel}
            onChange={(e) => setEducationLevel(e.target.value)}
            className="rounded-xl border px-3 py-2 font-medium focus:outline-none focus:border-[#FF6B5E]"
            style={{
              background: 'var(--surface)',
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

          <button
            type="button"
            onClick={() => {
              setConversationId(null);
              setMessages([]);
            }}
            className="px-3.5 py-2 rounded-xl border font-semibold inline-flex items-center gap-1.5"
            style={{
              background: 'var(--surface)',
              borderColor: 'var(--border)',
              color: 'var(--foreground)',
            }}
          >
            <Plus className="w-3.5 h-3.5" style={{ color: 'var(--accent)' }} />
            New Session
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-xs text-red-500 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* Main Multimodal Workspace */}
        <div className="lg:col-span-8 space-y-5">
          {/* Controls & Input Card */}
          <div
            className="rounded-2xl border p-5 space-y-4"
            style={{
              background: 'var(--surface)',
              borderColor: 'var(--border)',
              boxShadow: 'var(--card-shadow)',
            }}
          >
            {/* Voice & Speech Controls */}
            <div className="flex flex-wrap items-center gap-2.5">
              {!isRecording ? (
                <button
                  type="button"
                  onClick={handleStartRecording}
                  disabled={transcribing}
                  className="px-4 py-2.5 rounded-xl text-xs font-semibold text-white inline-flex items-center gap-2 disabled:opacity-50"
                  style={{ background: 'var(--accent)' }}
                >
                  {transcribing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Mic className="w-4 h-4" />}
                  {transcribing ? 'Transcribing...' : 'Start Voice Input'}
                </button>
              ) : (
                <div className="flex items-center gap-2">
                  <span className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-red-500/15 border border-red-500/40 text-red-500 text-xs font-semibold animate-pulse">
                    <MicOff className="w-3.5 h-3.5" /> Recording...
                  </span>
                  <button
                    type="button"
                    onClick={handleStopRecording}
                    className="px-3 py-2 rounded-xl text-xs font-semibold text-white"
                    style={{ background: 'var(--accent)' }}
                  >
                    Stop
                  </button>
                  <button
                    type="button"
                    onClick={handleCancelRecording}
                    className="px-3 py-2 rounded-xl border text-xs font-medium"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                  >
                    Cancel
                  </button>
                </div>
              )}

              <input
                ref={fileRef}
                type="file"
                accept=".png,.jpg,.jpeg,.webp"
                className="hidden"
                onChange={(e) => handleUpload(e.target.files)}
              />

              <div className="ml-auto flex flex-wrap items-center gap-3 text-xs" style={{ color: 'var(--muted)' }}>
                <label className="inline-flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={autoRead}
                    onChange={(e) => setAutoRead(e.target.checked)}
                    className="accent-[#FF6B5E]"
                  />
                  Auto-read
                </label>

                <label className="inline-flex items-center gap-1.5">
                  <span>Speed:</span>
                  <select
                    value={ttsSpeed}
                    onChange={(e) => setTtsSpeed(Number(e.target.value))}
                    className="rounded-lg border px-2 py-1 text-xs"
                    style={{
                      background: 'var(--surface-elevated)',
                      borderColor: 'var(--border)',
                      color: 'var(--foreground)',
                    }}
                  >
                    <option value={0.75}>0.75x</option>
                    <option value={1}>1x</option>
                    <option value={1.25}>1.25x</option>
                    <option value={1.5}>1.5x</option>
                  </select>
                </label>
              </div>
            </div>

            {/* Drag-and-Drop Image Upload */}
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setIsDragging(true);
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setIsDragging(false);
                handleUpload(e.dataTransfer.files);
              }}
              onClick={() => !uploading && fileRef.current?.click()}
              className="rounded-xl border-2 border-dashed px-4 py-3 flex items-center justify-between gap-3 cursor-pointer transition-colors text-xs"
              style={{
                background: isDragging ? 'var(--accent-soft)' : 'var(--surface-elevated)',
                borderColor: isDragging ? 'var(--accent)' : 'var(--border)',
              }}
            >
              <div className="flex items-center gap-2.5">
                {uploading ? (
                  <Loader2 className="w-4 h-4 animate-spin" style={{ color: 'var(--accent)' }} />
                ) : (
                  <ImageIcon className="w-4 h-4" style={{ color: 'var(--accent)' }} />
                )}
                <span>
                  {uploading
                    ? 'Uploading image...'
                    : 'Drag & drop a textbook photo, handwritten question, equation, or diagram (PNG, JPG, WEBP)'}
                </span>
              </div>
              <span className="font-semibold shrink-0" style={{ color: 'var(--accent)' }}>
                Browse
              </span>
            </div>

            {previewUrl && attachmentName && (
              <div
                className="flex flex-wrap items-center gap-3 p-3 rounded-xl border"
                style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={previewUrl}
                  alt={attachmentName}
                  className="w-20 h-20 rounded-lg object-cover border"
                  style={{ borderColor: 'var(--border)' }}
                />
                <div className="flex-1 min-w-0 space-y-2">
                  <div className="text-xs font-semibold truncate">{attachmentName}</div>
                  <div className="flex flex-wrap gap-1.5">
                    {VISUAL_PROMPTS.map((p) => (
                      <button
                        key={p}
                        type="button"
                        onClick={() => handleAsk(p)}
                        disabled={loading}
                        className="px-2.5 py-1 rounded-full text-[11px] font-medium hover:opacity-85"
                        style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}
                      >
                        {p}
                      </button>
                    ))}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={handleRemoveImage}
                  title="Delete uploaded image"
                  className="p-1.5 opacity-70 hover:text-red-500"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            )}

            {/* Editable Transcript / Text Question */}
            <div className="space-y-2">
              <textarea
                rows={3}
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) handleAsk();
                }}
                placeholder="Speak your question, edit the transcript here, or type a follow-up..."
                className="w-full rounded-xl border px-3.5 py-2.5 text-sm focus:outline-none focus:border-[#FF6B5E]"
                style={{
                  background: 'var(--surface-elevated)',
                  borderColor: 'var(--border)',
                  color: 'var(--foreground)',
                }}
              />
              <div className="flex justify-end">
                <button
                  type="button"
                  disabled={loading || (!question.trim() && !attachmentId)}
                  onClick={() => handleAsk()}
                  className="px-5 py-2.5 rounded-xl text-white text-xs font-semibold inline-flex items-center gap-2 disabled:opacity-50"
                  style={{ background: 'var(--accent)' }}
                >
                  {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                  {loading ? 'Analyzing...' : 'Ask Learnify AI'}
                </button>
              </div>
            </div>
          </div>

          {/* Multimodal Conversation Thread */}
          {messages.length > 0 && (
            <div
              className="rounded-2xl border p-5 space-y-4"
              style={{
                background: 'var(--surface)',
                borderColor: 'var(--border)',
                boxShadow: 'var(--card-shadow)',
              }}
            >
              <div className="flex items-center justify-between pb-2 border-b" style={{ borderColor: 'var(--border)' }}>
                <span className="text-sm font-bold flex items-center gap-2">
                  <Sparkles className="w-4 h-4" style={{ color: 'var(--accent)' }} />
                  Multimodal Session
                </span>
                {isSpeaking && (
                  <div className="flex items-center gap-1.5 text-xs">
                    <button
                      type="button"
                      onClick={handlePauseResumeSpeak}
                      className="px-2.5 py-1 rounded-lg border inline-flex items-center gap-1"
                      style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                    >
                      {isPaused ? <Play className="w-3 h-3" /> : <Pause className="w-3 h-3" />}
                      {isPaused ? 'Resume' : 'Pause'}
                    </button>
                    <button
                      type="button"
                      onClick={handleStopSpeak}
                      className="px-2.5 py-1 rounded-lg bg-red-600 text-white inline-flex items-center gap-1"
                    >
                      <Square className="w-3 h-3 fill-current" /> Stop
                    </button>
                  </div>
                )}
              </div>

              <div className="space-y-3 max-h-[520px] overflow-y-auto pr-1">
                {messages.map((m) => (
                  <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                    <div
                      className="max-w-[88%] rounded-2xl px-4 py-3 text-sm"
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
                        <div className="space-y-2">
                          <div className="prose prose-neutral dark:prose-invert prose-sm max-w-none">
                            <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
                              {m.content}
                            </ReactMarkdown>
                          </div>
                          <div className="pt-1.5 border-t flex justify-end" style={{ borderColor: 'var(--border)' }}>
                            <button
                              type="button"
                              onClick={() => handleSpeak(m.content)}
                              className="text-xs font-semibold inline-flex items-center gap-1 hover:underline"
                              style={{ color: 'var(--accent)' }}
                            >
                              <Volume2 className="w-3.5 h-3.5" /> Read Aloud ({ttsSpeed}x)
                            </button>
                          </div>
                        </div>
                      ) : (
                        <p className="whitespace-pre-wrap">{m.content}</p>
                      )}
                    </div>
                  </div>
                ))}
                <div ref={messagesEndRef} />
              </div>
            </div>
          )}
        </div>

        {/* Right Sidebar: Voice & Image Conversation History */}
        <aside
          className="lg:col-span-4 rounded-2xl border p-4 space-y-3"
          style={{
            background: 'var(--surface)',
            borderColor: 'var(--border)',
            boxShadow: 'var(--card-shadow)',
          }}
        >
          <div className="text-xs font-semibold flex items-center gap-1.5 pb-2 border-b" style={{ borderColor: 'var(--border)' }}>
            <History className="w-4 h-4" style={{ color: 'var(--accent)' }} />
            Conversation History ({conversations.length})
          </div>
          <div className="space-y-2 max-h-[500px] overflow-y-auto pr-0.5">
            {conversations.length === 0 ? (
              <p className="text-xs py-6 text-center" style={{ color: 'var(--muted)' }}>
                No conversations yet.
              </p>
            ) : (
              conversations.map((c) => {
                const active = conversationId === c.id;
                return (
                  <div
                    key={c.id}
                    onClick={() => handleSelectConversation(c.id)}
                    className="p-3 rounded-xl border cursor-pointer flex items-center justify-between gap-2 transition-colors"
                    style={{
                      background: active ? 'var(--accent-soft)' : 'var(--surface-elevated)',
                      borderColor: active ? 'var(--accent)' : 'var(--border)',
                    }}
                  >
                    <span className="text-xs font-medium truncate">{c.title}</span>
                    <button
                      type="button"
                      onClick={(e) => handleDeleteConversation(c.id, e)}
                      title="Delete conversation"
                      className="opacity-60 hover:text-red-500 shrink-0"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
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
