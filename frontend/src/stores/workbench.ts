import { defineStore } from "pinia";
import { computed, ref } from "vue";
import type { LocalDataset } from "@/runtime/data";
import { readLocalDataset } from "@/runtime/data";

export interface SessionFile {
  id: string;
  name: string;
  size: number;
  type: string;
  file: File;
  createdAt: string;
  sha256?: string;
}

export type LocalTaskStatus = "RUNNING" | "SUCCEEDED" | "FAILED" | "CANCELLED";

export interface SessionTask {
  id: string;
  name: string;
  type: string;
  status: LocalTaskStatus;
  progress: number;
  message: string;
  createdAt: string;
  completedAt?: string;
}

export interface SessionDiagram {
  id: string;
  name: string;
  graph_data: any;
  createdAt: string;
  updatedAt: string;
}

const datasets = new Map<string, LocalDataset>();
const diagrams = new Map<string, SessionDiagram>();

async function hashFile(file: File) {
  if (!crypto.subtle) return undefined;
  const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

export const useWorkbenchStore = defineStore("workbench", () => {
  const files = ref<SessionFile[]>([]);
  const tasks = ref<SessionTask[]>([]);
  const diagramsState = ref<SessionDiagram[]>([]);
  const dataFiles = computed(() => files.value.filter((file) => /\.(csv|tsv|xlsx|xls)$/i.test(file.name)));
  const documentFiles = computed(() => files.value.filter((file) => /\.docx$/i.test(file.name)));
  const tableFiles = computed(() => files.value.filter((file) => /\.(docx|xlsx|xls|csv)$/i.test(file.name)));

  function fileById(id: string) {
    return files.value.find((file) => file.id === id);
  }

  async function importFiles(incoming: File[]) {
    const added: SessionFile[] = [];
    for (const file of incoming) {
      const item: SessionFile = {
        id: crypto.randomUUID(),
        name: file.name,
        size: file.size,
        type: file.type,
        file,
        createdAt: new Date().toISOString(),
      };
      item.sha256 = await hashFile(file);
      files.value.unshift(item);
      added.push(item);
      if (/\.(csv|tsv|xlsx|xls)$/i.test(file.name)) {
        const dataset = await readLocalDataset(file);
        dataset.fileId = item.id;
        datasets.set(item.id, dataset);
      }
    }
    return added;
  }

  function dataset(id: string) {
    return datasets.get(id);
  }

  function removeFile(id: string) {
    files.value = files.value.filter((file) => file.id !== id);
    datasets.delete(id);
  }

  function startTask(name: string, type: string) {
    const task: SessionTask = {
      id: crypto.randomUUID(), name, type, status: "RUNNING", progress: 0,
      message: "正在浏览器内处理", createdAt: new Date().toISOString(),
    };
    tasks.value.unshift(task);
    return task;
  }

  function updateTask(task: SessionTask, progress: number, message?: string) {
    task.progress = Math.max(0, Math.min(100, progress));
    if (message) task.message = message;
  }

  function finishTask(task: SessionTask, status: "SUCCEEDED" | "FAILED" | "CANCELLED", message: string) {
    task.status = status;
    task.progress = status === "SUCCEEDED" ? 100 : task.progress;
    task.message = message;
    task.completedAt = new Date().toISOString();
  }

  function clearTasks() {
    tasks.value = [];
  }

  function saveDiagram(name: string, graphData: any, id?: string) {
    const existing = id ? diagrams.get(id) : undefined;
    const item: SessionDiagram = existing
      ? { ...existing, name, graph_data: structuredClone(graphData), updatedAt: new Date().toISOString() }
      : { id: crypto.randomUUID(), name, graph_data: structuredClone(graphData), createdAt: new Date().toISOString(), updatedAt: new Date().toISOString() };
    diagrams.set(item.id, item);
    diagramsState.value = [item, ...Array.from(diagrams.values()).filter((diagram) => diagram.id !== item.id)];
    return item;
  }

  function listDiagrams() {
    return diagramsState.value;
  }

  function diagram(id: string) {
    return diagrams.get(id);
  }

  function removeDiagram(id: string) {
    diagrams.delete(id);
    diagramsState.value = diagramsState.value.filter((item) => item.id !== id);
  }

  function clearSession() {
    files.value = [];
    tasks.value = [];
    diagramsState.value = [];
    datasets.clear();
    diagrams.clear();
  }

  return { files, tasks, diagramsState, dataFiles, documentFiles, tableFiles, importFiles, fileById, dataset, removeFile, startTask, updateTask, finishTask, clearTasks, saveDiagram, listDiagrams, diagram, removeDiagram, clearSession };
});
