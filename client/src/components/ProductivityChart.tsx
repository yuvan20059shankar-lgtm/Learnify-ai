'use client';

import { useState, useEffect } from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from 'recharts';

interface ChartProps {
  data?: Array<{
    day: string;
    hours: number;
    target: number;
    productivity: number;
  }>;
}

const defaultWeeklyData = [
  { day: 'Mon', hours: 3.5, target: 4.0, productivity: 75 },
  { day: 'Tue', hours: 4.2, target: 4.0, productivity: 88 },
  { day: 'Wed', hours: 2.8, target: 4.0, productivity: 65 },
  { day: 'Thu', hours: 4.5, target: 4.0, productivity: 92 },
  { day: 'Fri', hours: 3.8, target: 4.0, productivity: 80 },
  { day: 'Sat', hours: 5.0, target: 4.0, productivity: 95 },
  { day: 'Sun', hours: 3.2, target: 4.0, productivity: 78 },
];

export default function ProductivityChart({ data }: ChartProps) {
  const [mounted, setMounted] = useState(false);
  const [metric, setMetric] = useState<'hours' | 'productivity'>('hours');

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) {
    return (
      <div className="h-64 w-full bg-slate-900/40 rounded-2xl animate-pulse flex items-center justify-center">
        <span className="text-xs text-slate-500 font-semibold">Loading Productivity Chart...</span>
      </div>
    );
  }

  const chartData = data && data.length > 0 ? data : defaultWeeklyData;

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-slate-900 border border-slate-700/80 p-3 rounded-xl shadow-xl text-xs space-y-1">
          <p className="font-bold text-white mb-1">{label}</p>
          <p className="text-indigo-400">
            Study Time: <span className="font-extrabold text-white">{payload[0]?.value} hrs</span>
          </p>
          {payload[1] && (
            <p className="text-slate-400">
              Daily Target: <span className="font-semibold text-slate-200">{payload[1]?.value} hrs</span>
            </p>
          )}
        </div>
      );
    }
    return null;
  };

  return (
    <div className="w-full">
      <div className="flex justify-between items-center mb-4">
        <div>
          <span className="text-[10px] font-bold text-indigo-400 uppercase tracking-widest block">
            WEEKLY STUDY VELOCITY
          </span>
          <h4 className="text-base font-extrabold text-white mt-0.5">Focus Hours & Trend</h4>
        </div>
        <div className="flex bg-slate-800/80 p-1 rounded-xl border border-slate-700/60 text-xs font-semibold">
          <button
            onClick={() => setMetric('hours')}
            className={`px-3 py-1 rounded-lg transition-all cursor-pointer ${
              metric === 'hours' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            Study Hours
          </button>
          <button
            onClick={() => setMetric('productivity')}
            className={`px-3 py-1 rounded-lg transition-all cursor-pointer ${
              metric === 'productivity' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-white'
            }`}
          >
            Score %
          </button>
        </div>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
            <defs>
              <linearGradient id="hoursGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4} />
                <stop offset="95%" stopColor="#6366f1" stopOpacity={0.0} />
              </linearGradient>
              <linearGradient id="targetGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#10b981" stopOpacity={0.2} />
                <stop offset="95%" stopColor="#10b981" stopOpacity={0.0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="day" stroke="#64748b" fontSize={11} tickLine={false} />
            <YAxis stroke="#64748b" fontSize={11} tickLine={false} />
            <Tooltip content={<CustomTooltip />} />
            {metric === 'hours' ? (
              <>
                <Area
                  type="monotone"
                  dataKey="hours"
                  stroke="#6366f1"
                  strokeWidth={2.5}
                  fillOpacity={1}
                  fill="url(#hoursGrad)"
                />
                <Area
                  type="monotone"
                  dataKey="target"
                  stroke="#64748b"
                  strokeWidth={1.5}
                  strokeDasharray="4 4"
                  fill="none"
                />
              </>
            ) : (
              <Area
                type="monotone"
                dataKey="productivity"
                stroke="#10b981"
                strokeWidth={2.5}
                fillOpacity={1}
                fill="url(#targetGrad)"
              />
            )}
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
