'use client';

import Link from 'next/link';
import DashboardLayout from '@/app/dashboard/layout';
import {
  Briefcase, Compass, Layers, FolderGit2, FileText, FileSearch,
  CheckCircle2, Mic, Code2, GitBranch, ClipboardList, Award, ArrowRight
} from 'lucide-react';

export default function CareerHubPage() {
  const modules = [
    { label: 'AI Career Roadmap', href: '/career/roadmap', icon: Compass, desc: 'Role-specific milestones & skills' },
    { label: 'Skill Gap Analyzer', href: '/career/skills', icon: Layers, desc: 'Identify missing target skills' },
    { label: 'Project Recommendations', href: '/career/projects', icon: FolderGit2, desc: 'Tailored portfolio builds' },
    { label: 'AI Resume Builder', href: '/resume-builder', icon: FileText, desc: 'ATS templates & PDF export' },
    { label: 'AI Resume Analyzer', href: '/resume-analyzer', icon: FileSearch, desc: 'Structure & readability check' },
    { label: 'ATS Compatibility', href: '/ats-analyzer', icon: CheckCircle2, desc: 'Compare resume vs JD keywords' },
    { label: 'AI Mock Interview', href: '/mock-interview', icon: Mic, desc: 'HR, Technical, Behavioural, Coding' },
    { label: 'Coding Preparation', href: '/coding-preparation', icon: Code2, desc: 'DSA practice in isolated sandbox' },
    { label: 'GitHub Analyzer', href: '/github-analyzer', icon: GitBranch, desc: 'Public repo & README audit' },
    { label: 'Job Description Analyzer', href: '/job-analyzer', icon: ClipboardList, desc: 'Extract requirements & prep plan' },
    { label: 'Placement Readiness', href: '/placement-readiness', icon: Award, desc: 'Transparent readiness breakdown' }
  ];

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-7xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <Briefcase className="h-8 w-8 text-indigo-400" /> AI Career &amp; Placement Intelligence
          </h1>
          <p className="text-zinc-400 text-sm mt-1">
            Build ATS-ready resumes, close skill gaps, practice mock interviews, audit GitHub repositories, and track placement readiness.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {modules.map((m) => (
            <Link key={m.href} href={m.href}>
              <div className="bg-zinc-900 hover:bg-zinc-800/80 border border-zinc-800 hover:border-indigo-500/40 rounded-2xl p-5 flex items-center justify-between gap-3 transition-all cursor-pointer">
                <div className="flex items-center gap-3.5">
                  <div className="p-2.5 rounded-xl bg-indigo-500/10 text-indigo-400">
                    <m.icon className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-white">{m.label}</h3>
                    <p className="text-xs text-zinc-400">{m.desc}</p>
                  </div>
                </div>
                <ArrowRight className="h-4 w-4 text-zinc-500" />
              </div>
            </Link>
          ))}
        </div>
      </div>
    </DashboardLayout>
  );
}
