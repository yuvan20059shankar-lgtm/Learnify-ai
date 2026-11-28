'use client';

import { useState, useEffect } from 'react';
import api from '@/lib/api';
import { 
  Upload, FileText, Loader2, Sparkles, Edit2, Check, RefreshCw, Plus, Trash2, X, Calendar, Clock, BookOpen, Key
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

export default function TimetablePage() {
  const [timetable, setTimetable] = useState<any>(null);
  const [file, setFile] = useState<File | null>(null);
  const [textInput, setTextInput] = useState('');
  const [customApiKey, setCustomApiKey] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isUploading, setIsUploading] = useState(false);

  // Redesign / Edit Modals
  const [showRedesignModal, setShowRedesignModal] = useState(false);
  const [showAddSlotModal, setShowAddSlotModal] = useState(false);
  const [selectedDay, setSelectedDay] = useState('Monday');

  // New Slot Form State
  const [newSlot, setNewSlot] = useState({
    subject: '',
    startTime: '09:00',
    endTime: '10:30',
    room: 'Lab 101'
  });

  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

  const fetchTimetable = async () => {
    setIsLoading(true);
    try {
      const response = await api.get('/timetable');
      setTimetable(response.data);
    } catch (err) {
      console.log('No timetable found yet');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchTimetable();
    const savedKey = localStorage.getItem('user_gemini_api_key');
    if (savedKey) setCustomApiKey(savedKey);
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
    }
  };

  const handleUpload = async () => {
    setIsUploading(true);

    const extraHeaders: Record<string, string> = {};
    if (customApiKey.trim()) {
      extraHeaders['x-gemini-api-key'] = customApiKey.trim();
      localStorage.setItem('user_gemini_api_key', customApiKey.trim());
    }

    try {
      let response;
      if (file) {
        const formData = new FormData();
        formData.append('file', file);
        response = await api.post('/timetable/upload', formData, {
          headers: { ...extraHeaders, 'Content-Type': 'multipart/form-data' }
        });
      } else {
        const payloadText = textInput.trim() || 'Analyze and generate engineering timetable for my enrolled courses';
        const blob = new Blob([payloadText], { type: 'text/plain' });
        const textFile = new File([blob], 'timetable.txt', { type: 'text/plain' });
        const formData = new FormData();
        formData.append('file', textFile);
        response = await api.post('/timetable/upload', formData, {
          headers: { ...extraHeaders, 'Content-Type': 'multipart/form-data' }
        });
      }
      setTimetable(response.data.timetable);
      setShowRedesignModal(false);
      setFile(null);
      setTextInput('');
    } catch (err) {
      console.error('Upload failed:', err);
    } finally {
      setIsUploading(false);
    }
  };

  const handleResetTimetable = async () => {
    if (!confirm('Are you sure you want to reset and redesign your timetable?')) return;
    try {
      await api.delete('/timetable');
      setTimetable(null);
    } catch (err) {
      console.error('Failed to reset timetable:', err);
    }
  };

  const handleAddSlot = async () => {
    if (!newSlot.subject.trim() || !timetable) return;

    const updatedSchedule = { ...timetable.schedule };
    const dayClasses = updatedSchedule[selectedDay] || [];
    dayClasses.push({
      subject: newSlot.subject,
      startTime: newSlot.startTime,
      endTime: newSlot.endTime,
      room: newSlot.room
    });
    updatedSchedule[selectedDay] = dayClasses;

    try {
      const response = await api.put('/timetable', { schedule: updatedSchedule });
      setTimetable(response.data.timetable);
      setShowAddSlotModal(false);
      setNewSlot({ subject: '', startTime: '09:00', endTime: '10:30', room: 'Lab 101' });
    } catch (err) {
      console.error('Failed to save slot:', err);
    }
  };

  const handleDeleteSlot = async (dayName: string, slotIndex: number) => {
    if (!timetable) return;
    const updatedSchedule = { ...timetable.schedule };
    updatedSchedule[dayName] = (updatedSchedule[dayName] || []).filter((_: any, idx: number) => idx !== slotIndex);

    try {
      const response = await api.put('/timetable', { schedule: updatedSchedule });
      setTimetable(response.data.timetable);
    } catch (err) {
      console.error('Failed to delete slot:', err);
    }
  };

  return (
    <div className="space-y-8 pb-20">
      
      {/* Page Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-bold text-orange-500 uppercase tracking-widest">Timetable Manager</span>
            <span className="text-zinc-600">•</span>
            <span className="text-xs font-semibold text-zinc-400">AI Code Resolution &amp; Schedule Optimization</span>
          </div>
          <h1 className="text-3xl font-extrabold text-white">Weekly Class Timetable</h1>
        </div>

        {timetable && (
          <div className="flex items-center gap-3">
            <button 
              onClick={() => setShowRedesignModal(true)}
              className="px-4 py-2.5 bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white rounded-xl text-xs font-bold shadow-lg flex items-center gap-2 transition-all cursor-pointer"
            >
              <RefreshCw className="h-4 w-4" /> Redesign Timetable with AI
            </button>
            <button 
              onClick={handleResetTimetable}
              className="px-4 py-2.5 bg-zinc-900 border border-zinc-800 hover:border-rose-900/50 hover:bg-rose-500/10 text-rose-400 rounded-xl text-xs font-bold transition-all cursor-pointer"
            >
              Reset Schedule
            </button>
          </div>
        )}
      </div>

      {/* API Key Bar */}
      <div className="glass-card border border-zinc-800 rounded-2xl p-4 bg-zinc-900/60 flex flex-col md:flex-row justify-between items-start md:items-center gap-3">
        <div className="flex items-center gap-3">
          <div className="h-8 w-8 rounded-lg bg-orange-500/10 border border-orange-500/20 flex items-center justify-center text-orange-400">
            <Key className="h-4 w-4" />
          </div>
          <div>
            <span className="text-xs font-bold text-white block">Gemini API Key (Optional Override)</span>
            <span className="text-[10px] text-zinc-400">Paste an active key to bypass quota limits or test custom keys</span>
          </div>
        </div>
        <div className="w-full md:w-auto flex items-center gap-2">
          <input
            type="password"
            value={customApiKey}
            onChange={e => {
              setCustomApiKey(e.target.value);
              localStorage.setItem('user_gemini_api_key', e.target.value);
            }}
            placeholder="Paste Gemini API Key (e.g. AIzaSy...)"
            className="bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2 text-xs text-white placeholder-zinc-600 focus:outline-none focus:border-orange-500 w-full md:w-64 font-mono"
          />
          {customApiKey && (
            <span className="text-[10px] text-emerald-400 font-bold px-2 py-1 bg-emerald-500/10 rounded-lg">Key Active ✓</span>
          )}
        </div>
      </div>

      {/* Initial Empty State (Upload / Design) */}
      {!timetable && (
        <div className="glass-card border border-dashed border-slate-800 rounded-3xl p-12 text-center bg-slate-900/40 relative overflow-hidden">
          <div className="w-16 h-16 rounded-2xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center mx-auto mb-6 text-indigo-400 shadow-xl">
            <Upload className="h-8 w-8" />
          </div>
          <h3 className="text-2xl font-extrabold text-white mb-2">Upload or Design your Engineering Timetable</h3>
          <p className="text-slate-400 max-w-lg mx-auto mb-8 text-sm leading-relaxed">
            Upload an image, PDF, or type your course codes (e.g. <span className="text-indigo-400 font-semibold">CS301, EC204, MA102</span>). AI Vision & OCR will analyze free slots and build your study schedule.
          </p>

          <div className="max-w-xl mx-auto space-y-6 text-left">
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Upload Image or PDF</label>
              <input
                type="file"
                onChange={handleFileChange}
                className="block w-full text-sm text-slate-400 file:mr-4 file:py-2.5 file:px-5 file:rounded-xl file:border-0 file:text-xs file:font-extrabold file:bg-indigo-600 file:text-white hover:file:bg-indigo-500 transition-all cursor-pointer shadow-lg shadow-indigo-500/20"
              />
            </div>

            <div className="relative flex py-2 items-center">
              <div className="flex-grow border-t border-zinc-800" />
              <span className="flex-shrink mx-4 text-xs font-bold text-zinc-500 uppercase">OR TYPE SCHEDULE / CODES</span>
              <div className="flex-grow border-t border-zinc-800" />
            </div>

            <div>
              <textarea
                rows={3}
                value={textInput}
                onChange={e => setTextInput(e.target.value)}
                placeholder="e.g. Monday: CS301 (09:00 - 10:30), EC204 (11:00 - 12:30)"
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3.5 text-white placeholder-zinc-600 text-xs focus:outline-none focus:border-orange-500 transition-all resize-none"
              />
            </div>

            <div className="flex flex-col sm:flex-row gap-3 pt-2">
              <button
                onClick={handleUpload}
                disabled={isUploading}
                className="flex-1 bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white font-bold py-3.5 px-4 rounded-xl transition-all shadow-xl flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50 text-xs"
              >
                {isUploading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Analyzing Image &amp; Resolving Course Codes...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" />
                    {file || textInput.trim() ? 'Analyze Image & Parse Schedule' : 'Auto-Generate from Onboarding Profile'}
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Active Timetable Display */}
      {timetable && (
        <div className="space-y-8">
          
          {/* Active Control Bar */}
          <div className="flex justify-between items-center bg-zinc-900/80 border border-zinc-800 p-4 rounded-2xl glass-card">
            <div className="flex items-center gap-3">
              <span className="h-3 w-3 rounded-full bg-emerald-500 ring-4 ring-emerald-500/20" />
              <span className="text-sm font-bold text-white">Active Engineering Timetable</span>
            </div>
            <button 
              onClick={() => setShowAddSlotModal(true)}
              className="flex items-center gap-2 text-orange-400 hover:text-orange-300 font-bold text-xs bg-orange-500/10 border border-orange-500/20 px-3.5 py-2 rounded-xl transition-all cursor-pointer"
            >
              <Plus className="h-4 w-4" /> Add Custom Class Slot
            </button>
          </div>

          {/* Days Grid */}
          <div className="grid grid-cols-1 md:grid-cols-7 gap-4">
            {days.map((day) => {
              const classes = timetable.schedule?.[day] || [];
              return (
                <div key={day} className="glass-card border border-zinc-800 rounded-2xl p-4 flex flex-col min-h-[320px] bg-zinc-900/40">
                  <div className="flex justify-between items-center border-b border-zinc-800 pb-2.5 mb-3">
                    <h3 className="font-bold text-white text-sm">{day}</h3>
                    <span className="text-[10px] font-semibold text-zinc-500">{classes.length} Classes</span>
                  </div>

                  <div className="space-y-3 flex-1">
                    {classes.map((cls: any, i: number) => (
                      <div key={i} className="bg-zinc-950/80 border border-zinc-800/80 p-3 rounded-xl text-xs relative group hover:border-orange-500/30 transition-all">
                        <button
                          onClick={() => handleDeleteSlot(day, i)}
                          className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 text-zinc-500 hover:text-rose-400 transition-all cursor-pointer"
                          title="Delete slot"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                        <p className="font-bold text-white pr-4">{cls.subject}</p>
                        <div className="flex items-center gap-1 text-orange-400 mt-1 font-semibold text-[11px]">
                          <Clock className="h-3 w-3" />
                          <span>{cls.startTime} - {cls.endTime}</span>
                        </div>
                        {cls.room && <p className="text-zinc-500 mt-1 font-medium text-[10px]">Room: {cls.room}</p>}
                      </div>
                    ))}

                    {classes.length === 0 && (
                      <div className="h-full flex items-center justify-center">
                        <p className="text-xs text-zinc-600 italic">No classes scheduled</p>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {/* AI-Generated Study Plan Section */}
          {timetable.schedule?.studyPlan && timetable.schedule.studyPlan.length > 0 && (
            <div className="mt-12 space-y-6 glass-card p-8 rounded-3xl border border-zinc-800 bg-zinc-900/30">
              <div className="flex items-center gap-3">
                <div className="h-9 w-9 rounded-xl bg-orange-500/10 border border-orange-500/20 flex items-center justify-center text-orange-400">
                  <Sparkles className="h-5 w-5" />
                </div>
                <div>
                  <h2 className="text-2xl font-extrabold text-white">AI Free-Slot Study Plan</h2>
                  <p className="text-zinc-400 text-xs mt-0.5">Automated self-study blocks scheduled during non-class hours</p>
                </div>
              </div>
              
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {timetable.schedule.studyPlan.map((plan: any, i: number) => (
                  <div key={i} className="bg-zinc-950/70 border border-zinc-800/80 rounded-2xl p-5 hover:border-orange-500/30 transition-all flex flex-col justify-between space-y-4 relative overflow-hidden group">
                    <div className="absolute top-0 right-0 w-24 h-24 bg-orange-500/5 rounded-full blur-xl pointer-events-none" />
                    <div className="space-y-2">
                      <div className="flex justify-between items-start">
                        <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-orange-500/10 text-orange-400 border border-orange-500/20">
                          {plan.day}
                        </span>
                        <span className="text-xs text-zinc-400 font-bold">
                          {plan.duration}
                        </span>
                      </div>
                      <h3 className="font-bold text-white text-base group-hover:text-orange-400 transition-colors mt-2">
                        {plan.subject}
                      </h3>
                      <p className="text-zinc-400 text-xs font-semibold">
                        <span className="text-zinc-500">Topic:</span> {plan.topic}
                      </p>
                      <p className="text-zinc-300 text-xs leading-relaxed">
                        {plan.activity}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* MODAL 1: Redesign / Upload New Schedule */}
      <AnimatePresence>
        {showRedesignModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/80 backdrop-blur-md">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="glass-card bg-zinc-900 border border-zinc-800 rounded-3xl p-8 max-w-lg w-full relative shadow-2xl"
            >
              <button 
                onClick={() => setShowRedesignModal(false)}
                className="absolute top-6 right-6 text-zinc-500 hover:text-white transition-colors cursor-pointer"
              >
                <X className="h-5 w-5" />
              </button>

              <div className="flex items-center gap-3 mb-6">
                <div className="h-10 w-10 rounded-xl bg-orange-500/10 border border-orange-500/20 flex items-center justify-center text-orange-400">
                  <RefreshCw className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-xl font-extrabold text-white">Redesign Timetable</h3>
                  <p className="text-xs text-zinc-400">Upload a new schedule or enter updated course codes</p>
                </div>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Upload New Image or PDF</label>
                  <input
                    type="file"
                    onChange={handleFileChange}
                    className="block w-full text-xs text-zinc-400 file:mr-4 file:py-2.5 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-bold file:bg-orange-500 file:text-white hover:file:bg-orange-600 cursor-pointer"
                  />
                </div>

                <div className="relative flex py-2 items-center">
                  <div className="flex-grow border-t border-zinc-800" />
                  <span className="flex-shrink mx-4 text-[10px] font-bold text-zinc-500 uppercase">OR TYPE TEXT</span>
                  <div className="flex-grow border-t border-zinc-800" />
                </div>

                <textarea
                  rows={3}
                  value={textInput}
                  onChange={e => setTextInput(e.target.value)}
                  placeholder="e.g. Monday: CS301 (09:00 - 10:30), EC204 (11:00 - 12:30)"
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 text-white placeholder-zinc-600 text-xs focus:outline-none focus:border-orange-500 resize-none"
                />

                <div className="flex gap-3 pt-4">
                  <button
                    onClick={() => setShowRedesignModal(false)}
                    className="px-5 py-2.5 rounded-xl text-xs font-bold text-zinc-400 hover:text-white transition-all flex-1"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleUpload}
                    disabled={isUploading}
                    className="px-6 py-2.5 bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white rounded-xl text-xs font-bold shadow-lg flex-1 flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
                  >
                    {isUploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                    Redesign Now
                  </button>
                </div>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* MODAL 2: Add Custom Class Slot */}
      <AnimatePresence>
        {showAddSlotModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/80 backdrop-blur-md">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="glass-card bg-zinc-900 border border-zinc-800 rounded-3xl p-8 max-w-md w-full relative shadow-2xl"
            >
              <button 
                onClick={() => setShowAddSlotModal(false)}
                className="absolute top-6 right-6 text-zinc-500 hover:text-white transition-colors cursor-pointer"
              >
                <X className="h-5 w-5" />
              </button>

              <div className="flex items-center gap-3 mb-6">
                <div className="h-10 w-10 rounded-xl bg-orange-500/10 border border-orange-500/20 flex items-center justify-center text-orange-400">
                  <Plus className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-xl font-extrabold text-white">Add Class Slot</h3>
                  <p className="text-xs text-zinc-400">Add a subject lecture or lab slot manually</p>
                </div>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Select Day</label>
                  <select
                    value={selectedDay}
                    onChange={e => setSelectedDay(e.target.value)}
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2.5 text-white text-xs font-semibold focus:outline-none focus:border-orange-500"
                  >
                    {days.map(d => <option key={d} value={d} className="bg-zinc-900 text-white">{d}</option>)}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Subject Name / Course Code</label>
                  <input
                    type="text"
                    value={newSlot.subject}
                    onChange={e => setNewSlot({ ...newSlot, subject: e.target.value })}
                    placeholder="e.g. CS301: Data Structures"
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2.5 text-white placeholder-zinc-600 text-xs font-semibold focus:outline-none focus:border-orange-500"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Start Time</label>
                    <input
                      type="text"
                      value={newSlot.startTime}
                      onChange={e => setNewSlot({ ...newSlot, startTime: e.target.value })}
                      placeholder="09:00"
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2.5 text-white text-xs font-semibold focus:outline-none focus:border-orange-500"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">End Time</label>
                    <input
                      type="text"
                      value={newSlot.endTime}
                      onChange={e => setNewSlot({ ...newSlot, endTime: e.target.value })}
                      placeholder="10:30"
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2.5 text-white text-xs font-semibold focus:outline-none focus:border-orange-500"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Room / Hall (Optional)</label>
                  <input
                    type="text"
                    value={newSlot.room}
                    onChange={e => setNewSlot({ ...newSlot, room: e.target.value })}
                    placeholder="e.g. Lab 202"
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2.5 text-white placeholder-zinc-600 text-xs font-semibold focus:outline-none focus:border-orange-500"
                  />
                </div>

                <div className="flex gap-3 pt-4">
                  <button
                    onClick={() => setShowAddSlotModal(false)}
                    className="px-5 py-2.5 rounded-xl text-xs font-bold text-zinc-400 hover:text-white transition-all flex-1"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleAddSlot}
                    disabled={!newSlot.subject.trim()}
                    className="px-6 py-2.5 bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white rounded-xl text-xs font-bold shadow-lg flex-1 flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
                  >
                    Save Slot
                  </button>
                </div>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

    </div>
  );
}
