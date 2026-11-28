'use client';

import { useAuthStore } from '@/store/authStore';
import { useTheme, ThemeMode } from '@/components/ThemeProvider';
import { FeedbackButton } from '@/components/FeedbackModal';
import api from '@/lib/api';
import { useRouter, usePathname } from 'next/navigation';
import Link from 'next/link';
import { useEffect, useState } from 'react';
import { 
  LayoutDashboard, FileText, Brain, LogOut, ListTodo, 
  Sparkles, Target, GraduationCap, Calculator, Mic, Sliders,
  TrendingUp, Shield, LogIn, User as UserIcon, BookOpen, Sun, Moon, Monitor
} from 'lucide-react';
import { motion } from 'framer-motion';

const navSections = [
  {
    label: 'MAIN',
    items: [
      { name: 'Universal Dashboard', href: '/dashboard', icon: LayoutDashboard },
      { name: 'AI Tutor 24/7', href: '/dashboard/chat', icon: Brain },
    ],
  },
  {
    label: 'LEARNING TOOLS',
    items: [
      { name: 'Personalized Learning', href: '/dashboard/personalized-learning', icon: Sliders },
      { name: 'AI Study Planner', href: '/dashboard/tasks', icon: ListTodo },
      { name: 'AI Notes Generator', href: '/dashboard/notes', icon: BookOpen },
      { name: 'AI PDF Assistant', href: '/dashboard/documents', icon: FileText },
      { name: 'AI Question Generator', href: '/dashboard/questions', icon: Target },
      { name: 'AI Problem Solver', href: '/dashboard/problem-solver', icon: Calculator },
      { name: 'Voice & Image Learning', href: '/dashboard/voice-image', icon: Mic },
    ],
  },
  {
    label: 'MY LEARNING',
    items: [
      { name: 'Smart Progress Tracker', href: '/dashboard/learning-brain', icon: TrendingUp },
      { name: 'AI Learning Recommendations', href: '/recommendations', icon: Sparkles },
      { name: 'Learning Profile', href: '/dashboard/profile', icon: UserIcon },
    ],
  },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { user, refreshToken, isAuthenticated, logout, openAuthModal } = useAuthStore();
  const { theme, setTheme } = useTheme();
  const router = useRouter();
  const pathname = usePathname();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  const allNavSections = [
    ...navSections,
    ...(user?.role === 'admin'
      ? [
          {
            label: 'ADMINISTRATION',
            items: [
              { name: 'AI Service Status', href: '/dashboard/admin/ai-status', icon: Sparkles },
              { name: 'Knowledge & Quality', href: '/dashboard/admin/knowledge', icon: Shield },
            ],
          },
        ]
      : []),
  ];

  if (!mounted) {
    return (
      <div className="min-h-screen bg-[#0B0F19] flex items-center justify-center text-slate-100 font-sans">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-3 border-indigo-500 border-t-transparent rounded-full animate-spin" />
          <span className="text-xs font-bold uppercase tracking-widest text-slate-400">Loading Learnify AI 2.0...</span>
        </div>
      </div>
    );
  }

  const roleLabel = (user?.role || 'student').toUpperCase();
  const isAdmin = user?.role === 'admin';
  const displayName = user?.first_name 
    ? `${user.first_name} ${user.last_name || ''}`.trim() 
    : user?.email?.split('@')[0] || 'Scholar';

  return (
    <div className="min-h-screen bg-[var(--background)] text-[var(--foreground)] flex font-sans transition-colors duration-200">
      {/* Sidebar */}
      <aside className="w-64 bg-[var(--surface)] border-r border-[var(--border)] flex flex-col p-4 fixed h-full z-10 backdrop-blur-xl transition-colors duration-200">
        <div className="flex items-center gap-3 px-2 mb-6 mt-2">
          <div className="w-9 h-9 rounded-xl bg-[#FF6B5E] flex items-center justify-center shadow-sm">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <div className="flex flex-col">
            <span className="text-lg font-extrabold tracking-tight text-[var(--foreground)]">
              Learnify<span className="text-[#FF6B5E]">.ai</span> <span className="text-xs text-[#FF6B5E] font-bold">2.0</span>
            </span>
            <span className="text-[10px] font-bold text-[var(--muted)] uppercase tracking-widest">Learning Platform</span>
          </div>
        </div>

        {/* User Profile Card in Sidebar */}
        <div className="mb-5 p-3 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center justify-between">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center font-bold text-xs shrink-0 bg-[var(--accent-soft)] text-[#FF6B5E] border border-[var(--border)]">
              {isAdmin ? <Shield className="h-4 w-4" /> : displayName.charAt(0).toUpperCase()}
            </div>
            <div className="flex flex-col truncate">
              <span className="text-xs font-bold text-[var(--foreground)] truncate">{displayName}</span>
              <span className="text-[9px] font-extrabold tracking-wider text-[#FF6B5E]">
                {roleLabel}
              </span>
            </div>
          </div>
          {!isAuthenticated && (
            <button
              onClick={openAuthModal}
              title="Sign in or switch account"
              className="text-[10px] px-2.5 py-1 bg-[#FF6B5E] hover:bg-[#E9544F] text-white font-semibold rounded-lg transition-colors cursor-pointer"
            >
              Sign In
            </button>
          )}
        </div>

        <nav className="flex-1 space-y-4 overflow-y-auto pr-1">
          {allNavSections.map((section) => (
            <div key={section.label} className="space-y-1">
              <div className="px-3 text-[10px] font-bold uppercase tracking-wider text-[var(--muted)]">
                {section.label}
              </div>
              {section.items.map((item) => {
                const isActive = pathname === item.href;
                return (
                  <Link key={item.name} href={item.href}>
                    <div className={`relative flex items-center gap-3 px-3.5 py-2 rounded-xl transition-all font-semibold text-xs ${
                      isActive 
                        ? 'bg-[var(--accent-soft)] text-[#FF6B5E] border border-[var(--border)]' 
                        : 'text-[var(--muted)] hover:text-[var(--foreground)] hover:bg-[var(--surface-elevated)]'
                    }`}>
                      <item.icon className={`h-4 w-4 shrink-0 ${isActive ? 'text-[#FF6B5E]' : 'text-[var(--muted)]'}`} />
                      <span className="truncate">{item.name}</span>
                      {isActive && (
                        <motion.div 
                          layoutId="activeNav" 
                          className="absolute left-0 w-1 h-5 bg-[#FF6B5E] rounded-r-full" 
                        />
                      )}
                    </div>
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="pt-3 border-t border-[var(--border)] space-y-2 mt-2">
          {/* Theme Switcher: Light / Dark / System */}
          <div
            role="group"
            aria-label="Theme mode"
            className="grid grid-cols-3 gap-1 p-1 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)]"
          >
            {(
              [
                { id: 'light', label: 'Light', Icon: Sun },
                { id: 'dark', label: 'Dark', Icon: Moon },
                { id: 'system', label: 'Auto', Icon: Monitor },
              ] as Array<{ id: ThemeMode; label: string; Icon: typeof Sun }>
            ).map(({ id, label, Icon }) => {
              const active = theme === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => setTheme(id)}
                  aria-pressed={active}
                  title={`${label} theme`}
                  className={`flex items-center justify-center gap-1 py-1.5 rounded-lg text-[11px] font-semibold transition-all cursor-pointer ${
                    active
                      ? 'bg-[#FF6B5E] text-white shadow-sm'
                      : 'text-[var(--muted)] hover:text-[var(--foreground)]'
                  }`}
                >
                  <Icon className="w-3 h-3" />
                  <span>{label}</span>
                </button>
              );
            })}
          </div>

          <FeedbackButton currentPath={pathname} />
          <button
            onClick={openAuthModal}
            className="w-full flex items-center gap-3 px-3.5 py-2 text-[var(--muted)] hover:text-[#FF6B5E] hover:bg-[var(--accent-soft)] rounded-xl transition-all font-semibold text-xs cursor-pointer"
          >
            <LogIn className="h-3.5 w-3.5" />
            <span>Switch Account / Auth</span>
          </button>
          <button 
            onClick={async () => {
              try {
                await api.post('/auth/logout', { refresh_token: refreshToken });
              } catch {
                // proceed with local sign-out
              }
              logout();
              router.push('/');
            }}
            className="w-full flex items-center gap-3 px-3.5 py-2 text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 rounded-xl transition-all font-semibold text-xs cursor-pointer"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 ml-64 p-8 relative overflow-y-auto">
        {pathname.startsWith('/dashboard/admin') && !isAdmin ? (
          <div className="max-w-lg mx-auto mt-16 p-6 rounded-2xl bg-slate-900 border border-rose-500/30 text-center space-y-3">
            <Shield className="w-10 h-10 text-rose-400 mx-auto" />
            <h2 className="text-lg font-bold text-white">403 — Administrator Access Required</h2>
            <p className="text-xs text-slate-400">
              Your account role ({roleLabel}) does not have permission to access administrator pages.
            </p>
            <button
              onClick={() => router.push('/dashboard')}
              className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold text-white"
            >
              Return to Dashboard
            </button>
          </div>
        ) : (
          children
        )}
      </main>
    </div>
  );
}
