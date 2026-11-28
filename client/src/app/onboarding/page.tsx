'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { motion, AnimatePresence } from 'framer-motion';
import api from '@/lib/api';
import { 
  Sparkles, ArrowRight, Check, Building2, GraduationCap, Calendar, BookOpen, 
  Target, Clock, AlertTriangle, ShieldCheck, ChevronRight
} from 'lucide-react';

const popularColleges = [
  'IIT Bombay', 'IIT Delhi', 'IIT Madras', 'BITS Pilani', 
  'NIT Trichy', 'Anna University', 'VTU Belagavi', 'DTU Delhi', 
  'JNTU Hyderabad', 'GTU Ahmedabad', 'SRM Institute', 'VIT Vellore'
];

const engineeringBranches = [
  'Computer Science & Engineering (CSE)',
  'Artificial Intelligence & Data Science (AI/DS)',
  'Information Technology (IT)',
  'Electronics & Communication Engineering (ECE)',
  'Electrical & Electronics Engineering (EEE)',
  'Mechanical Engineering (ME)',
  'Civil Engineering (CE)',
  'Chemical & Materials Engineering'
];

const careerGoalOptions = [
  'Campus Placements (Software / Tech)',
  'GATE Exam (Post-Graduation / PSU)',
  'Core Engineering Industry Job',
  'Higher Studies (MS / PhD Abroad)',
  'Competitive Programming & Hackathons'
];

