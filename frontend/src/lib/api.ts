const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export class APIClient {
  private baseURL: string;
  private token: string | null = null;

  constructor() {
    this.baseURL = API_BASE_URL;
    if (typeof window !== 'undefined') {
      this.token = localStorage.getItem('token');
    }
  }

  setToken(token: string) {
    this.token = token;
    if (typeof window !== 'undefined') {
      localStorage.setItem('token', token);
    }
  }

  clearToken() {
    this.token = null;
    if (typeof window !== 'undefined') {
      localStorage.removeItem('token');
    }
  }

  private async request(endpoint: string, options: RequestInit = {}) {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(options.headers as Record<string, string> || {}),
    };

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    const response = await fetch(`${this.baseURL}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Request failed' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return response.json();
  }

  // Auth
  async login(email: string, password: string) {
    const response = await this.request('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    this.setToken(response.access_token);
    return response;
  }

  async register(email: string, password: string) {
    return this.request('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
  }

  // Content Generation
  async generateContent(contentType: string, prompt: string, options: any = {}) {
    return this.request('/api/v1/content', {
      method: 'POST',
      body: JSON.stringify({
        format: contentType,
        ...options,
      }),
    });
  }

  // Research
  async startResearch(query: string, depth: string = 'quick') {
    return this.request('/api/v1/research', {
      method: 'POST',
      body: JSON.stringify({ query, depth }),
    });
  }

  async getResearchStatus(taskId: string) {
    return this.request(`/api/v1/research/${taskId}`);
  }

  async getReport(taskId: string) {
    return this.request(`/api/v1/research/${taskId}`);
  }

  // Content Management
  async listContent(params: any = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/api/v1/content?${query}`);
  }

  async getContent(id: string) {
    return this.request(`/api/v1/content/${id}`);
  }

  async updateContent(id: string, data: any) {
    return this.request(`/api/v1/content/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteContent(id: string) {
    return this.request(`/api/v1/content/${id}`, {
      method: 'DELETE',
    });
  }

  // Templates
  async listTemplates() {
    return this.request('/api/v1/templates');
  }

  async createTemplate(data: any) {
    return this.request('/api/v1/templates', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  // Brand Voice
  async getBrandVoice() {
    return this.request('/api/v1/brand-voice');
  }

  async updateBrandVoice(data: any) {
    return this.request('/api/v1/brand-voice', {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  // Analytics
  async getAnalytics(params: any = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/api/v1/analytics?${query}`);
  }

  async getAnalyticsOverview(days: number = 30) {
    return this.request(`/api/v1/analytics/overview?days=${days}`);
  }

  async getContentAnalytics(contentId: string, days: number = 30) {
    return this.request(`/api/v1/analytics/content/${contentId}?days=${days}`);
  }

  async recordEvent(contentId: string, eventType: string, count: number = 1) {
    return this.request(`/api/v1/analytics/content/${contentId}/event`, {
      method: 'POST',
      body: JSON.stringify({ event_type: eventType, count }),
    });
  }

  // Publishing
  async publishContent(contentId: string, platforms: string[]) {
    return this.request('/api/v1/publish', {
      method: 'POST',
      body: JSON.stringify({ content_id: contentId, platforms }),
    });
  }

  async publishToWordPress(contentId: string, status: string = 'draft', tags?: string[]) {
    return this.request(`/api/v1/publish/${contentId}/wordpress`, {
      method: 'POST',
      body: JSON.stringify({ platform: 'wordpress', status, tags }),
    });
  }

  async publishToMedium(contentId: string, status: string = 'draft', tags?: string[]) {
    return this.request(`/api/v1/publish/${contentId}/medium`, {
      method: 'POST',
      body: JSON.stringify({ platform: 'medium', status, tags }),
    });
  }

  async publishToGhost(contentId: string, status: string = 'draft', tags?: string[]) {
    return this.request(`/api/v1/publish/${contentId}/ghost`, {
      method: 'POST',
      body: JSON.stringify({ platform: 'ghost', status, tags }),
    });
  }

  async publishToDevTo(contentId: string, status: string = 'draft', tags?: string[]) {
    return this.request(`/api/v1/publish/${contentId}/devto`, {
      method: 'POST',
      body: JSON.stringify({ platform: 'devto', status, tags }),
    });
  }

  async getPublishLogs(contentId: string) {
    return this.request(`/api/v1/publish/${contentId}/logs`);
  }

  // Video Generation
  async generateVideo(contentId: string, style: string = 'professional') {
    return this.request('/api/v1/video/generate', {
      method: 'POST',
      body: JSON.stringify({ content_id: contentId, style }),
    });
  }

  async getVideoStatus(videoId: string) {
    return this.request(`/api/v1/video/${videoId}/status`);
  }

  // Podcast Generation
  async generatePodcast(contentId: string, voice: string = 'default', duration: number = 30) {
    return this.request('/api/v1/podcast/generate', {
      method: 'POST',
      body: JSON.stringify({ content_id: contentId, voice, duration }),
    });
  }

  async getPodcastStatus(podcastId: string) {
    return this.request(`/api/v1/podcast/${podcastId}/status`);
  }

  // Media Management
  async uploadMedia(file: File, type: string) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('type', type);

    const response = await fetch(`${this.baseURL}/api/v1/media/upload`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${this.token}`,
      },
      body: formData,
    });

    if (!response.ok) throw new Error('Upload failed');
    return response.json();
  }

  async listMedia(contentId?: string) {
    const endpoint = contentId ? `/api/v1/media/${contentId}` : '/api/v1/media';
    return this.request(endpoint);
  }

  async deleteMedia(mediaId: string) {
    return this.request(`/api/v1/media/${mediaId}`, {
      method: 'DELETE',
    });
  }

  async generateImage(contentId: string, prompt: string, type: string, platform?: string) {
    return this.request('/api/v1/media/generate-image', {
      method: 'POST',
      body: JSON.stringify({ content_id: contentId, prompt, type, platform }),
    });
  }

  async generateChart(contentId: string, chartType: string) {
    return this.request('/api/v1/media/generate-chart', {
      method: 'POST',
      body: JSON.stringify({ content_id: contentId, chart_type: chartType }),
    });
  }

  async generateInfographic(contentId: string, infographicType: string, orientation: string, themeId?: string) {
    return this.request('/api/v1/media/generate-infographic', {
      method: 'POST',
      body: JSON.stringify({
        content_id: contentId,
        infographic_type: infographicType,
        orientation,
        theme_id: themeId,
      }),
    });
  }

  // Brand Themes
  async getThemes() {
    return this.request('/api/v1/themes');
  }

  async createTheme(data: any) {
    return this.request('/api/v1/themes', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getTheme(themeId: string) {
    return this.request(`/api/v1/themes/${themeId}`);
  }

  async updateTheme(themeId: string, data: any) {
    return this.request(`/api/v1/themes/${themeId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteTheme(themeId: string) {
    return this.request(`/api/v1/themes/${themeId}`, {
      method: 'DELETE',
    });
  }

  async activateTheme(themeId: string) {
    return this.request(`/api/v1/themes/${themeId}/activate`, {
      method: 'POST',
    });
  }

  async generateTheme(brandName: string, brandTone: string, targetFormats: string[], researchTaskId?: string) {
    return this.request('/api/v1/themes/generate', {
      method: 'POST',
      body: JSON.stringify({
        brand_name: brandName,
        brand_tone: brandTone,
        target_formats: targetFormats,
        research_task_id: researchTaskId,
      }),
    });
  }

  // Calendar
  async getCalendar(startDate?: string, endDate?: string) {
    const params = new URLSearchParams();
    if (startDate) params.append('start_date', startDate);
    if (endDate) params.append('end_date', endDate);
    return this.request(`/api/v1/calendar?${params.toString()}`);
  }

  async scheduleContent(contentId: string, scheduledAt: string, platform: string) {
    return this.request('/api/v1/calendar/schedule', {
      method: 'POST',
      body: JSON.stringify({ content_id: contentId, scheduled_at: scheduledAt, platform }),
    });
  }

  async bulkSchedule(contentIds: string[], startDate: string, intervalHours: number, platform: string) {
    return this.request('/api/v1/calendar/bulk-schedule', {
      method: 'POST',
      body: JSON.stringify({
        content_ids: contentIds,
        start_date: startDate,
        interval_hours: intervalHours,
        platform,
      }),
    });
  }

  async rescheduleContent(contentId: string, newScheduledAt: string) {
    return this.request(`/api/v1/calendar/${contentId}/reschedule`, {
      method: 'PUT',
      body: JSON.stringify({ new_scheduled_at: newScheduledAt }),
    });
  }

  async unscheduleContent(contentId: string) {
    return this.request(`/api/v1/calendar/${contentId}/unschedule`, {
      method: 'DELETE',
    });
  }

  // SEO
  async analyzeSEO(content: string, title: string) {
    return this.request('/api/v1/seo/analyze', {
      method: 'POST',
      body: JSON.stringify({ content, title }),
    });
  }

  async getSEOSuggestions(contentId: string) {
    return this.request(`/api/v1/seo/${contentId}/suggestions`);
  }
}

export const apiClient = new APIClient();
