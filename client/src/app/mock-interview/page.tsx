'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Mic, Send, Loader2 } from 'lucide-react';

export default function MockInterviewPage() {
  const [mode, setMode] = useState('Technical');
  const [role, setRole] = useState('Full-Stack Developer');
  const [interviewId, setInterviewId] = useState<string | null>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [answer, setAnswer] = useState('');
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get('/interview/history').then((res) => setHistory(res.data)).catch(() => {});
  }, []);

  const handleStart = async () => {
    setLoading(true);
    try {
      const res = await api.post('/interview/start', { mode, target_role: role });
      setInterviewId(res.data.interview_id);
      setMessages([{ role: 'interviewer', text: res.data.questions[0].question_text }]);
    } finally {
      setLoading(false);
    }
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!answer.trim() || !interviewId) return;
    const text = answer.trim();
    setMessages((prev) => [...prev, { role: 'candidate', text }]);
    setAnswer('');
    setLoading(true);
    try {
      const res = await api.post('/interview/answer', { interview_id: interviewId, answer_text: text });
      const ev = res.data.evaluation;
      setMessages((prev) => [
        ...prev,
        { role: 'interviewer', text: `${ev.feedback} (Practice Score: ${ev.overall_score}%)${res.data.next_question ? `\n\n${res.data.next_question}` : '\n\nInterview completed!'}` }
      ]);
      api.get('/interview/history').then((r) => setHistory(r.data));
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-5xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <Mic className="h-8 w-8 text-purple-400" /> AI Mock Interview
          </h1>
          <p className="text-zinc-400 text-sm mt-1">Practice HR, Technical, Behavioural, Coding, and Project-based interviews with structured feedback.</p>
        </div>

        {!interviewId ? (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <select value={mode} onChange={(e) => setMode(e.target.value)} className="bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white">
                <option>Technical</option><option>HR</option><option>Behavioural</option><option>Coding</option><option>Project-based</option>
              </select>
              <input value={role} onChange={(e) => setRole(e.target.value)} placeholder="Target Role" className="bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white" />
            </div>
            <button onClick={handleStart} disabled={loading} className="bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold px-6 py-3 rounded-xl">
              {loading ? 'Starting...' : 'Start Mock Interview'}
            </button>
          </div>
        ) : (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            <div className="space-y-3 max-h-96 overflow-y-auto">
              {messages.map((m, i) => (
                <div key={i} className={`p-4 rounded-2xl text-xs whitespace-pre-wrap ${m.role === 'interviewer' ? 'bg-zinc-950 border border-zinc-800 text-zinc-200' : 'bg-indigo-600 text-white ml-12'}`}>
                  {m.text}
                </div>
              ))}
            </div>
            <form onSubmit={handleSend} className="flex gap-2">
              <input value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Type your interview answer..." className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-3 text-xs text-white" />
              <button type="submit" disabled={loading} className="bg-purple-600 hover:bg-purple-500 text-white px-5 py-3 rounded-xl">
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
              </button>
            </form>
          </div>
        )}

        {history.length > 0 && (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-2">
            <h2 className="text-sm font-bold text-white">Recent Interview History</h2>
            {history.map((h) => (
              <div key={h.id} className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 flex justify-between text-xs">
                <span className="text-white">{h.mode} • {h.target_role}</span>
                <span className="text-emerald-400 font-bold">{h.average_score}% ({h.status})</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
