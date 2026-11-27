export interface FigureModule {
  label: string;
  subtitle: string;
  role: "input" | "process" | "model" | "output" | "database" | "decision";
  emphasis: boolean;
}
export interface FigureBrief {
  title: string;
  paper_text: string;
  research_type: string;
  figure_type: string;
  palette: string;
  language: "zh" | "en";
  modules: FigureModule[];
  connections: number[][] | null;
  use_llm: boolean;
}
export interface FigurePlan {
  version: number;
  brief: FigureBrief;
  graph_data: { nodes: any[]; edges: any[]; theme: string; [key: string]: any };
  prompt: string;
  output?: { width_mm: number; aspect: number; dpi: number };
  warnings: string[];
  checklist: { id: string; label: string; status: "pass" | "review" }[];
  analysis: { mode: string; reason: string; matched_keywords: string[]; source_excerpts: string[]; source_sha256: string };
}
export interface FigureCatalog {
  research_types: { id: string; name: string }[];
  figure_types: { id: string; name: string; description: string }[];
  palettes: { id: string; name: string; colors: string[]; fills: string[] }[];
  llm_configured: boolean;
  image_provider: { available: boolean; notice: string };
}
