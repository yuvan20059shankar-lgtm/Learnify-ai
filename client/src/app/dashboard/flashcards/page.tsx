'use client';

import { useState, useEffect } from 'react';
import api from '@/lib/api';
import { 
  Layers, RotateCw, CheckCircle, Brain, Sparkles, ChevronLeft, 
  ChevronRight, Plus, Loader2, Award, Clock, ArrowRight
} from 'lucide-react';

interface Flashcard {
  id: string;
  collection_id: string;
  question: string;
  answer: string;
  difficulty: string;
  box: number;
  repetitions: number;
  next_review?: string | null;
  created_at: string;
}

interface FlashcardCollection {
  id: string;
  title: string;
  description?: string | null;
}

export default function FlashcardsPage() {
  const [cards, setCards] = useState<Flashcard[]>([]);
  const [collections, setCollections] = useState<FlashcardCollection[]>([]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);
  const [reviewedCount, setReviewedCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [xpToast, setXpToast] = useState<string | null>(null);

  // Form State
  const [topic, setTopic] = useState('');
  const [subject, setSubject] = useState('Computer Networks');

  const fetchFlashcards = async () => {
    try {
      setLoading(true);
      const [cardsRes, colRes] = await Promise.all([
        api.get('/flashcards'),
        api.get('/flashcards/collections').catch(() => ({ data: [] }))
      ]);
      setCards(cardsRes.data);
      setCollections(colRes.data);
    } catch (err) {
      console.warn('Failed to load flashcards:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFlashcards();
  }, []);

  const handleNext = () => {
    setIsFlipped(false);
    setCurrentIdx((prev) => (prev + 1) % cards.length);
  };

  const handlePrev = () => {
    setIsFlipped(false);
    setCurrentIdx((prev) => (prev - 1 + cards.length) % cards.length);
  };

  const handleReviewRating = async (rating: number) => {
    if (cards.length === 0) return;
    const card = cards[currentIdx];

    try {
      const res = await api.patch(`/flashcards/${card.id}/review`, { rating });
      const updated = cards.map((c) => (c.id === card.id ? res.data : c));
      setCards(updated);
      setReviewedCount((r) => r + 1);

      setXpToast('+10 XP Active Recall Boost!');
      setTimeout(() => setXpToast(null), 2500);

      // Advance to next card
      handleNext();
    } catch (err) {
      console.error('Error recording review rating:', err);
    }
  };

  const handleGenerateCards = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!topic.trim()) return;

    try {
      setGenerating(true);
      const res = await api.post('/flashcards/generate', {
        subject,
        topic: topic.trim(),
        count: 5
      });
      setCards([...res.data, ...cards]);
      setCurrentIdx(0);
      setIsFlipped(false);
      setTopic('');
    } catch (err) {
      console.error('Error generating cards:', err);
    } finally {
      setGenerating(false);
    }
  };

  const currentCard = cards[currentIdx];

  return (
    <div className="space-y-8 max-w-4xl mx-auto pb-20">
      {/* Toast Notification */}
      {xpToast && (
        <div className="fixed bottom-6 right-6 z-50 bg-indigo-600 text-white px-5 py-3 rounded-2xl shadow-2xl flex items-center gap-3 animate-bounce border border-indigo-400/40">
          <Award className="h-5 w-5 text-amber-300" />
          <span className="font-semibold text-sm">{xpToast}</span>
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-bold text-orange-500 uppercase tracking-widest">Active Recall</span>
            <span className="text-zinc-600">•</span>
            <span className="text-xs font-semibold text-zinc-400">Leitner Spaced Repetition (Boxes 1-5)</span>
          </div>
          <h1 className="text-3xl font-extrabold text-white">AI Spaced Repetition Flashcards</h1>
        </div>

        <div className="bg-zinc-900 border border-zinc-800 px-4 py-2 rounded-2xl text-xs font-bold text-zinc-300 shadow-md">
          Reviewed Today: <span className="text-orange-400 font-extrabold text-sm">{reviewedCount}</span> cards
        </div>
      </div>

      {/* Generate Flashcards Accordion / Bar */}
      <div className="bg-zinc-900 border border-zinc-800 rounded-3xl p-5 shadow-xl">
        <form onSubmit={handleGenerateCards} className="flex flex-col sm:flex-row items-center gap-3">
          <div className="w-full sm:w-1/3">
            <select
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white focus:outline-none focus:border-orange-500"
            >
              <option>Computer Networks</option>
              <option>Algorithms & Complexity</option>
              <option>Operating Systems</option>
              <option>Database Management</option>
            </select>
          </div>

          <div className="w-full sm:flex-1">
            <input
              type="text"
              required
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g. TCP 3-Way Handshake, Master Theorem, B-Trees..."
              className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-2.5 text-xs text-white placeholder:text-zinc-600 focus:outline-none focus:border-orange-500"
            />
          </div>

          <button
            type="submit"
            disabled={generating || !topic.trim()}
            className="w-full sm:w-auto bg-orange-600 hover:bg-orange-500 disabled:opacity-50 text-white font-semibold px-5 py-2.5 rounded-xl transition-all shadow-md text-xs flex items-center justify-center gap-1.5 shrink-0"
          >
            {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            <span>Generate 5 Cards</span>
          </button>
        </form>
      </div>

      {loading ? (
        <div className="flex flex-col items-center justify-center py-20 text-zinc-500 gap-2">
          <Loader2 className="h-8 w-8 animate-spin text-orange-500" />
          <span className="text-xs">Loading flashcards from database...</span>
        </div>
      ) : cards.length === 0 ? (
        <div className="text-center py-20 border border-dashed border-zinc-800 rounded-3xl p-8">
          <Layers className="h-10 w-10 text-zinc-600 mx-auto mb-2" />
          <p className="text-zinc-400 text-sm font-semibold">No flashcards in your deck yet.</p>
          <p className="text-zinc-600 text-xs mt-1">Generate a set using the form above to begin active recall testing.</p>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="flex justify-between items-center text-xs font-bold text-zinc-400 px-2">
            <span>
              Card {currentIdx + 1} of {cards.length}
            </span>
            <div className="flex items-center gap-2">
              <span className="bg-zinc-800 text-zinc-300 px-2.5 py-0.5 rounded-full font-mono text-[11px]">
                Leitner Box {currentCard.box} / 5
              </span>
              <span className="text-orange-400 bg-orange-500/10 px-3 py-1 rounded-full border border-orange-500/20 text-xs">
                {currentCard.difficulty}
              </span>
            </div>
          </div>

          {/* 3D Flip Card */}
          <div
            onClick={() => setIsFlipped(!isFlipped)}
            className="rounded-3xl p-10 min-h-[340px] border border-zinc-800 bg-zinc-900/90 flex flex-col justify-between items-center text-center cursor-pointer shadow-2xl relative overflow-hidden transition-all hover:border-orange-500/40"
          >
            <div className="absolute top-0 right-0 w-48 h-48 bg-orange-500/5 rounded-full blur-3xl pointer-events-none" />

            <div className="w-full flex justify-between items-center text-xs font-bold text-zinc-500">
              <span className="tracking-wider">
                {isFlipped ? '💡 ANSWER' : '❓ QUESTION (Click anywhere to flip)'}
              </span>
              <RotateCw className="h-4 w-4 text-orange-400" />
            </div>

            <div className="my-auto max-w-xl py-6">
              <h3 className="text-xl md:text-2xl font-bold text-white leading-relaxed whitespace-pre-wrap">
                {isFlipped ? currentCard.answer : currentCard.question}
              </h3>
            </div>

            <div className="text-xs font-semibold text-zinc-500">
              {isFlipped ? 'Click card to review question' : 'Click card to reveal model answer'}
            </div>
          </div>

          {/* Spaced Repetition Rating Controls (When flipped) */}
          {isFlipped ? (
            <div className="space-y-2 p-4 bg-zinc-900 border border-zinc-800 rounded-2xl animate-fadeIn">
              <div className="text-center text-xs text-zinc-400 font-semibold mb-2">
                How well did you recall this answer? (Updates next spaced review interval)
              </div>
              <div className="grid grid-cols-5 gap-2">
                {[
                  { rating: 1, label: 'Again', desc: '12 hours', color: 'bg-rose-500/20 text-rose-300 border-rose-500/30' },
                  { rating: 2, label: 'Hard', desc: '1 day', color: 'bg-amber-500/20 text-amber-300 border-amber-500/30' },
                  { rating: 3, label: 'Good', desc: '3 days', color: 'bg-blue-500/20 text-blue-300 border-blue-500/30' },
                  { rating: 4, label: 'Easy', desc: '7 days', color: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30' },
                  { rating: 5, label: 'Mastered', desc: '30 days', color: 'bg-purple-500/20 text-purple-300 border-purple-500/30' }
                ].map((item) => (
                  <button
                    key={item.rating}
                    onClick={() => handleReviewRating(item.rating)}
                    className={`p-2.5 rounded-xl border text-center transition-all hover:scale-105 ${item.color}`}
                  >
                    <div className="text-xs font-bold">{item.label}</div>
                    <div className="text-[10px] opacity-75">{item.desc}</div>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            /* Navigation Controls */
            <div className="flex justify-between items-center pt-2">
              <button
                onClick={handlePrev}
                className="bg-zinc-900 border border-zinc-800 hover:bg-zinc-800 text-zinc-300 px-4 py-2.5 rounded-xl text-xs font-semibold flex items-center gap-2 transition-all shadow-md"
              >
                <ChevronLeft className="h-4 w-4" /> Previous Card
              </button>

              <button
                onClick={handleNext}
                className="bg-zinc-900 border border-zinc-800 hover:bg-zinc-800 text-zinc-300 px-4 py-2.5 rounded-xl text-xs font-semibold flex items-center gap-2 transition-all shadow-md"
              >
                Next Card <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
