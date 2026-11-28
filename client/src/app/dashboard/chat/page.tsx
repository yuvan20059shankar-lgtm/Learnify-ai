'use client';

import React, { useState, useEffect, useRef, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import rehypeHighlight from 'rehype-highlight';
import 'katex/dist/katex.min.css';
import 'highlight.js/styles/github-dark.css';
import api, { getApiBaseUrl, getValidAuthToken } from '@/lib/api';
import { useAuthStore } from '@/store/authStore';
import {
  Send, Sparkles, Brain, Loader2, Mic, MicOff, Volume2, VolumeX, Pause, Play,
  Trash2, Plus, MessageSquare, CheckCircle, HelpCircle, ArrowRight,
  RefreshCw, Image as ImageIcon, Paperclip, Globe, Search, Settings,
  Bookmark, Pencil, Copy, Check, RotateCcw, ThumbsUp, ThumbsDown,
  Square, AlertTriangle, X, FileText, Award
} from 'lucide-react';

interface WebSource {
  title: string;
  url: string;
  snippet?: string;
}

interface AttachmentItem {
  id: string;
  filename: string;
  file_type: string;
  file_size: number;
  is_image: boolean;
  has_extracted_text?: boolean;
  preview_url?: string;
}

interface AIMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  mode?: string;
  model_used?: string;
  is_error?: boolean;
  status?: string;
  web_sources?: WebSource[];
  knowledge_sources?: { title: string; source: string; page_number: number; education_level: string }[];
  follow_up_suggestions?: string[];
  feedback?: number | null;
  created_at: string;
}

interface AIConversation {
  id: string;
  subject_id?: string | null;
  title: string;
  mode: string;
  topic?: string;
  is_saved?: boolean;
  teach_me_step?: number;
  teach_me_mastery?: number;
  created_at: string;
  updated_at: string;
  messages?: AIMessage[];
}

interface Subject {
  id: string;
  name: string;
  code: string;
}

interface ProviderInfo {
  id: string;
  name: string;
  priority: number;
  configured: boolean;
  default_model: string;
  available_models?: string[];
  setup_instructions?: string | null;
}

interface AIStatus {
  any_provider_configured?: boolean;
  openai_configured: boolean;
  active_provider?: string | null;
  active_provider_name?: string | null;
  active_model?: string | null;
  model: string;
  vision_model: string;
  web_search_configured: boolean;
  providers?: ProviderInfo[];
  ollama?: ProviderInfo;
}

interface UserPreferences {
  preferred_length: string;
  explanation_difficulty: string;
  preferred_language: string;
  learning_style: string;
  response_tone: string;
}

const EXPLANATION_STYLES = [
  'Universal Chat',
  'Very Easy',
  'Beginner Level',
  'Intermediate',
  'Advanced Level',
  'Expert',
  'Simple Explanation',
  'Detailed Explanation',
  'Step-by-Step',
  'Practical Examples',
  'Exam Preparation',
  'Professional Explanation',
];

const SUGGESTED_PROMPTS = [
  {
    category: 'Programming & Debugging',
    title: 'Debug a Next.js / TypeScript bug',
    prompt: 'Explain why "Cannot read properties of undefined" happens in React async data fetching and show a clean TypeScript fix.',
  },
  {
    category: 'Mathematics & Science',
    title: 'Solve with step-by-step LaTeX',
    prompt: 'Derive the quadratic formula step-by-step using LaTeX equations and solve $2x^2 + 5x - 3 = 0$.',
  },
  {
    category: 'General Knowledge',
    title: 'Compare complex concepts clearly',
    prompt: 'Compare SQL vs NoSQL databases in a structured markdown table with real-world use cases.',
  },
  {
    category: 'Career & Writing',
    title: 'Draft a sharp technical summary',
    prompt: 'Help me write 3 high-impact resume bullet points for a full-stack AI project built with Next.js and FastAPI.',
  },
];

