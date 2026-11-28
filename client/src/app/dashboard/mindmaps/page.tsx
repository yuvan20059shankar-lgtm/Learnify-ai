'use client';

import { useState, useEffect } from 'react';
import api from '@/lib/api';
import { 
  Sparkles, Download, ChevronRight, ChevronDown, Plus, 
  FolderTree, Share2, Loader2, BookOpen, Layers
} from 'lucide-react';

interface MindMapNode {
  id: string;
  label: string;
  type?: string;
  description?: string;
  children?: MindMapNode[];
}

interface MindMapData {
  id: string;
  title: string;
  central_concept: string;
  nodes: MindMapNode;
  created_at: string;
}

interface Subject {
  id: string;
  name: string;
  code: string;
}

function TreeNode({ 
  node, 
  level = 0, 
  collapsedState, 
  onToggle 
}: { 
  node: MindMapNode; 
  level?: number; 
  collapsedState: Record<string, boolean>; 
  onToggle: (id: string) => void; 
}) {
  const hasChildren = node.children && node.children.length > 0;
  const isCollapsed = collapsedState[node.id];

  const levelColors = [
    'border-indigo-500 bg-indigo-500/10 text-indigo-300 font-bold',
    'border-purple-500 bg-purple-500/10 text-purple-300 font-semibold',
    'border-cyan-500 bg-cyan-500/10 text-cyan-300 font-medium',
    'border-emerald-500 bg-emerald-500/10 text-emerald-300'
  ];
  const nodeStyle = levelColors[Math.min(level, levelColors.length - 1)];

  return (
    <div className="space-y-2">
      <div 
        onClick={() => hasChildren && onToggle(node.id)}
        className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-2xl border transition-all cursor-pointer shadow-sm ${nodeStyle} hover:scale-[1.02]`}
      >
        {hasChildren && (
          <span className="text-zinc-400">
            {isCollapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
          </span>
        )}
        <span className="text-xs sm:text-sm">{node.label}</span>
        {node.children && (
          <span className="text-[10px] bg-zinc-800/80 px-2 py-0.5 rounded-full text-zinc-400 font-mono">
            {node.children.length}
          </span>
        )}
      </div>

      {hasChildren && !isCollapsed && (
        <div className="pl-6 border-l-2 border-zinc-800 ml-3 space-y-3 pt-1">
          {node.children!.map((child) => (
            <TreeNode
              key={child.id}
              node={child}
              level={level + 1}
              collapsedState={collapsedState}
              onToggle={onToggle}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export default function MindMapsPage() {
  const [mindmaps, setMindmaps] = useState<MindMapData[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [selectedMap, setSelectedMap] = useState<MindMapData | null>(null);
  const [collapsedState, setCollapsedState] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  // Form State
  const [subject, setSubject] = useState('Computer Networks');
  const [topic, setTopic] = useState('');

  const fetchMindMaps = async () => {
    try {
      setLoading(true);
      const [mapsRes, subRes] = await Promise.all([
        api.get('/mindmaps'),
        api.get('/subjects').catch(() => ({ data: [] }))
      ]);
      setMindmaps(mapsRes.data);
      setSubjects(subRes.data);
      if (mapsRes.data.length > 0) {
        setSelectedMap(mapsRes.data[0]);
      }
    } catch (err) {
      console.warn('Failed to load mindmaps:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMindMaps();
  }, []);

  const handleToggle = (id: string) => {
    setCollapsedState((prev) => ({
      ...prev,
      [id]: !prev[id]
    }));
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!topic.trim()) return;

    try {
      setGenerating(true);
      const res = await api.post('/mindmaps/generate', {
        subject,
        topic: topic.trim()
      });
      setMindmaps([res.data, ...mindmaps]);
      setSelectedMap(res.data);
      setCollapsedState({});
      setTopic('');
    } catch (err) {
      console.error('Error generating mind map:', err);
    } finally {
      setGenerating(false);
    }
  };

  const handleExportJSON = () => {
    if (!selectedMap) return;
    const blob = new Blob([JSON.stringify(selectedMap.nodes, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${selectedMap.title.replace(/[^a-zA-Z0-9]/g, '_')}_mindmap.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6 max-w-[1600px] mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-white tracking-tight flex items-center gap-2">
          AI Mind Map Studio
          <span className="text-xs bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 px-2 py-0.5 rounded-full font-mono">
            Hierarchical Trees
          </span>
        </h1>
        <p className="text-zinc-400 text-sm mt-1">
          Automatically synthesize central concepts, dependencies, proofs, and edge cases into expandable visual topic maps.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 h-[calc(100vh-13rem)]">
        {/* Left Form & Library (4 Cols) */}
        <div className="lg:col-span-4 bg-zinc-900 border border-zinc-800 rounded-3xl p-5 flex flex-col justify-between overflow-hidden shadow-xl space-y-4">
          <div className="space-y-4 overflow-y-auto pr-1">
            {/* Mind Map Generator Form */}
            <div className="bg-zinc-950/60 border border-zinc-800/80 rounded-2xl p-4 space-y-3">
              <span className="text-xs font-bold text-white flex items-center gap-1.5 uppercase tracking-wider">
                <Sparkles className="h-3.5 w-3.5 text-indigo-400" /> Generate Mind Map
              </span>

              <form onSubmit={handleGenerate} className="space-y-3">
                <div className="space-y-1">
                  <label className="text-[11px] font-semibold text-zinc-400 uppercase">Subject</label>
                  <select
                    value={subject}
                    onChange={(e) => setSubject(e.target.value)}
                    className="w-full bg-zinc-900 border border-zinc-800 rounded-xl p-2.5 text-xs text-white focus:outline-none focus:border-indigo-500"
                  >
                    <option>Computer Networks</option>
                    <option>Theory of Computation</option>
                    <option>Algorithms & Data Structures</option>
                    <option>Software Engineering</option>
                  </select>
                </div>

                <div className="space-y-1">
                  <label className="text-[11px] font-semibold text-zinc-400 uppercase">Central Concept / Topic *</label>
                  <input
                    type="text"
                    required
                    value={topic}
                    onChange={(e) => setTopic(e.target.value)}
                    placeholder="e.g. Microservices vs Monolith Architecture"
                    className="w-full bg-zinc-900 border border-zinc-800 rounded-xl p-2.5 text-xs text-white placeholder:text-zinc-600 focus:outline-none focus:border-indigo-500"
                  />
                </div>

                <button
                  type="submit"
                  disabled={generating || !topic.trim()}
                  className="w-full bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white font-semibold py-2.5 rounded-xl transition-all shadow-md text-xs flex items-center justify-center gap-2"
                >
                  {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <FolderTree className="h-4 w-4" />}
                  <span>{generating ? 'Mapping Hierarchy...' : 'Generate Mind Map'}</span>
                </button>
              </form>
            </div>

            {/* Saved Mind Maps List */}
            <div className="space-y-2">
              <span className="text-xs font-bold uppercase tracking-wider text-zinc-400">
                Saved Mind Maps ({mindmaps.length})
              </span>

              <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
                {mindmaps.map((mm) => {
                  const isSelected = selectedMap?.id === mm.id;
                  return (
                    <div
                      key={mm.id}
                      onClick={() => {
                        setSelectedMap(mm);
                        setCollapsedState({});
                      }}
                      className={`p-3 rounded-2xl border transition-all cursor-pointer flex items-center justify-between gap-2 ${
                        isSelected
                          ? 'bg-zinc-800 border-indigo-500 shadow-sm'
                          : 'bg-zinc-950/40 border-zinc-800/80 hover:bg-zinc-800/40'
                      }`}
                    >
                      <div className="truncate">
                        <h4 className="text-xs font-bold text-white truncate">{mm.title}</h4>
                        <span className="text-[10px] text-zinc-500 font-mono">Central: {mm.central_concept}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>

        {/* Right Mind Map Interactive Tree Viewer (8 Cols) */}
        <div className="lg:col-span-8 bg-zinc-900 border border-zinc-800 rounded-3xl flex flex-col justify-between overflow-hidden shadow-2xl">
          {selectedMap ? (
            <>
              {/* Action Toolbar */}
              <div className="p-4 bg-zinc-950/80 border-b border-zinc-800 flex items-center justify-between gap-4">
                <div className="truncate">
                  <h2 className="text-base font-bold text-white truncate">{selectedMap.title}</h2>
                  <p className="text-xs text-zinc-500">
                    Central Concept: <span className="text-indigo-400 font-semibold">{selectedMap.central_concept}</span> • Click any node to expand/collapse
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={handleExportJSON}
                    className="bg-indigo-600/20 text-indigo-300 border border-indigo-500/30 hover:bg-indigo-600/30 text-xs font-semibold px-3 py-1.5 rounded-xl transition-all flex items-center gap-1.5"
                  >
                    <Download className="h-3.5 w-3.5" /> Export JSON
                  </button>
                </div>
              </div>

              {/* Tree Canvas */}
              <div className="flex-1 overflow-auto p-8 bg-zinc-950/40">
                <div className="min-w-fit">
                  <TreeNode
                    node={selectedMap.nodes}
                    level={0}
                    collapsedState={collapsedState}
                    onToggle={handleToggle}
                  />
                </div>
              </div>
            </>
          ) : (
            <div className="h-full flex flex-col items-center justify-center text-center p-6 space-y-3 text-zinc-500">
              <FolderTree className="h-12 w-12 text-zinc-700" />
              <p className="text-zinc-400 text-sm font-semibold">No mind map selected</p>
              <p className="text-zinc-600 text-xs">Generate a topic map on the left to explore concept relationships.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
