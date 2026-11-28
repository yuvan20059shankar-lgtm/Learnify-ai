'use client';

import { useState } from 'react';
import { Trophy, Award, Flame, Zap, CheckCircle2, Lock, Star, Sparkles } from 'lucide-react';

export default function AchievementsPage() {
  const [xp, setXp] = useState(1450);
  const [level, setLevel] = useState(4);
  const nextLevelXp = 2000;

  const badges = [
    { title: '7-Day Streak Warrior', desc: 'Logged in and completed learning missions 7 days in a row', icon: '🔥', unlocked: true },
    { title: 'Algorithms Master', desc: 'Resolved CSE2503 course codes and completed 10 DP problems', icon: '🧠', unlocked: true },
    { title: 'Pomodoro Focus Ninja', desc: 'Completed 5+ Pomodoro deep work blocks in a single day', icon: '⏱️', unlocked: true },
    { title: 'PDF Document Specialist', desc: 'Analyzed lecture slides with Groq 70B AI Document QA', icon: '📄', unlocked: true },
    { title: 'Timetable Vision Explorer', desc: 'Uploaded & parsed aSc timetable grid image', icon: '📅', unlocked: true },
    { title: 'Code Workbench Tracer', desc: 'Dry-run memory traced C++/Java sorting code snippets', icon: '💻', unlocked: false },
    { title: 'GPA Honor Roll (9.0+)', desc: 'Calculated 9.0+ target SGPA in GPA Calculator', icon: '🏆', unlocked: false }
  ];

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-20">
      
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-bold text-orange-500 uppercase tracking-widest font-mono">Gamified Study Progress</span>
            <span className="text-zinc-600">•</span>
            <span className="text-xs font-semibold text-zinc-400">Level &amp; Badges</span>
          </div>
          <h1 className="text-3xl font-extrabold text-white">Student Achievements &amp; XP System</h1>
        </div>

        <div className="flex items-center gap-3 bg-zinc-900 border border-zinc-800 px-5 py-3 rounded-2xl">
          <Trophy className="h-6 w-6 text-amber-400" />
          <div>
            <span className="text-xs text-zinc-400 block font-semibold">Current Rank</span>
            <span className="text-sm font-extrabold text-white">Level {level} Engineering Scholar</span>
          </div>
        </div>
      </div>

      {/* Level XP Progress Banner */}
      <div className="glass-card rounded-3xl p-8 border border-zinc-800 bg-zinc-900/60 space-y-4 relative overflow-hidden shadow-2xl">
        <div className="absolute top-0 right-0 w-64 h-64 bg-orange-500/5 rounded-full blur-3xl pointer-events-none" />

        <div className="flex justify-between items-end">
          <div>
            <span className="text-xs font-bold text-orange-500 uppercase tracking-widest block">XP Progress Bar</span>
            <h2 className="text-2xl font-extrabold text-white mt-1">{xp} / {nextLevelXp} XP Points</h2>
          </div>
          <span className="text-xs text-zinc-400 font-semibold">{nextLevelXp - xp} XP to Level 5</span>
        </div>

        <div className="w-full h-3 bg-zinc-950 rounded-full overflow-hidden border border-zinc-800">
          <div className="h-full bg-gradient-to-r from-orange-500 to-amber-500 rounded-full" style={{ width: `${(xp / nextLevelXp) * 100}%` }} />
        </div>
      </div>

      {/* Badges Grid */}
      <div className="space-y-4">
        <h3 className="text-xl font-bold text-white">Earned Badges ({badges.filter(b => b.unlocked).length}/{badges.length})</h3>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {badges.map((badge, i) => (
            <div 
              key={i} 
              className={`glass-card rounded-2xl p-6 border transition-all flex flex-col justify-between space-y-4 ${
                badge.unlocked 
                  ? 'border-orange-500/30 bg-zinc-900/50 hover:border-orange-500/50' 
                  : 'border-zinc-800/60 bg-zinc-950/40 opacity-60'
              }`}
            >
              <div className="flex justify-between items-start">
                <span className="text-4xl">{badge.icon}</span>
                {badge.unlocked ? (
                  <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                    UNLOCKED ✓
                  </span>
                ) : (
                  <Lock className="h-4 w-4 text-zinc-600" />
                )}
              </div>

              <div>
                <h4 className="font-bold text-white text-base">{badge.title}</h4>
                <p className="text-xs text-zinc-400 mt-1 leading-relaxed">{badge.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
