// Core type definitions for the Lindner Bid Intelligence frontend

export interface User {
  user_id: string;
  email: string;
  role: 'admin' | 'analyst' | 'viewer';
  display_name: string;
}

export interface Source {
  id: string;
  name: string;
  source_type: 'rss' | 'sitemap' | 'html_listing' | 'detail_page' | 'playwright';
  base_url: string;
  description: string;
  enabled: boolean;
  status: 'active' | 'paused' | 'error' | 'disabled';
  trust_level: number;
  schedule_cron: string;
  tags: string[];
  last_run: {
    last_run_at?: string;
    last_success_at?: string;
    last_error_message?: string;
    pages_crawled_last_run: number;
    new_opportunities_last_run: number;
    consecutive_failures: number;
  };
  created_at: string;
}

export interface Opportunity {
  id: string;
  source_id: string;
  source_name: string;
  source_url: string;
  title: string;
  issuer: string;
  issuer_type: string;
  bid_number: string;
  location_raw: string;
  city: string;
  state: string;
  country: string;
  due_date?: string;
  publish_date?: string;
  estimated_value?: number;
  estimated_value_raw: string;
  project_type: string;
  project_categories: string[];
  description: string;
  scope_text: string;
  qualification_requirements: string;
  status: 'new' | 'updated' | 'active' | 'closed' | 'expired' | 'awarded' | 'under_review';
  match_score?: number;
  match_priority?: 'critical' | 'high' | 'medium' | 'low' | 'none';
  attachments: Attachment[];
  contact: ContactInfo;
  detected_at: string;
  last_seen_at: string;
}

export interface Attachment {
  url: string;
  filename?: string;
  description?: string;
  gcs_path?: string;
  signed_url?: string;
  size_bytes?: number;
  downloaded: boolean;
}

export interface ContactInfo {
  name?: string;
  email?: string;
  phone?: string;
  organization?: string;
}

export interface MatchResult {
  id: string;
  opportunity_id: string;
  overall_score: number;
  confidence: number;
  priority: string;
  score_reasons: string[];
  exclusion_reasons: string[];
  flags: string[];
  hard_filter: {
    passed: boolean;
    failed_filters: string[];
  };
  soft_score: {
    keyword_score: number;
    geography_score: number;
    project_type_score: number;
    value_range_score: number;
    sector_score: number;
    semantic_score: number;
    evidence: EvidenceSnippet[];
  };
  ai_summary?: string;
  scored_at: string;
}

export interface OpportunityBrief {
  headline: string;
  executive_summary: string;
  why_fit: string[];
  risks: string[];
  next_steps: string[];
  grounded_facts: string[];
  source: 'adk' | 'fallback' | string;
}

export interface EvidenceSnippet {
  field: string;
  text: string;
  keywords_matched: string[];
  weight: number;
}

export interface AnalystReview {
  id: string;
  opportunity_id: string;
  analyst_id: string;
  analyst_name: string;
  action: string;
  notes: string;
  priority?: string;
  internal_rating?: number;
  created_at: string;
}

export interface CrawlRun {
  id: string;
  source_id: string;
  source_name: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'partial';
  started_at: string;
  completed_at?: string;
  duration_seconds?: number;
  stats: {
    pages_fetched: number;
    pages_failed: number;
    new_documents: number;
    updated_documents: number;
    duplicate_documents: number;
    attachments_downloaded: number;
  };
  error_message?: string;
}

export interface InterestProfile {
  id: string;
  name: string;
  version: string;
  geography: {
    include_states: string[];
    exclude_states: string[];
    include_countries: string[];
    state_weights: Record<string, number>;
  };
  min_project_value?: number;
  max_project_value?: number;
  primary_keywords: {
    name: string;
    keywords: string[];
    weight: number;
  };
  secondary_keywords: {
    name: string;
    keywords: string[];
    weight: number;
  };
  exclusion_keywords: string[];
  preferred_project_types: string[];
  score_weights: Record<string, number>;
}

export interface SystemStats {
  sources: { total: number; active: number };
  opportunities: { total: number; new: number; high_priority: number };
  crawl_runs: { total: number };
}
