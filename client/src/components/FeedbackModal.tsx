'use client';

import React, { useState } from 'react';
import api, { getApiErrorMessage } from '@/lib/api';
import { MessageSquarePlus, X, Star, Loader2, CheckCircle2 } from 'lucide-react';

const FEATURE_OPTIONS = [
  { key: 'ai_tutor', label: 'Universal AI Tutor 24/7' },
  { key: 'personalized_learning', label: 'Personalized Learning' },
  { key: 'study_planner', label: 'AI Study Planner' },
  { key: 'notes_generator', label: 'AI Notes Generator' },
  { key: 'pdf_assistant', label: 'AI PDF Assistant' },
  { key: 'question_generator', label: 'AI Question Generator' },
  { key: 'problem_solver', label: 'AI Problem Solver' },
  { key: 'voice_image', label: 'Voice & Image Learning' },
  { key: 'progress_tracker', label: 'Smart Progress Tracker' },
  { key: 'recommendations', label: 'AI Learning Recommendations' },
];

const FEEDBACK_TYPES = [
  { id: 'helpful', label: 'Helpful' },
  { id: 'not_helpful', label: 'Not Helpful' },
  { id: 'incorrect', label: 'Incorrect / Irrelevant AI' },
  { id: 'suggestion', label: 'Suggestion' },
  { id: 'technical_issue', label: 'Technical Problem' },
];

export function FeedbackButton({ currentPath }: { currentPath: string }) {
  const inferFeature = () => {
    if (currentPath.includes('/chat')) return 'ai_tutor';
    if (currentPath.includes('/personalized-learning')) return 'personalized_learning';
    if (currentPath.includes('/tasks')) return 'study_planner';
    if (currentPath.includes('/notes')) return 'notes_generator';
    if (currentPath.includes('/documents')) return 'pdf_assistant';
    if (currentPath.includes('/questions')) return 'question_generator';
    if (currentPath.includes('/problem-solver')) return 'problem_solver';
    if (currentPath.includes('/voice-image')) return 'voice_image';
    if (currentPath.includes('/learning-brain')) return 'progress_tracker';
    if (currentPath.includes('/recommendations')) return 'recommendations';
    return 'ai_tutor';
  };

  const [open, setOpen] = useState(false);
  const [featureKey, setFeatureKey] = useState(inferFeature);
  const [feedbackType, setFeedbackType] = useState('helpful');
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleOpen = () => {
    setFeatureKey(inferFeature());
    setSubmitted(false);
    setError(null);
    setOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await api.post('/feedback', {
        feature_key: featureKey,
        rating,
        helpful: feedbackType === 'helpful' ? true : feedbackType === 'not_helpful' ? false : rating >= 3,
        feedback_type: feedbackType,
        comment: comment.trim() || null,
      });
      setSubmitted(true);
      setComment('');
      setTimeout(() => setOpen(false), 1200);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Could not submit feedback.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <button
        type="button"
        onClick={handleOpen}
        className="w-full flex items-center gap-3 px-3.5 py-2 text-[var(--muted)] hover:text-[#FF6B5E] hover:bg-[var(--accent-soft)] rounded-xl transition-all font-semibold text-xs cursor-pointer"
      >
        <MessageSquarePlus className="h-3.5 w-3.5" />
        <span>Send Feedback</span>
      </button>

      {open && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div
            className="w-full max-w-md rounded-2xl border p-5 space-y-4"
            style={{
              background: 'var(--surface)',
              borderColor: 'var(--border)',
              color: 'var(--foreground)',
            }}
          >
            <div className="flex items-center justify-between border-b pb-3" style={{ borderColor: 'var(--border)' }}>
              <h3 className="font-bold text-sm flex items-center gap-2">
                <MessageSquarePlus className="w-4 h-4" style={{ color: 'var(--accent)' }} />
                Share Feature Feedback
              </h3>
              <button type="button" onClick={() => setOpen(false)} className="opacity-70 hover:opacity-100">
                <X className="w-4 h-4" />
              </button>
            </div>

            {submitted ? (
              <div className="py-8 text-center space-y-2 text-xs">
                <CheckCircle2 className="w-8 h-8 text-emerald-500 mx-auto" />
                <p className="font-semibold">Thank you! Your feedback has been recorded.</p>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-3 text-xs">
                <div>
                  <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
                    Feature
                  </label>
                  <select
                    value={featureKey}
                    onChange={(e) => setFeatureKey(e.target.value)}
                    className="w-full rounded-xl border px-3 py-2"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)', color: 'var(--foreground)' }}
                  >
                    {FEATURE_OPTIONS.map((f) => (
                      <option key={f.key} value={f.key}>
                        {f.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
                    Feedback Type
                  </label>
                  <div className="flex flex-wrap gap-1.5">
                    {FEEDBACK_TYPES.map((ft) => (
                      <button
                        key={ft.id}
                        type="button"
                        onClick={() => setFeedbackType(ft.id)}
                        className="px-2.5 py-1 rounded-lg border font-medium"
                        style={{
                          background: feedbackType === ft.id ? 'var(--accent)' : 'var(--surface-elevated)',
                          borderColor: feedbackType === ft.id ? 'var(--accent)' : 'var(--border)',
                          color: feedbackType === ft.id ? '#FFFFFF' : 'var(--foreground)',
                        }}
                      >
                        {ft.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
                    Rating ({rating}/5)
                  </label>
                  <div className="flex gap-1.5">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <button key={star} type="button" onClick={() => setRating(star)}>
                        <Star
                          className="w-5 h-5"
                          style={{
                            color: star <= rating ? '#FF6B5E' : 'var(--muted)',
                            fill: star <= rating ? '#FF6B5E' : 'none',
                          }}
                        />
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block mb-1 font-medium" style={{ color: 'var(--muted)' }}>
                    Details / Suggestion (optional)
                  </label>
                  <textarea
                    rows={3}
                    value={comment}
                    onChange={(e) => setComment(e.target.value)}
                    placeholder="Describe what worked well, an incorrect answer, or a technical issue..."
                    className="w-full rounded-xl border p-2.5"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)', color: 'var(--foreground)' }}
                  />
                </div>

                {error && <p className="text-red-500">{error}</p>}

                <div className="flex justify-end gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => setOpen(false)}
                    className="px-3.5 py-2 rounded-xl border font-medium"
                    style={{ background: 'var(--surface-elevated)', borderColor: 'var(--border)' }}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="px-4 py-2 rounded-xl text-white font-semibold inline-flex items-center gap-1.5"
                    style={{ background: 'var(--accent)' }}
                  >
                    {submitting && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                    Submit Feedback
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </>
  );
}
