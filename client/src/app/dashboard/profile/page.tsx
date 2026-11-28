'use client';

import { useState, useEffect } from 'react';
import api from '@/lib/api';
import { useAuthStore } from '@/store/authStore';
import { 
  User, Mail, Building2, GraduationCap, Calendar, Clock, 
  Sparkles, Shield, KeyRound, CheckCircle2, AlertCircle, Save
} from 'lucide-react';

export default function StudentProfilePage() {
  const { user } = useAuthStore();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState({ text: '', type: '' });

  // Profile form state
  const [fullName, setFullName] = useState('');
  const [studentId, setStudentId] = useState('');
  const [email, setEmail] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [university, setUniversity] = useState('');
  const [college, setCollege] = useState('');
  const [degree, setDegree] = useState('');
  const [branch, setBranch] = useState('');
  const [semester, setSemester] = useState(4);
  const [academicYear, setAcademicYear] = useState('2025-2026');
  const [currentCgpa, setCurrentCgpa] = useState(8.5);
  const [targetCgpa, setTargetCgpa] = useState(9.0);
  const [preferredStudyHours, setPreferredStudyHours] = useState(4.0);
  const [preferredLearningStyle, setPreferredLearningStyle] = useState('Visual & Practical');

  // Password state
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [passwordFeedback, setPasswordFeedback] = useState({ text: '', type: '' });

  useEffect(() => {
    async function loadProfile() {
      try {
        const res = await api.get('/students/profile');
        const p = res.data;
        if (p) {
          setFullName(p.full_name || `${p.first_name || ''} ${p.last_name || ''}`.trim());
          setStudentId(p.student_id || '');
          setEmail(p.email || '');
          setPhoneNumber(p.phone_number || '');
          setUniversity(p.university || '');
          setCollege(p.college || '');
          setDegree(p.degree || '');
          setBranch(p.branch || '');
          setSemester(p.semester || 1);
          setAcademicYear(p.academic_year || '2025-2026');
          setCurrentCgpa(p.current_cgpa ?? 0);
          setTargetCgpa(p.target_cgpa ?? 0);
          setPreferredStudyHours(p.preferred_study_hours ?? 2.0);
          setPreferredLearningStyle(p.preferred_learning_style || 'Visual & Practical');
        }
      } catch (err) {
        console.warn('Failed to fetch profile:', err);
      } finally {
        setLoading(false);
      }
    }
    loadProfile();
  }, []);

  const handleUpdateProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFeedback({ text: '', type: '' });

    try {
      await api.put('/users/profile', {
        full_name: fullName,
        student_id: studentId,
        phone_number: phoneNumber,
        university,
        college,
        degree,
        branch,
        semester: Number(semester),
        academic_year: academicYear,
        current_cgpa: Number(currentCgpa),
        target_cgpa: Number(targetCgpa),
        preferred_study_hours: Number(preferredStudyHours),
        preferred_learning_style: preferredLearningStyle
      });
      setFeedback({ text: 'Academic profile successfully updated!', type: 'success' });
    } catch (err: any) {
      setFeedback({ text: err.response?.data?.detail || 'Failed to update profile.', type: 'error' });
    } finally {
      setSaving(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentPassword || !newPassword) return;
    setPasswordFeedback({ text: '', type: '' });

    try {
      await api.put('/users/change-password', {
        current_password: currentPassword,
        new_password: newPassword
      });
      setPasswordFeedback({ text: 'Password successfully updated!', type: 'success' });
      setCurrentPassword('');
      setNewPassword('');
    } catch (err: any) {
      setPasswordFeedback({ text: err.response?.data?.detail || 'Password update failed.', type: 'error' });
    }
  };

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse max-w-4xl mx-auto">
        <div className="h-12 bg-zinc-900 rounded-2xl w-1/3" />
        <div className="h-64 bg-zinc-900 rounded-3xl" />
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8 pb-16">
      <div>
        <h1 className="text-3xl font-extrabold text-white tracking-tight">Student Profile & Settings</h1>
        <p className="text-zinc-400 text-sm mt-1">
          Manage your institutional identity, curriculum credentials, study budget, and security.
        </p>
      </div>

      {feedback.text && (
        <div className={`p-4 rounded-2xl border text-xs flex items-center gap-2 ${
          feedback.type === 'success' 
            ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300' 
            : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
        }`}>
          {feedback.type === 'success' ? <CheckCircle2 className="h-4 w-4" /> : <AlertCircle className="h-4 w-4" />}
          <span>{feedback.text}</span>
        </div>
      )}

      {/* Main Profile Form */}
      <form onSubmit={handleUpdateProfile} className="glass-card p-8 rounded-3xl border border-zinc-800 space-y-6">
        <div className="flex items-center gap-4 pb-6 border-b border-zinc-800">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center font-extrabold text-2xl text-white shadow-xl shadow-indigo-500/20">
            {fullName.charAt(0).toUpperCase() || 'S'}
          </div>
          <div>
            <h2 className="text-lg font-bold text-white">{fullName}</h2>
            <p className="text-xs text-zinc-400">{email} • {university}</p>
            <span className="inline-block mt-1 text-[10px] font-extrabold px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 uppercase tracking-widest">
              {branch}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-semibold">
          <div>
            <label className="block text-zinc-400 mb-1.5">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-zinc-400 mb-1.5">Student ID / Roll Number</label>
            <input
              type="text"
              value={studentId}
              onChange={(e) => setStudentId(e.target.value)}
              placeholder="e.g. PU2024CSE108"
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500 font-mono"
            />
          </div>

          <div>
            <label className="block text-zinc-400 mb-1.5">University</label>
            <input
              type="text"
              value={university}
              onChange={(e) => setUniversity(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-zinc-400 mb-1.5">College / Department</label>
            <input
              type="text"
              value={college}
              onChange={(e) => setCollege(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-zinc-400 mb-1.5">Branch</label>
            <input
              type="text"
              value={branch}
              onChange={(e) => setBranch(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-zinc-400 mb-1.5">Semester (1-8)</label>
              <input
                type="number"
                min={1}
                max={8}
                value={semester}
                onChange={(e) => setSemester(Number(e.target.value))}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
              />
            </div>
            <div>
              <label className="block text-zinc-400 mb-1.5">Academic Year</label>
              <input
                type="text"
                value={academicYear}
                onChange={(e) => setAcademicYear(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-zinc-400 mb-1.5">Current CGPA</label>
              <input
                type="number"
                step="0.01"
                min={0}
                max={10}
                value={currentCgpa}
                onChange={(e) => setCurrentCgpa(Number(e.target.value))}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
              />
            </div>
            <div>
              <label className="block text-zinc-400 mb-1.5">Target CGPA</label>
              <input
                type="number"
                step="0.01"
                min={0}
                max={10}
                value={targetCgpa}
                onChange={(e) => setTargetCgpa(Number(e.target.value))}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-zinc-400 mb-1.5">Daily Study Target</label>
              <input
                type="number"
                step="0.5"
                min={1}
                max={12}
                value={preferredStudyHours}
                onChange={(e) => setPreferredStudyHours(Number(e.target.value))}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
              />
            </div>
            <div>
              <label className="block text-zinc-400 mb-1.5">Learning Style</label>
              <select
                value={preferredLearningStyle}
                onChange={(e) => setPreferredLearningStyle(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
              >
                <option value="Visual & Practical">Visual & Practical</option>
                <option value="Theory & Notation">Theory & Proofs</option>
                <option value="Auditory & Lectures">Auditory & Discussions</option>
                <option value="Problem Solving">Numerical Problem Solving</option>
              </select>
            </div>
          </div>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="px-6 py-3 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-indigo-600/20 flex items-center gap-2 cursor-pointer transition-all disabled:opacity-50"
        >
          <Save className="h-4 w-4" />
          {saving ? 'Saving...' : 'Save Profile Changes'}
        </button>
      </form>

      {/* Security & Password Card */}
      <form onSubmit={handleChangePassword} className="glass-card p-8 rounded-3xl border border-zinc-800 space-y-4">
        <div className="flex items-center gap-3 mb-2">
          <KeyRound className="h-5 w-5 text-indigo-400" />
          <h2 className="text-lg font-bold text-white">Security & Password</h2>
        </div>
        <p className="text-xs text-zinc-400">Update your account password to maintain institutional security.</p>

        {passwordFeedback.text && (
          <div className={`p-3 rounded-xl border text-xs flex items-center gap-2 ${
            passwordFeedback.type === 'success' 
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300' 
              : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
          }`}>
            <span>{passwordFeedback.text}</span>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs font-semibold">
          <div>
            <label className="block text-zinc-400 mb-1.5">Current Password</label>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              placeholder="••••••••••••"
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
            />
          </div>
          <div>
            <label className="block text-zinc-400 mb-1.5">New Password</label>
            <input
              type="password"
              required
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="••••••••••••"
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2.5 text-white focus:outline-none focus:border-indigo-500"
            />
          </div>
        </div>

        <button
          type="submit"
          className="px-5 py-2.5 bg-zinc-800 hover:bg-zinc-700 text-white rounded-xl text-xs font-bold transition-all cursor-pointer"
        >
          Update Password
        </button>
      </form>
    </div>
  );
}
