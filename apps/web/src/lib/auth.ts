/**
 * Client-side auth utilities.
 * JWT tokens are stored in localStorage (demo mode).
 * For production, consider httpOnly cookies.
 */

import api from './api';

export interface AuthState {
  isAuthenticated: boolean;
  user: { user_id: string; email: string; role: string; display_name: string } | null;
}

export function isAuthenticated(): boolean {
  return !!api.getToken();
}

export async function getCurrentUser() {
  if (!isAuthenticated()) return null;
  try {
    return await api.getMe();
  } catch {
    api.clearToken();
    return null;
  }
}

export function logout(): void {
  api.logout();
  window.location.href = '/login';
}
