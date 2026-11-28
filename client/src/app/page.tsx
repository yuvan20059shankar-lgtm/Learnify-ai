'use client';

import Link from 'next/link';
import { motion } from 'framer-motion';
import { Brain, Sparkles, Target, ArrowRight, Shield, LogIn, GraduationCap, BookOpen } from 'lucide-react';
import { useAuthStore } from '@/store/authStore';

export default function Home() {
  const { openAuthModal, isAuthenticated, user } = useAuthStore();

  return (
    <div className="min-h-screen bg-[var(--background)] text-[var(--foreground)] flex flex-col relative overflow-hidden font-sans transition-colors duration-200">
      {/* Subtle Coral Ambient Glow */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        <div
          className="aurora-blob absolute -top-36 left-1/3 w-[36rem] h-[36rem] rounded-full blur-[140px]"
          style={{ background: 'radial-gradient(circle, rgba(255,107,94,0.14) 0%, transparent 70%)' }}
        />
      </div>

      {/* Header */}
      <header className="max-w-6xl mx-auto w-full px-6 py-6 flex justify-between items-center relative z-10 border-b border-[var(--border)]">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#FF6B5E] flex items-center justify-center shadow-sm">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <span className="text-xl font-extrabold tracking-tight text-[var(--foreground)]">
            Learnify<span className="text-[#FF6B5E]">.ai</span>{' '}
            <span className="text-xs font-bold text-[#FF6B5E] border border-[var(--border)] px-2 py-0.5 rounded-full">2.0</span>
          </span>
        </div>
        <div className="flex items-center gap-3">
          {isAuthenticated ? (
            <div className="flex items-center gap-3">
              <span className="text-xs text-[var(--muted)] hidden sm:inline">
                Signed in as <span className="text-[#FF6B5E] font-semibold">{user?.first_name || user?.email?.split('@')[0]}</span>
              </span>
              <Link
                href="/dashboard"
                className="bg-[#FF6B5E] hover:bg-[#E9544F] text-white px-4 py-2 rounded-xl text-xs font-bold transition-colors shadow-sm"
              >
                Dashboard →
              </Link>
            </div>
          ) : (
            <>
              <button
                onClick={openAuthModal}
                className="px-4 py-2 text-xs font-semibold text-[var(--foreground)] bg-[var(--surface)] hover:bg-[var(--surface-elevated)] border border-[var(--border)] rounded-xl transition-colors cursor-pointer flex items-center gap-1.5"
              >
                <LogIn className="h-3.5 w-3.5 text-[#FF6B5E]" /> Sign In / Register
              </button>
              <Link
                href="/dashboard"
                className="bg-[#FF6B5E] hover:bg-[#E9544F] text-white px-4 py-2 rounded-xl text-xs font-bold transition-colors shadow-sm"
              >
                Open Workspace
              </Link>
            </>
          )}
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1 flex flex-col items-center justify-center text-center px-6 relative z-10 max-w-5xl mx-auto my-8">
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="space-y-6"
        >
          <div className="inline-flex items-center gap-2 px-4 py-1.5 bg-[var(--surface)] border border-[var(--border)] rounded-full text-xs text-[#FF6B5E] font-semibold shadow-sm">
            <Sparkles className="h-3.5 w-3.5 text-[#FF6B5E]" /> Universal AI Tutor &amp; Personalized Learning Engine
          </div>

          <h1 className="text-4xl sm:text-6xl md:text-7xl font-black tracking-tight leading-[1.06] text-[var(--foreground)]">
            Learn Deeper, Faster <br className="hidden md:block" />{' '}
            <span className="text-[#FF6B5E]">Across Every Subject.</span>
          </h1>

          <p className="text-base sm:text-lg md:text-xl text-[var(--muted)] max-w-2xl mx-auto leading-relaxed">
            Built for school students, competitive exam aspirants, university learners, and self-learners — combining 24/7 multimodal AI tutoring, RAG study notes, adaptive quizzes, and smart study planning.
          </p>

          <div className="flex flex-wrap justify-center gap-4 pt-4">
            <Link
              href="/dashboard"
              className="group bg-[#FF6B5E] hover:bg-[#E9544F] text-white px-7 py-3.5 rounded-xl font-bold text-sm transition-colors flex items-center gap-2 shadow-sm cursor-pointer"
            >
              Launch Student Dashboard
              <ArrowRight className="h-4 w-4 group-hover:translate-x-1 transition-transform" />
            </Link>
            <button
              onClick={openAuthModal}
              className="px-6 py-3.5 bg-[var(--surface)] hover:bg-[var(--surface-elevated)] border border-[var(--border)] rounded-xl font-bold text-sm text-[var(--foreground)] transition-colors cursor-pointer flex items-center gap-2"
            >
              <GraduationCap className="h-4 w-4 text-[#FF6B5E]" />
              Sign In or Create Account
            </button>
          </div>
        </motion.div>

        {/* Feature Highlights */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-16 w-full">
          {[
            {
              title: '24/7 Multimodal AI Tutor',
              desc: 'Ask questions by text, voice, or uploaded images & diagrams with level-adapted explanations.',
              icon: Brain,
            },
            {
              title: 'RAG Notes & Document Q&A',
              desc: 'Upload PDFs, DOCX, or PPTX slides for grounded summaries, flashcards, and cited answers.',
              icon: BookOpen,
            },
            {
              title: 'Adaptive Planner & Quizzes',
              desc: 'Generate personalized daily/weekly study schedules and practice assessments with instant feedback.',
              icon: Target,
            },
          ].map((feature, idx) => (
            <motion.div
              key={feature.title}
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, delay: 0.06 * idx }}
              className="glass-card glass-card-hover rounded-2xl p-6 text-left"
            >
              <div className="h-10 w-10 rounded-xl bg-[var(--accent-soft)] text-[#FF6B5E] flex items-center justify-center mb-4">
                <feature.icon className="h-5 w-5" />
              </div>
              <h3 className="font-bold text-[var(--foreground)] mb-2">{feature.title}</h3>
              <p className="text-[var(--muted)] text-sm leading-relaxed">{feature.desc}</p>
            </motion.div>
          ))}
        </div>

        <div className="mt-10 flex items-center gap-2 text-xs text-[var(--muted)]">
          <Shield className="w-3.5 h-3.5 text-[#FF6B5E]" />
          <span>Supports Primary, High School, Competitive Exams, Undergraduate, Postgraduate &amp; Self-Learners</span>
        </div>
      </main>
    </div>
  );
}
