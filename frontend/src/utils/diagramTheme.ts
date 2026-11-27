export interface NodeTokens {
  fill: string;
  stroke: string;
  text: string;
  accent?: string;
}

export interface DiagramTheme {
  id: string;
  name: string;
  description: string;
  background: string;
  grid: string;
  edge: string;
  edgeLabel: string;
  fontFamily: string;
  fontSize: number;
  strokeWidth: number;
  shadow: boolean;
  cornerRadius: number;
  nodes: Record<string, NodeTokens>;
}

const sharedFont = 'Arial, "SimHei", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", Arial, sans-serif';

export const DIAGRAM_THEMES: DiagramTheme[] = [
  {
    id: "academic",
    name: "Academic 论文技术路线",
    description: "白底、低饱和、细线条，适合论文插图",
    background: "#FFFFFF",
    grid: "#ECF0F4",
    edge: "#5B6B7C",
    edgeLabel: "#4B5A68",
    fontFamily: sharedFont,
    fontSize: 12,
    strokeWidth: 1.2,
    shadow: false,
    cornerRadius: 6,
    nodes: {
      start: { fill: "#EEF3F8", stroke: "#2F4A6D", text: "#1F2D3D" },
      end: { fill: "#EEF3F8", stroke: "#2F4A6D", text: "#1F2D3D" },
      process: { fill: "#F8FAFC", stroke: "#4C6478", text: "#1F2D3D" },
      decision: { fill: "#FBF7EF", stroke: "#9A7B4F", text: "#3A2E1F" },
      input: { fill: "#F5F9F7", stroke: "#4F7A5E", text: "#1F2D3D" },
      output: { fill: "#F5F7FB", stroke: "#4F637A", text: "#1F2D3D" },
      database: { fill: "#F4F8FA", stroke: "#3F6B7A", text: "#1F2D3D" },
      model: { fill: "#F7F5FB", stroke: "#5E548A", text: "#1F2D3D" },
      service: { fill: "#F8FAFC", stroke: "#46617A", text: "#1F2D3D", accent: "#2F4A6D" },
      group: { fill: "none", stroke: "#9AA8B6", text: "#5B6B7C" },
      note: { fill: "#FBF9F3", stroke: "#B7A98A", text: "#4A4234" },
      default: { fill: "#F8FAFC", stroke: "#4C6478", text: "#1F2D3D" },
    },
  },
  {
    id: "engineering",
    name: "Engineering 系统工程",
    description: "模块化分组、技术组件区分、清晰边界",
    background: "#FBFCFE",
    grid: "#E3E9F0",
    edge: "#4A5A6A",
    edgeLabel: "#42505E",
    fontFamily: sharedFont,
    fontSize: 12,
    strokeWidth: 1.4,
    shadow: true,
    cornerRadius: 4,
    nodes: {
      start: { fill: "#E8F0FE", stroke: "#1A73E8", text: "#17324D" },
      end: { fill: "#E6F4EA", stroke: "#188038", text: "#17324D" },
      process: { fill: "#FFFFFF", stroke: "#5F6B7A", text: "#1F2A37" },
      decision: { fill: "#FFF7E6", stroke: "#C77700", text: "#4A3200" },
      input: { fill: "#EAF7F6", stroke: "#0F766E", text: "#123B38" },
      output: { fill: "#EEF2FF", stroke: "#4355B9", text: "#1D2450" },
      database: { fill: "#E8F4FD", stroke: "#0B6E99", text: "#0D2B3A" },
      model: { fill: "#F3EEFC", stroke: "#6D28D9", text: "#2C1A4A" },
      service: { fill: "#FFFFFF", stroke: "#245BDB", text: "#172B4D", accent: "#245BDB" },
      group: { fill: "#F4F7FB", stroke: "#98A6B5", text: "#5B6B7C" },
      note: { fill: "#FFFDF5", stroke: "#B9A66B", text: "#4A4234" },
      default: { fill: "#FFFFFF", stroke: "#5F6B7A", text: "#1F2A37" },
    },
  },
  {
    id: "minimal",
    name: "Minimal 算法极简",
    description: "极简线条、强流程关系、弱装饰",
    background: "#FFFFFF",
    grid: "#F0F0F0",
    edge: "#333333",
    edgeLabel: "#555555",
    fontFamily: sharedFont,
    fontSize: 12,
    strokeWidth: 1.1,
    shadow: false,
    cornerRadius: 0,
    nodes: {
      start: { fill: "#FFFFFF", stroke: "#111111", text: "#111111" },
      end: { fill: "#111111", stroke: "#111111", text: "#FFFFFF" },
      process: { fill: "#FFFFFF", stroke: "#333333", text: "#111111" },
      decision: { fill: "#FFFFFF", stroke: "#111111", text: "#111111" },
      input: { fill: "#FFFFFF", stroke: "#555555", text: "#111111" },
      output: { fill: "#FFFFFF", stroke: "#555555", text: "#111111" },
      database: { fill: "#FAFAFA", stroke: "#333333", text: "#111111" },
      model: { fill: "#FFFFFF", stroke: "#111111", text: "#111111" },
      service: { fill: "#FFFFFF", stroke: "#333333", text: "#111111", accent: "#111111" },
      group: { fill: "none", stroke: "#AAAAAA", text: "#555555" },
      note: { fill: "#FFFFFF", stroke: "#999999", text: "#333333" },
      default: { fill: "#FFFFFF", stroke: "#333333", text: "#111111" },
    },
  },
];

export const THEME_BY_ID: Record<string, DiagramTheme> = Object.fromEntries(DIAGRAM_THEMES.map((t) => [t.id, t]));

export function themeById(id: string): DiagramTheme {
  return THEME_BY_ID[id] || DIAGRAM_THEMES[0];
}

export const NODE_LIBRARY = [
  { type: "start", label: "开始", width: 140, height: 46 },
  { type: "end", label: "结束", width: 140, height: 46 },
  { type: "process", label: "处理步骤", width: 168, height: 56 },
  { type: "decision", label: "判断条件", width: 156, height: 92 },
  { type: "input", label: "输入数据", width: 168, height: 56 },
  { type: "output", label: "输出结果", width: 168, height: 56 },
  { type: "database", label: "数据库", width: 150, height: 74 },
  { type: "model", label: "模型", width: 156, height: 64 },
  { type: "service", label: "服务", width: 168, height: 64 },
  { type: "group", label: "分组区域", width: 300, height: 190 },
  { type: "note", label: "注释", width: 190, height: 96 },
];

export function nodeTokens(theme: DiagramTheme, nodeType: string): NodeTokens {
  return theme.nodes[nodeType] || theme.nodes.default;
}

export function nodeDefaults(nodeType: string) {
  return NODE_LIBRARY.find((n) => n.type === nodeType) || NODE_LIBRARY[2];
}