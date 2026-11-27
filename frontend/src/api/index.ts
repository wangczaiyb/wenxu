import { api, fetchBlob } from "./http";
import type {
  AgentTask,
  AuditIssue,
  AuditReportInfo,
  ChartInfo,
  DashboardSummary,
  DiagramInfo,
  FileItem,
  JobInfo,
  LlmStatus,
  ProfileResult,
  Project,
  StructureResult,
  TableElement,
  TemplateDetail,
  TemplateInfo,
  ThemeInfo,
  UserInfo,
} from "@/types";

// ---------- auth ----------
export const authApi = {
  sendCode: (email: string) =>
    api.post<{ message?: string }>("/auth/send-code", { email: email.trim().toLowerCase(), purpose: "reset" }),
  login: (email: string, password: string) =>
    api.post<{ user: UserInfo }>("/auth/login", { email: email.trim().toLowerCase(), password }),
  register: (email: string, password: string) =>
    api.post<{ user: UserInfo }>("/auth/register", {
      email: email.trim().toLowerCase(),
      password,
    }),
  resetPassword: (email: string, code: string, password: string) =>
    api.post("/auth/reset-password", { email: email.trim().toLowerCase(), code: code.trim(), password }),
  logout: () => api.post("/auth/logout"),
  me: () => api.get<UserInfo | null>("/auth/me"),
};

// ---------- dashboard ----------
export const dashboardApi = {
  summary: () => api.get<DashboardSummary>("/dashboard/summary"),
};

// ---------- projects ----------
export const projectApi = {
  list: (params?: { q?: string; project_type?: string; status?: string }) =>
    api.get<Project[]>("/projects", params),
  create: (data: { name: string; project_type?: string; description?: string }) =>
    api.post<Project>("/projects", data),
  get: (id: string) =>
    api.get<{ project: Project; files: FileItem[]; jobs: JobInfo[] }>(`/projects/${id}`),
  update: (id: string, data: Record<string, any>) => api.patch<Project>(`/projects/${id}`, data),
  remove: (id: string) => api.delete(`/projects/${id}`),
};

// ---------- files ----------
export const fileApi = {
  list: (projectId?: string) => api.get<FileItem[]>("/files", projectId ? { project_id: projectId } : undefined),
  upload: (file: File, projectId?: string, onProgress?: (pct: number) => void) => {
    const form = new FormData();
    form.append("file", file);
    if (projectId) form.append("project_id", projectId);
    return api.upload<FileItem>("/files/upload", form, onProgress);
  },
  get: (id: string) => api.get<FileItem>(`/files/${id}`),
  remove: (id: string) => api.delete(`/files/${id}`),
};

// ---------- documents ----------
export const documentApi = {
  analyze: (fileId: string) =>
    api.post<{ analysis_id: string; structure: StructureResult; styles: any }>(`/documents/${fileId}/analyze`),
  structure: (fileId: string) => api.get<StructureResult>(`/documents/${fileId}/structure`),
  styles: (fileId: string) => api.get<any>(`/documents/${fileId}/styles`),
  correct: (fileId: string, elementId: string, elementType: string) =>
    api.post<StructureResult>(`/documents/${fileId}/structure/correct`, {
      element_id: elementId,
      element_type: elementType,
    }),
  diff: (fileId: string, body: { ruleset?: any; template_id?: string; scope: string }) =>
    api.post<any>(`/documents/${fileId}/format/diff`, body),
  apply: (fileId: string, body: { ruleset?: any; template_id?: string; scope: string; source_file_id?: string }) =>
    api.post<{ job: JobInfo }>(`/documents/${fileId}/format/apply`, body),
  versions: (fileId: string) => api.get<any[]>(`/documents/${fileId}/versions`),
};

// ---------- templates ----------
export const templateApi = {
  list: (category?: string) => api.get<TemplateInfo[]>("/templates", category ? { category } : undefined),
  create: (data: { name: string; category: string; description?: string; rule_config: any }) =>
    api.post<TemplateInfo>("/templates", data),
  get: (id: string) => api.get<TemplateDetail>(`/templates/${id}`),
  parse: (file: File, opts: { name?: string; category?: string; save?: boolean }) => {
    const form = new FormData();
    form.append("file", file);
    form.append("name", opts.name || "");
    form.append("category", opts.category || "undergraduate");
    form.append("save", String(Boolean(opts.save)));
    return api.upload<{ parsed: any; saved_template: TemplateInfo | null }>("/templates/parse", form);
  },
  rules: (id: string) =>
    api.get<{ current_version: number; rule_config: any; versions: { version: number; created_at: string }[] }>(
      `/templates/${id}/rules`,
    ),
  updateRules: (id: string, ruleConfig: any) =>
    api.put<{ template: TemplateInfo; rule_config: any }>(`/templates/${id}/rules`, { rule_config: ruleConfig }),
  copy: (id: string) => api.post<TemplateInfo>(`/templates/${id}/copy`),
  remove: (id: string) => api.delete(`/templates/${id}`),
};

