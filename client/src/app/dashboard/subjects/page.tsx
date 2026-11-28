'use client';

import { useState, useEffect } from 'react';
import api from '@/lib/api';
import { 
  BookOpen, Plus, Trash2, Edit3, Award, Calendar, CheckCircle, 
  Sparkles, X, ChevronRight, AlertCircle
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

export default function SubjectsPage() {
  const [subjects, setSubjects] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editingSubject, setEditingSubject] = useState<any>(null);

  // Form states
  const [name, setName] = useState('');
  const [code, setCode] = useState('');
  const [credits, setCredits] = useState(4);
  const [semester, setSemester] = useState(4);
  const [difficulty, setDifficulty] = useState('Intermediate');
  const [completionPercentage, setCompletionPercentage] = useState(0);
  const [examDate, setExamDate] = useState('');
  const [color, setColor] = useState('#6366f1');
  const [description, setDescription] = useState('');

  const fetchSubjects = async () => {
    try {
      const res = await api.get('/subjects');
      setSubjects(res.data || []);
    } catch (err) {
      console.warn('Failed to load subjects:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSubjects();
  }, []);

  const openCreateModal = () => {
    setEditingSubject(null);
    setName('');
    setCode('');
    setCredits(4);
    setSemester(4);
    setDifficulty('Intermediate');
    setCompletionPercentage(0);
    setExamDate('');
    setColor('#6366f1');
    setDescription('');
    setShowModal(true);
  };

  const openEditModal = (sub: any) => {
    setEditingSubject(sub);
    setName(sub.name);
    setCode(sub.code);
    setCredits(sub.credits);
    setSemester(sub.semester);
    setDifficulty(sub.difficulty);
    setCompletionPercentage(sub.completion_percentage || 0);
    setExamDate(sub.examination_date ? sub.examination_date.split('T')[0] : '');
    setColor(sub.color || '#6366f1');
    setDescription(sub.description || '');
    setShowModal(true);
  };

  const handleSaveSubject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !code) return;

    const payload = {
      name,
      code: code.toUpperCase(),
      credits: Number(credits),
      semester: Number(semester),
      difficulty,
      completion_percentage: Number(completionPercentage),
      examination_date: examDate ? new Date(examDate).toISOString() : null,
      color,
      description
    };

    try {
      if (editingSubject) {
        const res = await api.put(`/subjects/${editingSubject.id}`, payload);
        setSubjects(subjects.map((s) => (s.id === editingSubject.id ? res.data : s)));
      } else {
        const res = await api.post('/subjects', payload);
        setSubjects([...subjects, res.data]);
      }
      setShowModal(false);
    } catch (err: any) {
      console.warn('Failed to save subject:', err);
    }
  };

  const handleDeleteSubject = async (id: string) => {
    if (!confirm('Are you sure you want to remove this subject?')) return;
    try {
      await api.delete(`/subjects/${id}`);
      setSubjects(subjects.filter((s) => s.id !== id));
    } catch (err) {
      console.warn('Failed to delete subject:', err);
    }
  };

  return (
    <div className="space-y-8 pb-16">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-extrabold text-white tracking-tight">Academic Curriculum & Subjects</h1>
          <p className="text-zinc-400 text-sm mt-1">
            Manage your university course codes, credits, exam dates, and syllabus completion velocity.
          </p>
        </div>
        <button
          onClick={openCreateModal}
          className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-indigo-600/20 flex items-center gap-2 cursor-pointer transition-all"
        >
          <Plus className="h-4 w-4" /> Add Subject
        </button>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-pulse">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="h-48 bg-zinc-900 border border-zinc-800 rounded-2xl" />
          ))}
        </div>
      ) : subjects.length === 0 ? (
        <div className="text-center py-16 bg-zinc-900/40 border border-zinc-800 rounded-3xl p-8">
          <BookOpen className="h-12 w-12 text-zinc-600 mx-auto mb-3" />
          <h3 className="text-lg font-bold text-white">No Subjects Enrolled Yet</h3>
          <p className="text-xs text-zinc-400 mt-1 mb-4 max-w-sm mx-auto">
            Add your engineering semester subjects to track course progress and connect study plans.
          </p>
          <button
            onClick={openCreateModal}
            className="px-4 py-2 bg-indigo-600 text-white rounded-xl text-xs font-bold"
          >
            Add First Subject
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {subjects.map((sub) => (
            <div
              key={sub.id}
              className="glass-card hover:border-zinc-700 p-6 rounded-2xl flex flex-col justify-between transition-all relative overflow-hidden group"
            >
              <div
                className="absolute top-0 left-0 w-full h-1"
                style={{ backgroundColor: sub.color || '#6366f1' }}
              />

              <div>
                <div className="flex justify-between items-start mb-3">
                  <span className="text-[10px] font-mono font-extrabold uppercase px-2 py-0.5 rounded bg-white/5 border border-white/10 text-indigo-300">
                    {sub.code}
                  </span>
                  <div className="flex items-center gap-1.5 opacity-80 group-hover:opacity-100 transition-opacity">
                    <button
                      onClick={() => openEditModal(sub)}
                      className="p-1 hover:text-indigo-400 text-zinc-400 transition-colors"
                      title="Edit"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                    </button>
                    <button
                      onClick={() => handleDeleteSubject(sub.id)}
                      className="p-1 hover:text-rose-400 text-zinc-400 transition-colors"
                      title="Delete"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>

                <h3 className="text-base font-bold text-white mb-1 leading-snug">{sub.name}</h3>
                <p className="text-xs text-zinc-400 line-clamp-2 mb-4">
                  {sub.description || 'Core engineering curriculum course module.'}
                </p>
              </div>

              <div className="space-y-3 pt-3 border-t border-zinc-800/80">
                <div className="flex justify-between items-center text-xs font-semibold">
                  <span className="text-zinc-400">Syllabus Progress</span>
                  <span className="text-white font-bold">{Math.round(sub.completion_percentage || 0)}%</span>
                </div>
                <div className="w-full h-1.5 bg-zinc-800 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all"
                    style={{
                      width: `${sub.completion_percentage || 0}%`,
                      backgroundColor: sub.color || '#6366f1'
                    }}
                  />
                </div>

                <div className="flex justify-between items-center text-[10px] text-zinc-400 pt-1">
                  <span>Credits: <strong className="text-zinc-200">{sub.credits}</strong></span>
                  <span>Difficulty: <strong className="text-amber-400">{sub.difficulty}</strong></span>
                  <span>Sem <strong className="text-zinc-200">{sub.semester}</strong></span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add / Edit Modal */}
      <AnimatePresence>
        {showModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/80 backdrop-blur-md">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 sm:p-8 max-w-md w-full relative shadow-2xl text-white font-sans"
            >
              <button
                onClick={() => setShowModal(false)}
                className="absolute top-6 right-6 text-zinc-400 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>

              <h2 className="text-xl font-extrabold text-white mb-4">
                {editingSubject ? 'Edit Subject' : 'Add New Subject'}
              </h2>

              <form onSubmit={handleSaveSubject} className="space-y-4 text-xs font-semibold">
                <div>
                  <label className="block text-zinc-400 mb-1">Subject Name</label>
                  <input
                    type="text"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="e.g. Machine Learning Techniques"
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-zinc-400 mb-1">Subject Code</label>
                    <input
                      type="text"
                      required
                      value={code}
                      onChange={(e) => setCode(e.target.value)}
                      placeholder="e.g. CSE3012"
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500 uppercase font-mono"
                    />
                  </div>
                  <div>
                    <label className="block text-zinc-400 mb-1">Credits</label>
                    <input
                      type="number"
                      min={1}
                      max={10}
                      value={credits}
                      onChange={(e) => setCredits(Number(e.target.value))}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-zinc-400 mb-1">Difficulty</label>
                    <select
                      value={difficulty}
                      onChange={(e) => setDifficulty(e.target.value)}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
                    >
                      <option value="Beginner">Beginner</option>
                      <option value="Intermediate">Intermediate</option>
                      <option value="Advanced">Advanced</option>
                      <option value="Tough">Tough</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-zinc-400 mb-1">Completion %</label>
                    <input
                      type="number"
                      min={0}
                      max={100}
                      value={completionPercentage}
                      onChange={(e) => setCompletionPercentage(Number(e.target.value))}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-zinc-400 mb-1">Exam Date (Optional)</label>
                  <input
                    type="date"
                    value={examDate}
                    onChange={(e) => setExamDate(e.target.value)}
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>

                <div>
                  <label className="block text-zinc-400 mb-1">Description / Modules</label>
                  <textarea
                    rows={2}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Key modules or syllabus topics..."
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-white focus:outline-none focus:border-indigo-500 resize-none"
                  />
                </div>

                <button
                  type="submit"
                  className="w-full py-3 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-indigo-600/25 transition-all mt-2 cursor-pointer"
                >
                  {editingSubject ? 'Update Subject' : 'Add Subject to Curriculum'}
                </button>
              </form>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}
