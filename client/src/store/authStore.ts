import { create } from 'zustand';

export interface User {
  id: string;
  email: string;
  role?: string; // 'student' | 'admin'
  first_name?: string;
  last_name?: string;
  university?: string;
  branch?: string;
  semester?: number;
  profile?: any;
}

interface AuthState {
  user: User | null;
  token: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  hydrated: boolean;
  isAuthModalOpen: boolean;
  hydrate: () => void;
  openAuthModal: () => void;
  closeAuthModal: () => void;
  setAuth: (user: User, token: string, refreshToken?: string | null) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: null,
  refreshToken: null,
  isAuthenticated: false,
  hydrated: false,
  isAuthModalOpen: false,

  hydrate: () => {
    if (typeof window === 'undefined') return;
    const savedToken = localStorage.getItem('token');
    const savedRefreshToken = localStorage.getItem('refresh_token');
    let savedUser: User | null = null;
    try {
      const raw = localStorage.getItem('user');
      if (raw) savedUser = JSON.parse(raw);
    } catch {
      savedUser = null;
    }
    set({
      user: savedUser,
      token: savedToken,
      refreshToken: savedRefreshToken,
      isAuthenticated: !!savedToken,
      hydrated: true,
    });
  },

  openAuthModal: () => set({ isAuthModalOpen: true }),
  closeAuthModal: () => set({ isAuthModalOpen: false }),

  setAuth: (user, token, refreshToken) => {
    if (typeof window !== 'undefined') {
      localStorage.setItem('token', token);
      localStorage.setItem('user', JSON.stringify(user));
      if (refreshToken) {
        localStorage.setItem('refresh_token', refreshToken);
      }
    }
    set((state) => ({
      user,
      token,
      refreshToken: refreshToken !== undefined ? refreshToken : state.refreshToken,
      isAuthenticated: true,
      hydrated: true,
      isAuthModalOpen: false,
    }));
  },

  logout: () => {
    if (typeof window !== 'undefined') {
      localStorage.removeItem('token');
      localStorage.removeItem('refresh_token');
      localStorage.removeItem('user');
    }
    set({ user: null, token: null, refreshToken: null, isAuthenticated: false });
  },
}));
