import apiClient from "./api-client";
import type {
  ContentPiece,
  ContentTemplate,
  MediaAsset,
  SEOAnalysis,
  BrandVoice,
  CalendarItem,
  AnalyticsOverview,
  PublishLog,
  ContentFormat,
  ContentTone,
} from "@/types/api";

// ─── Content ────────────────────────────────────────────────────────────────

export const contentApi = {
  generate: (payload: {
    research_task_id: string;
    format: ContentFormat;
    tone?: ContentTone;
    target_length?: number;
    keywords?: string[];
    platform?: string;
  }) => apiClient.post<ContentPiece & { seo_analysis: SEOAnalysis }>("/content", payload),

  list: (params?: { format?: string; status?: string; skip?: number; limit?: number }) =>
    apiClient.get<{ content: ContentPiece[]; total: number }>("/content", { params }),

  get: (id: string) => apiClient.get<ContentPiece>(`/content/${id}`),

  update: (id: string, payload: Partial<Pick<ContentPiece, "title" | "content" | "status" | "tone">>) =>
    apiClient.put(`/content/${id}`, payload),

  delete: (id: string) => apiClient.delete(`/content/${id}`),

  repurpose: (id: string, targetFormat: ContentFormat) =>
    apiClient.post<ContentPiece>(`/content/${id}/repurpose`, null, {
      params: { target_format: targetFormat },
    }),

  schedule: (id: string, scheduledAt: string, platform: string) =>
    apiClient.post(`/content/${id}/schedule`, { scheduled_at: scheduledAt, platform }),

  publishNow: (id: string, platform: string) =>
    apiClient.post(`/content/${id}/publish`, null, { params: { platform } }),

  export: (id: string, format: "markdown" | "docx" | "html" | "json") =>
    apiClient.get(`/content/${id}/export`, {
      params: { format },
      responseType: "blob",
    }),
};

// ─── Templates ──────────────────────────────────────────────────────────────

export const templatesApi = {
  list: (format?: string) =>
    apiClient.get<{ templates: ContentTemplate[] }>("/templates", {
      params: format ? { format } : {},
    }),

  get: (id: string) => apiClient.get<ContentTemplate>(`/templates/${id}`),

  create: (payload: {
    name: string;
    format: ContentFormat;
    structure: Record<string, any>;
    placeholders?: Record<string, any>;
    example?: string;
  }) => apiClient.post<ContentTemplate>("/templates", payload),
};

// ─── Media ───────────────────────────────────────────────────────────────────

export const mediaApi = {
  generateImage: (payload: {
    content_id: string;
    prompt: string;
    type?: "featured_image" | "thumbnail" | "social_image";
    platform?: string;
  }) => apiClient.post<MediaAsset>("/media/generate-image", payload),

  generateChart: (payload: { content_id: string; chart_type?: "bar" | "line" | "pie" }) =>
    apiClient.post("/media/generate-chart", payload),

  list: (contentId: string) =>
    apiClient.get<{ assets: MediaAsset[] }>(`/media/${contentId}`),
};

// ─── SEO ─────────────────────────────────────────────────────────────────────

export const seoApi = {
  analyze: (content: string, title?: string) =>
    apiClient.post<SEOAnalysis>("/seo/analyze", { content, title }),

  analyzeContent: (contentId: string) =>
    apiClient.post<SEOAnalysis>(`/seo/analyze/${contentId}`),

  keywords: (content: string, maxKeywords?: number) =>
    apiClient.post<{ keywords: Array<{ keyword: string; score: number }> }>("/seo/keywords", {
      content,
      max_keywords: maxKeywords ?? 20,
    }),

  altText: (imageDescription: string, context?: string) =>
    apiClient.post<{ alt_text: string }>("/seo/alt-text", {
      image_description: imageDescription,
      context,
    }),

  get: (contentId: string) => apiClient.get<SEOAnalysis>(`/seo/${contentId}`),
};

// ─── Calendar ────────────────────────────────────────────────────────────────

export const calendarApi = {
  get: (startDate?: string, endDate?: string) =>
    apiClient.get<{ items: CalendarItem[]; start_date: string; end_date: string }>("/calendar", {
      params: { start_date: startDate, end_date: endDate },
    }),

  schedule: (contentId: string, scheduledAt: string, platform: string) =>
    apiClient.post("/calendar/schedule", {
      content_id: contentId,
      scheduled_at: scheduledAt,
      platform,
    }),

  bulkSchedule: (payload: {
    content_ids: string[];
    start_date: string;
    interval_hours: number;
    platform: string;
  }) => apiClient.post("/calendar/bulk-schedule", payload),

  reschedule: (contentId: string, newScheduledAt: string) =>
    apiClient.put(`/calendar/${contentId}/reschedule`, { new_scheduled_at: newScheduledAt }),

  unschedule: (contentId: string) =>
    apiClient.delete(`/calendar/${contentId}/unschedule`),
};

// ─── Analytics ───────────────────────────────────────────────────────────────

export const analyticsApi = {
  overview: (days?: number) =>
    apiClient.get<AnalyticsOverview>("/analytics/overview", { params: { days } }),

  content: (contentId: string, days?: number) =>
    apiClient.get(`/analytics/content/${contentId}`, { params: { days } }),

  recordEvent: (contentId: string, eventType: "view" | "click" | "share" | "conversion", count = 1) =>
    apiClient.post(`/analytics/content/${contentId}/event`, { event_type: eventType, count }),
};

// ─── Brand Voice ─────────────────────────────────────────────────────────────

export const brandApi = {
  list: () => apiClient.get<{ brand_voices: BrandVoice[] }>("/brand"),

  uploadSamples: (payload: { name: string; tone: ContentTone; sample_texts: string[] }) =>
    apiClient.post<BrandVoice>("/brand/upload-samples", payload),

  fineTune: (id: string) => apiClient.post(`/brand/${id}/fine-tune`),

  activate: (id: string) => apiClient.post(`/brand/${id}/activate`),

  delete: (id: string) => apiClient.delete(`/brand/${id}`),

  status: () => apiClient.get("/brand/status"),
};

// ─── Publish ─────────────────────────────────────────────────────────────────

export const publishApi = {
  toWordPress: (contentId: string, payload: { status: string; tags?: string[] }) =>
    apiClient.post(`/publish/${contentId}/wordpress`, payload),

  toMedium: (contentId: string, payload: { status: string; tags?: string[] }) =>
    apiClient.post(`/publish/${contentId}/medium`, payload),

  toGhost: (contentId: string, payload: { status: string; tags?: string[] }) =>
    apiClient.post(`/publish/${contentId}/ghost`, payload),

  toDevTo: (contentId: string, payload: { status: string; tags?: string[] }) =>
    apiClient.post(`/publish/${contentId}/devto`, payload),

  logs: (contentId: string) =>
    apiClient.get<{ logs: PublishLog[] }>(`/publish/${contentId}/logs`),
};
