import { api } from "./http";
import type { FigureBrief, FigureCatalog, FigurePlan } from "@/types/figure";
import type { DiagramInfo } from "@/types";

export const figureApi = {
  catalog: () => api.get<FigureCatalog>("/figures/catalog"),
  plan: (brief: FigureBrief) => api.post<FigurePlan>("/figures/plan", brief),
  extract: (file: File) => {
    const form = new FormData(); form.append("file", file);
    return api.upload<{ text: string; truncated: boolean; filename: string }>("/figures/extract", form);
  },
  save: (brief: FigureBrief, prompt: string, output: { width_mm: number; aspect: number; dpi: number }, diagram_id?: string, graph_data?: FigurePlan["graph_data"]) => api.post<DiagramInfo>("/figures", { brief, prompt, output, diagram_id, graph_data }),
};
