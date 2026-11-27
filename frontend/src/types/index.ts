export interface UserInfo {
  id: string;
  username: string;
  email: string;
  email_verified?: boolean;
  created_at: string;
}

export interface Project {
  id: string;
  name: string;
  project_type: string;
  description: string;
  status: string;
  file_count: number;
  created_at: string;
  updated_at: string;
}

export interface FileItem {
  id: string;
  project_id: string | null;
  original_name: string;
  mime_type: string;
  file_size: number;
  sha256: string;
  source_file_id: string | null;
  created_at: string;
}

export type JobStatus =
  | "CREATED"
  | "QUEUED"
  | "RUNNING"
  | "WAITING_CONFIRMATION"
  | "SUCCEEDED"
  | "FAILED"
  | "CANCELLED";

export interface JobInfo {
  id: string;
  project_id: string | null;
  job_type: string;
  status: JobStatus;
  progress: number;
  result_data: Record<string, any> | null;
  error_message: string;
  retry_count: number;
  created_at: string;
  completed_at: string | null;
}

export interface FontStyle {
  east_asia?: string | null;
  latin?: string | null;
  size_pt?: number | null;
  bold?: boolean | null;
  color?: string | null;
}

export interface ParagraphStyle {
  alignment?: string | null;
  line_spacing_multiple?: number | null;
  line_spacing_pt?: number | null;
  before_pt?: number | null;
  after_pt?: number | null;
  first_line_indent_chars?: number | null;
}

export interface EffectiveStyle {
  font: FontStyle & { italic?: boolean | null; char_spacing_pt?: number | null };
  paragraph: ParagraphStyle & {
    first_line_indent_pt?: number | null;
    left_indent_pt?: number | null;
    right_indent_pt?: number | null;
  };
}

export interface StructureElement {
  element_id: string;
  body_index: number;
  paragraph_index: number | null;
  text: string;
  style_id: string | null;
  effective_style: EffectiveStyle;
  has_complex_objects: boolean;
  image_count: number;
  element_type: string;
  heading_level?: number;
  recognition_basis: string;
  recognition_confidence: "high" | "medium" | "low" | string;
  row_count?: number;
  col_count?: number;
}

export interface PageInfo {
  size: string;
  orientation: string;
  margin_top_mm: number;
  margin_bottom_mm: number;
  margin_left_mm: number;
  margin_right_mm: number;
}

export interface StructureResult {
  elements: StructureElement[];
  page: PageInfo;
  media: string[];
  has_header: boolean;
  has_footer: boolean;
  stats: { paragraphs: number; tables: number; images: number; headings: number };
  warnings: string[];
  preview_note: string;
}

export interface StyleTargetConfig {
  font?: FontStyle;
  paragraph?: ParagraphStyle;
}

export interface RuleSetConfig {
  styles: Record<string, StyleTargetConfig>;
  page?: Partial<PageInfo> & { size?: string | null };
}

export interface DiffItem {
  element_id: string;
  paragraph_index: number | null;
  element_type: string;
  text_preview: string;
  property: string;
  property_label: string;
  current_value: string;
  target_value: string;
  severity: "high" | "medium" | "low" | string;
  suggested_action: string;
}

export interface DiffResult {
  diff_count: number;
  checked_elements: number;
  high_count: number;
  diffs: DiffItem[];
}

export interface TemplateInfo {
  id: string;
  name: string;
  category: string;
  description: string;
  current_version: number;
  is_builtin: boolean;
  owner_id: string | null;
  created_at: string;
}

export interface ConfidenceInfo {
  status: "explicit" | "inferred" | "missing" | string;
  source?: string;
  detail?: string;
}

export interface TemplateDetail {
  template: TemplateInfo;
  rule_config: RuleSetConfig;
  confidence_report: Record<string, ConfidenceInfo> | Record<string, string>;
}

export interface ChartInfo {
  id: string;
  project_id: string | null;
  source_file_id: string;
  chart_name: string;
  chart_type: string;
  chart_config: Record<string, any>;
  theme_id: string;
  svg_file_id: string | null;
  png_file_id: string | null;
  pdf_file_id: string | null;
  tiff_file_id: string | null;
  render_warnings?: string[];
  render_metadata?: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface ThemeInfo {
  id: string;
  name: string;
  config: Record<string, any>;
  is_builtin: boolean;
}

export interface DataField {
  name: string;
  dtype: string;
  missing: number;
  unique: number;
  sample: string[];
}

export interface ProfileResult {
  sheet_names: string[];
  active_sheet: string;
  row_count: number;
  col_count: number;
  fields: DataField[];
  preview_columns: string[];
  preview_rows: (string | number | null)[][];
  preview_row_limit: number;
  total_missing: number;
  numeric_stats: Record<string, Record<string, number | null>>;
  correlation: { fields: string[]; matrix: (number | null)[][] } | null;
  histograms: Record<string, { counts: number[]; edges: number[] }>;
  file_id?: string;
  file_name?: string;
}

export interface TableElement {
  element_id: string;
  table_index?: number;
  sheet?: string;
  row_count: number;
  col_count: number;
  rows_preview: string[][];
  text: string;
}

export interface AuditIssue {
  issue_id: string;
  issue_type: string;
  severity: "high" | "medium" | "low" | string;
  element_id: string;
  paragraph_index: number | null;
  original_text: string;
  problem_description: string;
  suggestion: string;
  can_auto_fix: boolean;
  fix_status: "pending" | "fixed" | "ignored" | string;
  fixed_file_id?: string | null;
  fix?: Record<string, any>;
}

export interface AuditReportInfo {
  id: string;
  file_id: string;
  audit_type: string;
  issue_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  fixed_count: number;
  ignored_count: number;
  pending_count: number;
  created_at: string;
}

export interface AgentStep {
  step: number;
  tool: string;
  title: string;
  params: Record<string, any>;
  depends_on?: number | null;
}

export interface AgentPlan {
  steps: AgentStep[];
  notes: string[];
  llm: { configured: boolean; provider?: string; model?: string; notice?: string };
}

export interface AgentRunInfo {
  id: string;
  instruction: string;
  execution_plan: AgentPlan;
  model_name: string;
  status: string;
  events: AgentEvent[];
}

export interface AgentEvent {
  ts: string;
  step: number;
  tool: string;
  status: string;
  summary: string;
  detail?: Record<string, any> | null;
}

export interface AgentTask {
  job: JobInfo;
  run: AgentRunInfo | null;
}

export interface DiagramInfo {
  id: string;
  project_id: string | null;
  name: string;
  graph_data: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface LlmStatus {
  configured: boolean;
  provider: string;
  model: string;
  base_url: string;
  notice: string;
}

export interface LlmSettings extends LlmStatus {
  enabled: boolean;
  has_api_key: boolean;
  source: "local" | "environment" | "unreadable";
}

export interface LlmSettingsInput {
  enabled: boolean;
  provider: "openai_compatible";
  base_url: string;
  model: string;
  api_key: string;
  clear_api_key: boolean;
}

export interface DashboardSummary {
  projects: Project[];
  files: FileItem[];
  jobs: JobInfo[];
  llm_configured: boolean;
}
