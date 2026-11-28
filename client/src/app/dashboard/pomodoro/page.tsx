'use client';

import { useState, useEffect } from 'react';
import { Play, Pause, RotateCcw, Coffee, Zap, Volume2, VolumeX, CheckCircle, Sparkles } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

const playBeep = () => {
  try {
    const AudioContext = window.AudioContext || (window as any).webkitAudioContext;
    if (!AudioContext) return;
    const ctx = new AudioContext();
    const duration = 7; // Play alarm for 7 seconds
    
    // Main oscillator for the beep tone
    const osc = ctx.createOscillator();
    osc.type = 'square';
    osc.frequency.setValueAtTime(800, ctx.currentTime);
    
    // LFO for the pulsing effect (4 pulses per second)
    const lfo = ctx.createOscillator();
    lfo.type = 'square';
    lfo.frequency.setValueAtTime(4, ctx.currentTime);
    
    // Gain node controlled by the LFO
    const lfoGain = ctx.createGain();
    lfoGain.gain.setValueAtTime(1, ctx.currentTime);
    
    // Connect LFO to control the gain (volume)
    lfo.connect(lfoGain.gain);
    
    // Master volume to keep it from being too loud
    const masterGain = ctx.createGain();
    masterGain.gain.setValueAtTime(0.1, ctx.currentTime);
    
    osc.connect(lfoGain);
    lfoGain.connect(masterGain);
    masterGain.connect(ctx.destination);
    
    osc.start(ctx.currentTime);
    lfo.start(ctx.currentTime);
    
    // Stop after the duration
    osc.stop(ctx.currentTime + duration);
    lfo.stop(ctx.currentTime + duration);
  } catch (err) {
    console.error("Audio playback failed", err);
  }
};

