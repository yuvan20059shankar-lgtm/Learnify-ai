'use client';

import { useState } from 'react';
import api from '@/lib/api';
import { Target, Calendar, Sparkles, Loader2, BookOpen, CheckCircle, Clock } from 'lucide-react';

export default function ExamPrepPage() {
  const [examName, setExamName] = useState('Semester 4 Mid-Term Examinations');
  const [examDaysLeft, setExamDaysLeft] = useState('14');
  const [selectedSubjects, setSelectedSubjects] = useState('CSE2503: Algorithms, CSE2264: Networks, MAT2605: Discrete Math, CSE2260: OS');
  const [isGenerating, setIsGenerating] = useState(false);

  const [revisionSchedule, setRevisionSchedule] = useState<any[]>([
    { day: 'Day 1-2', subject: 'CSE2503: Algorithms', focus: 'Dynamic Programming & Recurrence Relations', activity: 'Solve 10 classic DP state transition numericals' },
    { day: 'Day 3-4', subject: 'CSE2264: Computer Networks', focus: 'TCP/IP Model & CIDR Subnetting', activity: 'Work through IP routing table worksheets' },
    { day: 'Day 5-6', subject: 'MAT2605: Discrete Math', focus: 'Graph Theory & Combinatorics proofs', activity: 'Practice matrix representations & proof exercises' },
    { day: 'Day 7-8', subject: 'CSE2260: Operating Systems', focus: 'Process Synchronization & Semaphores', activity: 'Code Peterson algorithm & Producer-Consumer deadlock solutions' },
    { day: 'Day 9-10', subject: 'CSE2262: OOP', focus: 'Polymorphism & Memory Management', activity: 'Review virtual functions and destructors' },
    { day: 'Day 11-12', subject: 'Mock Exam Practice', focus: 'Previous 3-Year Question Papers', activity: 'Timed 3-hour mock exam paper solving' },
    { day: 'Day 13-14', subject: 'Final Formula & Mindmap Revision', focus: 'Weak Topics Refinement', activity: 'Quick revision of key formulas and definitions' }
  ]);

  const handleGenerateRevisionPlan = async () => {
    setIsGenerating(true);
    try {
      // Prompt Groq AI via chat endpoint or dashboard endpoint
      const response = await api.post('/chat/session/exam-plan', {
        examName,
        examDaysLeft,
        selectedSubjects
      }).catch(() => null);

      if (response?.data?.revisionPlan) {
        setRevisionSchedule(response.data.revisionPlan);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-20">
      
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-1">
          <span className="text-xs font-bold text-orange-500 uppercase tracking-widest">AI Exam Readiness</span>
          <span className="text-zinc-600">•</span>
          <span className="text-xs font-semibold text-zinc-400">Targeted Revision Planner</span>
        </div>
        <h1 className="text-3xl font-extrabold text-white">AI Exam Preparation &amp; Revision Schedule</h1>
      </div>

      {/* Control Box */}
      <div className="glass-card rounded-2xl p-6 border border-zinc-800 bg-zinc-900/50 space-y-4">
        <h3 className="text-lg font-bold text-white flex items-center gap-2">
          <Target className="h-5 w-5 text-orange-400" /> Configure Exam Target
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Exam Title</label>
            <input
              type="text"
              value={examName}
              onChange={e => setExamName(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-orange-500 font-semibold"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Days Remaining Until Exam</label>
            <input
              type="number"
              value={examDaysLeft}
              onChange={e => setExamDaysLeft(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-orange-500 font-semibold"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Target Subjects</label>
            <input
              type="text"
              value={selectedSubjects}
              onChange={e => setSelectedSubjects(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-orange-500 font-semibold"
            />
          </div>
        </div>

        <button
          onClick={handleGenerateRevisionPlan}
          disabled={isGenerating}
          className="w-full py-3 bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white font-bold rounded-xl text-xs shadow-lg transition-all cursor-pointer flex items-center justify-center gap-2"
        >
          {isGenerating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
          Generate Groq 70B AI Exam Revision Plan
        </button>
      </div>

      {/* Revision Plan Timeline */}
      <div className="space-y-4">
        <h3 className="text-xl font-bold text-white">Your {examDaysLeft}-Day Intensive Revision Schedule</h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {revisionSchedule.map((plan, i) => (
            <div key={i} className="glass-card rounded-2xl p-5 border border-zinc-800 bg-zinc-900/40 space-y-2 hover:border-orange-500/30 transition-all">
              <div className="flex justify-between items-center">
                <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-orange-500/10 text-orange-400 border border-orange-500/20">
                  {plan.day}
                </span>
                <span className="text-xs font-semibold text-zinc-400">{plan.subject}</span>
              </div>

              <h4 className="font-bold text-white text-base mt-2">{plan.focus}</h4>
              <p className="text-xs text-zinc-400 leading-relaxed"><span className="text-zinc-500 font-semibold">Action Task:</span> {plan.activity}</p>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
