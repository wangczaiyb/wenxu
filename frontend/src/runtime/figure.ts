import JSZip from "jszip";
import * as dagre from "dagre";
import { MarkerType } from "@vue-flow/core";
import { DIAGRAM_THEMES, nodeDefaults } from "@/utils/diagramTheme";

export type FigureRole = "input" | "process" | "model" | "output" | "database" | "decision";
export type LayoutDirection = "TB" | "LR" | "BT" | "RL";
export interface FigureModule {
  id: string;
  label: string;
  subtitle: string;
  role: FigureRole;
  emphasis: boolean;
}
export interface FigureRelation {
  id: string;
  source: string;
  target: string;
  label: string;
}
export interface ParsedMethod {
  modules: FigureModule[];
  relations: FigureRelation[];
  notices: string[];
}

const roles: FigureRole[] = ["input", "process", "model", "output", "database", "decision"];
const labelLimit = (value: string, length = 28) => [...value].slice(0, length).join("");

/** Deterministic, local parsing only: no network and no generated sample content. */
export function parseMethodText(text: string): ParsedMethod {
  const modules: FigureModule[] = [];
  const relations: FigureRelation[] = [];
  const notices: string[] = [];
  const relationPattern = /([^\n；;|]{1,60}?)\s*(?:->|→|=>|➜)\s*([^\n；;|]{1,60}?)(?=\s*(?:\||；;|$|\n))/g;
  const relationNames: string[] = [];
  const cleaned = text.replace(/\r\n?/g, "\n").replace(relationPattern, (_match, source: string, target: string) => {
    relationNames.push(source.trim(), target.trim());
    return " ";
  });
  const candidates: Array<{ label: string; subtitle: string }> = [];
  for (const rawLine of cleaned.split("\n")) {
    const line = rawLine.trim();
    if (!line || /^(abstract|摘要|keywords?|关键词)[:：]/i.test(line)) continue;
    const withoutBullet = line.replace(/^(?:[-*•·]|\d+[.)、]|[（(]\d+[）)])\s*/, "").trim();
    if (!withoutBullet) continue;
    const named = withoutBullet.match(/^([^:：]{1,36})[:：]\s*(.+)$/);
    if (named) {
      candidates.push({ label: named[1].trim(), subtitle: named[2].trim() });
      continue;
    }
    const chunks = withoutBullet.split(/(?<=[。！？.!?])\s*/).map((part) => part.trim()).filter(Boolean);
    for (const chunk of chunks) {
      if (chunk.length <= 60) candidates.push({ label: chunk, subtitle: "" });
      else {
        const split = chunk.search(/[，,；;]/);
        candidates.push(split > 1
          ? { label: labelLimit(chunk.slice(0, split)), subtitle: chunk.slice(split + 1) }
          : { label: labelLimit(chunk), subtitle: "" });
      }
    }
  }
  const seen = new Map<string, string>();
  const idFor = (name: string) => {
    const normalized = name.trim().toLowerCase();
    const existing = seen.get(normalized);
    if (existing) return existing;
    const module: FigureModule = {
      id: `module-${modules.length + 1}`,
      label: labelLimit(name.trim()),
      subtitle: "",
      role: inferRole(`${name} ${candidates.find((item) => item.label.trim().toLowerCase() === normalized)?.subtitle || ""}`),
      emphasis: false,
    };
    modules.push(module);
    seen.set(normalized, module.id);
    return module.id;
  };
  for (const candidate of candidates) {
    const id = idFor(candidate.label);
    const module = modules.find((item) => item.id === id)!;
    if (candidate.subtitle) module.subtitle = candidate.subtitle.slice(0, 160);
  }
  for (const name of relationNames) idFor(name);
  let match: RegExpExecArray | null;
  relationPattern.lastIndex = 0;
  while ((match = relationPattern.exec(text))) {
    const source = seen.get(match[1].trim().toLowerCase());
    const target = seen.get(match[2].trim().toLowerCase());
    if (source && target && source !== target && !relations.some((item) => item.source === source && item.target === target)) {
      relations.push({ id: `relation-${relations.length + 1}`, source, target, label: "" });
    }
  }
  if (!relations.length && modules.length > 1) {
    for (let index = 1; index < modules.length; index++) {
      relations.push({ id: `relation-${relations.length + 1}`, source: modules[index - 1].id, target: modules[index].id, label: "" });
    }
    notices.push("原文未显式给出连线，已按段落顺序生成可编辑的有向关系。");
  }
  if (modules.length > 24) {
    modules.splice(24);
    const ids = new Set(modules.map((item) => item.id));
    for (let index = relations.length - 1; index >= 0; index--) {
      if (!ids.has(relations[index].source) || !ids.has(relations[index].target)) relations.splice(index, 1);
    }
    notices.push("为保证插图可读性，保留前24个模块，其余内容仍在原始文本与导出提示词中。");
  }
  if (!modules.length) notices.push("没有识别到非空模块，请补充方法步骤、模块说明或箭头关系。");
  return { modules, relations, notices };
}

