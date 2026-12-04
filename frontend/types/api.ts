export interface PageMeta {
  page: number;
  page_size: number;
  total: number;
  pages: number;
}

export interface Paginated<T> {
  items: T[];
  meta: PageMeta;
}

export interface ReviewOut {
  id: string;
  product_id: string;
  source: string;
  source_id: string;
  source_url: string | null;
  company: string | null;
  product: string | null;
  title: string | null;
  text: string;
  rating: number | null;
  author: string | null;
  published_at: string | null;
  collected_at: string;
  language: string;
  sentiment: string | null;
  sentiment_score: number | null;
  theme: string | null;
  problem: string | null;
  severity: string | null;
  feature: string | null;
  intent: string | null;
  confidence: number | null;
  evidence_strength: number | null;
  version: string | null;
  country: string | null;
  platform: string | null;
  helpful_count: number;
  is_duplicate: boolean;
  is_demo: boolean;
}

export interface ProductOut {
  id: string;
  slug: string;
  name: string;
  company: string;
  description: string | null;
  category: string | null;
  is_default: boolean;
  is_demo: boolean;
  created_at: string;
}

export interface ProductDetail extends ProductOut {
  review_count: number;
  theme_count: number;
  problem_count: number;
  event_count: number;
  avg_rating: number | null;
  sentiment_breakdown: Record<string, number>;
}

export interface ProblemOut {
  id: string;
  product_id: string;
  title: string;
  description: string | null;
  theme: string | null;
  severity: string | null;
  frequency: number;
  growth_rate: number;
  source_count: number;
  recency_score: number;
  evidence_strength: number;
  ai_confidence: number | null;
  first_seen: string | null;
  last_seen: string | null;
  status: string;
}

export interface ProblemDetail extends ProblemOut {
  source_breakdown: Record<string, number>;
  sample_evidence: ReviewOut[];
}

export interface ThemeAnalytics {
  id: string;
  product_id: string;
  slug: string;
  name: string;
  description: string | null;
  is_ai_generated: boolean;
  review_count: number;
  avg_sentiment_score: number | null;
  problem_count: number;
}

export interface ThemeDetail extends ThemeAnalytics {
  related_problems: ProblemOut[];
  sample_reviews: ReviewOut[];
}

export interface EventOut {
  id: string;
  product_id: string;
  title: string;
  description: string | null;
  event_type: string;
  published_at: string;
  source_url: string | null;
  source_name: string | null;
  is_demo: boolean;
}

export interface OverviewResponse {
  product_id: string;
  total_feedback: number;
  feedback_growth_pct: number | null;
  sentiment_breakdown: Record<string, number>;
  top_themes: { theme: string; count: number }[];
  emerging_problems_count: number;
  source_distribution: Record<string, number>;
  recent_feedback: ReviewOut[];
  recent_events: EventOut[];
  avg_rating: number | null;
}

export interface TrendPoint {
  date: string;
  total: number;
  positive: number;
  negative: number;
  neutral: number;
  mixed: number;
}

export interface TrendsResponse {
  product_id: string;
  interval: string;
  points: TrendPoint[];
}

export interface SourceBreakdownItem {
  source: string;
  total: number;
  sentiment_breakdown: Record<string, number>;
  avg_rating: number | null;
  top_theme: string | null;
  growth_pct: number | null;
}

export interface SourcesResponse {
  product_id: string;
  sources: SourceBreakdownItem[];
}

export interface ThemeAnalyticsItem {
  theme: string;
  review_count: number;
  avg_sentiment_score: number | null;
  growth_pct: number | null;
}

export interface ThemesAnalyticsResponse {
  product_id: string;
  themes: ThemeAnalyticsItem[];
}

export interface ProblemsAnalyticsResponse {
  product_id: string;
  problems: ProblemOut[];
}

export interface SearchResponse {
  product_id: string | null;
  query: string | null;
  mode: string;
  meta: PageMeta;
  items: ReviewOut[];
}

export interface PeriodStats {
  start: string;
  end: string;
  days: number;
  count: number;
  per_day: number;
  negative_pct: number;
  avg_rating: number | null;
}

export interface ChangeItem {
  label: string;
  before: number;
  after: number;
  delta: number;
}

export interface EventComparison {
  event: EventOut;
  window_days: number;
  window_complete: boolean;
  before: PeriodStats;
  after: PeriodStats;
  theme_changes: ChangeItem[];
  problem_changes: ChangeItem[];
  statement: string;
}

export interface SourceInfo {
  name: string;
  display_name: string;
  support_level: string;
  enabled: boolean;
  requires_credentials: boolean;
  description: string | null;
  status: string;
  message: string;
  configuration_required: string[];
  review_count: number;
}

export interface CountItem {
  label: string;
  count: number;
}

export interface SourceTrendPoint {
  date: string;
  total: number;
  negative: number;
}

export interface SourceDetail {
  source: string;
  days: number;
  total: number;
  themes: CountItem[];
  problems: CountItem[];
  trend: SourceTrendPoint[];
}

export interface FilterOptions {
  sources: string[];
  themes: string[];
  problems: string[];
  languages: string[];
  versions: string[];
  platforms: string[];
  countries: string[];
}

export interface WeekPoint {
  week: string;
  count: number;
  negative: number;
}

export interface ExploreBreakdown {
  total: number;
  demo_count: number;
  source_breakdown: Record<string, number>;
  theme_breakdown: Record<string, number>;
  sentiment_breakdown: Record<string, number>;
  weekly: WeekPoint[];
  first_published: string | null;
  last_published: string | null;
}

export interface CopilotChatResponse {
  answer: string;
  key_findings: string[];
  evidence: ReviewOut[];
  sources: string[];
  limitations: string[];
  tools_used: string[];
  ai_used: boolean;
  insufficient_evidence: boolean;
  request_id: string | null;
}

export interface HealthResponse {
  status: string;
  version: string;
  environment: string;
  uptime_seconds: number;
  database: {
    configured: boolean;
    connected: boolean;
    pgvector: boolean;
    vector_dimension: number | null;
    vector_dimension_matches: boolean;
    tables_expected: number;
    tables_present: number;
    missing_tables: string[];
    error: string | null;
  };
  features: {
    gemini_configured: boolean;
    embedding_model: string;
    embedding_dimension: number;
    logfire_configured: boolean;
  };
}