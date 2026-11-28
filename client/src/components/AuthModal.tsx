'use client';

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useAuthStore } from '@/store/authStore';
import api from '@/lib/api';
import { 
  X, Sparkles, Lock, Mail, User as UserIcon, Shield, GraduationCap, 
  ArrowRight, CheckCircle2, AlertCircle, KeyRound, Building2
} from 'lucide-react';

export default function AuthModal() {
  const { isAuthModalOpen, closeAuthModal, setAuth } = useAuthStore();
  const [tab, setTab] = useState<'signin' | 'register' | 'forgot'>('signin');
  const [role, setRole] = useState<'student' | 'admin'>('student');
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [successMessage, setSuccessMessage] = useState('');

  // Form states
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [preferredLanguage, setPreferredLanguage] = useState('English');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [educationCategory, setEducationCategory] = useState('High School');
  const [gradeOrClass, setGradeOrClass] = useState('Class 10');
  const [board, setBoard] = useState('CBSE');
  const [medium, setMedium] = useState('English');
  const [examName, setExamName] = useState('');
  const [targetExamDate, setTargetExamDate] = useState('');
  const [preparationLevel, setPreparationLevel] = useState('Intermediate');
  const [skillGoals, setSkillGoals] = useState('');
  const [isMinor, setIsMinor] = useState(false);
  const [university, setUniversity] = useState('');
  const [branch, setBranch] = useState('General Studies');
  const [semester, setSemester] = useState(1);

  if (!isAuthModalOpen) return null;

  const handleDemoLogin = async (demoRole: 'student' | 'admin') => {
    setLoading(true);
    setErrorMessage('');
    try {
      const res = await api.get(`/auth/demo?role=${demoRole}`);
      if (res.data?.access_token && res.data?.user) {
        setAuth(res.data.user, res.data.access_token, res.data.refresh_token);
        closeAuthModal();
      }
    } catch (err: any) {
      setErrorMessage(err.response?.data?.detail || 'Failed to initialize demo session.');
    } finally {
      setLoading(false);
    }
  };

  const handleSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setErrorMessage('Please enter both email and password.');
      return;
    }
    setLoading(true);
    setErrorMessage('');
    try {
      const res = await api.post('/auth/login', { email, password });
      if (res.data?.access_token && res.data?.user) {
        setAuth(res.data.user, res.data.access_token, res.data.refresh_token);
        closeAuthModal();
      }
    } catch (err: any) {
      setErrorMessage(err.response?.data?.detail || 'Invalid email or password.');
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSignIn = () => {
    const clientId = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID;
    if (!clientId) {
      setErrorMessage('Google OAuth is not configured (set NEXT_PUBLIC_GOOGLE_CLIENT_ID and GOOGLE_CLIENT_ID).');
      return;
    }
    const g = (window as unknown as { google?: any }).google;
    if (!g?.accounts?.id) {
      setErrorMessage('Google Identity Services script is not loaded. Please refresh or use email login.');
      return;
    }
    setLoading(true);
    setErrorMessage('');
    g.accounts.id.initialize({
      client_id: clientId,
      callback: async (response: { credential?: string }) => {
        try {
          const res = await api.post('/auth/google', {
            id_token: response.credential,
            education_category: educationCategory,
            preferred_language: preferredLanguage,
          });
          if (res.data?.access_token && res.data?.user) {
            setAuth(res.data.user, res.data.access_token, res.data.refresh_token);
            closeAuthModal();
          }
        } catch (err: any) {
          setErrorMessage(err.response?.data?.detail || 'Google authentication failed.');
        } finally {
          setLoading(false);
        }
      },
    });
    g.accounts.id.prompt();
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password || !firstName) {
      setErrorMessage('Please complete all required fields.');
      return;
    }
    if (password !== confirmPassword) {
      setErrorMessage('Password and confirm password do not match.');
      return;
    }
    if (password.length < 8 || !/[A-Z]/.test(password) || !/[a-z]/.test(password) || !/\d/.test(password)) {
      setErrorMessage('Password must be at least 8 characters and include uppercase, lowercase, and a number.');
      return;
    }
    setLoading(true);
    setErrorMessage('');
    try {
      const fullName = `${firstName} ${lastName}`.trim();
      const res = await api.post('/auth/register', {
        email,
        password,
        confirm_password: confirmPassword,
        full_name: fullName,
        first_name: firstName,
        last_name: lastName || 'Student',
        education_category: educationCategory,
        preferred_language: preferredLanguage,
        grade_or_class: ['Primary School', 'Middle School', 'High School', 'Higher Secondary'].includes(educationCategory) ? gradeOrClass : undefined,
        board: ['Primary School', 'Middle School', 'High School', 'Higher Secondary'].includes(educationCategory) ? board : undefined,
        medium: preferredLanguage,
        exam_name: educationCategory === 'Competitive Examination Preparation' ? examName : undefined,
        target_exam_date: educationCategory === 'Competitive Examination Preparation' ? targetExamDate : undefined,
        preparation_level: preparationLevel,
        skill_goals: ['Independent Learning', 'Professional Certification'].includes(educationCategory)
          ? skillGoals.split(',').map((s) => s.trim()).filter(Boolean)
          : undefined,
        is_minor: isMinor || ['Primary School', 'Middle School', 'High School'].includes(educationCategory),
        university: ['Diploma', 'Undergraduate', 'Postgraduate'].includes(educationCategory) ? university : '',
        branch: ['Diploma', 'Undergraduate', 'Postgraduate'].includes(educationCategory) ? branch : 'General Studies',
        semester: ['Diploma', 'Undergraduate', 'Postgraduate'].includes(educationCategory) ? Number(semester) : 1,
        role
      });
      if (res.data?.access_token && res.data?.user) {
        setAuth(res.data.user, res.data.access_token, res.data.refresh_token);
        closeAuthModal();
      }
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      setErrorMessage(typeof detail === 'string' ? detail : 'Registration failed. Check password strength or email.');
    } finally {
      setLoading(false);
    }
  };

  const handleForgotPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email) {
      setErrorMessage('Please enter your registered email.');
      return;
    }
    setLoading(true);
    setErrorMessage('');
    try {
      const res = await api.post('/auth/forgot-password', { email });
      setSuccessMessage(res.data?.message || 'Password reset link sent to your email.');
    } catch (err: any) {
      setErrorMessage(err.response?.data?.detail || 'Failed to process request.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/80 backdrop-blur-md">
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 15 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 15 }}
          className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 sm:p-8 max-w-lg w-full relative shadow-2xl text-white font-sans overflow-hidden"
        >
          {/* Subtle ambient blur */}
          <div className="absolute top-0 right-0 w-48 h-48 bg-indigo-500/10 rounded-full blur-3xl pointer-events-none" />
          <div className="absolute bottom-0 left-0 w-48 h-48 bg-purple-500/10 rounded-full blur-3xl pointer-events-none" />

          {/* Close button */}
          <button
            onClick={closeAuthModal}
            className="absolute top-6 right-6 text-zinc-400 hover:text-white transition-colors cursor-pointer p-1"
          >
            <X className="h-5 w-5" />
          </button>

          {/* Header */}
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
            <div>
              <h3 className="text-xl font-extrabold text-white">
                Learnify<span className="text-indigo-400">.ai</span> 2.0
              </h3>
              <p className="text-xs text-zinc-400">Academic Mentor & Study Intelligence Platform</p>
            </div>
          </div>

          {/* Instant 1-Click Evaluation Banners */}
          <div className="grid grid-cols-2 gap-2 mb-6">
            <button
              onClick={() => handleDemoLogin('student')}
              disabled={loading}
              className="py-2.5 px-3 bg-indigo-600/15 hover:bg-indigo-600/25 border border-indigo-500/30 rounded-xl text-xs font-bold text-indigo-300 flex items-center justify-center gap-1.5 transition-all cursor-pointer hover:border-indigo-500/50"
            >
              <GraduationCap className="h-4 w-4" /> Student Demo
            </button>
            <button
              onClick={() => handleDemoLogin('admin')}
              disabled={loading}
              className="py-2.5 px-3 bg-purple-600/15 hover:bg-purple-600/25 border border-purple-500/30 rounded-xl text-xs font-bold text-purple-300 flex items-center justify-center gap-1.5 transition-all cursor-pointer hover:border-purple-500/50"
            >
              <Shield className="h-4 w-4" /> Admin Demo
            </button>
          </div>

          {/* Navigation Tabs */}
          <div className="flex border-b border-zinc-800 mb-6 text-sm font-semibold">
            <button
              onClick={() => { setTab('signin'); setErrorMessage(''); setSuccessMessage(''); }}
              className={`pb-3 px-4 transition-all cursor-pointer ${
                tab === 'signin' ? 'text-indigo-400 border-b-2 border-indigo-500 font-bold' : 'text-zinc-400 hover:text-white'
              }`}
            >
              Sign In
            </button>
            <button
              onClick={() => { setTab('register'); setErrorMessage(''); setSuccessMessage(''); }}
              className={`pb-3 px-4 transition-all cursor-pointer ${
                tab === 'register' ? 'text-indigo-400 border-b-2 border-indigo-500 font-bold' : 'text-zinc-400 hover:text-white'
              }`}
            >
              Create Account
            </button>
            <button
              onClick={() => { setTab('forgot'); setErrorMessage(''); setSuccessMessage(''); }}
              className={`pb-3 px-4 transition-all cursor-pointer ${
                tab === 'forgot' ? 'text-indigo-400 border-b-2 border-indigo-500 font-bold' : 'text-zinc-400 hover:text-white'
              }`}
            >
              Reset Key
            </button>
          </div>

          {/* Feedback messages */}
          {errorMessage && (
            <div className="mb-4 p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-300 flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
              <span>{errorMessage}</span>
            </div>
          )}
          {successMessage && (
            <div className="mb-4 p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-xs text-emerald-300 flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
              <span>{successMessage}</span>
            </div>
          )}

          {/* Tab 1: Sign In */}
          {tab === 'signin' && (
            <form onSubmit={handleSignIn} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-zinc-400 mb-1.5">Email Address</label>
                <div className="relative">
                  <Mail className="absolute left-3.5 top-3.5 h-4 w-4 text-zinc-500" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="student@presidency.edu"
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl pl-10 pr-4 py-2.5 text-sm text-white placeholder-zinc-600 focus:outline-none focus:border-indigo-500 transition-all font-medium"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-400 mb-1.5">Password</label>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-3.5 h-4 w-4 text-zinc-500" />
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••••••"
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl pl-10 pr-4 py-2.5 text-sm text-white placeholder-zinc-600 focus:outline-none focus:border-indigo-500 transition-all font-medium"
                    required
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-sm font-bold shadow-lg shadow-indigo-600/25 flex items-center justify-center gap-2 transition-all cursor-pointer disabled:opacity-50 mt-2"
              >
                {loading ? 'Authenticating...' : 'Sign In to Portal'} <ArrowRight className="h-4 w-4" />
              </button>

              <button
                type="button"
                disabled={loading}
                onClick={handleGoogleSignIn}
                className="w-full py-2.5 bg-zinc-950 hover:bg-zinc-800 border border-zinc-700 text-zinc-200 rounded-xl text-xs font-semibold flex items-center justify-center gap-2 transition-all cursor-pointer disabled:opacity-50"
              >
                Continue with Google
              </button>
            </form>
          )}

          {/* Tab 2: Register */}
          {tab === 'register' && (
            <form onSubmit={handleRegister} className="space-y-3.5 max-h-[420px] overflow-y-auto pr-1">
              {/* Role selection */}
              <div>
                <label className="block text-xs font-semibold text-zinc-400 mb-1">Select Role</label>
                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => setRole('student')}
                    className={`py-2 px-3 rounded-xl text-xs font-bold border transition-all cursor-pointer flex items-center justify-center gap-1.5 ${
                      role === 'student' ? 'bg-indigo-600 text-white border-indigo-500' : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-white'
                    }`}
                  >
                    <GraduationCap className="h-4 w-4" /> Student
                  </button>
                  <button
                    type="button"
                    onClick={() => setRole('admin')}
                    className={`py-2 px-3 rounded-xl text-xs font-bold border transition-all cursor-pointer flex items-center justify-center gap-1.5 ${
                      role === 'admin' ? 'bg-purple-600 text-white border-purple-500' : 'bg-zinc-950 border-zinc-800 text-zinc-400 hover:text-white'
                    }`}
                  >
                    <Shield className="h-4 w-4" /> Administrator
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-zinc-400 mb-1">First Name</label>
                  <input
                    type="text"
                    value={firstName}
                    onChange={(e) => setFirstName(e.target.value)}
                    placeholder="e.g. Maya"
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-xs text-white placeholder-zinc-600 focus:outline-none focus:border-indigo-500 transition-all font-medium"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-zinc-400 mb-1">Last Name</label>
                  <input
                    type="text"
                    value={lastName}
                    onChange={(e) => setLastName(e.target.value)}
                    placeholder="e.g. Rao"
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-xs text-white placeholder-zinc-600 focus:outline-none focus:border-indigo-500 transition-all font-medium"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-400 mb-1">Email</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@university.edu"
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-xs text-white placeholder-zinc-600 focus:outline-none focus:border-indigo-500 transition-all font-medium"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-400 mb-1">Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Create secure password"
                  className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-xs text-white placeholder-zinc-600 focus:outline-none focus:border-indigo-500 transition-all font-medium"
                  required
                />
              </div>

              {role === 'student' && (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 mb-1">Education Category</label>
                    <select
                      value={educationCategory}
                      onChange={(e) => setEducationCategory(e.target.value)}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-xs text-white focus:outline-none focus:border-indigo-500"
                    >
                      <option value="Primary School">1. Primary School</option>
                      <option value="Middle School">2. Middle School</option>
                      <option value="High School">3. High School</option>
                      <option value="Higher Secondary">4. Higher Secondary</option>
                      <option value="Diploma">5. Diploma</option>
                      <option value="Undergraduate">6. Undergraduate</option>
                      <option value="Postgraduate">7. Postgraduate</option>
                      <option value="Competitive Examination Preparation">8. Competitive Examination Preparation</option>
                      <option value="Professional Certification">9. Professional Certification</option>
                      <option value="Independent Learning">10. Independent Learning</option>
                    </select>
                  </div>

                  {['Primary School', 'Middle School', 'High School', 'Higher Secondary'].includes(educationCategory) && (
                    <div className="grid grid-cols-3 gap-2">
                      <div>
                        <label className="block text-[11px] font-semibold text-zinc-400 mb-1">Class / Grade</label>
                        <input type="text" value={gradeOrClass} onChange={(e) => setGradeOrClass(e.target.value)} placeholder="Grade 10" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-1.5 text-xs text-white" />
                      </div>
                      <div>
                        <label className="block text-[11px] font-semibold text-zinc-400 mb-1">Board</label>
                        <input type="text" value={board} onChange={(e) => setBoard(e.target.value)} placeholder="CBSE / IB" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-1.5 text-xs text-white" />
                      </div>
                      <div>
                        <label className="block text-[11px] font-semibold text-zinc-400 mb-1">Medium</label>
                        <input type="text" value={medium} onChange={(e) => setMedium(e.target.value)} placeholder="English" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-1.5 text-xs text-white" />
                      </div>
                    </div>
                  )}

                  {['Diploma', 'Undergraduate', 'Postgraduate'].includes(educationCategory) && (
                    <>
                      <div>
                        <label className="block text-xs font-semibold text-zinc-400 mb-1">College / University</label>
                        <input type="text" value={university} onChange={(e) => setUniversity(e.target.value)} placeholder="Institution name" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-xs text-white" />
                      </div>
                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="block text-xs font-semibold text-zinc-400 mb-1">Course / Branch</label>
                          <input type="text" value={branch} onChange={(e) => setBranch(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-xs text-white" />
                        </div>
                        <div>
                          <label className="block text-xs font-semibold text-zinc-400 mb-1">Semester</label>
                          <input type="number" min={1} max={12} value={semester} onChange={(e) => setSemester(Number(e.target.value))} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-xs text-white" />
                        </div>
                      </div>
                    </>
                  )}

                  {educationCategory === 'Competitive Examination Preparation' && (
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <label className="block text-[11px] font-semibold text-zinc-400 mb-1">Exam Name</label>
                        <input type="text" value={examName} onChange={(e) => setExamName(e.target.value)} placeholder="e.g. JEE, NEET, SAT" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-1.5 text-xs text-white" />
                      </div>
                      <div>
                        <label className="block text-[11px] font-semibold text-zinc-400 mb-1">Target Date</label>
                        <input type="date" value={targetExamDate} onChange={(e) => setTargetExamDate(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3 py-1.5 text-xs text-white" />
                      </div>
                    </div>
                  )}

                  {['Independent Learning', 'Professional Certification'].includes(educationCategory) && (
                    <div>
                      <label className="block text-xs font-semibold text-zinc-400 mb-1">Skill Goals &amp; Interests</label>
                      <input type="text" value={skillGoals} onChange={(e) => setSkillGoals(e.target.value)} placeholder="e.g. Python, Public Speaking, Finance" className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 py-2 text-xs text-white" />
                    </div>
                  )}

                  <div className="grid grid-cols-2 gap-2 items-center">
                    <div>
                      <label className="block text-[11px] font-semibold text-zinc-400 mb-1">Preferred Language</label>
                      <select value={preferredLanguage} onChange={(e) => setPreferredLanguage(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-1.5 text-xs text-white">
                        <option value="English">English</option>
                        <option value="Hindi">Hindi</option>
                        <option value="Spanish">Spanish</option>
                        <option value="French">French</option>
                        <option value="German">German</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-[11px] font-semibold text-zinc-400 mb-1">Confirm Password</label>
                      <input
                        type="password"
                        value={confirmPassword}
                        onChange={(e) => setConfirmPassword(e.target.value)}
                        placeholder="Repeat password"
                        className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-1.5 text-xs text-white placeholder-zinc-600"
                        required
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-2 items-center">
                    <div>
                      <label className="block text-[11px] font-semibold text-zinc-400 mb-1">Preferred Difficulty</label>
                      <select value={preparationLevel} onChange={(e) => setPreparationLevel(e.target.value)} className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-2.5 py-1.5 text-xs text-white">
                        <option value="Very Easy">Very Easy</option>
                        <option value="Beginner">Beginner</option>
                        <option value="Intermediate">Intermediate</option>
                        <option value="Advanced">Advanced</option>
                        <option value="Expert">Expert</option>
                      </select>
                    </div>
                    <label className="flex items-center gap-2 text-[11px] text-zinc-300 mt-4 cursor-pointer">
                      <input type="checkbox" checked={isMinor} onChange={(e) => setIsMinor(e.target.checked)} className="rounded border-zinc-700" />
                      <span>Under 18 (Minor Safeguards)</span>
                    </label>
                  </div>
                </>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-sm font-bold shadow-lg shadow-indigo-600/25 flex items-center justify-center gap-2 transition-all cursor-pointer disabled:opacity-50 mt-2"
              >
                {loading ? 'Creating Account...' : 'Complete Registration'} <ArrowRight className="h-4 w-4" />
              </button>
            </form>
          )}

          {/* Tab 3: Forgot Password */}
          {tab === 'forgot' && (
            <form onSubmit={handleForgotPassword} className="space-y-4">
              <p className="text-xs text-zinc-400">
                Enter your verified institutional or personal email to receive secure recovery instructions.
              </p>
              <div>
                <label className="block text-xs font-semibold text-zinc-400 mb-1.5">Registered Email</label>
                <div className="relative">
                  <Mail className="absolute left-3.5 top-3.5 h-4 w-4 text-zinc-500" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="student@presidency.edu"
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl pl-10 pr-4 py-2.5 text-sm text-white placeholder-zinc-600 focus:outline-none focus:border-indigo-500 transition-all font-medium"
                    required
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-sm font-bold shadow-lg shadow-indigo-600/25 flex items-center justify-center gap-2 transition-all cursor-pointer disabled:opacity-50"
              >
                {loading ? 'Processing...' : 'Send Recovery Instructions'} <KeyRound className="h-4 w-4" />
              </button>
            </form>
          )}
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
