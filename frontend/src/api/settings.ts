import { api } from "./http";
import type { LlmSettings, LlmSettingsInput } from "@/types";

export const settingsApi = {
  getLlm: () => api.get<LlmSettings>("/settings/llm"),
  saveLlm: (body: LlmSettingsInput) => api.put<LlmSettings>("/settings/llm", body),
  testLlm: (body: LlmSettingsInput) => api.post<{ok: boolean; latency_ms: number; message: string}>("/settings/llm/test", body),
};