export function inferRole(text: string): FigureRole {
  if (/输入|采集|数据集|原始数据|input|dataset|source/i.test(text)) return "input";
  if (/输出|结果|成果|预测|output|result|prediction/i.test(text)) return "output";
  if (/判断|是否|条件|决策|decision|whether|if\b/i.test(text)) return "decision";
  if (/模型|网络|分类|回归|神经|model|network|transformer|cnn/i.test(text)) return "model";
  if (/数据库|存储|索引|缓存|database|storage|cache/i.test(text)) return "database";
  return "process";
}

function handles(direction: LayoutDirection) {
  if (direction === "LR") return { source: "right", target: "left" };
  if (direction === "BT") return { source: "top", target: "bottom" };
  if (direction === "RL") return { source: "left", target: "right" };
  return { source: "bottom", target: "top" };
}

export function layoutFigureGraph(modules: FigureModule[], relations: FigureRelation[], direction: LayoutDirection, palette: string) {
  const graph = new dagre.graphlib.Graph();
  graph.setGraph({ rankdir: direction, nodesep: 38, ranksep: 66, marginx: 28, marginy: 28 });
  graph.setDefaultEdgeLabel(() => ({}));
  for (const module of modules) graph.setNode(module.id, { width: module.emphasis ? 232 : 204, height: module.emphasis ? 104 : 88 });
  for (const relation of relations) {
    if (graph.hasNode(relation.source) && graph.hasNode(relation.target) && relation.source !== relation.target) graph.setEdge(relation.source, relation.target);
  }
  dagre.layout(graph);
  const anchor = handles(direction);
  const nodes = modules.map((module, index) => {
    const point = graph.node(module.id);
    const width = module.emphasis ? 232 : 204;
    const height = module.emphasis ? 104 : 88;
    const defaults = nodeDefaults(module.role);
    return {
      id: module.id,
      type: `dl-${module.role}`,
      position: { x: Math.round(point.x - width / 2), y: Math.round(point.y - height / 2) },
      parentId: undefined,
      data: {
        label: module.label || `模块 ${index + 1}`,
        subtitle: module.subtitle,
        nodeType: module.role,
        width,
        height,
        fontSize: null,
        bold: module.emphasis,
        fill: null,
        stroke: null,
        textColor: null,
      },
      style: { width: `${width}px`, height: `${height}px` },
    };
  });
  const edges = relations.filter((relation) => modules.some((item) => item.id === relation.source) && modules.some((item) => item.id === relation.target)).map((relation) => ({
    id: relation.id,
    source: relation.source,
    target: relation.target,
    type: "dl",
    label: relation.label,
    sourceHandle: anchor.source,
    targetHandle: anchor.target,
    markerEnd: relation.source === relation.target ? undefined : MarkerType.ArrowClosed,
    style: { stroke: DIAGRAM_THEMES.find((theme) => theme.id === palette)?.edge || "#5B6B7C", strokeWidth: 1.5 },
    data: { arrow: "end", width: 1.5, color: null, dashed: false, edgeStyle: "orthogonal" },
  }));
  return { nodes, edges, theme: palette, direction, version: 3, coordinate_space: "absolute" };
}

export function buildFigurePrompt(source: string, modules: FigureModule[], relations: FigureRelation[], direction: LayoutDirection, palette: string, widthMm: number, aspect: number, dpi: number) {
  const moduleLines = modules.map((item, index) => `${index + 1}. ${item.label}${item.subtitle ? `：${item.subtitle}` : ""}［角色：${item.role}${item.emphasis ? "，重点强调" : ""}］`).join("\n");
  const relationLines = relations.map((item) => {
    const sourceLabel = modules.find((module) => module.id === item.source)?.label || item.source;
    const targetLabel = modules.find((module) => module.id === item.target)?.label || item.target;
    return `${sourceLabel} -> ${targetLabel}${item.label ? `（${item.label}）` : ""}`;
  }).join("\n");
  return `请根据以下用户原文制作可编辑的方法框架图。保留原意，不虚构实验、数据或结论。\n\n【用户原文】\n${source.trim()}\n\n【已解析模块】\n${moduleLines || "（无）"}\n\n【有向关系】\n${relationLines || "（无）"}\n\n【版式要求】\n方向：${direction}；配色：${palette}；宽度：${widthMm} mm；宽高比：${aspect}；PNG 分辨率：${dpi} DPI。\n使用清晰的矢量模块与有向箭头，中文优先，避免装饰性图片和不可编辑文字截图。\n\n本提示词由浏览器本地规则解析生成，未调用 AI 或上传原文。`;
}

