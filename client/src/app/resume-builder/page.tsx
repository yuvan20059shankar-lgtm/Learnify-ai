'use client';

import { useState, useEffect } from 'react';
import DashboardLayout from '@/app/dashboard/layout';
import api from '@/lib/api';
import { FileText, Download, Plus, Loader2 } from 'lucide-react';

export default function ResumeBuilderPage() {
  const [resumes, setResumes] = useState<any[]>([]);
  const [fullName, setFullName] = useState('Scholar Student');
  const [email, setEmail] = useState('scholar@learnify.ai');
  const [summary, setSummary] = useState('Engineering student passionate about backend APIs, ML pipelines, and scalable systems.');
  const [skillsText, setSkillsText] = useState('Python, FastAPI, TypeScript, Next.js, PostgreSQL, Scikit-learn');
  const [projectsText, setProjectsText] = useState('Learnify AI 2.0 - Educational SaaS Platform');
  const [templateName, setTemplateName] = useState('Modern ATS');
  const [saving, setSaving] = useState(false);

  const load = async () => {
    const res = await api.get('/resume');
    setResumes(res.data);
  };

  useEffect(() => { load(); }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.post('/resume/create', {
        title: `${fullName} - ${templateName}`,
        template_name: templateName,
        full_name: fullName,
        email,
        summary,
        education: ['B.Tech Computer Science & Engineering'],
        skills: skillsText.split(',').map((s) => s.trim()).filter(Boolean),
        projects: projectsText.split('\n').map((s) => s.trim()).filter(Boolean)
      });
      await load();
    } finally {
      setSaving(false);
    }
  };

  const handleDownloadPdf = async (id: string, name: string) => {
    const res = await api.get(`/resume/${id}/export-pdf`, { responseType: 'blob' });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${name.replace(/\s+/g, '_')}_Resume.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <DashboardLayout>
      <div className="space-y-8 max-w-6xl mx-auto pb-16">
        <div>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <FileText className="h-8 w-8 text-indigo-400" /> AI Resume Builder &amp; PDF Export
          </h1>
          <p className="text-zinc-400 text-sm mt-1">Create ATS-friendly resumes with version tracking and instant PDF export.</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form onSubmit={handleCreate} className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 space-y-3">
            <select value={templateName} onChange={(e) => setTemplateName(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white">
              <option>Modern ATS</option>
              <option>Minimalist Tech</option>
              <option>Academic Executive</option>
            </select>
            <div className="grid grid-cols-2 gap-2">
              <input required value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Full Name" className="bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white" />
              <input required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" className="bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white" />
            </div>
            <textarea value={summary} onChange={(e) => setSummary(e.target.value)} placeholder="Professional Summary" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white min-h-[70px]" />
            <input value={skillsText} onChange={(e) => setSkillsText(e.target.value)} placeholder="Comma-separated skills" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white" />
            <textarea value={projectsText} onChange={(e) => setProjectsText(e.target.value)} placeholder="Projects (one per line)" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white min-h-[70px]" />
            <button type="submit" disabled={saving} className="w-full bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold py-3 rounded-xl flex items-center justify-center gap-2">
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
              Save Resume Version
            </button>
          </form>

          <div className="space-y-3">
            {resumes.map((r) => (
              <div key={r.id} className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5 flex items-center justify-between gap-4">
                <div>
                  <h3 className="text-sm font-bold text-white">{r.title}</h3>
                  <p className="text-xs text-zinc-400">Completion: {r.completion_score}% • Versions: {r.versions_count}</p>
                </div>
                <button onClick={() => handleDownloadPdf(r.id, r.full_name)} className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-3.5 py-2 rounded-xl flex items-center gap-1.5">
                  <Download className="h-3.5 w-3.5" /> Export PDF
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