export default function PomodoroPage() {
  const [timeLeft, setTimeLeft] = useState(0);
  const [duration, setDuration] = useState(0);
  const [isActive, setIsActive] = useState(false);
  const [completedSessions, setCompletedSessions] = useState(3);
  const [totalFocusMinutes, setTotalFocusMinutes] = useState(75);
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [ambientSound, setAmbientSound] = useState<'none' | 'rain' | 'lofi' | 'noise'>('none');
  const [showSettings, setShowSettings] = useState(false);

  const handleDurationChange = (field: 'h' | 'm' | 's', value: number) => {
    let h = Math.floor(duration / 3600);
    let min = Math.floor((duration % 3600) / 60);
    let s = duration % 60;

    if (field === 'h') h = value;
    if (field === 'm') min = value;
    if (field === 's') s = value;

    const newTotal = h * 3600 + min * 60 + s;
    setDuration(newTotal);
    if (!isActive) {
      setTimeLeft(newTotal);
    }
  };

  useEffect(() => {
    let interval: any = null;
    if (isActive && timeLeft > 0) {
      interval = setInterval(() => {
        setTimeLeft((t) => t - 1);
      }, 1000);
    } else if (timeLeft === 0 && isActive) {
      setIsActive(false);
      setCompletedSessions((s) => s + 1);
      setTotalFocusMinutes((m) => m + Math.floor(duration / 60));
      if (soundEnabled) {
        playBeep();
      }
      // Small delay before alert so the beep can be heard before browser blocks thread
      setTimeout(() => {
        alert('🎉 Timer completed!');
      }, 100);
      setTimeLeft(duration);
    }
    return () => clearInterval(interval);
  }, [isActive, timeLeft, duration]);

  const formatTime = (secs: number) => {
    const h = Math.floor(secs / 3600);
    const m = Math.floor((secs % 3600) / 60);
    const s = secs % 60;
    return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  };

  const progressPercentage = duration > 0 ? ((duration - timeLeft) / duration) * 100 : 0;

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-20">
      
      {/* Header */}
      <div className="flex justify-between items-start md:items-center">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-bold text-orange-500 uppercase tracking-widest">Focus Productivity Engine</span>
            <span className="text-zinc-600">•</span>
            <span className="text-xs font-semibold text-zinc-400">Custom Timer</span>
          </div>
          <h1 className="text-3xl font-extrabold text-white">Focus Timer</h1>
        </div>

        <div className="flex items-center gap-3 bg-zinc-900 border border-zinc-800 px-4 py-2 rounded-2xl">
          <Zap className="h-5 w-5 text-orange-400" />
          <div>
            <span className="text-xs text-zinc-400 block font-semibold">Today's Focus</span>
            <span className="text-sm font-extrabold text-white">{totalFocusMinutes} mins ({completedSessions} blocks)</span>
          </div>
        </div>
      </div>

      {/* Main Timer Container */}
      <div className="glass-card rounded-3xl p-8 border border-zinc-800 bg-zinc-900/50 text-center relative overflow-hidden space-y-8 shadow-2xl">
        
        <div className="absolute top-0 right-0 w-64 h-64 bg-orange-500/5 rounded-full blur-3xl pointer-events-none" />

        {/* Timer Display */}
        <div className="relative max-w-sm mx-auto my-6">
          <div className="text-7xl md:text-8xl font-black text-white font-mono tracking-wider bg-zinc-950 py-8 px-6 rounded-3xl border border-zinc-800 shadow-2xl">
            {formatTime(timeLeft)}
          </div>
          
          <div className="w-full h-2 bg-zinc-800 rounded-full mt-6 overflow-hidden">
            <motion.div 
              animate={{ width: `${progressPercentage}%` }}
              className="h-full rounded-full bg-orange-500"
            />
          </div>
        </div>

        {/* Controls */}
        <div className="flex justify-center items-center gap-4 pt-2">
          <button
            onClick={() => setIsActive(!isActive)}
            className={`px-8 py-4 rounded-2xl text-sm font-extrabold shadow-xl flex items-center gap-3 transition-all transform hover:scale-105 cursor-pointer ${
              isActive 
                ? 'bg-zinc-800 hover:bg-zinc-700 text-white border border-zinc-700' 
                : 'bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white'
            }`}
          >
            {isActive ? <Pause className="h-5 w-5 fill-white" /> : <Play className="h-5 w-5 fill-white" />}
            <span>{isActive ? 'Pause Timer' : 'Start Timer'}</span>
          </button>

          <button
            onClick={() => {
              setIsActive(false);
              setTimeLeft(duration);
            }}
            className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800 hover:bg-zinc-800 text-zinc-400 hover:text-white transition-all cursor-pointer"
            title="Reset Timer"
          >
            <RotateCcw className="h-5 w-5" />
          </button>
        </div>

        {/* Ambient Sounds bar */}
        <div className="pt-6 border-t border-zinc-800/80 flex flex-wrap justify-center items-center gap-4 text-xs font-semibold">
          <span className="text-zinc-500">Ambient Background Audio:</span>
          {[
            { id: 'none', label: '🔇 Silent' },
            { id: 'rain', label: '🌧️ Lofi Rain' },
            { id: 'lofi', label: '🎧 Deep Focus Beats' },
            { id: 'noise', label: '🌊 White Noise' }
          ].map((s) => (
            <button
              key={s.id}
              onClick={() => setAmbientSound(s.id as any)}
              className={`px-3 py-1.5 rounded-xl border transition-all cursor-pointer ${
                ambientSound === s.id 
                  ? 'bg-orange-500/10 border-orange-500/30 text-orange-400 font-bold' 
                  : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-white'
              }`}
            >
              {s.label}
            </button>
          ))}
        </div>

        {/* Settings Toggle */}
        <div className="pt-4 flex justify-center">
          <button 
            onClick={() => setShowSettings(!showSettings)}
            className="text-xs text-zinc-500 hover:text-white transition-colors underline underline-offset-4 cursor-pointer"
          >
            {showSettings ? 'Hide Settings' : 'Customize Timer Duration'}
          </button>
        </div>

        {/* Settings Panel */}
        <AnimatePresence>
          {showSettings && (
            <motion.div 
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="overflow-hidden"
            >
              <div className="pt-6 border-t border-zinc-800/80 flex flex-col gap-4 text-left">
                {/* Timer Duration Settings */}
                <div className="bg-zinc-950 p-4 rounded-xl border border-zinc-800">
                  <label className="text-xs text-zinc-400 block mb-3 font-semibold uppercase tracking-wider">Timer Duration</label>
                  <div className="flex gap-2">
                    <div className="flex-1">
                      <label className="text-[10px] text-zinc-500 mb-1 block">Hours</label>
                      <input 
                        type="number" min="0" max="23"
                        value={Math.floor(duration / 3600)}
                        onChange={(e) => handleDurationChange('h', parseInt(e.target.value) || 0)}
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-lg p-2 text-white text-sm focus:outline-none focus:border-orange-500 transition-colors"
                      />
                    </div>
                    <div className="flex-1">
                      <label className="text-[10px] text-zinc-500 mb-1 block">Minutes</label>
                      <input 
                        type="number" min="0" max="59"
                        value={Math.floor((duration % 3600) / 60)}
                        onChange={(e) => handleDurationChange('m', parseInt(e.target.value) || 0)}
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-lg p-2 text-white text-sm focus:outline-none focus:border-orange-500 transition-colors"
                      />
                    </div>
                    <div className="flex-1">
                      <label className="text-[10px] text-zinc-500 mb-1 block">Seconds</label>
                      <input 
                        type="number" min="0" max="59"
                        value={duration % 60}
                        onChange={(e) => handleDurationChange('s', parseInt(e.target.value) || 0)}
                        className="w-full bg-zinc-900 border border-zinc-800 rounded-lg p-2 text-white text-sm focus:outline-none focus:border-orange-500 transition-colors"
                      />
                    </div>
                  </div>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

      </div>

    </div>
  );
}