export async function extractLocalText(file: File): Promise<string> {
  if (/\.txt$/i.test(file.name) || file.type.startsWith("text/")) return file.text();
  if (!/\.docx$/i.test(file.name)) throw new Error("仅支持 TXT 或 DOCX 文件");
  const zip = await JSZip.loadAsync(file);
  const document = zip.file("word/document.xml");
  if (!document) throw new Error("DOCX 中未找到 word/document.xml");
  const xml = await document.async("string");
  const doc = new DOMParser().parseFromString(xml, "application/xml");
  if (doc.querySelector("parsererror")) throw new Error("DOCX 正文解析失败");
  const paragraphs = Array.from(doc.getElementsByTagNameNS("http://schemas.openxmlformats.org/wordprocessingml/2006/main", "p"));
  return paragraphs.map((paragraph) => Array.from(paragraph.getElementsByTagNameNS("http://schemas.openxmlformats.org/wordprocessingml/2006/main", "t")).map((node) => node.textContent || "").join("")).join("\n").trim();
}

export interface GraphProject {
  name: string;
  theme: string;
  direction: LayoutDirection;
  version: number;
  coordinate_space: "absolute";
  nodes: any[];
  edges: any[];
  [key: string]: any;
}

const isRecord = (value: unknown): value is Record<string, any> => Boolean(value) && typeof value === "object" && !Array.isArray(value);
const finite = (value: unknown) => typeof value === "number" && Number.isFinite(value);

/** Strict structural validation for imported JSON and session graph_data. */
export function validateGraphProject(input: unknown): GraphProject {
  if (!isRecord(input)) throw new Error("项目必须是 JSON 对象");
  const raw = isRecord(input.graph_data) ? input.graph_data : input;
  if (!Array.isArray(raw.nodes) || !Array.isArray(raw.edges)) throw new Error("项目缺少 nodes 或 edges 数组");
  if (raw.nodes.length > 200) throw new Error("节点数量超过200个上限");
  if (raw.edges.length > 400) throw new Error("连线数量超过400条上限");
  const ids = new Set<string>();
  const nodes = raw.nodes.map((node: unknown, index: number) => {
    if (!isRecord(node) || typeof node.id !== "string" || !node.id.trim()) throw new Error(`第${index + 1}个节点缺少有效 id`);
    if (ids.has(node.id)) throw new Error(`节点 id 重复：${node.id}`);
    ids.add(node.id);
    if (!isRecord(node.position) || !finite(node.position.x) || !finite(node.position.y)) throw new Error(`节点 ${node.id} 的坐标无效`);
    if (!isRecord(node.data)) throw new Error(`节点 ${node.id} 缺少 data 对象`);
    const nodeType = typeof node.data.nodeType === "string" ? node.data.nodeType.replace(/^dl-/, "") : "process";
    const defaults = nodeDefaults(nodeType);
    const width = finite(node.data.width) ? Math.max(60, Math.min(640, node.data.width)) : defaults.width;
    const height = finite(node.data.height) ? Math.max(32, Math.min(480, node.data.height)) : defaults.height;
    return {
      ...node,
      type: typeof node.type === "string" && node.type.startsWith("dl-") ? node.type : `dl-${nodeType}`,
      parentId: typeof node.parentId === "string" ? node.parentId : typeof node.parentNode === "string" ? node.parentNode : undefined,
      data: { ...node.data, nodeType, width, height },
    };
  });
  for (const node of nodes as any[]) {
    if (node.parentId && !ids.has(node.parentId)) throw new Error(`节点 ${node.id} 引用了不存在的分组`);
    if (node.parentId === node.id) throw new Error(`节点 ${node.id} 不能作为自己的分组`);
  }
  const edgeIds = new Set<string>();
  const edges = raw.edges.map((edge: unknown, index: number) => {
    if (!isRecord(edge) || typeof edge.source !== "string" || typeof edge.target !== "string") throw new Error(`第${index + 1}条连线缺少 source/target`);
    if (!ids.has(edge.source) || !ids.has(edge.target)) throw new Error(`连线 ${edge.source} -> ${edge.target} 引用了不存在的节点`);
    const id = typeof edge.id === "string" && edge.id ? edge.id : `edge-${index + 1}`;
    if (edgeIds.has(id)) throw new Error(`连线 id 重复：${id}`);
    edgeIds.add(id);
    return { ...edge, id, data: isRecord(edge.data) ? edge.data : {} };
  });
  const theme = typeof raw.theme === "string" ? raw.theme : "academic";
  const direction: LayoutDirection = ["TB", "LR", "BT", "RL"].includes(raw.direction) ? raw.direction : "TB";
  const name = typeof input.name === "string" && input.name.trim() ? input.name.trim() : typeof raw.name === "string" && raw.name.trim() ? raw.name.trim() : "导入的流程图";
  return { ...raw, name, theme, direction, version: 3, coordinate_space: "absolute", nodes, edges };
}

export const FIGURE_ROLE_OPTIONS = roles;
export const FIGURE_PALETTES = [
  { id: "academic", name: "学术蓝灰", colors: ["#2F4A6D", "#4C6478", "#9A7B4F"] },
  { id: "engineering", name: "工程清晰", colors: ["#1A73E8", "#188038", "#6D28D9"] },
  { id: "minimal", name: "极简黑白", colors: ["#111111", "#555555", "#999999"] },
];
