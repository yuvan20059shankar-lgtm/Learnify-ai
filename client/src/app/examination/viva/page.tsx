'use client';

import { useState } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Mic, MicOff, Send, Volume2, Loader2 } from 'lucide-react';

export default function VivaSimulatorPage() {
  const [subject, setSubject] = useState('Computer Networks');
  const [topic, setTopic] = useState('TCP Congestion Control');
  const [difficulty, setDifficulty] = useState('Medium');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [answer, setAnswer] = useState('');
  const [finalReport, setFinalReport] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);

  const handleStart = async () => {
    setLoading(true);
    setFinalReport(null);
    try {
      const res = await api.post('/exams/viva/start', { subject_name: subject, topic, difficulty });
      setSessionId(res.data.viva_session_id);
      setMessages(res.data.messages);
    } finally {
      setLoading(false);
    }
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!answer.trim() || !sessionId) return;
    const text = answer.trim();
    setMessages((prev) => [...prev, { role: 'student', content: text }]);
    setAnswer('');
    setLoading(true);
    try {
      const res = await api.post('/exams/viva/answer', { viva_session_id: sessionId, answer_text: text });
      if (res.data.next_question) {
        setMessages((prev) => [...prev, { role: 'examiner', content: `${res.data.feedback}\n\n${res.data.next_question}`, score: res.data.score }]);
      }
      if (res.data.final_report) {
        setFinalReport(res.data.final_report);
      }
    } finally {
      setLoading(false);
    }
  };

  const toggleMic = () => {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) { alert('Speech recognition unavailable in this browser.'); return; }
    const rec = new SR();
    rec.onstart = () => setListening(true);
    rec.onend = () => setListening(false);
    rec.onresult = (e: any) => setAnswer(e.results[0][0].transcript);
    rec.start();
  };

  const speak = (txt: string) => {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(txt.replace(/[*#]/g, '')));
  };

  return (
    <DashboardLayout>
      <div className="space-y-6 max-w-5xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <Mic className="h-8 w-8 text-purple-400" /> AI Viva Simulator
          </h1>
          <p className="text-zinc-400 text-sm mt-1">Adaptive oral examination with sequential follow-up questions and voice support.</p>
        </div>

        {!sessionId ? (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <input value={subject} onChange={(e) => setSubject(e.target.value)} placeholder="Subject" className="bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white" />
              <input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Topic" className="bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white" />
              <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-xs text-white">
                <option>Easy</option><option>Medium</option><option>Hard</option>
              </select>
            </div>
            <button onClick={handleStart} disabled={loading} className="bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold px-6 py-3 rounded-xl">
              {loading ? 'Starting...' : 'Begin Viva Examination'}
            </button>
          </div>
        ) : (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
            <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
              {messages.map((m, i) => (
                <div key={i} className={`p-4 rounded-2xl text-xs leading-relaxed ${m.role === 'examiner' ? 'bg-zinc-950 border border-zinc-800 text-zinc-200' : 'bg-indigo-600 text-white ml-12'}`}>
                  <div className="flex justify-between items-center mb-1">
                    <span className="font-bold uppercase text-[10px] opacity-75">{m.role}</span>
                    {m.role === 'examiner' && (
                      <button onClick={() => speak(m.content)} className="text-zinc-400 hover:text-white"><Volume2 className="h-3.5 w-3.5" /></button>
                    )}
                  </div>
                  <div className="whitespace-pre-wrap">{m.content}</div>
                </div>
              ))}
            </div>

            {finalReport ? (
              <div className="p-4 rounded-2xl bg-emerald-500/10 border border-emerald-500/30 space-y-1 text-xs">
                <h3 className="font-bold text-emerald-300">Final Viva Report: {finalReport.verdict} ({finalReport.average_score_estimate}%)</h3>
                <p className="text-zinc-400">{finalReport.disclaimer}</p>
              </div>
            ) : (
              <form onSubmit={handleSend} className="flex gap-2">
                <input value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Type or speak your viva response..." className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-3 text-xs text-white" />
                <button type="button" onClick={toggleMic} className={`p-3 rounded-xl border ${listening ? 'bg-rose-600 border-rose-500 text-white' : 'bg-zinc-950 border-zinc-800 text-zinc-400'}`}>
                  {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                </button>
                <button type="submit" disabled={loading} className="bg-purple-600 hover:bg-purple-500 text-white px-5 py-3 rounded-xl">
                  {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                </button>
              </form>
            )}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
