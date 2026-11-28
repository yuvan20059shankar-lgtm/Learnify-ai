'use client';

import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { useAuthStore } from '@/store/authStore';
import {
  Activity, AlertTriangle, CheckCircle2, Cpu, DollarSign,
  Loader2, RefreshCw, Server, ShieldAlert, Terminal, XCircle, Zap
} from 'lucide-react';

interface ProviderStatus {
  id: string;
  name: string;
  priority: number;
  configured: boolean;
  default_model: string;
  supports_vision: boolean;
  is_local: boolean;
  cli_installed?: boolean;
  server_running?: boolean;
  available_models?: string[];
  setup_instructions?: string | null;
}

interface RecentError {
  provider: string;
  code: string;
  message: string;
  timestamp: string;
}

interface UsageSummary {
  total_requests: number;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  estimated_cost_usd: number;
  by_model: {
    model: string;
    requests: number;
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
    estimated_cost_usd: number;
  }[];
}

interface PerformanceSummary {
  sample_count: number;
  failed_requests: number;
  avg_ttft_ms: number;
  avg_total_ms: number;
  avg_tokens_per_sec: number;
  recent: {
    provider: string;
    model: string;
    response_mode: string;
    ttft_ms: number;
    total_ms: number;
    load_ms: number;
    tokens_generated: number;
    tokens_per_sec: number;
    status: string;
    timestamp: string;
  }[];
}

interface AdminAIStatusResponse {
  any_provider_configured: boolean;
  active_provider: string | null;
  active_provider_name: string | null;
  active_model: string | null;
  providers: ProviderStatus[];
  recent_errors: RecentError[];
  performance?: PerformanceSummary;
  usage: UsageSummary;
}

interface TestResult {
  provider: string;
  connected: boolean;
  status: string;
  message: string;
  model?: string;
}

