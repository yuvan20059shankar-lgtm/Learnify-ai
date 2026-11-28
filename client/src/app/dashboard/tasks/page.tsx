'use client';

import { useState, useEffect } from 'react';
import api from '@/lib/api';
import StudyPlannerPanel from '@/components/StudyPlannerPanel';
import { 
  Plus, 
  Trash2, 
  Calendar, 
  CheckCircle2, 
  Circle, 
  Clock, 
  BookOpen, 
  AlertTriangle, 
  Filter, 
  Sparkles, 
  Loader2,
  CheckSquare,
  Award,
  Pencil,
  X
} from 'lucide-react';

interface Subject {
  id: string;
  name: string;
  code: string;
  color?: string;
}

interface StudyTask {
  id: string;
  user_id: string;
  subject_id?: string | null;
  study_plan_id?: string | null;
  title: string;
  description?: string | null;
  priority: 'Low' | 'Medium' | 'High' | 'Critical';
  status: 'Pending' | 'In Progress' | 'Completed' | 'Overdue';
  deadline?: string | null;
  estimated_minutes: number;
  actual_minutes: number;
  completed_at?: string | null;
  created_at: string;
  subject_name?: string | null;
  subject_code?: string | null;
}

export default function TasksPage() {
  const [tasks, setTasks] = useState<StudyTask[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [activeFilter, setActiveFilter] = useState<'All' | 'Pending' | 'In Progress' | 'Completed' | 'Critical'>('All');
  const [xpToast, setXpToast] = useState<string | null>(null);

  // Form State
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [subjectId, setSubjectId] = useState('');
  const [priority, setPriority] = useState<'Low' | 'Medium' | 'High' | 'Critical'>('Medium');
  const [deadline, setDeadline] = useState('');
  const [estimatedMinutes, setEstimatedMinutes] = useState(45);

  // Edit task state
  const [editingTaskId, setEditingTaskId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState('');
  const [editMinutes, setEditMinutes] = useState(45);
  const [editPriority, setEditPriority] = useState<'Low' | 'Medium' | 'High' | 'Critical'>('Medium');

  const fetchData = async () => {
    try {
      setLoading(true);
      const [tasksRes, subjectsRes] = await Promise.all([
        api.get('/tasks'),
        api.get('/subjects').catch(() => ({ data: [] }))
      ]);
      setTasks(tasksRes.data);
      setSubjects(subjectsRes.data);
    } catch (err) {
      console.warn('Failed to fetch tasks/subjects:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;

    try {
      setSubmitting(true);
      const payload = {
        title: title.trim(),
        description: description.trim() || null,
        subject_id: subjectId || null,
        priority,
        status: 'Pending',
        deadline: deadline ? new Date(deadline).toISOString() : null,
        estimated_minutes: Number(estimatedMinutes) || 45
      };

      const response = await api.post('/tasks', payload);
      setTasks([response.data, ...tasks]);
      
      // Reset form
      setTitle('');
      setDescription('');
      setSubjectId('');
      setPriority('Medium');
      setDeadline('');
      setEstimatedMinutes(45);
    } catch (err) {
      console.error('Error creating task:', err);
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleComplete = async (taskId: string) => {
    try {
      const response = await api.patch(`/tasks/${taskId}/complete`);
      const updatedTask: StudyTask = response.data;
      
      setTasks(tasks.map((t) => (t.id === taskId ? updatedTask : t)));

      if (updatedTask.status === 'Completed') {
        setXpToast('+25 XP Earned! Great job staying focused.');
        setTimeout(() => setXpToast(null), 3500);
      }
    } catch (err) {
      console.error('Error toggling task completion:', err);
    }
  };

  const handleDeleteTask = async (id: string) => {
    try {
      await api.delete(`/tasks/${id}`);
      setTasks(tasks.filter((t) => t.id !== id));
    } catch (err) {
      console.error('Error deleting task:', err);
    }
  };

  const handleStartEdit = (task: StudyTask) => {
    setEditingTaskId(task.id);
    setEditTitle(task.title);
    setEditMinutes(task.estimated_minutes || 45);
    setEditPriority(task.priority);
  };

  const handleSaveEdit = async (id: string) => {
    if (!editTitle.trim()) return;
    try {
      const res = await api.put(`/tasks/${id}`, {
        title: editTitle.trim(),
        estimated_minutes: Number(editMinutes) || 45,
        priority: editPriority,
      });
      setTasks((prev) => prev.map((t) => (t.id === id ? res.data : t)));
      setEditingTaskId(null);
    } catch (err) {
      console.error('Error updating task:', err);
    }
  };

  // Filtered Tasks
  const filteredTasks = tasks.filter((task) => {
    if (activeFilter === 'All') return true;
    if (activeFilter === 'Critical') return task.priority === 'Critical';
    return task.status === activeFilter;
  });

  // Analytics stats
  const totalTasks = tasks.length;
  const completedCount = tasks.filter((t) => t.status === 'Completed').length;
  const pendingCount = tasks.filter((t) => t.status === 'Pending' || t.status === 'In Progress').length;
  const totalPlannedMinutes = tasks
    .filter((t) => t.status !== 'Completed')
    .reduce((sum, t) => sum + (t.estimated_minutes || 0), 0);

  const priorityBadge = (pri: string) => {
    switch (pri) {
      case 'Critical':
        return 'bg-rose-500/10 text-rose-400 border border-rose-500/20';
      case 'High':
        return 'bg-amber-500/10 text-amber-400 border border-amber-500/20';
      case 'Medium':
        return 'bg-indigo-500/10 text-indigo-400 border border-indigo-500/20';
      default:
        return 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20';
    }
  };

  return (
    <div className="space-y-8 max-w-7xl mx-auto">
      {/* Toast Notification */}
      {xpToast && (
        <div className="fixed bottom-6 right-6 z-50 bg-indigo-600 text-white px-5 py-3 rounded-xl shadow-2xl flex items-center gap-3 animate-bounce border border-indigo-400/40">
          <Award className="h-5 w-5 text-amber-300" />
          <span className="font-semibold text-sm">{xpToast}</span>
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight flex items-center gap-2">
            Study Tasks & Academic Sprints
            <span className="text-xs bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 px-2 py-0.5 rounded-full font-mono">
              Live DB
            </span>
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Organize coursework, problem sets, lab exercises, and exam revisions. Completing tasks earns XP and optimizes your AI study schedule.
          </p>
        </div>
      </div>

      {/* Summary KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-zinc-900/60 border border-zinc-800/80 rounded-2xl p-4">
          <span className="text-xs text-zinc-400 font-medium">Total Tasks</span>
          <p className="text-2xl font-bold text-white mt-1">{totalTasks}</p>
        </div>
        <div className="bg-zinc-900/60 border border-zinc-800/80 rounded-2xl p-4">
          <span className="text-xs text-amber-400 font-medium">Pending / Active</span>
          <p className="text-2xl font-bold text-amber-300 mt-1">{pendingCount}</p>
        </div>
        <div className="bg-zinc-900/60 border border-zinc-800/80 rounded-2xl p-4">
          <span className="text-xs text-emerald-400 font-medium">Completed</span>
          <p className="text-2xl font-bold text-emerald-300 mt-1">{completedCount}</p>
        </div>
        <div className="bg-zinc-900/60 border border-zinc-800/80 rounded-2xl p-4">
          <span className="text-xs text-indigo-400 font-medium">Study Backlog</span>
          <p className="text-2xl font-bold text-indigo-300 mt-1">{Math.round(totalPlannedMinutes / 60 * 10) / 10} hrs</p>
        </div>
      </div>

      {/* AI Study Planner & Calendar */}
      <StudyPlannerPanel />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Creation Form */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-2xl p-6 h-fit space-y-6 shadow-xl">
          <div className="flex items-center gap-2 border-b border-zinc-800/80 pb-4">
            <Plus className="h-5 w-5 text-indigo-400" />
            <h2 className="text-lg font-semibold text-white">Create New Study Task</h2>
          </div>

          <form onSubmit={handleCreateTask} className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">Task Title *</label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-white text-sm focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 transition-all placeholder:text-zinc-600"
                placeholder="e.g. Implement Dijkstra's Algorithm in C++"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">Associated Subject</label>
              <select
                value={subjectId}
                onChange={(e) => setSubjectId(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-white text-sm focus:outline-none focus:border-indigo-500 transition-all"
              >
                <option value="">General / Independent Study</option>
                {subjects.map((sub) => (
                  <option key={sub.id} value={sub.id}>
                    {sub.code} - {sub.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">Priority</label>
                <select
                  value={priority}
                  onChange={(e) => setPriority(e.target.value as any)}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-white text-sm focus:outline-none focus:border-indigo-500 transition-all"
                >
                  <option value="Low">Low</option>
                  <option value="Medium">Medium</option>
                  <option value="High">High</option>
                  <option value="Critical">Critical</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">Duration (Mins)</label>
                <input
                  type="number"
                  min="5"
                  max="600"
                  step="5"
                  value={estimatedMinutes}
                  onChange={(e) => setEstimatedMinutes(Number(e.target.value))}
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-white text-sm focus:outline-none focus:border-indigo-500 transition-all"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">Target Deadline</label>
              <input
                type="datetime-local"
                value={deadline}
                onChange={(e) => setDeadline(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-white text-sm focus:outline-none focus:border-indigo-500 transition-all"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">Description & Goals</label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-white text-sm focus:outline-none focus:border-indigo-500 transition-all min-h-[90px] placeholder:text-zinc-600"
                placeholder="Mention specific chapters, theorems, or problem set numbers..."
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-medium py-3 rounded-xl transition-all shadow-lg shadow-indigo-600/25 flex items-center justify-center gap-2 text-sm"
            >
              {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
              <span>Add Study Task</span>
            </button>
          </form>
        </div>

        {/* Task List & Filter Section */}
        <div className="lg:col-span-2 space-y-4">
          {/* Filter Pills */}
          <div className="flex flex-wrap items-center gap-2 bg-zinc-900/60 p-1.5 rounded-xl border border-zinc-800/80">
            {(['All', 'Pending', 'In Progress', 'Completed', 'Critical'] as const).map((filter) => (
              <button
                key={filter}
                onClick={() => setActiveFilter(filter)}
                className={`px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all ${
                  activeFilter === filter
                    ? 'bg-indigo-600 text-white shadow-md'
                    : 'text-zinc-400 hover:text-white hover:bg-zinc-800/60'
                }`}
              >
                {filter}
              </button>
            ))}
          </div>

          {/* List Content */}
          <div className="space-y-3">
            {loading ? (
              <div className="flex flex-col items-center justify-center py-16 gap-3 text-zinc-500">
                <Loader2 className="h-6 w-6 animate-spin text-indigo-500" />
                <span className="text-sm">Loading tasks from database...</span>
              </div>
            ) : filteredTasks.length === 0 ? (
              <div className="text-center py-16 border border-zinc-800 rounded-2xl bg-zinc-900/30">
                <Sparkles className="h-8 w-8 text-zinc-600 mx-auto mb-3" />
                <p className="text-zinc-400 font-medium">No tasks found for &quot;{activeFilter}&quot;</p>
                <p className="text-zinc-500 text-xs mt-1">Add a new task using the left form to schedule your academic goals.</p>
              </div>
            ) : (
              filteredTasks.map((task) => {
                const isCompleted = task.status === 'Completed';
                return (
                  <div
                    key={task.id}
                    className={`bg-zinc-900 border transition-all duration-200 rounded-2xl p-4 sm:p-5 flex items-start justify-between gap-4 ${
                      isCompleted 
                        ? 'border-zinc-800/50 bg-zinc-900/40 opacity-70' 
                        : 'border-zinc-800 hover:border-zinc-700/80 shadow-md'
                    }`}
                  >
                    <div className="flex items-start gap-3.5 flex-1 min-w-0">
                      <button
                        onClick={() => handleToggleComplete(task.id)}
                        className={`mt-0.5 h-6 w-6 rounded-lg border transition-all flex items-center justify-center flex-shrink-0 ${
                          isCompleted
                            ? 'bg-emerald-500 border-emerald-500 text-white shadow-sm shadow-emerald-500/20'
                            : 'border-zinc-700 hover:border-indigo-500 bg-zinc-950/60 text-transparent hover:text-zinc-600'
                        }`}
                        title={isCompleted ? 'Mark Pending' : 'Mark Completed (+25 XP)'}
                      >
                        <CheckCircle2 className="h-4 w-4" />
                      </button>

                      <div className="space-y-1.5 flex-1 min-w-0">
                        {editingTaskId === task.id ? (
                          <div className="flex flex-wrap items-center gap-2">
                            <input
                              type="text"
                              value={editTitle}
                              onChange={(e) => setEditTitle(e.target.value)}
                              className="flex-1 min-w-[160px] bg-zinc-950 border border-zinc-700 rounded-lg px-2.5 py-1 text-xs text-white"
                            />
                            <input
                              type="number"
                              min={5}
                              max={480}
                              value={editMinutes}
                              onChange={(e) => setEditMinutes(Number(e.target.value))}
                              className="w-20 bg-zinc-950 border border-zinc-700 rounded-lg px-2 py-1 text-xs text-white"
                            />
                            <select
                              value={editPriority}
                              onChange={(e) => setEditPriority(e.target.value as 'Low' | 'Medium' | 'High' | 'Critical')}
                              className="bg-zinc-950 border border-zinc-700 rounded-lg px-2 py-1 text-xs text-white"
                            >
                              <option value="Low">Low</option>
                              <option value="Medium">Medium</option>
                              <option value="High">High</option>
                              <option value="Critical">Critical</option>
                            </select>
                            <button
                              type="button"
                              onClick={() => handleSaveEdit(task.id)}
                              className="px-2.5 py-1 rounded-lg bg-[#FF6B5E] text-white text-xs font-semibold"
                            >
                              Save
                            </button>
                            <button
                              type="button"
                              onClick={() => setEditingTaskId(null)}
                              className="p-1 text-zinc-400 hover:text-white"
                            >
                              <X className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        ) : (
                          <div className="flex flex-wrap items-center gap-2">
                            <h3 className={`font-semibold text-sm sm:text-base leading-snug break-words ${
                              isCompleted ? 'line-through text-zinc-500' : 'text-white'
                            }`}>
                              {task.title}
                            </h3>

                            {task.subject_code && (
                              <span className="bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 text-xs px-2 py-0.5 rounded-md font-mono">
                                {task.subject_code}
                              </span>
                            )}
                          </div>
                        )}

                        {task.description && (
                          <p className={`text-xs sm:text-sm line-clamp-2 ${
                            isCompleted ? 'text-zinc-600' : 'text-zinc-400'
                          }`}>
                            {task.description}
                          </p>
                        )}

                        <div className="flex flex-wrap items-center gap-2 pt-1 text-xs">
                          {/* Priority */}
                          <span className={`px-2 py-0.5 rounded-full font-medium ${priorityBadge(task.priority)}`}>
                            {task.priority} Priority
                          </span>

                          {/* Estimated Time */}
                          <span className="flex items-center gap-1 text-zinc-400 bg-zinc-800/60 px-2 py-0.5 rounded-md">
                            <Clock className="h-3 w-3 text-zinc-500" />
                            {task.estimated_minutes}m
                          </span>

                          {/* Deadline */}
                          {task.deadline && (
                            <span className="flex items-center gap-1 text-zinc-400 bg-zinc-800/60 px-2 py-0.5 rounded-md">
                              <Calendar className="h-3 w-3 text-zinc-500" />
                              {new Date(task.deadline).toLocaleDateString(undefined, {
                                month: 'short',
                                day: 'numeric',
                                hour: '2-digit',
                                minute: '2-digit'
                              })}
                            </span>
                          )}

                          {isCompleted && (
                            <span className="text-emerald-400 font-medium text-xs flex items-center gap-1">
                              <Award className="h-3.5 w-3.5" /> +25 XP
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-1 flex-shrink-0">
                      <button
                        type="button"
                        onClick={() => handleStartEdit(task)}
                        className="text-zinc-500 hover:text-[#FF6B5E] p-2 hover:bg-zinc-800/80 rounded-xl transition-colors"
                        title="Edit task"
                      >
                        <Pencil className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => handleDeleteTask(task.id)}
                        className="text-zinc-500 hover:text-rose-400 p-2 hover:bg-zinc-800/80 rounded-xl transition-colors"
                        title="Delete task"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
