'use client';

import { useState } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { GitBranch, Search, Loader2 } from 'lucide-react';

export default function GitHubAnalyzerPage() {
  const [url, setUrl] = useState('https://github.com/octocat');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post('/github/analyze', { github_url: url });
      setData(res.data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-5xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <GitBranch className="h-8 w-8 text-white" /> GitHub Portfolio Analyzer
          </h1>
          <p className="text-zinc-400 text-sm mt-1">Inspect public GitHub repositories, languages, README descriptions, and portfolio completeness.</p>
        </div>

        <form onSubmit={handleAnalyze} className="bg-zinc-900 border border-zinc-800 rounded-2xl p-4 flex gap-3">
          <input required value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://github.com/username" className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-2.5 text-xs text-white" />
          <button type="submit" disabled={loading} className="bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold px-5 py-2.5 rounded-xl flex items-center gap-1.5">
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            Analyze Profile
          </button>
        </form>

        {data && (
          <div className="space-y-5">
            <div className="grid grid-cols-3 gap-4">
              <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
                <span className="text-xs text-zinc-400">Public Repos</span>
                <p className="text-2xl font-bold text-white">{data.public_repos_count}</p>
              </div>
              <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
                <span className="text-xs text-zinc-400">README / Desc Score</span>
                <p className="text-2xl font-bold text-emerald-400">{data.readme_quality_score}%</p>
              </div>
              <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
                <span className="text-xs text-zinc-400">Portfolio Score</span>
                <p className="text-2xl font-bold text-indigo-400">{data.portfolio_completeness_score}%</p>
              </div>
            </div>
            <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-2 text-xs">
              <p className="text-zinc-400 font-mono">API Status: {data.api_status}</p>
              <p className="text-amber-300">{(data.recommendations || []).join(' ')}</p>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