export default function AdminAIStatusPage() {
  const { user, openAuthModal } = useAuthStore();
  const [data, setData] = useState<AdminAIStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [testingId, setTestingId] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, TestResult>>({});
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [postLaunch, setPostLaunch] = useState<any>(null);

  const fetchStatus = async () => {
    setLoading(true);
    setError(null);
    try {
      const [res, plRes] = await Promise.all([
        api.get('/ai/admin/status'),
        api.get('/feedback/admin/analytics').catch(() => ({ data: null })),
      ]);
      setData(res.data);
      setPostLaunch(plRes.data);
    } catch (err: unknown) {
      const status = (err as { response?: { status?: number } })?.response?.status;
      if (status === 403) {
        setError('Administrator access is required to view the AI Service Status Dashboard.');
      } else {
        setError('Failed to load AI Service Status.');
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStatus();
  }, [user?.role]);

  const handleTestConnection = async (providerId: string) => {
    setTestingId(providerId);
    try {
      const res = await api.post(`/ai/admin/test-connection/${providerId}`);
      setTestResults((prev) => ({ ...prev, [providerId]: res.data }));
    } catch {
      setTestResults((prev) => ({
        ...prev,
        [providerId]: {
          provider: providerId,
          connected: false,
          status: 'request_failed',
          message: 'Connection test request failed.',
        },
      }));
    } finally {
      setTestingId(null);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96 text-slate-300 gap-3">
        <Loader2 className="w-6 h-6 animate-spin text-indigo-400" />
        <span>Loading AI Service Status...</span>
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
    <div className="space-y-6 text-slate-100 max-w-6xl mx-auto">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
            <Cpu className="w-6 h-6 text-indigo-400" />
            AI Service Status Dashboard
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Monitor multi-provider connectivity, automatic fallback priority, token usage, and local Ollama models. Secret keys are never exposed.
          </p>
        </div>
        <button
          onClick={fetchStatus}
          className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-sm font-medium flex items-center gap-2"
        >
          <RefreshCw className="w-4 h-4" />
          Refresh Status
        </button>
      </div>

      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400 flex items-center gap-1.5">
            <Activity className="w-3.5 h-3.5 text-indigo-400" />
            Active Provider
          </div>
          <div className="text-lg font-bold text-white mt-1.5">
            {data?.active_provider_name || 'None Configured'}
          </div>
          <div className="text-xs text-slate-400 mt-0.5 truncate">
            Model: {data?.active_model || 'N/A'}
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400 flex items-center gap-1.5">
            <Zap className="w-3.5 h-3.5 text-emerald-400" />
            API Connection Health
          </div>
          <div className="text-lg font-bold mt-1.5 flex items-center gap-2">
            {data?.any_provider_configured ? (
              <span className="text-emerald-400">Operational</span>
            ) : (
              <span className="text-amber-400">Setup Required</span>
            )}
          </div>
          <div className="text-xs text-slate-400 mt-0.5">
            {data?.providers.filter((p) => p.configured).length || 0} of {data?.providers.length || 5} providers ready
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400 flex items-center gap-1.5">
            <Server className="w-3.5 h-3.5 text-purple-400" />
            Total Token Usage
          </div>
          <div className="text-lg font-bold text-white mt-1.5">
            {(data?.usage.total_tokens || 0).toLocaleString()}
          </div>
          <div className="text-xs text-slate-400 mt-0.5">
            Across {data?.usage.total_requests || 0} AI requests
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400 flex items-center gap-1.5">
            <DollarSign className="w-3.5 h-3.5 text-amber-400" />
            Estimated API Cost
          </div>
          <div className="text-lg font-bold text-white mt-1.5">
            ${(data?.usage.estimated_cost_usd || 0).toFixed(4)}
          </div>
          <div className="text-xs text-slate-400 mt-0.5">
            Based on logged token usage
          </div>
        </div>
      </div>

      {/* Performance Monitoring */}
      {data?.performance && (
        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-white">Streaming Latency &amp; Throughput</h2>
            <span className="text-xs text-slate-400">
              {data.performance.sample_count} sampled • {data.performance.failed_requests} failed
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800">
              <div className="text-slate-400">Avg Time to First Token</div>
              <div className="text-base font-bold text-white mt-1">{data.performance.avg_ttft_ms} ms</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800">
              <div className="text-slate-400">Avg Total Response</div>
              <div className="text-base font-bold text-white mt-1">{data.performance.avg_total_ms} ms</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800">
              <div className="text-slate-400">Avg Throughput</div>
              <div className="text-base font-bold text-white mt-1">{data.performance.avg_tokens_per_sec} tok/s</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800">
              <div className="text-slate-400">Failed Requests</div>
              <div className="text-base font-bold text-white mt-1">{data.performance.failed_requests}</div>
            </div>
          </div>
        </div>
      )}

      {/* Providers Grid */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
          <h2 className="font-semibold text-white">Configured AI Providers (Priority Order)</h2>
          <span className="text-xs text-slate-400">Automatic fallback enabled</span>
        </div>
        <div className="divide-y divide-slate-800">
          {data?.providers.map((provider) => {
            const test = testResults[provider.id];
            return (
              <div key={provider.id} className="p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div className="space-y-1.5">
                  <div className="flex items-center gap-2.5 flex-wrap">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-xs font-mono text-slate-300">
                      #{provider.priority}
                    </span>
                    <span className="font-semibold text-white">{provider.name}</span>
                    {provider.configured ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-xs text-emerald-300">
                        <CheckCircle2 className="w-3.5 h-3.5" /> Configured
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-slate-800 border border-slate-700 text-xs text-slate-400">
                        <XCircle className="w-3.5 h-3.5" /> Not Configured
                      </span>
                    )}
                    {data.active_provider === provider.id && (
                      <span className="px-2 py-0.5 rounded-full bg-indigo-500/20 border border-indigo-500/40 text-xs text-indigo-300 font-medium">
                        Active
                      </span>
                    )}
                  </div>

                  <div className="text-xs text-slate-400 flex flex-wrap gap-3">
                    <span>Default Model: <strong className="text-slate-200">{provider.default_model}</strong></span>
                    <span>Vision: <strong className="text-slate-200">{provider.supports_vision ? 'Yes' : 'Text Only'}</strong></span>
                    {provider.is_local && (
                      <span>
                        Server: <strong className="text-slate-200">{provider.server_running ? 'Running' : 'Offline'}</strong>
                        {' • '}Installed Models: <strong className="text-slate-200">{provider.available_models?.length || 0}</strong>
                      </span>
                    )}
                  </div>

                  {provider.setup_instructions && (
                    <div className="text-xs text-amber-300/90 flex items-center gap-1.5 mt-1">
                      <Terminal className="w-3.5 h-3.5 flex-shrink-0" />
                      <span>{provider.setup_instructions}</span>
                    </div>
                  )}

                  {test && (
                    <div
                      className={`mt-2 text-xs px-3 py-1.5 rounded-lg border inline-flex items-center gap-2 ${
                        test.connected
                          ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                          : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
                      }`}
                    >
                      {test.connected ? <CheckCircle2 className="w-3.5 h-3.5" /> : <AlertTriangle className="w-3.5 h-3.5" />}
                      <span>{test.message}</span>
                    </div>
                  )}
                </div>

                <button
                  onClick={() => handleTestConnection(provider.id)}
                  disabled={testingId === provider.id}
                  className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-xs font-medium flex items-center gap-2 self-start md:self-center"
                >
                  {testingId === provider.id ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Zap className="w-3.5 h-3.5" />
                  )}
                  Test Connection
                </button>
              </div>
            );
          })}
        </div>
      </div>

      {/* Recent Errors */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-2xl overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800">
          <h2 className="font-semibold text-white">Recent Provider Errors</h2>
        </div>
        {(!data?.recent_errors || data.recent_errors.length === 0) ? (
          <div className="p-6 text-sm text-slate-400">No recent provider errors recorded.</div>
        ) : (
          <div className="divide-y divide-slate-800">
            {data.recent_errors.map((err, i) => (
              <div key={i} className="px-5 py-3 flex items-center justify-between gap-4 text-xs">
                <div className="flex items-center gap-2.5">
                  <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0" />
                  <span className="font-semibold uppercase text-slate-300">{err.provider}</span>
                  <span className="px-1.5 py-0.5 rounded bg-slate-800 text-rose-300 font-mono">{err.code}</span>
                  <span className="text-slate-300">{err.message}</span>
                </div>
                <span className="text-slate-500 flex-shrink-0">
                  {new Date(err.timestamp).toLocaleTimeString()}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Post-Launch Learning Experience Analytics & Feedback */}
      {postLaunch && (
        <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-semibold text-white">Post-Launch Learning Experience Analytics (Privacy-Safe)</h2>
            <span className="text-xs text-slate-400">
              DAU: <strong className="text-white">{postLaunch.users?.daily_active_users ?? 0}</strong> •
              MAU: <strong className="text-white">{postLaunch.users?.monthly_active_users ?? 0}</strong> •
              Registered: <strong className="text-white">{postLaunch.users?.total_registered ?? 0}</strong>
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-slate-950/70 border border-slate-800">
              <div className="text-slate-400">AI Tutor Chats</div>
              <div className="text-lg font-bold text-white">{postLaunch.feature_usage?.ai_tutor_conversations ?? 0}</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-950/70 border border-slate-800">
              <div className="text-slate-400">Quizzes Submitted</div>
              <div className="text-lg font-bold text-white">{postLaunch.feature_usage?.quizzes_submitted ?? 0}</div>
            </div>
            <div className="p-3 rounded-xl bg-slate-950/70 border border-slate-800">
              <div className="text-slate-400">Notes &amp; Docs</div>
              <div className="text-lg font-bold text-white">
                {(postLaunch.feature_usage?.notes_generated ?? 0) + (postLaunch.feature_usage?.documents_uploaded ?? 0)}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-slate-950/70 border border-slate-800">
              <div className="text-slate-400">Tasks Completed</div>
              <div className="text-lg font-bold text-white">
                {postLaunch.feature_usage?.study_tasks_completed ?? 0} / {postLaunch.feature_usage?.study_tasks_total ?? 0}
              </div>
            </div>
          </div>
          {postLaunch.feedback_summary?.by_feature?.length > 0 && (
            <div className="text-xs space-y-1.5">
              <div className="font-semibold text-slate-300">Feature Feedback Ratings</div>
              <div className="flex flex-wrap gap-2">
                {postLaunch.feedback_summary.by_feature.map((f: { feature_key: string; count: number; avg_rating: number }) => (
                  <span key={f.feature_key} className="px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800 text-slate-300">
                    {f.feature_key}: <strong>{f.avg_rating}/5</strong> ({f.count})
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