// ---------- charts ----------
export const chartApi = {
  profile: (fileId: string, sheet?: string) =>
    api.post<ProfileResult>("/charts/data/profile", { file_id: fileId, sheet: sheet || null }),
  generate: (body: { source_file_id: string; spec: any; chart_id?: string; project_id?: string }) =>
    api.post<{ job: JobInfo }>("/charts/generate", body),
  list: (projectId?: string) => api.get<ChartInfo[]>("/charts", projectId ? { project_id: projectId } : undefined),
  get: (id: string) => api.get<ChartInfo>(`/charts/${id}`),
  update: (id: string, spec: any, sourceFileId?: string) =>
    api.put<{ job: JobInfo }>(`/charts/${id}`, { spec, source_file_id: sourceFileId }),
  remove: (id: string) => api.delete(`/charts/${id}`),
  exportFile: (id: string, format: "svg" | "png" | "pdf" | "tiff") =>
    api.post<{ file_id: string; file_name: string; download_url: string }>(`/charts/${id}/export`, { format }),
  themes: () => api.get<ThemeInfo[]>("/charts/themes"),
  createTheme: (name: string, config: Record<string, any>) =>
    api.post<ThemeInfo>("/charts/themes", { name, config }),
  removeTheme: (id: string) => api.delete(`/charts/themes/${id}`),
};

// ---------- tables ----------
export const tableApi = {
  parse: (fileId: string, sheet?: string) =>
    api.post<{ source_type: string; tables: TableElement[]; sheets?: string[] }>("/tables/parse", {
      file_id: fileId,
      sheet: sheet || null,
    }),
  threeLine: (body: { file_id: string; table_index?: number; sheet?: string; config?: any }) =>
    api.post<{ job: JobInfo }>("/tables/three-line", body),
  export: (outputFileId: string) =>
    api.post<{ file_id: string; file_name: string; download_url: string }>("/tables/export", {
      output_file_id: outputFileId,
    }),
};

// ---------- audits ----------
export const auditApi = {
  run: (fileId: string) => api.post<{ job: JobInfo }>("/audits/run", { file_id: fileId }),
  list: () => api.get<AuditReportInfo[]>("/audits"),
  get: (id: string) => api.get<{ report: AuditReportInfo; issues: AuditIssue[] }>(`/audits/${id}`),
  issues: (id: string, params?: { severity?: string; status?: string }) =>
    api.get<AuditIssue[]>(`/audits/${id}/issues`, params),
  fix: (reportId: string, issueId: string) =>
    api.post<{ issue: AuditIssue; output_file_id: string; download_url: string }>(
      `/audits/${reportId}/issues/${issueId}/fix`,
    ),
  ignore: (reportId: string, issueId: string) =>
    api.post(`/audits/${reportId}/issues/${issueId}/ignore`),
  export: (reportId: string) =>
    api.get<{ file_id: string; file_name: string; download_url: string }>(`/audits/${reportId}/export`),
};

// ---------- agents ----------
export const agentApi = {
  status: () => api.get<LlmStatus>("/agents/status"),
  createTask: (instruction: string, fileIds: string[]) =>
    api.post<AgentTask>("/agents/tasks", { instruction, file_ids: fileIds }),
  tasks: () => api.get<AgentTask[]>("/agents/tasks"),
  task: (id: string) => api.get<AgentTask>(`/agents/tasks/${id}`),
  confirm: (id: string) => api.post<AgentTask>(`/agents/tasks/${id}/confirm`),
  cancel: (id: string) => api.post<AgentTask>(`/agents/tasks/${id}/cancel`),
  events: (id: string) =>
    api.get<{ status: string; progress: number; events: any[]; result_data: any; error_message: string }>(
      `/agents/tasks/${id}/events`,
    ),
};

// ---------- diagrams ----------
export const diagramApi = {
  list: () => api.get<DiagramInfo[]>("/diagrams"),
  create: (data: { name: string; graph_data: any; project_id?: string }) => api.post<DiagramInfo>("/diagrams", data),
  get: (id: string) => api.get<DiagramInfo>(`/diagrams/${id}`),
  update: (id: string, data: { name: string; graph_data: any; project_id?: string }) =>
    api.put<DiagramInfo>(`/diagrams/${id}`, data),
  remove: (id: string) => api.delete(`/diagrams/${id}`),
  exportPdf: (body: { name: string; theme: string; nodes: any[]; edges: any[] }) =>
    fetchBlob("/diagrams/export", body),
};

// ---------- jobs ----------
export const jobApi = {
  list: (params?: { project_id?: string; status?: string }) => api.get<JobInfo[]>("/jobs", params),
  get: (id: string) => api.get<JobInfo>(`/jobs/${id}`),
  retry: (id: string) => api.post<JobInfo>(`/jobs/${id}/retry`),
  cancel: (id: string) => api.post<JobInfo>(`/jobs/${id}/cancel`),
};
