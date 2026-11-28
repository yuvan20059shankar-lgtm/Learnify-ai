'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { Cpu, RefreshCw, Loader2 } from 'lucide-react';

export default function PerformancePredictorPage() {
  const [models, setModels] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [training, setTraining] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadMetadata = async () => {
    setLoading(true);
    try {
      const res = await api.get('/academic/ml/metadata');
      setModels(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadMetadata(); }, []);

  const handleTrain = async () => {
    setTraining(true);
    setStatusMsg(null);
    const res = await api.post('/academic/ml/train');
    if (res.data.status === 'insufficient_real_data') {
      setStatusMsg(res.data.message);
    } else {
      setStatusMsg(`Models trained cleanly using chronological split (${res.data.train_samples} train / ${res.data.test_samples} test).`);
      await loadMetadata();
    }
    setTraining(false);
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
              <Cpu className="h-8 w-8 text-indigo-400" /> ML Performance Predictor &amp; Metrics
            </h1>
            <p className="text-zinc-400 text-sm mt-1">
              Linear Regression, Random Forest, Gradient Boosting, Decision Tree Classifier &amp; K-Means evaluated on chronological splits.
            </p>
          </div>
          <button
            onClick={handleTrain}
            disabled={training}
            className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold px-4 py-2.5 rounded-xl flex items-center gap-2 shrink-0"
          >
            <RefreshCw className={`h-4 w-4 ${training ? 'animate-spin' : ''}`} />
            Train Models
          </button>
        </div>

        {statusMsg && (
          <div className="p-4 rounded-2xl bg-indigo-500/10 border border-indigo-500/30 text-xs text-indigo-200">{statusMsg}</div>
        )}

        {loading ? (
          <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-indigo-500" /></div>
        ) : models.length === 0 ? (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-12 text-center space-y-2">
            <Cpu className="h-10 w-10 text-zinc-600 mx-auto" />
            <h3 className="text-base font-bold text-white">No Trained ML Models Yet</h3>
            <p className="text-xs text-zinc-400">Add at least 6 chronological records in Performance History, then click Train Models.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {models.map((m) => (
              <div key={m.id} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-bold text-white">{m.model_name}</h3>
                  <span className="text-[10px] uppercase font-mono px-2.5 py-0.5 rounded bg-indigo-500/15 text-indigo-300">
                    {m.model_type}
                  </span>
                </div>
                <div className="p-3 rounded-2xl bg-zinc-950 border border-zinc-800 text-xs font-mono text-emerald-300 space-y-1">
                  {Object.entries(m.metrics || {}).map(([k, v]) => (
                    <div key={k} className="flex justify-between">
                      <span className="text-zinc-400">{k}:</span>
                      <span>{JSON.stringify(v)}</span>
                    </div>
                  ))}
                </div>
                <p className="text-[11px] text-zinc-400"><strong>Preprocessing:</strong> {m.preprocessing_notes}</p>
                <p className="text-[11px] text-amber-400/90"><strong>Limitations:</strong> {m.limitations}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
