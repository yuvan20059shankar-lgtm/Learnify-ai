'use client';

import { useState } from 'react';
import api from '@/lib/api';
import { Code, Play, Sparkles, Loader2, Cpu, CheckCircle, Terminal } from 'lucide-react';

export default function CodeWorkbenchPage() {
  const [language, setLanguage] = useState('cpp');
  const [codeSnippet, setCodeSnippet] = useState(`// QuickSort Partition Function (C++)
int partition(int arr[], int low, int high) {
    int pivot = arr[high];
    int i = (low - 1);
    for (int j = low; j <= high - 1; j++) {
        if (arr[j] < pivot) {
            i++;
            swap(arr[i], arr[j]);
        }
    }
    swap(arr[i + 1], arr[high]);
    return (i + 1);
}`);

  const [isExplaining, setIsExplaining] = useState(false);
  const [explanation, setExplanation] = useState<any>({
    overview: "This snippet implements the Lomuto partition scheme for QuickSort algorithm. It selects the last element as the pivot, places the pivot at its correct position in the sorted array, and places all smaller elements to the left of the pivot.",
    timeComplexity: "O(N) for partitioning step (Overall QuickSort: Average O(N log N), Worst O(N²))",
    spaceComplexity: "O(1) auxiliary space (in-place partitioning)",
    dryRunTrace: [
      { step: 1, state: "Initial Array: [10, 80, 30, 90, 40, 50, 70], Pivot = 70, i = -1" },
      { step: 2, state: "j=0 (arr[0]=10 < 70) -> i=0, Swap(arr[0], arr[0]) -> [10, 80, 30, 90, 40, 50, 70]" },
      { step: 3, state: "j=2 (arr[2]=30 < 70) -> i=1, Swap(arr[1], arr[2]) -> [10, 30, 80, 90, 40, 50, 70]" },
      { step: 4, state: "j=4 (arr[4]=40 < 70) -> i=2, Swap(arr[2], arr[4]) -> [10, 30, 40, 90, 80, 50, 70]" },
      { step: 5, state: "Final Swap -> Pivot 70 placed at index 4 -> [10, 30, 40, 50, 70, 90, 80]" }
    ]
  });

  const handleExplainCode = async () => {
    setIsExplaining(true);
    try {
      const response = await api.post('/chat/session/code-explain', {
        language,
        code: codeSnippet
      }).catch(() => null);

      if (response?.data) {
        setExplanation(response.data);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setIsExplaining(false);
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-20">
      
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-1">
          <span className="text-xs font-bold text-orange-500 uppercase tracking-widest font-mono">Code Intelligence Workbench</span>
          <span className="text-zinc-600">•</span>
          <span className="text-xs font-semibold text-zinc-400">Groq 70B Memory Tracer</span>
        </div>
        <h1 className="text-3xl font-extrabold text-white">Engineering Code Explainer &amp; Dry-Run Tracer</h1>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        
        {/* Editor Box */}
        <div className="glass-card rounded-2xl p-6 border border-zinc-800 bg-zinc-900/50 space-y-4 flex flex-col justify-between">
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <span className="text-xs font-bold text-zinc-400 uppercase tracking-wider flex items-center gap-2">
                <Terminal className="h-4 w-4 text-orange-400" /> Lab Code Snippet
              </span>
              <select
                value={language}
                onChange={e => setLanguage(e.target.value)}
                className="bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none focus:border-orange-500 font-mono"
              >
                <option value="cpp">C++ (CSE2503)</option>
                <option value="java">Java (CSE2262)</option>
                <option value="python">Python</option>
                <option value="sql">SQL Query (CSE2504)</option>
              </select>
            </div>

            <textarea
              rows={12}
              value={codeSnippet}
              onChange={e => setCodeSnippet(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-4 text-orange-300 font-mono text-xs focus:outline-none focus:border-orange-500 resize-none leading-relaxed"
            />
          </div>

          <button
            onClick={handleExplainCode}
            disabled={isExplaining}
            className="w-full py-3 bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white font-bold rounded-xl text-xs shadow-lg transition-all cursor-pointer flex items-center justify-center gap-2"
          >
            {isExplaining ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Explain Code &amp; Generate Dry-Run Trace (Groq 70B)
          </button>
        </div>

        {/* Output Explanation & Memory Trace */}
        <div className="space-y-6">
          
          {/* Complexity Cards */}
          <div className="grid grid-cols-2 gap-4">
            <div className="glass-card p-4 rounded-xl border border-zinc-800 bg-zinc-900/40">
              <span className="text-[10px] font-bold text-orange-500 uppercase tracking-widest block">Time Complexity</span>
              <span className="text-xs font-mono font-bold text-white block mt-1">{explanation.timeComplexity}</span>
            </div>
            <div className="glass-card p-4 rounded-xl border border-zinc-800 bg-zinc-900/40">
              <span className="text-[10px] font-bold text-blue-500 uppercase tracking-widest block">Space Complexity</span>
              <span className="text-xs font-mono font-bold text-white block mt-1">{explanation.spaceComplexity}</span>
            </div>
          </div>

          {/* Overview */}
          <div className="glass-card p-5 rounded-2xl border border-zinc-800 bg-zinc-900/40 space-y-2">
            <span className="text-[10px] font-bold text-orange-500 uppercase tracking-widest block">Algorithm Overview</span>
            <p className="text-xs text-zinc-300 leading-relaxed">{explanation.overview}</p>
          </div>

          {/* Dry Run Memory Trace */}
          <div className="glass-card p-5 rounded-2xl border border-zinc-800 bg-zinc-900/40 space-y-3">
            <span className="text-[10px] font-bold text-orange-500 uppercase tracking-widest block">Dry-Run Execution Trace</span>

            <div className="space-y-2 max-h-[260px] overflow-y-auto pr-1">
              {explanation.dryRunTrace.map((trace: any, idx: number) => (
                <div key={idx} className="bg-zinc-950 border border-zinc-800/80 p-3 rounded-xl text-xs font-mono text-zinc-300">
                  <span className="text-orange-400 font-bold mr-2">Step {trace.step}:</span>
                  <span>{trace.state}</span>
                </div>
              ))}
            </div>
          </div>

        </div>

      </div>

    </div>
  );
}
