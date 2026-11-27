import axios, { type AxiosRequestConfig } from "axios";
import { ElMessage } from "element-plus";
import { BROWSER_RUNTIME } from "@/config/runtime";

export interface ApiEnvelope<T = any> {
  success: boolean;
  code: number;
  message: string;
  data: T;
  request_id?: string;
}

const http = axios.create({
  baseURL: "/api/v1",
  timeout: 120000,
  withCredentials: true,
});

http.interceptors.response.use(
  (resp) => resp,
  (error) => {
    const body = error?.response?.data;
    const message = body?.message || error?.message || "请求失败";
    const authRequest = String(error?.config?.url || "").startsWith("/auth/");
    if (!authRequest) ElMessage.error(message);
    if (error?.response?.status === 401 && !authRequest) {
      window.dispatchEvent(new CustomEvent("doculab:unauthorized"));
    }
    return Promise.reject(error);
  },
);

export async function request<T = any>(config: AxiosRequestConfig): Promise<T> {
  if (BROWSER_RUNTIME) throw new Error("浏览器评审模式不使用服务端接口，请使用本地文件处理功能。");
  const resp = await http.request<ApiEnvelope<T>>(config);
  const body = resp.data;
  if (!body || body.success !== true) {
    if (!String(config.url || "").startsWith("/auth/")) ElMessage.error(body?.message || "请求失败");
    throw new Error(body?.message || "请求失败");
  }
  return body.data;
}

export const api = {
  get: <T = any>(url: string, params?: Record<string, any>) => request<T>({ method: "get", url, params }),
  post: <T = any>(url: string, data?: any) => request<T>({ method: "post", url, data }),
  put: <T = any>(url: string, data?: any) => request<T>({ method: "put", url, data }),
  patch: <T = any>(url: string, data?: any) => request<T>({ method: "patch", url, data }),
  delete: <T = any>(url: string) => request<T>({ method: "delete", url }),
  upload: <T = any>(url: string, form: FormData, onProgress?: (pct: number) => void) =>
    request<T>({
      method: "post",
      url,
      data: form,
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (e) => {
        if (onProgress && e.total) onProgress(Math.round((e.loaded / e.total) * 100));
      },
    }),
};

export async function fetchBlob(url: string, data?: any): Promise<Blob> {
  if (BROWSER_RUNTIME) throw new Error("浏览器评审模式不使用服务端导出接口。");
  const resp = await http.post(url, data, { responseType: "blob" });
  return resp.data as Blob;
}

export async function downloadFile(fileId: string, fileName?: string) {
  const resp = await http.get(`/files/${fileId}/download`, { responseType: "blob" });
  downloadBlob(resp.data as Blob, fileName || `wenxu_${fileId.slice(0, 8)}`);
}

export function downloadBlob(blob: Blob, fileName: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fileName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

export function previewUrl(chartId: string, stamp?: number) {
  return `/api/v1/charts/${chartId}/preview?t=${stamp ?? Date.now()}`;
}

export function formatBytes(size: number): string {
  if (!size) return "0 B";
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  return `${(size / 1024 / 1024).toFixed(2)} MB`;
}

export function formatTime(iso?: string | null): string {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function pollJob(
  jobId: string,
  onTick?: (job: any) => void,
  timeoutMs = 300000,
): Promise<any> {
  const start = Date.now();
  // eslint-disable-next-line no-constant-condition
  while (true) {
    const job = await api.get(`/jobs/${jobId}`);
    onTick?.(job);
    if (["SUCCEEDED", "FAILED", "CANCELLED"].includes(job.status)) return job;
    if (Date.now() - start > timeoutMs) throw new Error("任务轮询超时");
    await sleep(1200);
  }
}

export default http;