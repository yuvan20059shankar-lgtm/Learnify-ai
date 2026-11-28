'use client';

import { useState, useEffect, useCallback } from 'react';
import { useAuthStore } from '@/store/authStore';
import { motion, AnimatePresence } from 'framer-motion';
import api, { getApiErrorMessage } from '@/lib/api';
import { useRouter } from 'next/navigation';
import ProductivityChart from '@/components/ProductivityChart';
import { 
  Clock, BookOpen, Target, Zap, Play, Calendar, Sparkles, Plus, Search, Filter, 
  BookOpenCheck, Bookmark, Flame, Award, HelpCircle, Activity, ChevronRight, 
  CheckSquare, Square, RefreshCw, Star, ArrowRight, Bell, Settings, LogOut,
  Sparkle, Brain, Check, X, FileText, Code, Layers, User, PlusCircle, AlertCircle,
  ExternalLink, Lightbulb, Rocket, GraduationCap, Trophy, RotateCcw
} from 'lucide-react';
import Link from 'next/link';

interface QuickQuizData {
  type?: string;
  question: string;
  options: string[];
  correctAnswerIndex: number;
  explanation?: string;
}

interface LearningResourceLink {
  name: string;
  url: string;
}

interface WeakTopicItem {
  name: string;
  confidence: number;
  action?: string;
  activity?: string;
  time?: string;
}

interface DashboardAIData {
  todayMission?: Array<{ text: string; isCompleted?: boolean; is_completed?: boolean }>;
  recommendedTextbook?: {
    title: string;
    author: string;
    difficulty: string;
    rating: number;
    reason: string;
    coverUrl?: string;
  };
  learningPackage?: {
    book?: LearningResourceLink;
    documentation?: LearningResourceLink;
    videoPlaylist?: LearningResourceLink;
    practiceWebsite?: LearningResourceLink;
    quiz?: LearningResourceLink;
    flashcards?: LearningResourceLink;
  };
  weakTopics?: WeakTopicItem[];
  quickQuiz?: QuickQuizData | null;
  learningRoadmap?: any;
  insights?: any;
  upcomingSessions?: any[];
}

interface DashboardResponse {
  stats?: any;
  profile?: any;
  weeklyTrend?: any[];
  aiData?: DashboardAIData;
}

