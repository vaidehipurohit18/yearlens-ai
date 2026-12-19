export type EpistemicClassification =
  | 'FACT'
  | 'INTERPRETATION'
  | 'HYPOTHESIS'
  | 'INSUFFICIENT_EVIDENCE';

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    details?: unknown;
    request_id?: string;
  };
}

export interface UserSummary {
  id: string;
  email: string;
  full_name: string;
  is_demo_user: boolean;
}

export interface UserProfile extends UserSummary {
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface WorkspaceBrief {
  id: string;
  name: string;
  default_year: number;
  role: string;
  is_demo: boolean;
  is_synthetic: boolean;
}

export interface Workspace extends WorkspaceBrief {
  description: string | null;
  owner_user_id: string;
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  user: UserSummary;
  csrf_token: string;
  workspaces: WorkspaceBrief[];
  default_workspace_id: string | null;
}

export interface DataSource {
  id: string;
  workspace_id: string;
  name: string;
  source_type: string;
  description: string | null;
  is_synthetic: boolean;
  file_count: number;
  record_count: number;
  created_at: string;
  updated_at: string;
}

export interface UploadedFile {
  id: string;
  workspace_id: string;
  source_id: string;
  original_filename: string;
  safe_filename: string;
  content_type: string;
  extension: string;
  size_bytes: number;
  sha256_hash: string;
  processing_status: 'pending' | 'processing' | 'completed' | 'partial' | 'failed';
  record_count: number;
  skipped_count: number;
  extraction_errors: string[];
  extraction_warnings: string[];
  is_private: boolean;
  is_synthetic: boolean;
  created_at: string;
  updated_at: string;
}

export interface ExtractedRecord {
  id: string;
  workspace_id: string;
  source_id: string;
  uploaded_file_id: string | null;
  record_type: string;
  record_date: string | null;
  end_date: string | null;
  record_year: number | null;
  record_month: number | null;
  title: string;
  content: string;
  numeric_value: number | null;
  unit: string | null;
  currency: string | null;
  status: string | null;
  category: string | null;
  is_private: boolean;
  attributes: Record<string, unknown>;
  source_ref: string;
  extraction_status: string;
  is_synthetic: boolean;
  created_at: string;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface MonthlyMetric {
  id: string;
  year: number;
  month: number;
  data_status: 'has_data' | 'no_data' | 'incomplete' | 'confirmed_inactivity';
  total_records: number;
  journal_count: number;
  calendar_event_count: number;
  activity_count: number;
  achievement_count: number;
  project_milestone_count: number;
  completed_milestone_count: number;
  goal_count: number;
  completed_goal_count: number;
  postponed_goal_count: number;
  habit_count: number;
  reflection_count: number;
  expense_count: number;
  expense_total: number | null;
  source_types_present: string[];
  metrics_json: {
    expense_by_currency?: Record<string, number>;
    mixed_currencies?: boolean;
    distinct_sources?: number;
    partial_records?: number;
  };
}

export interface AnalyticsSummaryPayload {
  target_year: number;
  total_records: number;
  undated_record_count: number;
  distinct_source_count: number;
  months_with_data: number[];
  months_with_data_count: number;
  missing_months: number[];
  incomplete_months: number[];
  coverage_ratio: number;
  record_type_counts: Record<string, number>;
  achievement_count: number;
  goal_summary: {
    total: number;
    completed: number;
    postponed: number;
    completion_rate: number | null;
    repeatedly_postponed_count: number;
  };
  milestone_summary: {
    total: number;
    completed: number;
    completion_rate: number | null;
  };
  expense_summary: {
    record_count: number;
    records_with_valid_amount: number;
    missing_amount_count: number;
    single_currency_total: number | null;
    totals_by_currency: Record<string, number>;
    mixed_currencies: boolean;
  };
}

export interface AnalyticsPayload {
  target_year: number;
  summary: AnalyticsSummaryPayload;
  top_categories: { category: string; count: number }[];
  repeatedly_postponed_goals: {
    title: string;
    occurrences: number;
    is_repeatedly_postponed: boolean;
    months: number[];
    record_ids: string[];
    source_ids: string[];
  }[];
  expense_by_category: Record<string, Record<string, number>>;
  month_over_month_changes: {
    from_month: number;
    to_month: number;
    from_total: number;
    to_total: number;
    delta: number;
    pct_change: number;
  }[];
  anomalies: {
    month: number;
    total_records: number;
    mean_active_month: number;
    z_score: number;
    direction: 'spike' | 'dip';
    record_ids: string[];
  }[];
  ai_executive_summary?: string;
  ai_blind_spots?: string[];
  ai_missing_information?: string[];
}

export interface AnalysisRun {
  id: string;
  workspace_id: string;
  target_year: number;
  run_type: string;
  status: string;
  data_fingerprint: string;
  summary_payload: AnalyticsSummaryPayload;
  analytics_payload: AnalyticsPayload;
  ai_model: string | null;
  ai_status: string | null;
  ai_error: string | null;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  cached_from_run_id: string | null;
  created_at: string;
  completed_at: string | null;
  monthly_metrics: MonthlyMetric[];
}

export interface EvidenceItem {
  id: string;
  extracted_record_id: string;
  source_id: string;
  source_name: string | null;
  record_type: string | null;
  record_date: string | null;
  source_ref: string | null;
  excerpt: string;
  relevance_note: string;
  evidence_role: string;
}

export interface Insight {
  id: string;
  workspace_id: string;
  analysis_run_id: string | null;
  title: string;
  description: string;
  classification: EpistemicClassification;
  category: string;
  period_label: string;
  period_start: string | null;
  period_end: string | null;
  supporting_metric_ids: string[];
  source_ids: string[];
  evidence_count: number;
  confidence_level: 'high' | 'medium' | 'low' | 'insufficient';
  confidence_score: number;
  confidence_rationale: Record<string, unknown>;
  limitations: string[];
  is_private: boolean;
  generated_by: string;
  is_synthetic: boolean;
  supersedes_insight_id: string | null;
  created_at: string;
  evidence: EvidenceItem[];
}

export interface GenerateInsightsResponse {
  analysis_run_id: string;
  status: string;
  ai_status: string | null;
  ai_model: string | null;
  ai_error: string | null;
  insight_count: number;
  insights: Insight[];
}

export interface Message {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  classification: EpistemicClassification | null;
  cited_evidence_ids: string[];
  cited_source_ids: string[];
  limitations: string[];
  ai_model: string | null;
  ai_status: string | null;
  prompt_tokens: number;
  completion_tokens: number;
  created_at: string;
}

export interface Conversation {
  id: string;
  workspace_id: string;
  target_year: number;
  title: string;
  created_at: string;
  updated_at: string;
  messages: Message[];
}

export interface AskTurnResponse {
  user_message: Message;
  assistant_message: Message;
  follow_up_questions: string[];
}

export interface InsightFeedback {
  id: string;
  workspace_id: string;
  insight_id: string;
  challenge_type: 'inaccurate' | 'missing_context' | 'misinterpreted' | 'disagree';
  user_context: string;
  original_interpretation: string;
  original_classification: EpistemicClassification;
  revised_insight_id: string | null;
  revised_interpretation: string | null;
  revised_classification: EpistemicClassification | null;
  evidence_changes: {
    added_record_ids?: string[];
    removed_record_ids?: string[];
    unchanged_record_ids?: string[];
    what_changed?: string;
    what_remained_unchanged?: string;
    user_context_assessment?: string;
    user_context_verified_as_source?: boolean;
  };
  status: string;
  ai_model: string | null;
  ai_error: string | null;
  created_at: string;
  updated_at: string;
}

export interface PlanPriorityItem {
  title: string;
  rationale: string;
  referenced_insight_ids?: string[];
}

export interface MonthlyMilestoneItem {
  month: number;
  focus: string;
  milestone: string;
}

export interface RiskItem {
  risk: string;
  mitigation: string;
}

export interface ActionPlan {
  id: string;
  workspace_id: string;
  analysis_run_id: string | null;
  source_year: number;
  target_year: number;
  title: string;
  summary: string;
  priorities: PlanPriorityItem[];
  monthly_milestones: MonthlyMilestoneItem[];
  suggested_habits: string[];
  goals_to_continue: string[];
  goals_to_reconsider: string[];
  risks: RiskItem[];
  progress_indicators: string[];
  referenced_insight_ids: string[];
  generated_by: string;
  ai_model: string | null;
  limitations: string[];
  created_at: string;
  updated_at: string;
}

export interface Report {
  id: string;
  workspace_id: string;
  analysis_run_id: string | null;
  action_plan_id: string | null;
  target_year: number;
  title: string;
  exclude_private: boolean;
  size_bytes: number;
  sha256_hash: string;
  status: string;
  error_message: string | null;
  created_at: string;
}

export interface SignedDownloadResponse {
  report_id: string;
  download_url: string;
  expires_in_seconds: number;
}

export interface DemoStatus {
  exists: boolean;
  is_synthetic: boolean;
  workspace_id: string | null;
  default_year?: number;
  source_count: number;
  file_count: number;
  record_count: number;
  insight_count: number;
}

export interface DemoSeedResponse {
  workspace_id: string;
  is_synthetic: boolean;
  seeded_files: string[];
  skipped_existing_files: string[];
  analysis_run_id: string;
  summary: AnalyticsSummaryPayload;
  note: string;
}
