'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import {
  GraduationCap, Cpu, ShieldAlert, Sliders, TrendingUp,
  History, BookOpen, RefreshCw, Loader2, ArrowRight, CheckCircle2
} from 'lucide-react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';

export default function AcademicIntelligencePage() {
  const [trends, setTrends] = useState<any>(null);
  const [mlMeta, setMlMeta] = useState<any[]>([]);
  const [plan, setPlan] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [training, setTraining] = useState(false);
  const [trainMsg, setTrainMsg] = useState<string | null>(null);

  const loadAll = async () => {
    try {
      setLoading(true);
      const [tRes, mRes, pRes] = await Promise.all([
        api.get('/academic/performance-trends'),
        api.get('/academic/ml/metadata'),
        api.get('/academic/improvement-plan')
      ]);
      setTrends(tRes.data);
      setMlMeta(mRes.data);
      setPlan(pRes.data.improvement_plan || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadAll(); }, []);

  const handleTrainML = async () => {
    setTraining(true);
    setTrainMsg(null);
    try {
      const res = await api.post('/academic/ml/train');
      if (res.data.status === 'insufficient_real_data') {
        setTrainMsg(res.data.message);
      } else {
        setTrainMsg(`Trained ${res.data.models.length} ML models on ${res.data.train_samples} chronological records.`);
        await loadAll();
      }
    } finally {
      setTraining(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-7xl mx-auto pb-16">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
              <GraduationCap className="h-8 w-8 text-indigo-400" /> AI Academic Intelligence Hub
            </h1>
            <p className="text-zinc-400 text-sm mt-1">
              Forecast CGPA, train ML models on chronological academic records, simulate grades, and monitor early-warning risks.
            </p>
          </div>
          <button
            onClick={handleTrainML}
            disabled={training}
            className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold px-4 py-2.5 rounded-xl flex items-center gap-2 shrink-0"
          >
            <RefreshCw className={`h-4 w-4 ${training ? 'animate-spin' : ''}`} />
            {training ? 'Training Models...' : 'Train & Evaluate ML Models'}
          </button>
        </div>

        {trainMsg && (
          <div className="p-4 rounded-2xl bg-indigo-500/10 border border-indigo-500/30 text-xs text-indigo-200">
            {trainMsg}
          </div>
        )}

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {[
            { label: 'CGPA Predictor', href: '/cgpa-predictor', icon: TrendingUp },
            { label: 'ML Predictor', href: '/performance-predictor', icon: Cpu },
            { label: 'Subject Analysis', href: '/subject-analysis', icon: BookOpen },
            { label: 'Academic Risk', href: '/academic-risk', icon: ShieldAlert },
            { label: 'What-If Simulator', href: '/what-if-simulator', icon: Sliders },
            { label: 'Records & CSV', href: '/performance-history', icon: History }
          ].map((item) => (
            <Link key={item.href} href={item.href}>
              <div className="bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 rounded-2xl p-3.5 flex items-center gap-2 text-xs font-semibold text-zinc-200 cursor-pointer">
                <item.icon className="h-4 w-4 text-indigo-400 shrink-0" />
                <span className="truncate">{item.label}</span>
              </div>
            </Link>
          ))}
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
                <span className="text-xs text-zinc-400">Performance Classification</span>
                <p className="text-2xl font-extrabold text-white mt-1">{trends?.performance_classification}</p>
                <p className="text-[11px] text-zinc-500 mt-1">{trends?.classification_reasons?.[0]}</p>
              </div>
              <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
                <span className="text-xs text-zinc-400">Overall Average</span>
                <p className="text-2xl font-extrabold text-indigo-400 mt-1">
                  {trends?.overall_average_percentage !== null ? `${trends?.overall_average_percentage}%` : 'No Data'}
                </p>
                <p className="text-[11px] text-zinc-500 mt-1">{trends?.total_records || 0} verified subject records</p>
              </div>
              <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
                <span className="text-xs text-zinc-400">Trained ML Models</span>
                <p className="text-2xl font-extrabold text-emerald-400 mt-1">{mlMeta.length}</p>
                <p className="text-[11px] text-zinc-500 mt-1">Requires &ge; 6 chronological records</p>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-4">
                <h2 className="text-base font-bold text-white">Semester SGPA &amp; Cumulative CGPA Trajectory</h2>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trends?.semester_history || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                      <XAxis dataKey="semester" stroke="#a1a1aa" fontSize={12} />
                      <YAxis domain={[0, 10]} stroke="#a1a1aa" fontSize={12} />
                      <Tooltip contentStyle={{ backgroundColor: '#18181b', borderColor: '#27272a', borderRadius: '12px' }} />
                      <Line type="monotone" dataKey="sgpa" name="SGPA" stroke="#6366f1" strokeWidth={2.5} />
                      <Line type="monotone" dataKey="cgpa" name="CGPA" stroke="#10b981" strokeWidth={2.5} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
                <h2 className="text-base font-bold text-white">Integrated Improvement Plan</h2>
                {plan.length === 0 ? (
                  <p className="text-xs text-zinc-500 py-8 text-center">No urgent improvement actions detected.</p>
                ) : (
                  plan.map((item, idx) => (
                    <Link key={idx} href={item.route}>
                      <div className="p-3 rounded-2xl bg-zinc-950 border border-zinc-800 hover:border-indigo-500/40 space-y-1 mb-2 cursor-pointer">
                        <div className="flex justify-between text-[10px] font-mono">
                          <span className="text-indigo-400">{item.source}</span>
                          <span className="text-amber-400">{item.priority}</span>
                        </div>
                        <p className="text-xs text-zinc-200">{item.action}</p>
                      </div>
                    </Link>
                  ))
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </DashboardLayout>
  );
}
