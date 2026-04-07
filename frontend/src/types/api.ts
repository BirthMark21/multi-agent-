export type TaskStatus = "pending" | "running" | "completed" | "failed" | "cancelled";
export type ResearchDepth = "quick" | "deep";
export type ContentFormat =
  | "blog"
  | "social_twitter"
  | "social_linkedin"
  | "social_instagram"
  | "social_facebook"
  | "video_script"
  | "newsletter"
  | "presentation"
  | "landing_page"
  | "ad_copy_google"
  | "ad_copy_facebook"
  | "ad_copy_linkedin"
  | "twitter_thread"
  | "linkedin_carousel"
  | "instagram_carousel"
  | "summary"
  | "excerpt"
  | "tldr";

export type ContentStatus = "draft" | "review" | "scheduled" | "published";
export type ContentTone = "professional" | "casual" | "technical" | "friendly" | "humorous";

export interface ResearchTask {
  id: string;
  query: string;
  status: TaskStatus;
  depth: ResearchDepth;
  model_used?: string;
  created_at: string;
  completed_at?: string;
}

export interface Citation {
  source_url: string;
  title: string;
  excerpt: string;
  credibility_score: number;
}

export interface ReportSection {
  heading: string;
  content: string;
  citations: Citation[];
}

export interface Report {
  id: string;
  task_id: string;
  title: string;
  summary: string;
  sections: ReportSection[];
  version: number;
  export_url?: string;
  created_at: string;
}

export interface ContentPiece {
  id: string;
  research_task_id?: string;
  title: string;
  content: string;
  format: ContentFormat;
  status: ContentStatus;
  tone?: ContentTone;
  seo_score?: number;
  readability_score?: number;
  scheduled_at?: string;
  published_at?: string;
  platform?: string;
  external_url?: string;
  created_at: string;
  updated_at: string;
}

export interface ContentTemplate {
  id: string;
  name: string;
  format: ContentFormat;
  structure: Record<string, any>;
  placeholders?: Record<string, any>;
  example?: string;
}

export interface MediaAsset {
  id: string;
  content_id: string;
  type: "featured_image" | "thumbnail" | "social_image" | "chart" | "infographic";
  url: string;
  alt_text?: string;
  prompt?: string;
  model_used?: string;
  created_at: string;
}

export interface SEOAnalysis {
  keywords: Array<{ keyword: string; score: number }>;
  readability_score: {
    flesch_reading_ease: number;
    flesch_kincaid_grade: number;
    gunning_fog: number;
    automated_readability_index: number;
    coleman_liau_index: number;
  };
  word_count: number;
  meta_description: string;
  heading_structure: Record<string, number>;
  keyword_density: Record<string, number>;
  internal_links: string[];
  external_links: string[];
}

export interface BrandVoice {
  id: string;
  name: string;
  tone: ContentTone;
  sample_count: number;
  active: boolean;
  model_path?: string;
  created_at: string;
}

export interface CalendarItem {
  id: string;
  title: string;
  format: ContentFormat;
  status: ContentStatus;
  platform?: string;
  scheduled_at?: string;
  published_at?: string;
}

export interface AnalyticsOverview {
  period_days: number;
  total_views: number;
  total_clicks: number;
  total_shares: number;
  total_content: number;
  top_content: Array<{
    id: string;
    title: string;
    format: string;
    views: number;
    clicks: number;
    shares: number;
  }>;
}

export interface PublishLog {
  id: string;
  platform: string;
  status: "success" | "failed" | "pending";
  external_id?: string;
  published_at?: string;
  error?: string;
  created_at: string;
}

export interface Collaboration {
  id: string;
  content_id: string;
  user_id: string;
  role: "writer" | "editor" | "reviewer" | "viewer";
  comment?: string;
  status?: "pending" | "approved" | "rejected";
  created_at: string;
}

export interface AgentProgress {
  agent: string;
  message: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}