function CodeBlock({ className, children, ...props }: React.HTMLAttributes<HTMLElement>) {
  const [copied, setCopied] = useState(false);
  const match = /language-(\w+)/.exec(className || '');
  const codeText = String(children).replace(/\n$/, '');
  const isBlock = Boolean(match) || codeText.includes('\n');

  if (!isBlock) {
    return (
      <code className="px-1.5 py-0.5 rounded bg-neutral-200/80 dark:bg-neutral-800 text-[#E9544F] dark:text-[#FF8A7F] font-mono text-[0.85em]" {...props}>
        {children}
      </code>
    );
  }

  const handleCopy = () => {
    navigator.clipboard.writeText(codeText);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="my-3 rounded-xl overflow-hidden border border-slate-700/80 bg-[#0d1117]">
      <div className="flex items-center justify-between px-3.5 py-1.5 bg-slate-900/90 border-b border-slate-800 text-xs text-slate-400">
        <span className="font-mono uppercase tracking-wide">{match?.[1] || 'code'}</span>
        <button
          type="button"
          onClick={handleCopy}
          className="flex items-center gap-1.5 px-2 py-0.5 rounded hover:bg-slate-800 text-slate-300 transition-colors"
        >
          {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
          <span>{copied ? 'Copied' : 'Copy'}</span>
        </button>
      </div>
      <pre className="p-3.5 overflow-x-auto text-sm leading-relaxed">
        <code className={className} {...props}>
          {children}
        </code>
      </pre>
    </div>
  );
}

export default function AITutorPage() {
  const [aiStatus, setAiStatus] = useState<AIStatus | null>(null);
  const [conversations, setConversations] = useState<AIConversation[]>([]);
  const [activeSession, setActiveSession] = useState<AIConversation | null>(null);
  const [messages, setMessages] = useState<AIMessage[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>('');
  const [selectedStyle, setSelectedStyle] = useState<string>('Universal Chat');
  const [selectedProvider, setSelectedProvider] = useState<string>('');
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [useWebSearch, setUseWebSearch] = useState<boolean>(false);
  const [useMemory, setUseMemory] = useState<boolean>(true);
  const [responseMode, setResponseMode] = useState<'fast' | 'balanced' | 'detailed'>('balanced');
  const [visibleMsgLimit, setVisibleMsgLimit] = useState<number>(50);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState<boolean>(false);

  // Sidebar & search state
  const [searchQuery, setSearchQuery] = useState('');
  const [savedOnly, setSavedOnly] = useState(false);
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameText, setRenameText] = useState('');

  // Composer & streaming state
  const [input, setInput] = useState('');
  const [editingMessageId, setEditingMessageId] = useState<string | null>(null);
  const [attachments, setAttachments] = useState<AttachmentItem[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [voiceTranscript, setVoiceTranscript] = useState('');
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const [voiceAutoSpeak, setVoiceAutoSpeak] = useState(false);
  const [copiedMsgId, setCopiedMsgId] = useState<string | null>(null);

  // TTS state
  const [speakingMsgId, setSpeakingMsgId] = useState<string | null>(null);
  const [isPausedTts, setIsPausedTts] = useState(false);
  const [ttsMuted, setTtsMuted] = useState(false);
  const [ttsSpeed, setTtsSpeed] = useState<number>(1);

  // Settings Modal
  const [showSettings, setShowSettings] = useState(false);
  const [preferences, setPreferences] = useState<UserPreferences>({
    preferred_length: 'Balanced',
    explanation_difficulty: 'Intermediate',
    preferred_language: 'English',
    learning_style: 'Adaptive',
    response_tone: 'Helpful & Clear',
  });
  const [savingPrefs, setSavingPrefs] = useState(false);

  // Teach Me Mode State (preserved from Phase 4)
  const [activeTab, setActiveTab] = useState<'chat' | 'teach_me' | 'solver'>('chat');

  // Problem Solver State
  const [solverSubject, setSolverSubject] = useState('Mathematics');
  const [solverProblem, setSolverProblem] = useState('');
  const [solverCode, setSolverCode] = useState('');
  const [solverSolution, setSolverSolution] = useState<string | null>(null);
  const [solverVerification, setSolverVerification] = useState<{ verified: boolean; method?: string; computed_value?: number; balanced?: boolean } | null>(null);
  const [solving, setSolving] = useState(false);
  const [solverNotice, setSolverNotice] = useState<string | null>(null);
  const [teachTopic, setTeachTopic] = useState('Divide and Conquer');
  const [teachStep, setTeachStep] = useState(0);
  const [teachMastery, setTeachMastery] = useState(15);
  const [teachStepName, setTeachStepName] = useState('Concept Introduction');
  const [teachFeedback, setTeachFeedback] = useState<string | null>(null);
  const [studentAnswer, setStudentAnswer] = useState('');
  const [teachLoading, setTeachLoading] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const imageInputRef = useRef<HTMLInputElement>(null);
  const abortControllerRef = useRef<AbortController | null>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const recognitionRef = useRef<any>(null);
  const voiceTranscriptRef = useRef<string>('');
  const voiceCancelledRef = useRef<boolean>(false);
  const lastInputWasVoiceRef = useRef<boolean>(false);

  const loadConversations = useCallback(async (search = searchQuery, saved = savedOnly) => {
    try {
      const params: Record<string, string | boolean> = {};
      if (search.trim()) params.search = search.trim();
      if (saved) params.saved_only = true;
      const res = await api.get('/ai/conversations', { params });
      setConversations(res.data || []);
      return res.data || [];
    } catch (err) {
      console.error('Failed to load conversations:', err);
      return [];
    }
  }, [searchQuery, savedOnly]);

  const handleSelectSession = async (session: AIConversation) => {
    setActiveSession(session);
    setSelectedStyle(session.mode || 'Universal Chat');
    setSelectedSubjectId(session.subject_id || '');
    setEditingMessageId(null);
    try {
      const detail = await api.get(`/ai/conversations/${session.id}`);
      setMessages(detail.data.messages || []);
    } catch (err) {
      console.error('Failed to load conversation messages:', err);
    }
  };

  useEffect(() => {
    const init = async () => {
      try {
        const [statusRes, convs, subRes, prefRes] = await Promise.all([
          api.get('/ai/status').catch(() => ({ data: null })),
          loadConversations('', false),
          api.get('/subjects').catch(() => ({ data: [] })),
          api.get('/ai/preferences').catch(() => ({ data: null })),
        ]);
        if (statusRes.data) setAiStatus(statusRes.data);
        setSubjects(subRes.data || []);
        if (prefRes.data) {
          setPreferences({
            preferred_length: prefRes.data.preferred_length || 'Balanced',
            explanation_difficulty: prefRes.data.explanation_difficulty || 'Intermediate',
            preferred_language: prefRes.data.preferred_language || 'English',
            learning_style: prefRes.data.learning_style || 'Adaptive',
            response_tone: prefRes.data.response_tone || 'Helpful & Clear',
          });
        }
        if (convs.length > 0 && !activeSession) {
          handleSelectSession(convs[0]);
        }
      } catch (err) {
        console.error('Initialization failed:', err);
      }
    };
    init();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadConversations(searchQuery, savedOnly);
    }, 250);
    return () => clearTimeout(timer);
  }, [searchQuery, savedOnly, loadConversations]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isStreaming]);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`;
    }
  }, [input]);

  const handleNewChat = () => {
    if (isStreaming) {
      abortControllerRef.current?.abort();
    }
    setActiveSession(null);
    setMessages([]);
    setAttachments([]);
    setEditingMessageId(null);
    setActiveTab('chat');
    textareaRef.current?.focus();
  };

  const handleRenameConversation = async (id: string) => {
    if (!renameText.trim()) {
      setRenamingId(null);
      return;
    }
    try {
      await api.patch(`/ai/conversations/${id}`, { title: renameText.trim() });
      setConversations((prev) => prev.map((c) => (c.id === id ? { ...c, title: renameText.trim() } : c)));
      if (activeSession?.id === id) {
        setActiveSession((prev) => (prev ? { ...prev, title: renameText.trim() } : prev));
      }
    } catch (err) {
      console.error('Rename failed:', err);
    } finally {
      setRenamingId(null);
    }
  };

  const handleToggleSave = async (conv: AIConversation, e: React.MouseEvent) => {
    e.stopPropagation();
    const nextSaved = !conv.is_saved;
    try {
      await api.patch(`/ai/conversations/${conv.id}`, { is_saved: nextSaved });
      setConversations((prev) => prev.map((c) => (c.id === conv.id ? { ...c, is_saved: nextSaved } : c)));
      if (activeSession?.id === conv.id) {
        setActiveSession((prev) => (prev ? { ...prev, is_saved: nextSaved } : prev));
      }
    } catch (err) {
      console.error('Save toggle failed:', err);
    }
  };

  const handleDeleteConversation = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.delete(`/ai/conversations/${id}`);
      const remaining = conversations.filter((c) => c.id !== id);
      setConversations(remaining);
      if (activeSession?.id === id) {
        if (remaining.length > 0) handleSelectSession(remaining[0]);
        else handleNewChat();
      }
    } catch (err) {
      console.error('Delete failed:', err);
    }
  };

  const handleUploadFiles = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setIsUploading(true);
    try {
      for (const file of Array.from(files)) {
        const formData = new FormData();
        formData.append('file', file);
        const res = await api.post('/ai/attachments/upload', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
        const item: AttachmentItem = {
          ...res.data,
          preview_url: res.data.is_image ? URL.createObjectURL(file) : undefined,
        };
        setAttachments((prev) => [...prev, item]);
      }
    } catch (err) {
      console.error('Upload failed:', err);
    } finally {
      setIsUploading(false);
    }
  };

  const sendMessageStream = async (overrideText?: string) => {
    const text = (overrideText ?? input).trim();
    if (!text || isStreaming) return;

    const currentAttachments = [...attachments];
    const editId = editingMessageId;

    if (!overrideText) setInput('');
    setAttachments([]);
    setEditingMessageId(null);

    const tempUserId = `temp-user-${Date.now()}`;
    const tempAssistantId = `temp-ai-${Date.now()}`;

    const optimisticUser: AIMessage = {
      id: tempUserId,
      role: 'user',
      content: text,
      mode: selectedStyle,
      created_at: new Date().toISOString(),
    };

    const optimisticAssistant: AIMessage = {
      id: tempAssistantId,
      role: 'assistant',
      content: '',
      mode: selectedStyle,
      created_at: new Date().toISOString(),
    };

    if (editId) {
      const idx = messages.findIndex((m) => m.id === editId);
      const truncated = idx >= 0 ? messages.slice(0, idx) : messages;
      setMessages([...truncated, optimisticUser, optimisticAssistant]);
    } else {
      setMessages((prev) => [...prev, optimisticUser, optimisticAssistant]);
    }

    setIsStreaming(true);
    const controller = new AbortController();
    abortControllerRef.current = controller;

    try {
      const token = await getValidAuthToken();
      const baseUrl = getApiBaseUrl();

      const response = await fetch(`${baseUrl}/ai/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          message: text,
          conversation_id: activeSession?.id || null,
          mode: selectedStyle,
          subject_id: selectedSubjectId || null,
          attachment_ids: currentAttachments.map((a) => a.id),
          use_web_search: useWebSearch,
          use_memory: useMemory,
          edit_message_id: editId || null,
          provider: selectedProvider || null,
          model: selectedModel || null,
          response_mode: responseMode,
        }),
        signal: controller.signal,
      });

      if (!response.ok || !response.body) {
        const errText = await response.text();
        let errorDetail = `Server returned HTTP ${response.status}`;
        try {
          const parsed = JSON.parse(errText);
          errorDetail = parsed.detail || parsed.message || errorDetail;
        } catch {
          if (errText && errText.length < 300) errorDetail = errText;
        }
        throw new Error(errorDetail);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let activeConvId = activeSession?.id || '';
      let streamedText = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          const jsonStr = line.slice(6).trim();
          if (!jsonStr) continue;

          try {
            const evt = JSON.parse(jsonStr);
            if (evt.type === 'meta') {
              activeConvId = evt.conversation_id;
              setMessages((prev) =>
                prev.map((m) => {
                  if (m.id === tempUserId && evt.user_message_id) return { ...m, id: evt.user_message_id };
                  if (m.id === tempAssistantId) {
                    return {
                      ...m,
                      web_sources: evt.web_sources || [],
                      knowledge_sources: evt.knowledge_sources || [],
                    };
                  }
                  return m;
                })
              );
            } else if (evt.type === 'token') {
              streamedText += evt.content || '';
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === tempAssistantId ? { ...m, content: m.content + (evt.content || '') } : m
                )
              );
            } else if (evt.type === 'error') {
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === tempAssistantId
                    ? {
                        ...m,
                        content: `⚠️ **${evt.message || 'AI request failed.'}**`,
                        is_error: true,
                        status: evt.code,
                      }
                    : m
                )
              );
            } else if (evt.type === 'done') {
              const finalMsgId = evt.message_id || tempAssistantId;
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === tempAssistantId
                    ? { ...m, id: finalMsgId, model_used: evt.model_used }
                    : m
                )
              );
              if (voiceAutoSpeak && lastInputWasVoiceRef.current && !ttsMuted && streamedText.trim()) {
                handleSpeak(finalMsgId, streamedText);
              }
              lastInputWasVoiceRef.current = false;
            }
          } catch {
            // Ignore partial chunk JSON parse
          }
        }
      }

      if (activeConvId) {
        const convList = await loadConversations();
        const found = convList.find((c: AIConversation) => c.id === activeConvId);
        if (found) setActiveSession(found);
      }
    } catch (err: unknown) {
      const isAborted = err instanceof DOMException && err.name === 'AbortError';
      if (isAborted) {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === tempAssistantId && !m.content
              ? { ...m, content: '_Generation stopped._', is_error: false }
              : m
          )
        );
      } else {
        const rawMsg = err instanceof Error ? err.message : '';
        const userFriendlyMsg = rawMsg
          ? `⚠️ **AI Tutor Notice:** ${rawMsg}`
          : '⚠️ **Network or server error while streaming response. Please verify backend connectivity.**';

        setMessages((prev) =>
          prev.map((m) =>
            m.id === tempAssistantId
              ? {
                  ...m,
                  content: userFriendlyMsg,
                  is_error: true,
                }
              : m
          )
        );
      }
    } finally {
      setIsStreaming(false);
      abortControllerRef.current = null;
    }
  };

  const handleRegenerate = async (assistantMsgId: string) => {
    if (isStreaming || assistantMsgId.startsWith('temp-')) return;
    setIsStreaming(true);
    try {
      const res = await api.post(`/ai/messages/${assistantMsgId}/regenerate`);
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantMsgId
            ? {
                ...m,
                content: res.data.content,
                is_error: res.data.is_error,
                status: res.data.status,
                model_used: res.data.model_used,
              }
            : m
        )
      );
    } catch (err) {
      console.error('Regenerate failed:', err);
    } finally {
      setIsStreaming(false);
    }
  };

  const handleFeedback = async (msgId: string, rating: 1 | -1, feedbackType?: string) => {
    if (msgId.startsWith('temp-')) return;
    try {
      await api.post(`/ai/messages/${msgId}/feedback`, {
        rating,
        feedback_type: feedbackType || (rating === 1 ? 'helpful' : 'not_helpful'),
      });
      setMessages((prev) => prev.map((m) => (m.id === msgId ? { ...m, feedback: rating } : m)));
    } catch (err) {
      console.error('Feedback failed:', err);
    }
  };

  const handleCopyMessage = (msgId: string, content: string) => {
    navigator.clipboard.writeText(content);
    setCopiedMsgId(msgId);
    setTimeout(() => setCopiedMsgId(null), 1800);
  };

  const handleStopVoiceInput = (cancel = false) => {
    voiceCancelledRef.current = cancel;
    if (recognitionRef.current) {
      try {
        if (cancel) {
          recognitionRef.current.abort();
        } else {
          recognitionRef.current.stop();
        }
      } catch {
        // ignore if already stopped
      }
    }
    if (cancel) {
      voiceTranscriptRef.current = '';
      setVoiceTranscript('');
      setIsListening(false);
    }
  };

  const handleVoiceInput = async () => {
    if (isListening) {
      handleStopVoiceInput(false);
      return;
    }

    setVoiceError(null);
    const SpeechRec =
      (window as unknown as { SpeechRecognition?: new () => unknown; webkitSpeechRecognition?: new () => unknown })
        .SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: new () => unknown }).webkitSpeechRecognition;

    if (!SpeechRec) {
      setVoiceError('Speech recognition is not supported in this browser. Try Chrome, Edge, or Safari, or type your question.');
      return;
    }

    // Request microphone permission explicitly without storing raw audio
    if (typeof navigator !== 'undefined' && navigator.mediaDevices?.getUserMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.getTracks().forEach((t) => t.stop());
      } catch (err: unknown) {
        const errName = err instanceof Error ? err.name : '';
        if (errName === 'NotAllowedError' || errName === 'PermissionDeniedError') {
          setVoiceError('Microphone permission denied. Please allow microphone access in your browser settings.');
        } else if (errName === 'NotFoundError') {
          setVoiceError('No microphone detected. Please connect a microphone and try again.');
        } else {
          setVoiceError('Unable to access microphone. Please check your device permissions.');
        }
        return;
      }
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const recognition = new SpeechRec() as any;
    recognition.lang = 'en-US';
    recognition.continuous = true;
    recognition.interimResults = true;

    voiceCancelledRef.current = false;
    voiceTranscriptRef.current = '';
    setVoiceTranscript('');
    setIsListening(true);
    recognitionRef.current = recognition;

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    recognition.onresult = (event: any) => {
      let combined = '';
      for (let i = 0; i < event.results.length; i += 1) {
        combined += event.results[i][0].transcript;
      }
      voiceTranscriptRef.current = combined.trim();
      setVoiceTranscript(voiceTranscriptRef.current);
    };

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    recognition.onerror = (event: any) => {
      const code = event?.error;
      if (code === 'not-allowed' || code === 'service-not-allowed') {
        setVoiceError('Microphone permission denied. Please allow microphone access in your browser.');
      } else if (code !== 'aborted' && code !== 'no-speech') {
        setVoiceError(`Voice recognition error (${code || 'unknown'}). Please try again.`);
      }
      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
      recognitionRef.current = null;
      const finalSpoken = voiceTranscriptRef.current.trim();
      if (!voiceCancelledRef.current && finalSpoken) {
        lastInputWasVoiceRef.current = true;
        setInput((prev) => (prev ? `${prev} ${finalSpoken}` : finalSpoken));
        textareaRef.current?.focus();
      }
      voiceTranscriptRef.current = '';
      setVoiceTranscript('');
    };

    try {
      recognition.start();
    } catch {
      setIsListening(false);
      setVoiceError('Could not start voice recognition. Please try again.');
    }
  };

  const handleSpeak = (msgId: string, text: string) => {
    if (!('speechSynthesis' in window) || ttsMuted) return;
    if (speakingMsgId === msgId) {
      if (isPausedTts) {
        window.speechSynthesis.resume();
        setIsPausedTts(false);
      } else {
        window.speechSynthesis.pause();
        setIsPausedTts(true);
      }
      return;
    }
    window.speechSynthesis.cancel();
    const cleanText = text.replace(/```[\s\S]*?```/g, ' code block ').replace(/[#*`$_~>|]/g, '');
    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.rate = ttsSpeed;
    utterance.onend = () => {
      setSpeakingMsgId(null);
      setIsPausedTts(false);
    };
    utterance.onerror = () => {
      setSpeakingMsgId(null);
      setIsPausedTts(false);
    };
    setSpeakingMsgId(msgId);
    setIsPausedTts(false);
    window.speechSynthesis.speak(utterance);
  };

  const handleStopSpeak = () => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setSpeakingMsgId(null);
    setIsPausedTts(false);
  };

  const handleToggleMute = () => {
    setTtsMuted((prev) => {
      const next = !prev;
      if (next && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        setSpeakingMsgId(null);
        setIsPausedTts(false);
      }
      return next;
    });
  };

  const handleDeleteAttachment = async (attachmentId: string) => {
    setAttachments((prev) => prev.filter((a) => a.id !== attachmentId));
    try {
      await api.delete(`/ai/attachments/${attachmentId}`);
    } catch {
      // Ignore if already removed or expired
    }
  };

  const handleSavePreferences = async () => {
    setSavingPrefs(true);
    try {
      await api.put('/ai/preferences', preferences);
      setShowSettings(false);
    } catch (err) {
      console.error('Failed to save preferences:', err);
    } finally {
      setSavingPrefs(false);
    }
  };

  const handleTeachStep = async () => {
    if (!teachTopic.trim()) return;
    setTeachLoading(true);
    try {
      const res = await api.post('/ai/teach-me', {
        conversation_id: activeSession?.id || null,
        topic: teachTopic,
        step: teachStep,
        student_answer: studentAnswer || null,
      });
      setTeachStep(res.data.next_step);
      setTeachStepName(res.data.step_name);
      setTeachMastery(res.data.mastery_score);
      setTeachFeedback(res.data.ai_content);
      setStudentAnswer('');
    } catch (err) {
      console.error('Teach Me failed:', err);
    } finally {
      setTeachLoading(false);
    }
  };

  const handleSolveProblem = async (followUpInstruction?: string) => {
    if (!solverProblem.trim() || solving) return;
    setSolving(true);
    setSolverNotice(null);
    try {
      const res = await api.post('/ai/solve', {
        problem: solverProblem.trim(),
        subject: solverSubject,
        code_snippet: solverCode.trim() || null,
        attachment_ids: attachments.map((a) => a.id),
        follow_up_instruction: followUpInstruction || null,
      });
      setSolverSolution(res.data.solution);
      setSolverVerification(res.data.verification || null);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setSolverSolution(`⚠️ **${detail || 'Failed to solve problem. Ensure an AI provider is configured.'}**`);
      setSolverVerification(null);
    } finally {
      setSolving(false);
    }
  };

  const handleSaveSolutionAsNote = async () => {
    if (!solverSolution) return;
    const res = await api.post('/ai/solve/save-note', {
      title: `Solved (${solverSubject}): ${solverProblem.slice(0, 50)}`,
      subject: solverSubject,
      content_markdown: solverSolution,
    });
    setSolverNotice(`Saved solution to Smart Notes: "${res.data.title}"`);
  };

  return (
    <div className="flex h-[calc(100vh-5rem)] max-h-[920px] gap-4 text-slate-100">
      {/* Left Sidebar: ChatGPT-style Conversation History (Responsive Drawer on Mobile) */}
      <aside
        className={`${
          mobileSidebarOpen ? 'fixed inset-y-4 left-4 z-40 flex' : 'hidden md:flex'
        } w-72 flex-shrink-0 bg-slate-900/95 md:bg-slate-900/80 border border-slate-800 rounded-2xl flex-col overflow-hidden shadow-2xl md:shadow-none`}
      >
        <div className="p-3.5 border-b border-slate-800 space-y-2.5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
                <Sparkles className="w-4 h-4 text-white" />
              </div>
              <span className="font-semibold text-sm tracking-tight">Learnify AI</span>
            </div>
            <button
              onClick={() => setShowSettings(true)}
              title="AI Personalization Settings"
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            >
              <Settings className="w-4 h-4" />
            </button>
          </div>

          <button
            onClick={handleNewChat}
            className="w-full py-2 px-3 bg-[#FF6B5E] hover:bg-[#E9544F] text-white rounded-xl font-semibold text-sm flex items-center justify-center gap-2 transition-colors shadow-sm"
          >
            <Plus className="w-4 h-4" /> New Chat
          </button>

          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search conversations..."
              className="w-full bg-slate-950/70 border border-slate-800 rounded-lg pl-8 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div className="grid grid-cols-2 gap-1 bg-slate-950/60 p-1 rounded-lg">
            <button
              onClick={() => setSavedOnly(false)}
              className={`py-1 rounded-md text-xs font-medium transition-colors ${
                !savedOnly ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Recent
            </button>
            <button
              onClick={() => setSavedOnly(true)}
              className={`py-1 rounded-md text-xs font-medium transition-colors ${
                savedOnly ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Saved
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {conversations.length === 0 ? (
            <div className="text-center py-8 px-3 text-xs text-slate-500">
              {savedOnly ? 'No saved conversations yet.' : 'No conversations yet. Start a new chat!'}
            </div>
          ) : (
            conversations.map((conv) => (
              <div
                key={conv.id}
                onClick={() => handleSelectSession(conv)}
                className={`group flex items-center justify-between px-2.5 py-2 rounded-xl cursor-pointer transition-colors ${
                  activeSession?.id === conv.id
                    ? 'bg-indigo-600/20 border border-indigo-500/30 text-white'
                    : 'hover:bg-slate-800/60 text-slate-300 border border-transparent'
                }`}
              >
                <div className="flex items-center gap-2 min-w-0 flex-1">
                  <MessageSquare className="w-3.5 h-3.5 flex-shrink-0 text-indigo-400" />
                  {renamingId === conv.id ? (
                    <input
                      autoFocus
                      value={renameText}
                      onChange={(e) => setRenameText(e.target.value)}
                      onBlur={() => handleRenameConversation(conv.id)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') handleRenameConversation(conv.id);
                        if (e.key === 'Escape') setRenamingId(null);
                      }}
                      onClick={(e) => e.stopPropagation()}
                      className="w-full bg-slate-950 border border-indigo-500 rounded px-1.5 py-0.5 text-xs text-white"
                    />
                  ) : (
                    <span className="text-xs font-medium truncate">{conv.title}</span>
                  )}
                </div>

                <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity ml-1">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setRenamingId(conv.id);
                      setRenameText(conv.title);
                    }}
                    title="Rename"
                    className="p-1 rounded hover:bg-slate-700 text-slate-400 hover:text-white"
                  >
                    <Pencil className="w-3 h-3" />
                  </button>
                  <button
                    onClick={(e) => handleToggleSave(conv, e)}
                    title={conv.is_saved ? 'Unsave' : 'Save'}
                    className={`p-1 rounded hover:bg-slate-700 ${
                      conv.is_saved ? 'text-amber-400' : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    <Bookmark className="w-3 h-3" />
                  </button>
                  <button
                    onClick={(e) => handleDeleteConversation(conv.id, e)}
                    title="Delete"
                    className="p-1 rounded hover:bg-slate-700 text-slate-400 hover:text-rose-400"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Main Chat Container */}
      <main className="flex-1 flex flex-col bg-[#FAFAFA] dark:bg-[#141414] border border-[#E5E5E5] dark:border-[#2E2E2E] rounded-2xl overflow-hidden shadow-sm">
        {/* Mobile-only History Toggle */}
        <div className="md:hidden px-4 py-2 border-b border-[#E5E5E5] dark:border-[#2E2E2E] bg-white dark:bg-[#1A1A1A] flex items-center justify-between">
          <button
            type="button"
            onClick={() => setMobileSidebarOpen((v) => !v)}
            className="p-1.5 rounded-lg bg-white dark:bg-[#242424] border border-[#E5E5E5] dark:border-[#2E2E2E] text-[#242424] dark:text-neutral-200 flex items-center gap-1.5 text-xs font-medium"
            title="Toggle History"
          >
            <MessageSquare className="w-4 h-4 text-[#FF6B5E]" />
            <span>History</span>
          </button>
        </div>

        {/* Explicit Missing Provider Setup Banner (hidden when any real provider is active) */}
        {aiStatus && !(aiStatus.any_provider_configured ?? aiStatus.openai_configured) && (
          <div className="px-4 py-2.5 bg-amber-500/10 border-b border-amber-500/30 flex items-start gap-2.5 text-xs text-amber-200">
            <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
            <div className="space-y-1">
              <div>
                <strong>No AI Provider Configured:</strong> Add an API key (OpenAI, Gemini, Groq, or OpenRouter) in{' '}
                <code className="px-1 py-0.5 rounded bg-amber-950/60">backend/.env</code> and restart the backend, <strong>or</strong> use free local AI with Ollama.
              </div>
              {aiStatus.ollama?.setup_instructions && (
                <div className="text-amber-300/90">
                  Local Ollama: {aiStatus.ollama.setup_instructions}
                </div>
              )}
            </div>
          </div>
        )}

        {activeTab === 'solver' ? (
          <div className="flex-1 overflow-y-auto p-6 space-y-5">
            <div className="bg-slate-950/60 border border-slate-800 rounded-2xl p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-lg font-semibold text-white">AI Step-by-Step Problem Solver</h3>
                  <p className="text-xs text-slate-400">
                    Solve Math, Physics, Chemistry, Biology, Economics, Accounting &amp; Programming problems with automated verification.
                  </p>
                </div>
                <select
                  value={solverSubject}
                  onChange={(e) => setSolverSubject(e.target.value)}
                  className="bg-slate-900 border border-slate-700 rounded-xl px-3 py-1.5 text-xs text-white"
                >
                  {['Mathematics', 'Physics', 'Chemistry', 'Biology', 'Computer Science', 'Programming', 'Statistics', 'Economics', 'Accounting', 'Engineering', 'General'].map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>

              <textarea
                rows={3}
                value={solverProblem}
                onChange={(e) => setSolverProblem(e.target.value)}
                placeholder="Enter your problem, equation (e.g. 2H2 + O2 -> 2H2O), or question..."
                className="w-full bg-slate-900 border border-slate-800 rounded-xl p-3 text-sm text-white"
              />

              {['Programming', 'Computer Science', 'Engineering'].includes(solverSubject) && (
                <textarea
                  rows={4}
                  value={solverCode}
                  onChange={(e) => setSolverCode(e.target.value)}
                  placeholder="Optional: Paste your code here for debugging & complexity analysis..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs font-mono text-indigo-200"
                />
              )}

              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-xs text-slate-400">
                  <button
                    type="button"
                    onClick={() => imageInputRef.current?.click()}
                    className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 hover:text-white flex items-center gap-1.5"
                  >
                    <ImageIcon className="w-3.5 h-3.5" /> Upload Image / Screenshot
                  </button>
                  <button
                    type="button"
                    onClick={handleVoiceInput}
                    className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 hover:text-white flex items-center gap-1.5"
                  >
                    <Mic className="w-3.5 h-3.5" /> Voice
                  </button>
                </div>
                <button
                  type="button"
                  disabled={solving || !solverProblem.trim()}
                  onClick={() => handleSolveProblem()}
                  className="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white text-xs font-semibold flex items-center gap-2"
                >
                  {solving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                  Solve Step-by-Step
                </button>
              </div>
            </div>

            {solverNotice && (
              <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300">
                {solverNotice}
              </div>
            )}

            {solverSolution && (
              <div className="bg-slate-800/60 border border-slate-700 rounded-2xl p-5 space-y-4">
                {solverVerification?.verified && (
                  <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-xs text-emerald-300">
                    <CheckCircle className="w-3.5 h-3.5" />
                    {solverVerification.method === 'ast_math_evaluator'
                      ? `Math Verified: ${solverVerification.computed_value}`
                      : solverVerification.method === 'chemical_atom_balance'
                      ? `Chemical Equation ${solverVerification.balanced ? 'Balanced' : 'Unbalanced'}`
                      : 'Verified'}
                  </div>
                )}

                <div className="prose prose-invert prose-sm max-w-none">
                  <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex, rehypeHighlight]}>
                    {solverSolution}
                  </ReactMarkdown>
                </div>

                <div className="pt-3 border-t border-slate-700 flex flex-wrap gap-2 text-xs">
                  <button onClick={() => handleSolveProblem('Explain this in simpler terms')} className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-200">
                    Simpler Explanation
                  </button>
                  <button onClick={() => handleSolveProblem('Show an alternative solving method')} className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-200">
                    Alternative Method
                  </button>
                  <button onClick={() => handleSolveProblem('Give 2 similar practice examples with answers')} className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-200">
                    Similar Examples
                  </button>
                  <button onClick={handleSaveSolutionAsNote} className="px-3 py-1.5 rounded-lg bg-emerald-600/20 border border-emerald-500/30 text-emerald-300 hover:bg-emerald-600/30">
                    Save as Note
                  </button>
                  <a href="/dashboard/questions" className="px-3 py-1.5 rounded-lg bg-indigo-600/20 border border-indigo-500/30 text-indigo-300 hover:bg-indigo-600/30">
                    Generate Practice Questions →
                  </a>
                </div>
              </div>
            )}
          </div>
        ) : activeTab === 'chat' ? (
          <>
            {/* Messages Viewport */}
            <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-5 space-y-6">
              {messages.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center max-w-2xl mx-auto text-center space-y-6 py-8">
                  <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-indigo-500/20 to-purple-600/20 border border-indigo-500/30 flex items-center justify-center">
                    <Sparkles className="w-7 h-7 text-indigo-400" />
                  </div>
                  <div className="space-y-2">
                    <h2 className="text-2xl font-bold text-white">How can I help you today?</h2>
                    <p className="text-sm text-slate-400">
                      Ask anything across programming, math, science, writing, research, career prep, or upload images &amp; documents.
                    </p>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full text-left">
                    {SUGGESTED_PROMPTS.map((item) => (
                      <button
                        key={item.title}
                        onClick={() => sendMessageStream(item.prompt)}
                        className="p-3.5 rounded-xl bg-slate-950/60 hover:bg-slate-800/80 border border-slate-800 hover:border-indigo-500/40 transition-all group"
                      >
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-indigo-400 mb-1">
                          {item.category}
                        </div>
                        <div className="text-sm font-medium text-slate-200 group-hover:text-white">
                          {item.title}
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <>
                  {messages.length > visibleMsgLimit && (
                    <div className="flex justify-center pb-2">
                      <button
                        type="button"
                        onClick={() => setVisibleMsgLimit((n) => n + 50)}
                        className="px-3 py-1 rounded-full border border-[#E5E5E5] dark:border-[#2E2E2E] bg-white dark:bg-[#1A1A1A] text-xs text-[#737373] hover:text-[#FF6B5E] transition-colors"
                      >
                        Show earlier messages ({messages.length - visibleMsgLimit} hidden)
                      </button>
                    </div>
                  )}
                  {messages.slice(-visibleMsgLimit).map((msg) => (
                  <div
                    key={msg.id}
                    className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                    <div
                      className={`group max-w-[88%] sm:max-w-[78%] rounded-2xl px-4 py-3 ${
                        msg.role === 'user'
                          ? 'bg-[#FF6B5E] text-white rounded-br-sm shadow-sm'
                          : msg.is_error
                          ? 'bg-rose-50 dark:bg-rose-950/40 border border-rose-300 dark:border-rose-500/40 text-rose-900 dark:text-rose-100 rounded-bl-sm'
                          : 'bg-white dark:bg-[#1A1A1A] border border-[#E5E5E5] dark:border-[#2E2E2E] text-[#242424] dark:text-neutral-100 rounded-bl-sm shadow-sm'
                      }`}
                    >
                      {msg.role === 'assistant' ? (
                        <div className="prose prose-neutral dark:prose-invert prose-sm max-w-none leading-relaxed">
                          {msg.content ? (
                            <ReactMarkdown
                              remarkPlugins={[remarkGfm, remarkMath]}
                              rehypePlugins={[rehypeKatex, rehypeHighlight]}
                              components={{
                                code: CodeBlock as React.ComponentType<React.HTMLAttributes<HTMLElement>>,
                              }}
                            >
                              {msg.content}
                            </ReactMarkdown>
                          ) : (
                            <div className="flex items-center gap-2 text-slate-400 text-sm py-1">
                              <Loader2 className="w-4 h-4 animate-spin text-indigo-400" />
                              <span>Thinking...</span>
                            </div>
                          )}

                          {msg.knowledge_sources && msg.knowledge_sources.length > 0 && (
                            <div className="mt-3 pt-2.5 border-t border-slate-700/70 flex flex-wrap items-center gap-1.5">
                              <span className="text-[10px] uppercase tracking-wider text-emerald-400 font-semibold mr-1">
                                Cited Sources:
                              </span>
                              {msg.knowledge_sources.map((ks, i) => (
                                <span
                                  key={i}
                                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-500/10 border border-emerald-500/30 text-[11px] text-emerald-300"
                                >
                                  <FileText className="w-3 h-3" />
                                  <span>{ks.title} (p.{ks.page_number})</span>
                                </span>
                              ))}
                            </div>
                          )}

                          {msg.web_sources && msg.web_sources.length > 0 && (
                            <div className="mt-3 pt-2.5 border-t border-slate-700/70 flex flex-wrap gap-1.5">
                              {msg.web_sources.map((src, i) => (
                                <a
                                  key={i}
                                  href={src.url}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-slate-900/90 border border-slate-700 text-[11px] text-indigo-300 hover:text-white no-underline"
                                >
                                  <Globe className="w-3 h-3" />
                                  <span className="truncate max-w-[180px]">{src.title || src.url}</span>
                                </a>
                              ))}
                            </div>
                          )}
                        </div>
                      ) : (
                        <p className="text-sm whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                      )}

                      {/* Message Action Bar & Timestamp */}
                      {msg.content && (
                        <div
                          className={`mt-2 pt-1.5 flex items-center gap-1.5 text-xs flex-wrap ${
                            msg.role === 'user'
                              ? 'justify-end text-indigo-200/80'
                              : 'justify-start text-slate-400 border-t border-slate-700/50'
                          }`}
                        >
                          <span className="text-[10px] opacity-70 mr-1">
                            {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                          </span>
                          <button
                            onClick={() => handleCopyMessage(msg.id, msg.content)}
                            title="Copy"
                            className="p-1 rounded hover:bg-slate-700/60 hover:text-white transition-colors"
                          >
                            {copiedMsgId === msg.id ? (
                              <Check className="w-3.5 h-3.5 text-emerald-400" />
                            ) : (
                              <Copy className="w-3.5 h-3.5" />
                            )}
                          </button>

                          {msg.role === 'user' && !msg.id.startsWith('temp-') && (
                            <button
                              onClick={() => {
                                setEditingMessageId(msg.id);
                                setInput(msg.content);
                                textareaRef.current?.focus();
                              }}
                              title="Edit & Resend"
                              className="p-1 rounded hover:bg-indigo-500/40 hover:text-white transition-colors"
                            >
                              <Pencil className="w-3.5 h-3.5" />
                            </button>
                          )}

                          {msg.role === 'assistant' && !msg.id.startsWith('temp-') && (
                            <>
                              <button
                                onClick={() => handleRegenerate(msg.id)}
                                title={msg.is_error ? 'Retry' : 'Regenerate'}
                                className="p-1 rounded hover:bg-slate-700/60 hover:text-white transition-colors flex items-center gap-1"
                              >
                                <RotateCcw className="w-3.5 h-3.5" />
                                {msg.is_error && <span>Retry</span>}
                              </button>
                              <button
                                onClick={() => handleFeedback(msg.id, 1)}
                                title="Helpful"
                                className={`p-1 rounded hover:bg-slate-700/60 transition-colors ${
                                  msg.feedback === 1 ? 'text-emerald-400' : 'hover:text-white'
                                }`}
                              >
                                <ThumbsUp className="w-3.5 h-3.5" />
                              </button>
                              <button
                                onClick={() => handleFeedback(msg.id, -1, 'not_helpful')}
                                title="Not helpful"
                                className={`p-1 rounded hover:bg-slate-700/60 transition-colors ${
                                  msg.feedback === -1 ? 'text-rose-400' : 'hover:text-white'
                                }`}
                              >
                                <ThumbsDown className="w-3.5 h-3.5" />
                              </button>
                              <button
                                onClick={() => handleFeedback(msg.id, -1, 'too_difficult')}
                                title="Too difficult"
                                className="px-1.5 py-0.5 rounded hover:bg-slate-700/60 text-[10px] text-slate-400 hover:text-amber-300 transition-colors"
                              >
                                Too Hard
                              </button>
                              <button
                                onClick={() => handleFeedback(msg.id, -1, 'too_simple')}
                                title="Too simple"
                                className="px-1.5 py-0.5 rounded hover:bg-slate-700/60 text-[10px] text-slate-400 hover:text-sky-300 transition-colors"
                              >
                                Too Simple
                              </button>
                              <button
                                onClick={() => handleFeedback(msg.id, -1, 'more_examples')}
                                title="Need more examples"
                                className="px-1.5 py-0.5 rounded hover:bg-slate-700/60 text-[10px] text-slate-400 hover:text-emerald-300 transition-colors"
                              >
                                More Examples
                              </button>
                              <button
                                onClick={() => handleFeedback(msg.id, -1, 'incorrect')}
                                title="Report incorrect answer"
                                className="px-1.5 py-0.5 rounded hover:bg-slate-700/60 text-[10px] text-slate-400 hover:text-rose-300 transition-colors"
                              >
                                Incorrect
                              </button>
                              <button
                                onClick={() => handleSpeak(msg.id, msg.content)}
                                disabled={ttsMuted}
                                aria-label={speakingMsgId === msg.id ? (isPausedTts ? 'Resume speech' : 'Pause speech') : 'Read message aloud'}
                                title={ttsMuted ? 'Speech muted' : speakingMsgId === msg.id ? (isPausedTts ? 'Resume' : 'Pause') : `Read Aloud (${ttsSpeed}x)`}
                                className={`p-1 rounded hover:bg-slate-700/60 transition-colors disabled:opacity-40 ${
                                  speakingMsgId === msg.id ? 'text-indigo-400' : 'hover:text-white'
                                }`}
                              >
                                {speakingMsgId === msg.id ? (
                                  isPausedTts ? <Play className="w-3.5 h-3.5" /> : <Pause className="w-3.5 h-3.5" />
                                ) : (
                                  <Volume2 className="w-3.5 h-3.5" />
                                )}
                              </button>
                              {speakingMsgId === msg.id && (
                                <button
                                  onClick={handleStopSpeak}
                                  aria-label="Stop reading aloud"
                                  title="Stop Reading"
                                  className="p-1 rounded hover:bg-slate-700/60 text-rose-400"
                                >
                                  <Square className="w-3 h-3 fill-current" />
                                </button>
                              )}
                            </>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                  ))}
                </>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Composer Area */}
            <div className="p-4 border-t border-[#E5E5E5] dark:border-[#2E2E2E] bg-white dark:bg-[#1A1A1A] space-y-2.5">
              {editingMessageId && (
                <div className="flex items-center justify-between px-3 py-1.5 rounded-lg bg-indigo-500/15 border border-indigo-500/30 text-xs text-indigo-200">
                  <span>Editing previous message — sending will regenerate the response from that point.</span>
                  <button
                    onClick={() => {
                      setEditingMessageId(null);
                      setInput('');
                    }}
                    className="text-indigo-300 hover:text-white"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              )}

              {voiceError && (
                <div
                  role="alert"
                  className="flex items-center justify-between gap-2 px-3 py-2 rounded-xl bg-rose-500/15 border border-rose-500/30 text-xs text-rose-200"
                >
                  <div className="flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
                    <span>{voiceError}</span>
                  </div>
                  <button
                    type="button"
                    aria-label="Dismiss voice error"
                    onClick={() => setVoiceError(null)}
                    className="text-rose-300 hover:text-white"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              )}

              {isListening && (
                <div
                  aria-live="polite"
                  className="flex flex-wrap items-center justify-between gap-3 px-3.5 py-2.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs"
                >
                  <div className="flex items-center gap-2.5 min-w-0 flex-1">
                    <span className="relative flex h-2.5 w-2.5 shrink-0">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75" />
                      <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-rose-500" />
                    </span>
                    <span className="font-semibold text-rose-300 shrink-0">Recording</span>
                    <span className="text-slate-200 truncate">
                      {voiceTranscript || 'Listening... speak your question'}
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <button
                      type="button"
                      onClick={() => handleStopVoiceInput(false)}
                      className="px-2.5 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-medium transition-colors"
                    >
                      Stop &amp; Use
                    </button>
                    <button
                      type="button"
                      onClick={() => handleStopVoiceInput(true)}
                      className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white transition-colors"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              )}

              {attachments.some((a) => a.is_image) && (
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="text-[11px] font-medium text-indigo-300 mr-1">Visual Q&amp;A:</span>
                  {[
                    { label: 'Explain this image', prompt: 'Explain this uploaded image clearly step by step based only on what is visible.' },
                    { label: 'Solve this question', prompt: 'Solve the question shown in this uploaded image step by step.' },
                    { label: 'Explain this diagram', prompt: 'Break down this diagram into its components and explain the visible labels and relationships.' },
                    { label: 'Describe this chart', prompt: 'Describe the axes, visible data points, and key trends shown in this chart.' },
                    { label: 'Explain math equation', prompt: 'Read and explain the mathematical equation shown in this image and solve it step by step.' },
                    { label: 'Convert to study notes', prompt: 'Convert the content visible in this image into structured, easy-to-revise study notes.' },
                  ].map((chip) => (
                    <button
                      key={chip.label}
                      type="button"
                      disabled={isStreaming}
                      onClick={() => sendMessageStream(chip.prompt)}
                      className="px-2.5 py-1 rounded-full bg-indigo-500/15 hover:bg-indigo-500/25 border border-indigo-500/30 text-[11px] text-indigo-200 hover:text-white transition-colors disabled:opacity-40"
                    >
                      {chip.label}
                    </button>
                  ))}
                </div>
              )}

              {attachments.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {attachments.map((att) => (
                    <div
                      key={att.id}
                      className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-slate-200"
                    >
                      {att.is_image && att.preview_url ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img src={att.preview_url} alt={att.filename} className="w-6 h-6 rounded object-cover" />
                      ) : (
                        <FileText className="w-4 h-4 text-indigo-400" />
                      )}
                      <span className="truncate max-w-[140px]">{att.filename}</span>
                      <button
                        type="button"
                        aria-label={`Remove ${att.filename}`}
                        onClick={() => handleDeleteAttachment(att.id)}
                        className="text-slate-400 hover:text-rose-400"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              )}

              <div className="flex items-end gap-2 bg-[#FAFAFA] dark:bg-[#242424] border border-[#E5E5E5] dark:border-[#2E2E2E] focus-within:border-[#FF6B5E] rounded-2xl p-2 transition-colors">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.docx,.pptx,.txt,.csv,.md"
                  multiple
                  className="hidden"
                  onChange={(e) => handleUploadFiles(e.target.files)}
                />
                <input
                  ref={imageInputRef}
                  type="file"
                  accept=".png,.jpg,.jpeg,.webp"
                  multiple
                  className="hidden"
                  onChange={(e) => handleUploadFiles(e.target.files)}
                />

                <button
                  type="button"
                  disabled={isUploading || isStreaming}
                  onClick={() => fileInputRef.current?.click()}
                  aria-label="Attach Document"
                  title="Attach Document (PDF, DOCX, PPTX, TXT, CSV)"
                  className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-50"
                >
                  {isUploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Paperclip className="w-4 h-4" />}
                </button>

                <button
                  type="button"
                  disabled={isUploading || isStreaming}
                  onClick={() => imageInputRef.current?.click()}
                  aria-label="Attach Image"
                  title="Attach Image (PNG, JPG, JPEG, WEBP)"
                  className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-50"
                >
                  <ImageIcon className="w-4 h-4" />
                </button>

                <button
                  type="button"
                  onClick={handleVoiceInput}
                  aria-label={isListening ? 'Stop voice input' : 'Start voice input'}
                  title={isListening ? 'Stop Recording' : 'Voice Input'}
                  className={`p-2 rounded-xl transition-colors ${
                    isListening
                      ? 'bg-rose-500/20 text-rose-400 animate-pulse'
                      : 'text-slate-400 hover:text-white hover:bg-slate-800'
                  }`}
                >
                  {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
                </button>

                <textarea
                  ref={textareaRef}
                  rows={1}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      sendMessageStream();
                    }
                  }}
                  placeholder="Message AI Tutor, ask your doubt or share a question..."
                  className="flex-1 bg-transparent text-sm text-[#242424] dark:text-neutral-100 placeholder-[#737373] resize-none focus:outline-none py-2 px-1 max-h-[180px]"
                />

                {isStreaming ? (
                  <button
                    type="button"
                    onClick={() => abortControllerRef.current?.abort()}
                    aria-label="Stop Generation"
                    title="Stop Generation"
                    className="p-2.5 rounded-xl bg-rose-600 hover:bg-rose-500 text-white transition-colors"
                  >
                    <Square className="w-4 h-4 fill-current" />
                  </button>
                ) : (
                  <button
                    type="button"
                    disabled={!input.trim()}
                    onClick={() => sendMessageStream()}
                    aria-label="Send Message"
                    title="Send Message"
                    className="p-2.5 rounded-xl bg-[#FF6B5E] hover:bg-[#E9544F] disabled:bg-[#A3A3A3] disabled:opacity-60 text-white transition-colors"
                  >
                    <Send className="w-4 h-4" />
                  </button>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400 px-1">
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={handleToggleMute}
                    aria-label={ttsMuted ? 'Unmute AI voice output' : 'Mute AI voice output'}
                    className={`inline-flex items-center gap-1 hover:text-white transition-colors ${
                      ttsMuted ? 'text-rose-400' : ''
                    }`}
                  >
                    {ttsMuted ? <VolumeX className="w-3.5 h-3.5" /> : <Volume2 className="w-3.5 h-3.5" />}
                    <span>{ttsMuted ? 'Voice Muted' : 'Voice On'}</span>
                  </button>
                  <label className="inline-flex items-center gap-1.5">
                    <span>Speed:</span>
                    <select
                      aria-label="Speech playback speed"
                      value={ttsSpeed}
                      onChange={(e) => setTtsSpeed(Number(e.target.value))}
                      className="bg-slate-900 border border-slate-700 rounded px-1.5 py-0.5 text-[11px] text-slate-200 focus:outline-none"
                    >
                      <option value={0.75}>0.75x</option>
                      <option value={1}>1x</option>
                      <option value={1.25}>1.25x</option>
                      <option value={1.5}>1.5x</option>
                    </select>
                  </label>
                  <button
                    type="button"
                    onClick={() => setVoiceAutoSpeak((v) => !v)}
                    aria-pressed={voiceAutoSpeak}
                    className={`px-2 py-0.5 rounded border transition-colors ${
                      voiceAutoSpeak
                        ? 'bg-indigo-500/20 border-indigo-500/40 text-indigo-300'
                        : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    Auto-read voice replies: {voiceAutoSpeak ? 'On' : 'Off'}
                  </button>
                  <div className="inline-flex items-center rounded-lg border border-[#E5E5E5] dark:border-[#2E2E2E] overflow-hidden" role="group" aria-label="Response speed mode">
                    {(['fast', 'balanced', 'detailed'] as const).map((m) => (
                      <button
                        key={m}
                        type="button"
                        onClick={() => setResponseMode(m)}
                        className={`px-2 py-0.5 text-[11px] font-medium capitalize transition-colors ${
                          responseMode === m
                            ? 'bg-[#FF6B5E] text-white'
                            : 'text-[#737373] hover:text-[#242424] dark:hover:text-white'
                        }`}
                      >
                        {m}
                      </button>
                    ))}
                  </div>
                </div>
                <span className="text-[#737373]">Supports PNG, JPG, JPEG, WEBP, PDF, DOCX, PPTX, TXT, CSV</span>
              </div>
            </div>
          </>
        ) : (
          /* Interactive Teach Me Mode (Preserved Phase 4 Feature) */
          <div className="flex-1 overflow-y-auto p-6 space-y-6">
            <div className="bg-slate-950/60 border border-slate-800 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
              <div>
                <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                  <Award className="w-5 h-5 text-amber-400" />
                  Interactive Teach Me Mode
                </h3>
                <p className="text-xs text-slate-400 mt-1">
                  Master any topic step-by-step with Socratic checkpoints and mastery tracking.
                </p>
              </div>
              <div className="flex items-center gap-3">
                <div className="text-right">
                  <div className="text-xs text-slate-400">Mastery</div>
                  <div className="text-lg font-bold text-indigo-400">{teachMastery}%</div>
                </div>
                <div className="px-3 py-1.5 rounded-xl bg-indigo-500/15 border border-indigo-500/30 text-xs font-medium text-indigo-300">
                  Step {teachStep + 1}: {teachStepName}
                </div>
              </div>
            </div>

            <div className="flex gap-3">
              <input
                type="text"
                value={teachTopic}
                onChange={(e) => setTeachTopic(e.target.value)}
                placeholder="Enter a topic to master..."
                className="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-indigo-500"
              />
              <button
                onClick={handleTeachStep}
                disabled={teachLoading}
                className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium flex items-center gap-2 disabled:opacity-50"
              >
                {teachLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
                {teachFeedback ? 'Continue' : 'Start Lesson'}
              </button>
            </div>

            {teachFeedback && (
              <div className="bg-slate-800/60 border border-slate-700 rounded-2xl p-5 space-y-4">
                <div className="prose prose-invert prose-sm max-w-none">
                  <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
                    {teachFeedback}
                  </ReactMarkdown>
                </div>
                <div className="pt-3 border-t border-slate-700 flex gap-2">
                  <input
                    type="text"
                    value={studentAnswer}
                    onChange={(e) => setStudentAnswer(e.target.value)}
                    placeholder="Type your answer or reflection..."
                    className="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-3.5 py-2 text-sm text-white"
                  />
                  <button
                    onClick={handleTeachStep}
                    disabled={teachLoading}
                    className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium flex items-center gap-1.5"
                  >
                    <CheckCircle className="w-4 h-4" /> Submit
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            )}

            {!teachFeedback && (
              <div className="text-center py-12 text-slate-500 text-sm flex flex-col items-center gap-2">
                <HelpCircle className="w-8 h-8 text-slate-600" />
                Click <strong>Start Lesson</strong> to begin an interactive guided walkthrough.
              </div>
            )}
          </div>
        )}
      </main>

      {/* Personalization Settings Modal */}
      {showSettings && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold text-white">AI Personalization</h3>
              <button onClick={() => setShowSettings(false)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-3 text-sm">
              <div>
                <label className="block text-xs text-slate-400 mb-1">Response Length</label>
                <select
                  value={preferences.preferred_length}
                  onChange={(e) => setPreferences({ ...preferences, preferred_length: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white"
                >
                  <option value="Concise">Concise</option>
                  <option value="Balanced">Balanced</option>
                  <option value="Detailed">Detailed</option>
                </select>
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Explanation Difficulty</label>
                <select
                  value={preferences.explanation_difficulty}
                  onChange={(e) => setPreferences({ ...preferences, explanation_difficulty: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white"
                >
                  <option value="Beginner">Beginner</option>
                  <option value="Intermediate">Intermediate</option>
                  <option value="Advanced">Advanced</option>
                </select>
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Preferred Language</label>
                <input
                  type="text"
                  value={preferences.preferred_language}
                  onChange={(e) => setPreferences({ ...preferences, preferred_language: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Response Tone</label>
                <input
                  type="text"
                  value={preferences.response_tone}
                  onChange={(e) => setPreferences({ ...preferences, response_tone: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setShowSettings(false)}
                className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 text-sm hover:bg-slate-700"
              >
                Cancel
              </button>
              <button
                onClick={handleSavePreferences}
                disabled={savingPrefs}
                className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium flex items-center gap-2"
              >
                {savingPrefs && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                Save Preferences
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
