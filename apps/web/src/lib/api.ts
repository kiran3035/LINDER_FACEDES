/**
 * API client for the Lindner Bid Intelligence backend.
 * All requests automatically attach the JWT Bearer token.
 */

import axios, { AxiosInstance, AxiosError } from 'axios';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: `${API_BASE}/api/v1`,
      timeout: 30000,
      headers: { 'Content-Type': 'application/json' },
    });

    // Auto-attach JWT token
    this.client.interceptors.request.use((config) => {
      const token = this.getToken();
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    });

    // Handle 401 globally
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        if (error.response?.status === 401) {
          this.clearToken();
          if (typeof window !== 'undefined') {
            window.location.href = '/login';
          }
        }
        return Promise.reject(error);
      }
    );
  }

  // ---- Token management ----
  getToken(): string | null {
    if (typeof window === 'undefined') return null;
    return localStorage.getItem('access_token');
  }

  setToken(token: string): void {
    localStorage.setItem('access_token', token);
  }

  clearToken(): void {
    localStorage.removeItem('access_token');
  }

  // ---- Auth ----
  async login(email: string, password: string) {
    const res = await this.client.post('/auth/login', { email, password });
    this.setToken(res.data.access_token);
    return res.data;
  }

  async getMe() {
    const res = await this.client.get('/auth/me');
    return res.data;
  }

  logout() {
    this.clearToken();
  }

  // ---- Sources ----
  async getSources() {
    const res = await this.client.get('/sources');
    return res.data;
  }

  async getSource(id: string) {
    const res = await this.client.get(`/sources/${id}`);
    return res.data;
  }

  async createSource(data: Record<string, unknown>) {
    const res = await this.client.post('/sources', data);
    return res.data;
  }

  async updateSource(id: string, data: Record<string, unknown>) {
    const res = await this.client.patch(`/sources/${id}`, data);
    return res.data;
  }

  async deleteSource(id: string) {
    await this.client.delete(`/sources/${id}`);
  }

  // ---- Opportunities ----
  async getOpportunities(params?: Record<string, unknown>) {
    const res = await this.client.get('/opportunities', { params });
    return res.data;
  }

  async getOpportunity(id: string) {
    const res = await this.client.get(`/opportunities/${id}`);
    return res.data;
  }

  async getOpportunityVersions(id: string) {
    const res = await this.client.get(`/opportunities/${id}/versions`);
    return res.data;
  }

  async getOpportunityBrief(id: string) {
    const res = await this.client.get(`/opportunities/${id}/brief`);
    return res.data;
  }

  // ---- Matches ----
  async getMatches(params?: Record<string, unknown>) {
    const res = await this.client.get('/matches', { params });
    return res.data;
  }

  async getMatchSummary() {
    const res = await this.client.get('/matches/summary');
    return res.data;
  }

  // ---- Reviews ----
  async submitReview(opportunityId: string, data: Record<string, unknown>) {
    const res = await this.client.post(`/opportunities/${opportunityId}/review`, data);
    return res.data;
  }

  async getReviews(opportunityId: string) {
    const res = await this.client.get(`/opportunities/${opportunityId}/reviews`);
    return res.data;
  }

  // ---- Settings ----
  async getProfile() {
    const res = await this.client.get('/settings/profile');
    return res.data;
  }

  async updateProfile(data: Record<string, unknown>) {
    const res = await this.client.put('/settings/profile', data);
    return res.data;
  }

  async getStats() {
    const res = await this.client.get('/settings/stats');
    return res.data;
  }

  // ---- Alerts ----
  async getAlerts(params?: Record<string, unknown>) {
    const res = await this.client.get('/alerts', { params });
    return res.data;
  }

  // ---- Crawls ----
  async triggerCrawl(sourceId?: string) {
    const res = await this.client.post('/crawls/trigger', { source_id: sourceId });
    return res.data;
  }

  async getCrawlRuns(params?: Record<string, unknown>) {
    const res = await this.client.get('/crawls', { params });
    return res.data;
  }
}

export const api = new ApiClient();
export default api;
