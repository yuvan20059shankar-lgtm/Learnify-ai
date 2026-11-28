'use client';

import { useState } from 'react';
import { GraduationCap, Plus, Trash2, Award, Calculator, Sparkles, TrendingUp } from 'lucide-react';

export default function GPACalculatorPage() {
  const [courses, setCourses] = useState([
    { name: 'CSE2503: Design & Analysis of Algorithms', credits: 4, gradePoint: 9 },
    { name: 'CSE2264: Computer Networks', credits: 3, gradePoint: 8 },
    { name: 'MAT2605: Discrete Mathematical Structures', credits: 4, gradePoint: 9 },
    { name: 'CSE2262: Object Oriented Programming', credits: 3, gradePoint: 9 },
    { name: 'CSE2504: Database Systems Lab', credits: 2, gradePoint: 10 }
  ]);

  const [newCourseName, setNewCourseName] = useState('');
  const [newCredits, setNewCredits] = useState('3');
  const [newGradePoint, setNewGradePoint] = useState('9');

  const [targetCGPA, setTargetCGPA] = useState('8.5');

  const gradeOptions = [
    { label: 'O (Outstanding - 10)', value: 10 },
    { label: 'A+ (Excellent - 9)', value: 9 },
    { label: 'A (Very Good - 8)', value: 8 },
    { label: 'B+ (Good - 7)', value: 7 },
    { label: 'B (Above Average - 6)', value: 6 },
    { label: 'C (Average - 5)', value: 5 }
  ];

  const handleAddCourse = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCourseName.trim()) return;

    setCourses([
      ...courses,
      {
        name: newCourseName,
        credits: parseFloat(newCredits) || 3,
        gradePoint: parseFloat(newGradePoint) || 9
      }
    ]);
    setNewCourseName('');
  };

  const handleDeleteCourse = (idx: number) => {
    setCourses(courses.filter((_, i) => i !== idx));
  };

  const totalCredits = courses.reduce((acc, c) => acc + c.credits, 0);
  const totalPoints = courses.reduce((acc, c) => acc + c.credits * c.gradePoint, 0);
  const calculatedSGPA = totalCredits > 0 ? (totalPoints / totalCredits).toFixed(2) : '0.00';

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-20">
      
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-1">
          <span className="text-xs font-bold text-orange-500 uppercase tracking-widest">Academic Target Planning</span>
          <span className="text-zinc-600">•</span>
          <span className="text-xs font-semibold text-zinc-400">CGPA &amp; SGPA Calculator</span>
        </div>
        <h1 className="text-3xl font-extrabold text-white">GPA &amp; Target CGPA Calculator</h1>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Course Form & List */}
        <div className="lg:col-span-2 space-y-6">
          
          {/* Add Course Form */}
          <div className="glass-card rounded-2xl p-6 border border-zinc-800 bg-zinc-900/50 space-y-4">
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <Plus className="h-5 w-5 text-orange-400" /> Add Semester Subject Grade
            </h3>

            <form onSubmit={handleAddCourse} className="grid grid-cols-1 sm:grid-cols-4 gap-3">
              <input
                type="text"
                value={newCourseName}
                onChange={e => setNewCourseName(e.target.value)}
                placeholder="Subject (e.g. CSE2260: Operating Systems)"
                className="sm:col-span-2 bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-zinc-600 focus:outline-none focus:border-orange-500"
              />

              <select
                value={newCredits}
                onChange={e => setNewCredits(e.target.value)}
                className="bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-orange-500"
              >
                <option value="4">4 Credits (Core Theory)</option>
                <option value="3">3 Credits (Theory)</option>
                <option value="2">2 Credits (Lab / Tutorial)</option>
                <option value="1.5">1.5 Credits (Lab)</option>
                <option value="1">1 Credit (Seminar)</option>
              </select>

              <select
                value={newGradePoint}
                onChange={e => setNewGradePoint(e.target.value)}
                className="bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-orange-500"
              >
                {gradeOptions.map(g => <option key={g.value} value={g.value}>{g.label}</option>)}
              </select>

              <button
                type="submit"
                className="sm:col-span-4 py-2.5 bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white font-bold rounded-xl text-xs shadow-lg transition-all cursor-pointer"
              >
                Add Subject to Calculation
              </button>
            </form>
          </div>

          {/* Subjects Table */}
          <div className="glass-card rounded-2xl p-6 border border-zinc-800 bg-zinc-900/50 space-y-4">
            <h3 className="text-lg font-bold text-white">Current Semester Subjects ({courses.length})</h3>

            <div className="space-y-3">
              {courses.map((c, i) => (
                <div key={i} className="flex justify-between items-center bg-zinc-950 border border-zinc-800 p-4 rounded-xl text-xs">
                  <div>
                    <span className="font-bold text-white block text-sm">{c.name}</span>
                    <span className="text-zinc-500">{c.credits} Credits • Grade Point: {c.gradePoint}/10</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="font-mono text-orange-400 font-extrabold text-sm">{c.credits * c.gradePoint} Pts</span>
                    <button
                      onClick={() => handleDeleteCourse(i)}
                      className="text-zinc-500 hover:text-rose-400 transition-all cursor-pointer"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

        </div>

        {/* GPA Summary Card */}
        <div className="space-y-6">
          <div className="glass-card rounded-3xl p-8 border border-zinc-800 bg-zinc-900/60 text-center space-y-6 relative overflow-hidden shadow-2xl">
            <div className="w-16 h-16 rounded-2xl bg-orange-500/10 border border-orange-500/20 flex items-center justify-center mx-auto text-orange-400">
              <GraduationCap className="h-8 w-8" />
            </div>

            <div>
              <span className="text-xs font-bold text-zinc-400 uppercase tracking-widest block">Calculated Semester SGPA</span>
              <div className="text-6xl font-black text-white my-2 font-mono">
                {calculatedSGPA}
              </div>
              <span className="text-xs font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-3 py-1 rounded-full inline-block">
                First Class with Distinction ✓
              </span>
            </div>

            <div className="pt-4 border-t border-zinc-800 text-xs text-zinc-400 space-y-2 text-left">
              <div className="flex justify-between">
                <span>Total Credits:</span>
                <span className="font-bold text-white">{totalCredits}</span>
              </div>
              <div className="flex justify-between">
                <span>Total Grade Points:</span>
                <span className="font-bold text-white">{totalPoints}</span>
              </div>
              <div className="flex justify-between">
                <span>Placement Cutoff Target:</span>
                <span className="font-bold text-orange-400">8.50+ CGPA</span>
              </div>
            </div>
          </div>
        </div>

      </div>

    </div>
  );
}