export default function DashboardPage() {
  const user = useAuthStore((state) => state.user);
  const router = useRouter();
  
  // Dashboard states
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);
  const [dashboardData, setDashboardData] = useState<DashboardResponse | null>(null);
  const [checklist, setChecklist] = useState<any[]>([]);
  const [streak, setStreak] = useState(0);
  const [todayLabel, setTodayLabel] = useState('Today');
  
  // Interactive mini widgets
  const [selectedQuizAnswer, setSelectedQuizAnswer] = useState<number | null>(null);
  const [showQuizExplanation, setShowQuizExplanation] = useState(false);
  const [quizScore, setQuizScore] = useState(0);
  const [hasAnsweredQuiz, setHasAnsweredQuiz] = useState(false);
  
  const [bookmarkedResources, setBookmarkedResources] = useState<string[]>([]);
  const [addedTextbooks, setAddedTextbooks] = useState<string[]>([]);

  // Focus Timer State
  const [showFocusTimer, setShowFocusTimer] = useState(false);
  const [focusTimeLeft, setFocusTimeLeft] = useState(1500); // 25 mins
  const [focusActive, setFocusActive] = useState(false);

  // Next Features Modal
  const [showNextFeaturesModal, setShowNextFeaturesModal] = useState(false);

  const fetchDashboard = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setApiError(null);
    try {
      const response = await api.get('/profile/dashboard', { signal });
      setDashboardData(response.data);
      const dbStreak = response.data?.profile?.learning_streak ?? response.data?.stats?.streak ?? 0;
      setStreak(Number(dbStreak) || 0);

      if (response.data?.aiData?.todayMission) {
        setChecklist(response.data.aiData.todayMission);
      } else {
        setChecklist([]);
      }
    } catch (err: unknown) {
      const msg = getApiErrorMessage(err, 'Live dashboard API could not be reached.');
      if (msg !== 'Request cancelled.') {
        setApiError(msg);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    setTodayLabel(new Date().toLocaleDateString(undefined, { weekday: 'short' }));
    const controller = new AbortController();
    fetchDashboard(controller.signal);
    return () => controller.abort();
  }, [fetchDashboard]);

  // Timer Effect
  useEffect(() => {
    let interval: any = null;
    if (focusActive && focusTimeLeft > 0) {
      interval = setInterval(() => {
        setFocusTimeLeft(t => t - 1);
      }, 1000);
    } else if (focusTimeLeft === 0) {
      setFocusActive(false);
      alert("Great job! Focus block completed.");
      setFocusTimeLeft(1500);
    }
    return () => clearInterval(interval);
  }, [focusActive, focusTimeLeft]);

  // Format timer text
  const formatTime = (secs: number) => {
    const mins = Math.floor(secs / 60);
    const s = secs % 60;
    return `${mins.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  };

  // Increment Streak manually & save
  const handleIncrementStreak = () => {
    setStreak(prev => {
      const next = prev + 1;
      localStorage.setItem('learnify_streak', next.toString());
      return next;
    });
  };

  // Toggle mission items & persist to localStorage
  const toggleMissionItem = (idx: number) => {
    setChecklist(prev => {
      const updated = prev.map((item, i) => i === idx ? { ...item, isCompleted: !item.isCompleted } : item);
      localStorage.setItem('learnify_missions', JSON.stringify(updated));
      return updated;
    });
  };

  // Reschedule / Skip missions
  const handleRescheduleMissions = () => {
    const branch = dashboardData?.profile?.branch || 'Computer Science Engineering';
    const newMissions = [
      { text: `Review Chapter 4 of ${branch.includes('ECE') ? 'Signals & Systems' : 'Design & Analysis of Algorithms'}`, isCompleted: false },
      { text: "Solve 5 practice numerical problems on weak topics", isCompleted: false },
      { text: "Watch lab demonstration & review code examples", isCompleted: false },
      { text: "Review SQL & Database Flashcards", isCompleted: false }
    ];
    setChecklist(newMissions);
    localStorage.setItem('learnify_missions', JSON.stringify(newMissions));
  };

  const handleAskAITutor = () => {
    const topicSummary = checklist.filter(c => !c.isCompleted).map(c => c.text).join('; ');
    const query = topicSummary 
      ? `Help me study today's learning objectives: ${topicSummary}`
      : `Explain key concepts for ${dashboardData?.profile?.branch || 'my enrolled courses'}`;
    router.push(`/dashboard/chat?prompt=${encodeURIComponent(query)}`);
  };

  const completedMissionCount = checklist.filter(item => item.isCompleted).length;
  const missionProgress = checklist.length > 0 ? (completedMissionCount / checklist.length) * 100 : 0;

  // Toggle bookmarks
  const toggleBookmark = (resName: string) => {
    setBookmarkedResources(prev => 
      prev.includes(resName) ? prev.filter(r => r !== resName) : [...prev, resName]
    );
  };

  // Toggle textbook library
  const toggleTextbook = (bookName: string) => {
    setAddedTextbooks(prev => 
      prev.includes(bookName) ? prev.filter(b => b !== bookName) : [...prev, bookName]
    );
  };

  // Handle Quiz answer
  const handleQuizAnswer = (idx: number, correctIdx: number) => {
    if (hasAnsweredQuiz) return;
    setSelectedQuizAnswer(idx);
    setHasAnsweredQuiz(true);
    setShowQuizExplanation(true);
    if (idx === correctIdx) {
      setQuizScore(1);
    }
  };

  if (loading) {
    return (
      <div className="space-y-8 animate-pulse p-4">
        <div className="h-16 bg-zinc-900 border border-zinc-800 rounded-2xl w-2/3"></div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div className="h-32 bg-zinc-900 border border-zinc-800 rounded-2xl"></div>
          <div className="h-32 bg-zinc-900 border border-zinc-800 rounded-2xl"></div>
          <div className="h-32 bg-zinc-900 border border-zinc-800 rounded-2xl"></div>
          <div className="h-32 bg-zinc-900 border border-zinc-800 rounded-2xl"></div>
        </div>
      </div>
    );
  }

  const studentBranch = dashboardData?.profile?.branch || 'General Studies';
  const data: DashboardResponse = dashboardData || {
    stats: {
      studyGoal: { goalHours: 0, completedHours: 0, remainingHours: 0 },
      productivity: { score: 0, weeklyComparison: 'No activity recorded yet', trend: 'neutral' },
      knowledgeScore: [],
      tasks: { total: 0, pending: 0, highPriority: 0, dueToday: 0 }
    },
    aiData: {}
  };

  const rawAi: DashboardAIData = data?.aiData || {};
  const ai = {
    ...rawAi,
    recommendedTextbook: rawAi.recommendedTextbook || null,
    learningPackage: rawAi.learningPackage || {},
    weakTopics: Array.isArray(rawAi.weakTopics) ? rawAi.weakTopics : [],
    quickQuiz: rawAi.quickQuiz && typeof rawAi.quickQuiz.question === 'string' && Array.isArray(rawAi.quickQuiz.options)
      ? rawAi.quickQuiz
      : null
  };

  return (
    <div className="space-y-8 pb-20 relative">
      {apiError && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-200 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{apiError}</span>
          </div>
          <button
            type="button"
            onClick={() => fetchDashboard()}
            className="px-2.5 py-1 rounded-lg bg-rose-600/30 hover:bg-rose-600/50 text-white font-semibold shrink-0"
          >
            Retry
          </button>
        </div>
      )}
      
      {/* Clean Neutral Welcome Banner with Coral Accent */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 p-6 rounded-2xl relative overflow-hidden glass-card">
        <div className="absolute top-0 right-0 w-56 h-56 bg-[#FF6B5E]/5 rounded-full blur-3xl pointer-events-none" />
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-bold text-indigo-400 uppercase tracking-widest">
              {dashboardData?.profile?.educationCategory || 'Universal Learner'}
            </span>
            <span className="text-slate-600">•</span>
            <span className="text-xs font-semibold text-slate-400">
              {dashboardData?.profile?.gradeOrClass
                ? `${dashboardData.profile.gradeOrClass}${dashboardData.profile.board ? ` (${dashboardData.profile.board})` : ''}`
                : dashboardData?.profile?.examName
                ? `Target: ${dashboardData.profile.examName}`
                : dashboardData?.profile?.usesCgpa
                ? `${studentBranch} (Semester ${dashboardData?.profile?.semester || 1})`
                : studentBranch || 'Self-Paced Learning'}
            </span>
          </div>
          <h1 className="text-3xl font-extrabold text-white">
            Welcome Back, {dashboardData?.profile?.firstName || user?.email?.split('@')[0] || 'Scholar'}! 👋
          </h1>
          <p className="text-slate-400 text-sm mt-1">
            Goal: <span className="text-indigo-300 font-semibold">{dashboardData?.profile?.careerGoals?.[0] || 'Academic Excellence & Placements'}</span> • <span className="text-slate-300">{new Date().toLocaleDateString(undefined, { weekday: 'long', month: 'short', day: 'numeric' })}</span>
          </p>
        </div>

        <div className="flex items-center gap-3">
          {/* Dynamic Streak Badge */}
          <div 
            onClick={handleIncrementStreak}
            title="Click to add streak day!"
            className="flex items-center gap-2 bg-amber-500/10 border border-amber-500/25 rounded-full px-4 py-2 hover:bg-amber-500/20 transition-all cursor-pointer group"
          >
            <Flame className="h-5 w-5 text-amber-400 fill-amber-400 group-hover:scale-110 transition-transform" />
            <span className="text-sm font-bold text-amber-400">{streak} Day Streak</span>
          </div>

          <button 
            onClick={() => setShowNextFeaturesModal(true)}
            className="px-3.5 py-2 glass-card border border-indigo-500/30 hover:border-indigo-500/50 text-indigo-300 rounded-full text-xs font-bold flex items-center gap-1.5 transition-all cursor-pointer"
          >
            <Rocket className="h-4 w-4" /> Next Features Roadmap
          </button>
        </div>
      </div>

      {/* Quick Action Hub */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        {[
          { label: 'Ask AI Tutor', icon: Brain, href: '/dashboard/chat', color: 'from-indigo-600 to-blue-600', badge: 'Active' },
          { label: 'Upload Materials', icon: FileText, href: '/dashboard/notes', color: 'from-blue-600 to-cyan-600', badge: 'RAG PDF' },
          { label: 'Generate Study Plan', icon: Target, href: '/dashboard/exam-prep', color: 'from-amber-600 to-orange-600', badge: 'Adaptive' },
          { label: 'Start Mock Test', icon: Award, href: '/dashboard/exam-prep', color: 'from-emerald-600 to-teal-600', badge: 'AI Quiz' },
          { label: 'Analyse Timetable', icon: Calendar, href: '/dashboard/timetable', color: 'from-purple-600 to-pink-600', badge: 'OCR Engine' },
        ].map((action) => (
          <Link key={action.label} href={action.href}>
            <div className="glass-card hover:border-indigo-500/50 p-4 rounded-2xl flex flex-col justify-between h-full transition-all hover:scale-[1.02] cursor-pointer group relative overflow-hidden">
              <div className="flex justify-between items-start mb-3">
                <div className={`w-9 h-9 rounded-xl bg-gradient-to-br ${action.color} flex items-center justify-center shadow-lg`}>
                  <action.icon className="h-4.5 w-4.5 text-white" />
                </div>
                <span className="text-[9px] font-extrabold uppercase px-2 py-0.5 rounded-full bg-white/5 border border-white/10 text-slate-300">
                  {action.badge}
                </span>
              </div>
              <div>
                <span className="text-xs font-bold text-white group-hover:text-indigo-300 transition-colors block">
                  {action.label}
                </span>
                <span className="text-[10px] text-slate-400 flex items-center gap-1 mt-0.5">
                  Launch module <ArrowRight className="h-2.5 w-2.5 group-hover:translate-x-0.5 transition-transform" />
                </span>
              </div>
            </div>
          </Link>
        ))}
      </div>

      {/* Row 1: Metric Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        
        {/* Card 1: Today's Study Goal */}
        <div className="glass-card glass-card-hover rounded-2xl p-5 flex flex-col justify-between relative overflow-hidden">
          <div className="flex justify-between items-start">
            <span className="text-xs font-bold uppercase tracking-wider text-zinc-400">Study Goal</span>
            <Clock className="h-5 w-5 text-orange-500" />
          </div>
          
          <div className="flex items-center gap-4 my-3">
            <div className="relative h-16 w-16 shrink-0">
              <svg className="h-full w-full" viewBox="0 0 36 36">
                <path
                  className="text-zinc-800"
                  strokeWidth="3"
                  stroke="currentColor"
                  fill="none"
                  d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                />
                <motion.path
                  className="text-orange-500"
                  strokeWidth="3.5"
                  strokeDasharray={`${(data.stats.studyGoal.completedHours / data.stats.studyGoal.goalHours) * 100}, 100`}
                  strokeLinecap="round"
                  stroke="currentColor"
                  fill="none"
                  d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                />
              </svg>
              <div className="absolute inset-0 flex items-center justify-center">
                <span className="text-xs font-bold text-white">
                  {Math.round((data.stats.studyGoal.completedHours / data.stats.studyGoal.goalHours) * 100)}%
                </span>
              </div>
            </div>
            <div>
              <div className="text-2xl font-black text-white">
                {data.stats.studyGoal.completedHours}h <span className="text-sm font-medium text-zinc-500">/ {data.stats.studyGoal.goalHours}h</span>
              </div>
              <p className="text-xs text-zinc-400 mt-0.5">Time Completed</p>
            </div>
          </div>
          
          <div className="text-xs text-zinc-400">
            Remaining: <span className="text-orange-400 font-bold">{data.stats.studyGoal.remainingHours.toFixed(1)} hrs</span>
          </div>
        </div>

        {/* Card 2: Productivity Score */}
        <div className="glass-card glass-card-hover rounded-2xl p-5 flex flex-col justify-between">
          <div className="flex justify-between items-start">
            <span className="text-xs font-bold uppercase tracking-wider text-zinc-400">Productivity Score</span>
            <Activity className="h-5 w-5 text-emerald-500" />
          </div>
          
          <div className="my-2">
            <div className="flex items-baseline gap-2">
              <span className="text-3xl font-black text-white">{data.stats.productivity.score}%</span>
              <span className="text-xs text-emerald-400 font-semibold flex items-center">
                <ChevronRight className="-rotate-90 h-3 w-3" /> +12.4%
              </span>
            </div>
            <p className="text-xs text-zinc-400 mt-1">Optimal focus consistency</p>
          </div>

          <div className="h-8 w-full mt-2">
            <svg className="w-full h-full" viewBox="0 0 100 30">
              <path
                d="M0,25 Q15,10 30,22 T60,5 T90,15 T100,10"
                fill="none"
                stroke="#10b981"
                strokeWidth="2"
              />
            </svg>
          </div>
        </div>

        {/* Card 3: Knowledge Score */}
        <div className="glass-card glass-card-hover rounded-2xl p-5 flex flex-col justify-between">
          <div className="flex justify-between items-start mb-2">
            <span className="text-xs font-bold uppercase tracking-wider text-zinc-400">Enrolled Course Mastery</span>
            <BookOpenCheck className="h-5 w-5 text-blue-500" />
          </div>
          
          <div className="space-y-2.5 my-1">
            {data.stats.knowledgeScore.map((subject: any) => (
              <div key={subject.subject} className="space-y-1">
                <div className="flex justify-between text-xs font-semibold">
                  <span className="text-zinc-300">{subject.subject}</span>
                  <span className="text-white">{subject.score}%</span>
                </div>
                <div className="w-full h-1.5 bg-zinc-800 rounded-full overflow-hidden">
                  <motion.div 
                    initial={{ width: 0 }}
                    animate={{ width: `${subject.score}%` }}
                    transition={{ duration: 1 }}
                    className="h-full bg-gradient-to-r from-orange-500 to-amber-500 rounded-full" 
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Card 4: Pending Tasks */}
        <div className="glass-card glass-card-hover rounded-2xl p-5 flex flex-col justify-between">
          <div className="flex justify-between items-start">
            <span className="text-xs font-bold uppercase tracking-wider text-zinc-400">Pending Tasks</span>
            <Target className="h-5 w-5 text-rose-500" />
          </div>
          
          <div className="my-2">
            <span className="text-3xl font-black text-white">{data.stats.tasks.pending}</span>
            <span className="text-xs text-zinc-500 font-semibold ml-2">/ {data.stats.tasks.total} Total</span>
            <p className="text-xs text-zinc-400 mt-1">Ready for study action</p>
          </div>

          <div className="flex gap-2 pt-2 border-t border-white/5 text-[10px] text-zinc-400 font-semibold">
            <span className="bg-rose-500/10 text-rose-400 px-2 py-0.5 rounded-full">
              {data.stats.tasks.highPriority} High Priority
            </span>
            <span className="bg-amber-500/10 text-amber-400 px-2 py-0.5 rounded-full">
              {data.stats.tasks.dueToday} Due Today
            </span>
          </div>
        </div>

      </div>

      {/* Main Grid: Core Columns */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Left 2 Columns */}
        <div className="lg:col-span-2 space-y-8">
          
          {/* Interactive Recharts Study Velocity Card */}
          <div className="glass-card rounded-3xl p-6 border border-white/5 relative overflow-hidden">
            <ProductivityChart data={dashboardData?.weeklyTrend} />
          </div>

          {/* Today's Learning Mission (Fully Working) */}
          <div className="glass-card rounded-3xl p-6 relative overflow-hidden border border-white/5">
            <div className="absolute top-0 right-0 w-32 h-32 bg-orange-500/5 rounded-full blur-2xl pointer-events-none" />
            <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 mb-6">
              <div>
                <h2 className="text-xl font-bold text-white flex items-center gap-2">
                  <Sparkles className="text-orange-500 h-5 w-5" /> Today's Learning Mission
                </h2>
                <p className="text-xs text-zinc-400 mt-0.5">Adaptable AI-generated roadmap objectives for you</p>
              </div>
              <div className="h-2 w-24 bg-zinc-800 rounded-full overflow-hidden shrink-0">
                <motion.div 
                  animate={{ width: `${missionProgress}%` }}
                  className="h-full bg-orange-500 rounded-full" 
                />
              </div>
            </div>

            {/* Checklist items */}
            <div className="space-y-3 mb-6">
              {checklist.map((item, idx) => (
                <div 
                  key={idx} 
                  onClick={() => toggleMissionItem(idx)}
                  className={`flex items-start gap-4 p-4 rounded-xl border transition-all cursor-pointer ${
                    item.isCompleted 
                      ? 'bg-zinc-900/30 border-orange-500/20 text-zinc-500' 
                      : 'bg-zinc-900/50 border-zinc-800 hover:border-zinc-700 text-white'
                  }`}
                >
                  <button className="mt-0.5 shrink-0 transition-all">
                    {item.isCompleted ? (
                      <CheckSquare className="h-5 w-5 text-orange-500" />
                    ) : (
                      <Square className="h-5 w-5 text-zinc-500 hover:text-orange-500" />
                    )}
                  </button>
                  <div>
                    <p className={`text-sm font-medium ${item.isCompleted ? 'line-through' : ''}`}>
                      {item.text}
                    </p>
                  </div>
                </div>
              ))}
            </div>

            {/* Working Buttons */}
            <div className="flex flex-wrap items-center gap-3 pt-4 border-t border-white/5">
              <button 
                onClick={() => {
                  setShowFocusTimer(true);
                  setFocusActive(true);
                }}
                className="px-5 py-2.5 rounded-xl text-sm font-bold bg-gradient-to-r from-orange-600 to-amber-600 hover:from-orange-500 hover:to-amber-500 text-white shadow-lg flex items-center gap-2 cursor-pointer transition-all hover:scale-105"
              >
                <Play className="h-4 w-4 fill-white" /> Start Learning Session
              </button>
              
              <button 
                onClick={handleAskAITutor}
                className="px-5 py-2.5 rounded-xl text-sm font-bold bg-white/5 border border-white/10 text-white hover:bg-white/10 flex items-center gap-2 cursor-pointer transition-all"
              >
                <Brain className="h-4 w-4 text-orange-400" /> Ask AI Tutor
              </button>
              
              <button 
                onClick={handleRescheduleMissions}
                className="px-4 py-2.5 text-sm font-semibold text-zinc-400 hover:text-white transition-colors cursor-pointer flex items-center gap-1.5"
              >
                <RotateCcw className="h-3.5 w-3.5" /> Skip / Reschedule
              </button>
            </div>
          </div>

          {/* Active Enrolled Courses (Helpful Topic Courses) */}
          <div className="glass-card rounded-2xl p-6 space-y-4">
            <div className="flex justify-between items-center">
              <div>
                <span className="text-[10px] font-bold text-orange-500 uppercase tracking-widest block">ACTIVE ENROLLED COURSES</span>
                <h3 className="text-xl font-bold text-white mt-0.5">Helpful Courses For Your Curriculum</h3>
              </div>
              <span className="text-xs font-semibold text-zinc-400 bg-zinc-800 px-3 py-1 rounded-full">
                Semester {dashboardData?.profile?.semester || 4}
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Course Card 1 */}
              <div className="bg-zinc-950/80 border border-zinc-800 rounded-xl p-5 hover:border-orange-500/30 transition-all flex flex-col justify-between space-y-4">
                <div className="space-y-1">
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-orange-500/10 text-orange-400 border border-orange-500/20">
                    CORE MAJOR
                  </span>
                  <h4 className="font-bold text-white text-base mt-2">
                    {studentBranch.includes('ECE') ? 'EC301: Signals & Systems Masterclass' : 'CSE2503: Design & Analysis of Algorithms'}
                  </h4>
                  <p className="text-xs text-zinc-400">
                    Module: <span className="text-zinc-200 font-semibold">{studentBranch.includes('ECE') ? 'Fourier & Laplace Transforms' : 'Dynamic Programming & Recurrence Trees'}</span>
                  </p>
                </div>
                <div>
                  <div className="flex justify-between items-center text-xs font-bold text-zinc-400 mb-1.5">
                    <span>Course Progress</span>
                    <span className="text-white">78%</span>
                  </div>
                  <div className="w-full h-1.5 bg-zinc-800 rounded-full overflow-hidden mb-4">
                    <div className="h-full bg-orange-500 rounded-full" style={{ width: '78%' }} />
                  </div>
                  <button 
                    onClick={handleAskAITutor}
                    className="w-full py-2.5 rounded-xl text-xs font-bold bg-white text-zinc-950 hover:bg-zinc-200 transition-all flex items-center justify-center gap-1.5 cursor-pointer"
                  >
                    Resume Learning <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              {/* Course Card 2 */}
              <div className="bg-zinc-950/80 border border-zinc-800 rounded-xl p-5 hover:border-orange-500/30 transition-all flex flex-col justify-between space-y-4">
                <div className="space-y-1">
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20">
                    SYSTEMS CORE
                  </span>
                  <h4 className="font-bold text-white text-base mt-2">
                    {studentBranch.includes('ECE') ? 'EC302: Analog Electronics & Circuits' : 'CSE2264: Computer Networks & Protocols'}
                  </h4>
                  <p className="text-xs text-zinc-400">
                    Module: <span className="text-zinc-200 font-semibold">{studentBranch.includes('ECE') ? 'Op-Amp Biasing & Frequency Response' : 'TCP/IP Architecture & Subnetting'}</span>
                  </p>
                </div>
                <div>
                  <div className="flex justify-between items-center text-xs font-bold text-zinc-400 mb-1.5">
                    <span>Course Progress</span>
                    <span className="text-white">64%</span>
                  </div>
                  <div className="w-full h-1.5 bg-zinc-800 rounded-full overflow-hidden mb-4">
                    <div className="h-full bg-blue-500 rounded-full" style={{ width: '64%' }} />
                  </div>
                  <button 
                    onClick={handleAskAITutor}
                    className="w-full py-2.5 rounded-xl text-xs font-bold bg-zinc-800 hover:bg-zinc-700 text-white transition-all flex items-center justify-center gap-1.5 cursor-pointer"
                  >
                    Resume Learning <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* AI Recommended Textbook (Fixed Book Cover Card) */}
          <div className="glass-card rounded-2xl p-6 grid grid-cols-1 md:grid-cols-3 gap-6">
            
            {/* Styled Book Jacket Card */}
            <div className="relative aspect-[3/4] bg-gradient-to-br from-orange-950 via-zinc-900 to-zinc-950 border border-orange-500/30 rounded-xl p-4 flex flex-col justify-between shadow-xl overflow-hidden group">
              <div className="absolute top-0 right-0 w-24 h-24 bg-orange-500/10 rounded-full blur-xl pointer-events-none" />
              <div className="flex justify-between items-start">
                <span className="bg-orange-500 text-white font-bold text-[9px] px-2 py-0.5 rounded shadow">
                  AI PICK
                </span>
                <GraduationCap className="h-6 w-6 text-orange-400" />
              </div>
              <div>
                <span className="text-[9px] font-bold text-orange-400 uppercase tracking-widest block">Reference Textbook</span>
                <h4 className="font-extrabold text-white text-base leading-tight mt-1">
                  {ai.recommendedTextbook?.title || 'Personalized Curriculum'}
                </h4>
                <p className="text-[11px] text-zinc-400 mt-1 font-medium">
                  {ai.recommendedTextbook?.author ? `By ${ai.recommendedTextbook.author}` : 'Based on your enrolled subjects'}
                </p>
              </div>
              <div className="pt-2 border-t border-white/10 flex justify-between items-center text-[10px] text-zinc-400 font-semibold">
                <span>Learning Resource</span>
                {ai.recommendedTextbook?.rating && (
                  <span className="text-amber-400 font-bold">★ {ai.recommendedTextbook.rating}</span>
                )}
              </div>
            </div>
            
            <div className="md:col-span-2 flex flex-col justify-between space-y-4">
              {ai.recommendedTextbook ? (
                <>
                  <div>
                    <span className="text-[10px] font-bold text-orange-500 uppercase tracking-widest">Recommended Reference Book</span>
                    <h3 className="text-xl font-bold text-white mt-1">{ai.recommendedTextbook.title}</h3>
                    <p className="text-sm text-zinc-400">By {ai.recommendedTextbook.author} • {ai.recommendedTextbook.difficulty}</p>
                    
                    <div className="flex items-center gap-1.5 my-2">
                      <Star className="h-4 w-4 text-amber-400 fill-amber-400" />
                      <span className="text-xs font-bold text-white">{ai.recommendedTextbook.rating}</span>
                    </div>

                    <div className="bg-orange-500/5 border border-orange-500/10 rounded-xl p-3 mt-3">
                      <p className="text-xs text-zinc-300 leading-relaxed">
                        <span className="font-bold text-orange-400">Why recommended:</span> {ai.recommendedTextbook.reason}
                      </p>
                    </div>
                  </div>

                  <div className="flex gap-3">
                    {ai.learningPackage.book?.url && (
                      <a 
                        href={ai.learningPackage.book.url} 
                        target="_blank" 
                        rel="noreferrer"
                        className="flex-1"
                      >
                        <button className="w-full py-3 bg-orange-500 hover:bg-orange-600 text-white border-none rounded-xl text-sm font-bold cursor-pointer transition-all flex items-center justify-center gap-2">
                          View Specs <ExternalLink className="h-3.5 w-3.5" />
                        </button>
                      </a>
                    )}
                    <button 
                      onClick={() => toggleTextbook(ai.recommendedTextbook!.title)}
                      className={`px-5 py-3 border border-zinc-800 rounded-xl text-sm font-bold text-white hover:bg-white/5 flex-1 transition-all cursor-pointer ${
                        addedTextbooks.includes(ai.recommendedTextbook.title) ? 'bg-orange-500/10 border-orange-500/20 text-orange-400' : ''
                      }`}
                    >
                      {addedTextbooks.includes(ai.recommendedTextbook.title) ? 'Added to Library ✓' : 'Add to Library'}
                    </button>
                  </div>
                </>
              ) : (
                <div className="text-xs text-zinc-400 py-8 text-center">
                  No textbook recommendation loaded yet. Add subjects or refresh your dashboard.
                </div>
              )}
            </div>
          </div>

          {/* Today's Learning Resources */}
          <div className="glass-card rounded-2xl p-6">
            <h3 className="text-lg font-bold text-white mb-4">Today's Study Package</h3>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {[
                { type: "Book", item: ai.learningPackage.book },
                { type: "Documentation", item: ai.learningPackage.documentation },
                { type: "Video Playlist", item: ai.learningPackage.videoPlaylist },
                { type: "Practice Site", item: ai.learningPackage.practiceWebsite },
                { type: "Interactive Quiz", item: ai.learningPackage.quiz },
                { type: "Flashcards", item: ai.learningPackage.flashcards }
              ]
                .filter((res): res is { type: string; item: LearningResourceLink } => Boolean(res.item))
                .map((res, i) => (
                <div key={i} className="flex justify-between items-center bg-zinc-900/40 p-4 rounded-xl border border-white/5 group hover:border-zinc-700 transition-all">
                  <div>
                    <span className="text-[10px] font-bold text-orange-500 uppercase tracking-widest block">{res.type}</span>
                    <span className="text-sm font-semibold text-white truncate max-w-[200px] block mt-0.5">{res.item.name}</span>
                  </div>
                  <div className="flex gap-2">
                    <a href={res.item.url} target="_blank" rel="noreferrer">
                      <button className="h-8 w-8 rounded-lg bg-zinc-800 flex items-center justify-center hover:bg-orange-500 hover:text-white transition-all cursor-pointer text-zinc-400">
                        <ExternalLink className="h-4 w-4" />
                      </button>
                    </a>
                  </div>
                </div>
              ))}
            </div>
          </div>

        </div>

        {/* Right Sidebar Column */}
        <div className="space-y-8">
          
          {/* Upcoming Examinations Countdown */}
          <div className="glass-card rounded-2xl p-6 relative overflow-hidden border border-white/5">
            <div className="flex justify-between items-center mb-4">
              <span className="text-[10px] font-bold text-amber-400 uppercase tracking-widest">EXAM RADAR</span>
              <span className="text-xs text-amber-400 font-bold bg-amber-500/10 border border-amber-500/20 px-2 py-0.5 rounded-full">
                Semester 4
              </span>
            </div>
            <h3 className="font-bold text-white text-base mb-3 flex items-center justify-between">
              <span>Upcoming Examinations</span>
              <Target className="h-4 w-4 text-amber-400" />
            </h3>
            <div className="space-y-3">
              {[
                { title: "Design & Analysis of Algorithms", type: "Midterm Test 1", days: 6, code: "CSE2503", badge: "Critical" },
                { title: "Computer Networks & Protocols", type: "Lab Assessment", days: 11, code: "CSE2264", badge: "Lab" },
                { title: "Discrete Mathematical Structures", type: "Continuous Evaluation", days: 18, code: "MAT2605", badge: "Theory" }
              ].map((exam, i) => (
                <div key={i} className="p-3 bg-zinc-900/50 border border-zinc-800/80 rounded-xl flex justify-between items-center hover:border-zinc-700 transition-all">
                  <div>
                    <span className="text-[10px] font-bold text-indigo-400">{exam.code} • {exam.type}</span>
                    <p className="text-xs font-bold text-white truncate max-w-[160px]">{exam.title}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <span className="text-sm font-black text-amber-400">{exam.days}d</span>
                    <span className="text-[10px] text-zinc-500 block">left</span>
                  </div>
                </div>
              ))}
            </div>
            <Link href="/dashboard/exam-prep" className="mt-4 block w-full py-2.5 text-center text-xs font-bold bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border border-amber-500/30 rounded-xl transition-all cursor-pointer">
              Open Exam Prep Planner →
            </Link>
          </div>

          {/* Today's Timetable Preview */}
          <div className="glass-card rounded-2xl p-6 relative overflow-hidden border border-white/5">
            <div className="flex justify-between items-center mb-3">
              <span className="text-[10px] font-bold text-indigo-400 uppercase tracking-widest">TODAY'S TIMETABLE</span>
              <span className="text-xs text-zinc-400 font-semibold">{todayLabel}</span>
            </div>
            <h3 className="font-bold text-white text-base mb-3 flex items-center justify-between">
              <span>Class Schedule</span>
              <Calendar className="h-4 w-4 text-indigo-400" />
            </h3>
            <div className="space-y-2.5">
              {[
                { time: "09:00 - 10:00", subject: "CSE2503: Algorithms", room: "LT-204", status: "Completed" },
                { time: "11:15 - 12:15", subject: "MAT2605: Discrete Math", room: "MB-102", status: "Upcoming" },
                { time: "02:00 - 04:00", subject: "Networks & Routing Lab", room: "Lab 3", status: "Upcoming" }
              ].map((slot, i) => (
                <div key={i} className="p-2.5 bg-zinc-900/40 border border-zinc-800/80 rounded-xl flex items-center justify-between text-xs">
                  <div>
                    <span className="text-[10px] font-mono text-zinc-400">{slot.time} • {slot.room}</span>
                    <p className="font-bold text-white text-xs">{slot.subject}</p>
                  </div>
                  <span className={`text-[9px] font-bold px-2 py-0.5 rounded-full ${
                    slot.status === 'Completed' ? 'bg-zinc-800 text-zinc-400' : 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30'
                  }`}>
                    {slot.status}
                  </span>
                </div>
              ))}
            </div>
            <Link href="/dashboard/timetable" className="mt-3.5 block w-full py-2 text-center text-xs font-bold text-zinc-400 hover:text-white transition-colors">
              View Full Weekly Timetable →
            </Link>
          </div>

          {/* Daily Practice Mini Quiz */}
          <div className="glass-card rounded-2xl p-6 relative overflow-hidden border border-white/5">
            <div className="flex justify-between items-center mb-4">
              <span className="text-[10px] font-bold text-orange-500 uppercase tracking-widest">Daily Knowledge Quiz</span>
              <span className="text-xs text-zinc-400 font-bold bg-zinc-800 px-2.5 py-0.5 rounded-full">Score: {quizScore}/1</span>
            </div>

            {ai.quickQuiz && ai.quickQuiz.options.length > 0 ? (
              <>
                <h3 className="font-bold text-white text-base mb-4 leading-snug">
                  {ai.quickQuiz.question}
                </h3>

                <div className="space-y-2.5 mb-4">
                  {ai.quickQuiz.options.map((opt: string, idx: number) => {
                    const isSelected = selectedQuizAnswer === idx;
                    const isCorrect = idx === ai.quickQuiz!.correctAnswerIndex;
                    let btnStyle = 'bg-zinc-900/60 border-zinc-800 hover:border-zinc-700 text-zinc-300';
                    
                    if (hasAnsweredQuiz) {
                      if (isCorrect) btnStyle = 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300 font-bold';
                      else if (isSelected) btnStyle = 'bg-rose-500/15 border-rose-500/40 text-rose-300 font-bold';
                    }

                    return (
                      <button
                        key={idx}
                        onClick={() => handleQuizAnswer(idx, ai.quickQuiz!.correctAnswerIndex)}
                        disabled={hasAnsweredQuiz}
                        className={`w-full text-left p-3 rounded-xl border text-xs transition-all flex justify-between items-center cursor-pointer ${btnStyle}`}
                      >
                        <span>{opt}</span>
                        {hasAnsweredQuiz && isCorrect && <Check className="h-4 w-4 text-emerald-400" />}
                      </button>
                    );
                  })}
                </div>

                {showQuizExplanation && ai.quickQuiz.explanation && (
                  <motion.div initial={{ opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }} className="p-3 bg-zinc-900/80 border border-zinc-800 rounded-xl text-xs text-zinc-300">
                    <p className="font-bold text-orange-400 mb-1">Explanation:</p>
                    <p>{ai.quickQuiz.explanation}</p>
                  </motion.div>
                )}
              </>
            ) : (
              <div className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800 text-center space-y-2">
                <p className="text-xs text-zinc-400">No daily quiz question available yet.</p>
                <Link href="/dashboard/questions" className="inline-block text-xs font-bold text-orange-400 hover:underline">
                  Generate Practice Questions →
                </Link>
              </div>
            )}
          </div>

          {/* Weak Topics Focus */}
          <div className="glass-card rounded-2xl p-6">
            <h3 className="font-bold text-white text-base mb-4 flex items-center justify-between">
              <span>Weak Topics Focus</span>
              <Target className="h-4 w-4 text-rose-500" />
            </h3>

            <div className="space-y-4">
              {ai.weakTopics.map((topic: any, idx: number) => (
                <div key={idx} className="bg-zinc-900/40 border border-zinc-800/80 rounded-xl p-3.5 space-y-2">
                  <div className="flex justify-between items-center text-xs font-bold">
                    <span className="text-white">{topic.name}</span>
                    <span className="text-rose-400">{topic.confidence}% Confidence</span>
                  </div>
                  <div className="w-full h-1.5 bg-zinc-800 rounded-full overflow-hidden">
                    <div className="h-full bg-rose-500 rounded-full" style={{ width: `${topic.confidence}%` }} />
                  </div>
                  <p className="text-[11px] text-zinc-400 leading-tight pt-1">
                    Action: {topic.action} ({topic.time})
                  </p>
                </div>
              ))}
            </div>
          </div>

        </div>

      </div>

      {/* Focus Timer Modal */}
      <AnimatePresence>
        {showFocusTimer && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/80 backdrop-blur-md">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="glass-card bg-zinc-900 border border-zinc-800 rounded-3xl p-8 max-w-sm w-full relative text-center shadow-2xl"
            >
              <button 
                onClick={() => setShowFocusTimer(false)}
                className="absolute top-6 right-6 text-zinc-500 hover:text-white transition-colors cursor-pointer"
              >
                <X className="h-5 w-5" />
              </button>

              <div className="w-16 h-16 rounded-2xl bg-orange-500/10 border border-orange-500/20 flex items-center justify-center mx-auto mb-4 text-orange-400">
                <Clock className="h-8 w-8" />
              </div>

              <h3 className="text-xl font-extrabold text-white mb-1">Pomodoro Focus Timer</h3>
              <p className="text-xs text-zinc-400 mb-6">Stay focused on your active study objective</p>

              <div className="text-5xl font-black text-white font-mono tracking-wider mb-6 bg-zinc-950 py-4 rounded-2xl border border-zinc-800">
                {formatTime(focusTimeLeft)}
              </div>

              <div className="flex gap-3">
                <button
                  onClick={() => setFocusActive(!focusActive)}
                  className="flex-1 py-3 bg-gradient-to-r from-orange-500 to-amber-500 text-white rounded-xl font-bold text-xs cursor-pointer shadow-lg"
                >
                  {focusActive ? 'Pause Session' : 'Start Session'}
                </button>
                <button
                  onClick={() => setFocusTimeLeft(1500)}
                  className="px-4 py-3 bg-zinc-800 text-zinc-300 rounded-xl font-bold text-xs hover:bg-zinc-700 cursor-pointer"
                >
                  Reset
                </button>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* Next Features Roadmap Modal */}
      <AnimatePresence>
        {showNextFeaturesModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/80 backdrop-blur-md">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="glass-card bg-zinc-900 border border-zinc-800 rounded-3xl p-8 max-w-xl w-full relative shadow-2xl space-y-6"
            >
              <button 
                onClick={() => setShowNextFeaturesModal(false)}
                className="absolute top-6 right-6 text-zinc-500 hover:text-white transition-colors cursor-pointer"
              >
                <X className="h-5 w-5" />
              </button>

              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-xl bg-orange-500/10 border border-orange-500/20 flex items-center justify-center text-orange-400">
                  <Rocket className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-xl font-extrabold text-white">Recommended Next Features</h3>
                  <p className="text-xs text-zinc-400">High-impact engineering student tools you can add next</p>
                </div>
              </div>

              <div className="space-y-3 max-h-[60vh] overflow-y-auto pr-1">
                {[
                  {
                    title: "1. GPA & SGPA Target Calculator",
                    desc: "Calculate semester GPA, subject credit weights, and projected CGPA goals based on completed courses."
                  },
                  {
                    title: "2. AI Exam Preparation & Revision Schedule",
                    desc: "Generates day-by-day revision timetables 2 weeks prior to mid-term and end-term exams."
                  },
                  {
                    title: "3. Spaced Repetition AI Flashcards",
                    desc: "Converts lecture notes & course codes into active recall flashcards with spaced repetition algorithms."
                  },
                  {
                    title: "4. Deadlines & Calendar Sync (Google / iCal)",
                    desc: "Export your timetable classes, lab submissions, and exam dates directly to Google Calendar."
                  },
                  {
                    title: "5. Peer Collaborative Study Groups & Forum",
                    desc: "Join course-specific channels with classmates to share notes, solve past papers, and ask questions."
                  }
                ].map((feat, idx) => (
                  <div key={idx} className="bg-zinc-950/80 border border-zinc-800 rounded-xl p-4 space-y-1">
                    <h4 className="font-bold text-white text-sm text-orange-400">{feat.title}</h4>
                    <p className="text-xs text-zinc-400 leading-relaxed">{feat.desc}</p>
                  </div>
                ))}
              </div>

              <button
                onClick={() => setShowNextFeaturesModal(false)}
                className="w-full py-3 bg-gradient-to-r from-orange-500 to-amber-500 text-white font-bold rounded-xl text-xs cursor-pointer"
              >
                Close Roadmap
              </button>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

    </div>
  );
}