export default function OnboardingWizard() {
  const [step, setStep] = useState(0);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const router = useRouter();

  const [educationCategory, setEducationCategory] = useState('High School');
  const [gradeOrClass, setGradeOrClass] = useState('Grade 10');
  const [board, setBoard] = useState('CBSE');
  const [examName, setExamName] = useState('');
  const [preparationLevel, setPreparationLevel] = useState('Intermediate');

  // Form State
  const [formData, setFormData] = useState({
    firstName: '',
    lastName: '',
    university: '',
    course: 'General Studies',
    branch: 'General Studies',
    semester: 1,
    year: 1,
    enrolledCourses: 'Mathematics, Science, English',
    weakSubjects: '',
    strongSubjects: '',
    careerGoal: 'Concept Mastery & Academic Excellence',
    studyTime: 2
  });

  const updateField = (field: string, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const steps = [
    { title: "Welcome Learner", subtitle: "Select your education level to personalize Learnify AI" },
    { title: "Institution & Track", subtitle: "Tell us about your school, college, or self-study track" },
    { title: "Curriculum & Level", subtitle: "Your grade, course, exam, or difficulty preference" },
    { title: "Focus Subjects", subtitle: "Subjects or topics you are currently studying" },
    { title: "Skill Diagnostics", subtitle: "Identify your strong and weak topics" },
    { title: "Learning Goals & Time", subtitle: "Set your daily study budget & learning targets" }
  ];

  const handleFinish = async () => {
    setIsSubmitting(true);
    try {
      await api.put('/students/profile', {
        first_name: formData.firstName,
        last_name: formData.lastName,
        education_category: educationCategory,
        grade_or_class: gradeOrClass,
        board,
        exam_name: examName || undefined,
        preparation_level: preparationLevel,
        university: formData.university || '',
        college: formData.university || '',
        branch: formData.branch || 'General Studies',
        semester: Number(formData.semester),
        year: Number(formData.year),
        learning_goals: [formData.careerGoal],
        preferred_study_hours: Number(formData.studyTime),
        weak_subjects: formData.weakSubjects.split(',').map(s => s.trim()).filter(Boolean),
        strong_subjects: formData.strongSubjects.split(',').map(s => s.trim()).filter(Boolean)
      });
      router.push('/dashboard');
    } catch (err) {
      console.error('Failed to complete onboarding profile:', err);
      setIsSubmitting(false);
    }
  };

  const canProceed = () => {
    if (step === 0) return formData.firstName.trim().length > 0;
    if (step === 1) return formData.university.trim().length > 0;
    return true;
  };

  return (
    <div className="min-h-screen bg-zinc-950 text-white flex flex-col justify-between p-6 md:p-12 relative overflow-hidden font-sans">
      {/* Formal Ambient Glow */}
      <div className="absolute top-0 right-1/4 w-[600px] h-[600px] bg-orange-600/10 rounded-full blur-[140px] pointer-events-none" />
      <div className="absolute bottom-0 left-1/4 w-[600px] h-[600px] bg-amber-600/10 rounded-full blur-[140px] pointer-events-none" />

      {/* Top Header & Progress Indicator */}
      <div className="max-w-4xl mx-auto w-full z-10">
        <div className="flex items-center justify-between mb-8 border-b border-zinc-800 pb-4">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-orange-500/10 border border-orange-500/20 flex items-center justify-center text-orange-400 font-bold">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <span className="text-xs uppercase font-extrabold tracking-widest text-orange-500">Learnify AI</span>
              <h1 className="text-lg font-bold text-white">Engineering Onboarding</h1>
            </div>
          </div>
          <span className="text-xs font-semibold text-zinc-400">Step {step + 1} of {steps.length}</span>
        </div>

        {/* Step Progress Line */}
        <div className="w-full h-1 bg-zinc-850 rounded-full mb-10 overflow-hidden">
          <motion.div 
            className="h-full bg-gradient-to-r from-orange-500 to-amber-500"
            initial={{ width: 0 }}
            animate={{ width: `${((step + 1) / steps.length) * 100}%` }}
            transition={{ duration: 0.4 }}
          />
        </div>
      </div>

      {/* Wizard Content */}
      <div className="max-w-3xl mx-auto w-full z-10 my-auto">
        <AnimatePresence mode="wait">
          <motion.div
            key={step}
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -15 }}
            transition={{ duration: 0.3 }}
            className="glass-card p-8 md:p-12 rounded-3xl border border-zinc-800 bg-zinc-900/60 backdrop-blur-xl shadow-2xl"
          >
            <div className="mb-8">
              <span className="text-xs font-extrabold uppercase tracking-widest text-orange-400">{steps[step].subtitle}</span>
              <h2 className="text-2xl md:text-4xl font-extrabold text-white mt-1">{steps[step].title}</h2>
            </div>

            {/* STEP 0: Personal Name */}
            {step === 0 && (
              <div className="space-y-6">
                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">First Name</label>
                  <input
                    type="text"
                    value={formData.firstName}
                    onChange={e => updateField('firstName', e.target.value)}
                    placeholder="e.g. Alex"
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-3.5 text-white placeholder-zinc-600 focus:outline-none focus:border-orange-500 transition-all font-semibold"
                    autoFocus
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Last Name</label>
                  <input
                    type="text"
                    value={formData.lastName}
                    onChange={e => updateField('lastName', e.target.value)}
                    placeholder="e.g. Sharma"
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-3.5 text-white placeholder-zinc-600 focus:outline-none focus:border-orange-500 transition-all font-semibold"
                  />
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Education Category</label>
                    <select
                      value={educationCategory}
                      onChange={(e) => setEducationCategory(e.target.value)}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-3.5 text-white focus:outline-none focus:border-orange-500 font-semibold"
                    >
                      <option value="Primary School">Primary School</option>
                      <option value="Middle School">Middle School</option>
                      <option value="High School">High School</option>
                      <option value="Higher Secondary">Higher Secondary</option>
                      <option value="Diploma">Diploma</option>
                      <option value="Undergraduate">Undergraduate</option>
                      <option value="Postgraduate">Postgraduate</option>
                      <option value="Competitive Examination Preparation">Competitive Examination Preparation</option>
                      <option value="Professional Certification">Professional Certification</option>
                      <option value="Independent Learning">Independent Learning</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Preferred Explanation Level</label>
                    <select
                      value={preparationLevel}
                      onChange={(e) => setPreparationLevel(e.target.value)}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-3.5 text-white focus:outline-none focus:border-orange-500 font-semibold"
                    >
                      <option value="Very Easy">Very Easy</option>
                      <option value="Beginner">Beginner</option>
                      <option value="Intermediate">Intermediate</option>
                      <option value="Advanced">Advanced</option>
                      <option value="Expert">Expert</option>
                    </select>
                  </div>
                </div>
              </div>
            )}

            {/* STEP 1: College Selection */}
            {step === 1 && (
              <div className="space-y-6">
                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Enter College / University Name</label>
                  <div className="relative">
                    <Building2 className="absolute left-4 top-4 h-5 w-5 text-zinc-500" />
                    <input
                      type="text"
                      value={formData.university}
                      onChange={e => updateField('university', e.target.value)}
                      placeholder="e.g. Indian Institute of Technology Delhi"
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl pl-12 pr-4 py-3.5 text-white placeholder-zinc-600 focus:outline-none focus:border-orange-500 transition-all font-semibold"
                      autoFocus
                    />
                  </div>
                </div>

                <div>
                  <span className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-3">Popular Engineering Colleges:</span>
                  <div className="flex flex-wrap gap-2">
                    {popularColleges.map((college) => (
                      <button
                        key={college}
                        type="button"
                        onClick={() => updateField('university', college)}
                        className={`px-3 py-2 rounded-lg text-xs font-bold transition-all cursor-pointer border ${
                          formData.university === college
                            ? 'bg-orange-500 text-white border-orange-400 shadow-md'
                            : 'bg-zinc-950/80 border-zinc-800 text-zinc-300 hover:border-zinc-700'
                        }`}
                      >
                        {college}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* STEP 2: Branch & Semester */}
            {step === 2 && (
              <div className="space-y-6">
                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Engineering Branch</label>
                  <select
                    value={formData.branch}
                    onChange={e => updateField('branch', e.target.value)}
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-3.5 text-white focus:outline-none focus:border-orange-500 transition-all font-semibold cursor-pointer"
                  >
                    {engineeringBranches.map(b => (
                      <option key={b} value={b} className="bg-zinc-900 text-white">{b}</option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Semester (1 to 8)</label>
                    <select
                      value={formData.semester}
                      onChange={e => updateField('semester', Number(e.target.value))}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-3.5 text-white focus:outline-none focus:border-orange-500 transition-all font-semibold cursor-pointer"
                    >
                      {[1, 2, 3, 4, 5, 6, 7, 8].map(s => (
                        <option key={s} value={s} className="bg-zinc-900 text-white">Semester {s}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Year of Study</label>
                    <select
                      value={formData.year}
                      onChange={e => updateField('year', Number(e.target.value))}
                      className="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-3.5 text-white focus:outline-none focus:border-orange-500 transition-all font-semibold cursor-pointer"
                    >
                      {[1, 2, 3, 4].map(y => (
                        <option key={y} value={y} className="bg-zinc-900 text-white">Year {y}</option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>
            )}

            {/* STEP 3: Enrolled Course Codes */}
            {step === 3 && (
              <div className="space-y-6">
                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Current Course Codes / Subjects</label>
                  <p className="text-xs text-zinc-500 mb-3">AI will resolve course codes to standard subjects (e.g. CS301 -&gt; Data Structures)</p>
                  <textarea
                    rows={4}
                    value={formData.enrolledCourses}
                    onChange={e => updateField('enrolledCourses', e.target.value)}
                    placeholder="e.g. CS301 (Data Structures), EC204 (Signals), MA201 (Transform Calculus)"
                    className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-4 text-white placeholder-zinc-600 focus:outline-none focus:border-orange-500 transition-all font-semibold resize-none"
                  />
                </div>
              </div>
            )}

            {/* STEP 4: Weak & Strong Subjects */}
            {step === 4 && (
              <div className="space-y-6">
                <div>
                  <label className="block text-xs font-bold text-rose-400 uppercase tracking-wider mb-2">Weak Topics / Tough Subjects</label>
                  <input
                    type="text"
                    value={formData.weakSubjects}
                    onChange={e => updateField('weakSubjects', e.target.value)}
                    placeholder="e.g. Fourier Series, Heat Transfer, Dynamic Programming"
                    className="w-full bg-zinc-950 border border-rose-900/40 rounded-xl px-4 py-3.5 text-white placeholder-zinc-600 focus:outline-none focus:border-rose-500 transition-all font-semibold"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-emerald-400 uppercase tracking-wider mb-2">Strong Subjects</label>
                  <input
                    type="text"
                    value={formData.strongSubjects}
                    onChange={e => updateField('strongSubjects', e.target.value)}
                    placeholder="e.g. Logic Design, Object-Oriented Programming"
                    className="w-full bg-zinc-950 border border-emerald-900/40 rounded-xl px-4 py-3.5 text-white placeholder-zinc-600 focus:outline-none focus:border-emerald-500 transition-all font-semibold"
                  />
                </div>
              </div>
            )}

            {/* STEP 5: Career Goal & Hours */}
            {step === 5 && (
              <div className="space-y-6">
                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">Primary Career Objective</label>
                  <div className="space-y-2">
                    {careerGoalOptions.map(goal => (
                      <div
                        key={goal}
                        onClick={() => updateField('careerGoal', goal)}
                        className={`p-3.5 rounded-xl border text-sm font-semibold transition-all cursor-pointer flex justify-between items-center ${
                          formData.careerGoal === goal
                            ? 'bg-orange-500/10 border-orange-500 text-orange-400'
                            : 'bg-zinc-950 border-zinc-800 text-zinc-300 hover:border-zinc-700'
                        }`}
                      >
                        <span>{goal}</span>
                        {formData.careerGoal === goal && <Check className="h-4 w-4 text-orange-400" />}
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-2">
                    Daily Self-Study Budget: <span className="text-orange-400 font-extrabold">{formData.studyTime} Hours</span>
                  </label>
                  <input
                    type="range"
                    min={2}
                    max={10}
                    step={1}
                    value={formData.studyTime}
                    onChange={e => updateField('studyTime', Number(e.target.value))}
                    className="w-full accent-orange-500 cursor-pointer"
                  />
                </div>
              </div>
            )}

            {/* Wizard Navigation */}
            <div className="flex justify-between items-center mt-10 pt-6 border-t border-zinc-800/80">
              <button
                type="button"
                onClick={() => setStep(s => Math.max(0, s - 1))}
                disabled={step === 0}
                className="px-5 py-2.5 rounded-xl text-xs font-bold text-zinc-400 hover:text-white disabled:opacity-30 transition-all cursor-pointer"
              >
                Back
              </button>

              {step < steps.length - 1 ? (
                <button
                  type="button"
                  onClick={() => setStep(s => s + 1)}
                  disabled={!canProceed()}
                  className="px-6 py-3 bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white rounded-xl text-xs font-bold shadow-lg flex items-center gap-2 transition-all cursor-pointer disabled:opacity-50"
                >
                  Continue <ChevronRight className="h-4 w-4" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={handleFinish}
                  disabled={isSubmitting}
                  className="px-8 py-3.5 bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white rounded-xl text-sm font-extrabold shadow-xl flex items-center gap-2 transition-all cursor-pointer disabled:opacity-50"
                >
                  {isSubmitting ? 'Building Study Plan...' : 'Generate AI Dashboard'} <Sparkles className="h-4 w-4" />
                </button>
              )}
            </div>
          </motion.div>
        </AnimatePresence>
      </div>

      {/* Footer Branding */}
      <div className="max-w-4xl mx-auto w-full z-10 text-center text-xs text-zinc-500 mt-8">
        Tailored for Engineering Undergraduates • Powered by Gemini AI Vision & Academic Engine
      </div>
    </div>
  );
}
