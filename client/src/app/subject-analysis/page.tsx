'use client';

import { useState } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { BookOpen, Search, Loader2 } from 'lucide-react';

export default function SubjectAnalysisPage() {
  const [subjectName, setSubjectName] = useState('Algorithms');
  const [prediction, setPrediction] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!subjectName.trim()) return;
    setLoading(true);
    try {
      const res = await api.post('/academic/predict/subject', { subject_name: subjectName.trim() });
      setPrediction(res.data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-5xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <BookOpen className="h-8 w-8 text-blue-400" /> Subject-Wise Performance Prediction
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Inspect historical marks, score trends, estimated next assessment range, and uncertainty intervals.
          </p>
        </div>

        <form onSubmit={handleAnalyze} className="bg-zinc-900 border border-zinc-800 rounded-2xl p-4 flex gap-3">
          <input
            value={subjectName}
            onChange={(e) => setSubjectName(e.target.value)}
            placeholder="Enter subject name e.g. Algorithms, Compiler Design..."
            className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-2.5 text-xs text-white"
          />
          <button type="submit" disabled={loading} className="bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold px-5 py-2.5 rounded-xl flex items-center gap-1.5">
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            Analyze Subject
          </button>
        </form>

        {prediction && (
          <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-5">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold text-white">{prediction.subject_name}</h2>
              <span className="text-xs bg-blue-500/15 text-blue-300 px-3 py-1 rounded-full font-bold">
                Trend: {prediction.trend}
              </span>
            </div>

            {prediction.estimated_next_score === null ? (
              <p className="text-xs text-zinc-400">{prediction.recommendation}</p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800">
                  <span className="text-xs text-zinc-400">Estimated Next Score</span>
                  <p className="text-3xl font-extrabold text-blue-400">{prediction.estimated_next_score}%</p>
                </div>
                <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800">
                  <span className="text-xs text-zinc-400">Uncertainty Range</span>
                  <p className="text-xl font-bold text-white mt-1">
                    {prediction.uncertainty_range[0]}% – {prediction.uncertainty_range[1]}%
                  </p>
                </div>
                <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800">
                  <span className="text-xs text-zinc-400">Classification</span>
                  <p className="text-xl font-bold text-emerald-400 mt-1">{prediction.classification}</p>
                </div>
              </div>
            )}

            {prediction.recommendation && (
              <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800 text-xs text-zinc-300">
                <strong>Recommendation:</strong> {prediction.recommendation}
              </div>
            )}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
