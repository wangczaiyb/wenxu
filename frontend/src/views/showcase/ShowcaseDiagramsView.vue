<template>
  <div class="demo-page">
    <section class="demo-page-head">
      <div><span class="showcase-kicker">02 · DIAGRAM STUDIO</span><h1>流程图演示</h1><p>输入：原创研究流程模板。拖动节点、修改文字、添加或删除节点与连线，并导出 SVG / PNG。</p></div>
      <div class="boundary-badges"><span class="real">本地真实交互</span><span>Vue Flow</span></div>
    </section>
    <div class="diagram-workspace">
      <aside class="control-panel">
        <div class="panel-title"><span>01</span><b>编辑流程图</b></div>
        <label class="field-label">选择模板</label>
        <select v-model="template" @change="loadTemplate"><option value="research">科研技术路线</option><option value="algorithm">算法执行流程</option><option value="pipeline">数据处理流程</option></select>
        <label class="field-label">节点文字</label>
        <input :value="selectedNode?.data.label || ''" :disabled="!selectedNode" placeholder="点击画布中的节点" maxlength="30" @input="updateSelectedLabel" />
        <label class="field-label">节点类型</label>
        <select :value="selectedNode?.data.nodeType || 'process'" :disabled="!selectedNode" @change="updateSelectedType"><option value="process">处理</option><option value="input">输入</option><option value="decision">判断</option><option value="output">输出</option><option value="start">开始</option><option value="end">结束</option></select>
        <div class="button-grid"><button @click="addNode">添加节点</button><button :disabled="!selectedNode" @click="deleteNode">删除节点</button><button :class="{ active: connectMode }" @click="connectMode = !connectMode">连线模式</button><button :disabled="!selectedEdgeId" @click="deleteEdge">删除连线</button></div>
        <p class="interaction-hint">{{ connectMode ? '请依次点击起点和终点节点。也可以直接拖动节点两侧连接点。' : '拖动节点调整位置；拖动连接点可创建连线；点击连线后可删除。' }}</p>
        <div class="button-grid export-grid"><button @click="exportDiagram('svg')">导出 SVG</button><button class="primary" @click="exportDiagram('png')">导出 PNG</button></div>
        <button class="reset-button" @click="resetDemo">恢复初始模板</button>
        <p class="privacy-note">修改自动保存在当前浏览器的 localStorage，不是云端保存。清除浏览器数据后会恢复初始模板。</p>
      </aside>
      <section class="flow-panel">
        <div class="flow-toolbar"><div><b>交互画布</b><small>当前浏览器本地状态 · 不共享给其他访客</small></div><span>{{ nodes.length }} 节点 / {{ edges.length }} 连线</span></div>
        <div ref="flowRef" class="flow-canvas">
          <VueFlow :node-types="nodeTypes" :min-zoom="0.2" :max-zoom="2" :delete-key-code="null" :nodes-draggable="true" :nodes-connectable="true" :elements-selectable="true" :pan-on-drag="[1, 2]" :selection-on-drag="true" :default-edge-options="{ type: 'default', markerEnd: MarkerType.ArrowClosed, style: { stroke: '#7b8da8', strokeWidth: 1.5 } }" @node-click="onNodeClick" @edge-click="onEdgeClick" @pane-click="clearSelection" @connect="onConnect">
            <Background pattern-color="#dce3ec" :gap="20" />
            <Controls />
          </VueFlow>
        </div>
      </section>
    </div>
    <section class="explain-grid"><article><span>输入</span><h3>原创流程模板</h3><p>科研、算法和数据处理三类公开模板，不包含私人业务信息。</p></article><article><span>可修改</span><h3>真实 Vue Flow 编辑</h3><p>节点拖动、文字与类型修改、节点和连线增删均在浏览器内完成。</p></article><article><span>输出</span><h3>本地 SVG / PNG</h3><p>复用现有矢量导出器，文件由当前画布状态生成，不经过服务器。</p></article></section>
    <section class="backend-note"><b>仍需完整工作台</b><p>云端项目保存、协作编辑、自动布局任务、PDF 导出和账号权限需要完整服务支持。</p></section>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, provide, ref, watch } from "vue";
import { VueFlow, useVueFlow, MarkerType, type Connection, type Edge, type Node, type NodeMouseEvent, type EdgeMouseEvent } from "@vue-flow/core";
import { Background } from "@vue-flow/background";
import { Controls } from "@vue-flow/controls";
import "@vue-flow/core/dist/style.css";
import "@vue-flow/core/dist/theme-default.css";
import "@vue-flow/controls/dist/style.css";
import StartNode from "@/components/diagram/nodes/StartNode.vue";
import EndNode from "@/components/diagram/nodes/EndNode.vue";
import ProcessNode from "@/components/diagram/nodes/ProcessNode.vue";
import DecisionNode from "@/components/diagram/nodes/DecisionNode.vue";
import InputNode from "@/components/diagram/nodes/InputNode.vue";
import OutputNode from "@/components/diagram/nodes/OutputNode.vue";
import { exportPng, exportSvg } from "@/utils/diagramExport";
import { themeById } from "@/utils/diagramTheme";

const STORAGE_KEY = "wenxu-showcase-diagram-v1";
const nodeTypes: any = { start: StartNode, end: EndNode, process: ProcessNode, decision: DecisionNode, input: InputNode, output: OutputNode };
const templates: Record<string, { nodes: Node[]; edges: Edge[] }> = {
  research: {
    nodes: [
      { id: "start", position: { x: 310, y: 20 }, data: { nodeType: "start", label: "研究问题", width: 140, height: 54 } },
      { id: "input", position: { x: 310, y: 120 }, data: { nodeType: "input", label: "文献与数据采集", width: 170, height: 64 } },
      { id: "clean", position: { x: 310, y: 230 }, data: { nodeType: "process", label: "数据清洗与质控", width: 170, height: 64 } },
      { id: "model", position: { x: 310, y: 340 }, data: { nodeType: "process", label: "建模与验证", width: 170, height: 64 } },
      { id: "output", position: { x: 310, y: 450 }, data: { nodeType: "output", label: "论文与成果输出", width: 180, height: 64 } },
    ],
    edges: [
      { id: "e1", source: "start", target: "input" }, { id: "e2", source: "input", target: "clean" }, { id: "e3", source: "clean", target: "model" }, { id: "e4", source: "model", target: "output" },
    ],
  },
  algorithm: {
    nodes: [
      { id: "start", position: { x: 290, y: 20 }, data: { nodeType: "start", label: "开始", width: 120, height: 52 } },
      { id: "input", position: { x: 290, y: 115 }, data: { nodeType: "input", label: "输入数据与参数", width: 170, height: 62 } },
      { id: "init", position: { x: 290, y: 220 }, data: { nodeType: "process", label: "初始化状态", width: 160, height: 60 } },
      { id: "check", position: { x: 290, y: 325 }, data: { nodeType: "decision", label: "满足收敛条件？", width: 180, height: 86 } },
      { id: "output", position: { x: 290, y: 455 }, data: { nodeType: "output", label: "输出最优结果", width: 170, height: 62 } },
      { id: "end", position: { x: 290, y: 560 }, data: { nodeType: "end", label: "结束", width: 120, height: 52 } },
    ],
    edges: [{ id: "e1", source: "start", target: "input" }, { id: "e2", source: "input", target: "init" }, { id: "e3", source: "init", target: "check" }, { id: "e4", source: "check", target: "output", label: "是" }, { id: "e5", source: "output", target: "end" }],
  },
  pipeline: {
    nodes: [
      { id: "raw", position: { x: 20, y: 210 }, data: { nodeType: "input", label: "原始数据", width: 150, height: 60 } },
      { id: "clean", position: { x: 220, y: 210 }, data: { nodeType: "process", label: "缺失值与异常清洗", width: 190, height: 64 } },
      { id: "check", position: { x: 460, y: 205 }, data: { nodeType: "decision", label: "缺失率 > 5%？", width: 180, height: 82 } },
      { id: "fill", position: { x: 460, y: 350 }, data: { nodeType: "process", label: "插补或剔除", width: 160, height: 60 } },
      { id: "output", position: { x: 700, y: 210 }, data: { nodeType: "output", label: "特征表", width: 150, height: 60 } },
    ],
    edges: [{ id: "e1", source: "raw", target: "clean" }, { id: "e2", source: "clean", target: "check" }, { id: "e3", source: "check", target: "fill", label: "是" }, { id: "e4", source: "fill", target: "output" }, { id: "e5", source: "check", target: "output", label: "否" }],
  },
};

const { nodes, edges, setNodes, setEdges, addNodes, addEdges, fitView } = useVueFlow();
const template = ref("research");
const selectedNodeId = ref<string | null>(null);
const selectedEdgeId = ref<string | null>(null);
const connectMode = ref(false);
const connectSource = ref<string | null>(null);
const flowRef = ref<HTMLElement>();
const activeTheme = computed(() => themeById("academic"));
provide("diagramTheme", activeTheme);
const selectedNode = computed(() => nodes.value.find((node) => node.id === selectedNodeId.value) || null);

function cloneTemplate(id: string) {
  return JSON.parse(JSON.stringify(templates[id] || templates.research)) as { nodes: Node[]; edges: Edge[] };
}
function applyTemplate(id: string) {
  const graph = cloneTemplate(id);
  setNodes(graph.nodes);
  setEdges(graph.edges);
  selectedNodeId.value = null;
  selectedEdgeId.value = null;
  connectSource.value = null;
}
function loadTemplate() { applyTemplate(template.value); void nextTick(() => fitView({ padding: 0.15 })); }
function onNodeClick(event: NodeMouseEvent) {
  const node = event.node;
  selectedEdgeId.value = null;
  selectedNodeId.value = node.id;
  if (!connectMode.value) return;
  if (!connectSource.value) { connectSource.value = node.id; return; }
  if (connectSource.value === node.id) return;
  if (!edges.value.some((edge) => edge.source === connectSource.value && edge.target === node.id)) {
    addEdges({ id: `edge-${Date.now()}`, source: connectSource.value!, target: node.id, type: "default", markerEnd: MarkerType.ArrowClosed });
  }
  connectSource.value = null;
  connectMode.value = false;
}
function onEdgeClick(event: EdgeMouseEvent) { selectedEdgeId.value = event.edge.id; selectedNodeId.value = null; }
function clearSelection() { selectedNodeId.value = null; selectedEdgeId.value = null; connectSource.value = null; }
function onConnect(connection: Connection) {
  if (!connection.source || !connection.target) return;
  addEdges({ id: `edge-${Date.now()}`, source: connection.source, target: connection.target, sourceHandle: connection.sourceHandle || undefined, targetHandle: connection.targetHandle || undefined, type: "default", markerEnd: MarkerType.ArrowClosed });
}
function updateSelectedLabel(event: Event) {
  if (!selectedNodeId.value) return;
  const label = (event.target as HTMLInputElement).value;
  setNodes(nodes.value.map((node) => node.id === selectedNodeId.value ? { ...node, data: { ...node.data, label } } : node));
}
function updateSelectedType(event: Event) {
  if (!selectedNodeId.value) return;
  const nodeType = (event.target as HTMLSelectElement).value;
  setNodes(nodes.value.map((node) => node.id === selectedNodeId.value ? { ...node, data: { ...node.data, nodeType } } : node));
}
function addNode() {
  const id = `node-${Date.now()}`;
  addNodes({ id, position: { x: 350 + (nodes.value.length % 4) * 28, y: 190 + (nodes.value.length % 5) * 34 }, data: { nodeType: "process", label: "新节点", width: 160, height: 60 } });
  selectedNodeId.value = id;
}
function deleteNode() {
  if (!selectedNodeId.value) return;
  const id = selectedNodeId.value;
  setNodes(nodes.value.filter((node) => node.id !== id));
  setEdges(edges.value.filter((edge) => edge.source !== id && edge.target !== id));
  selectedNodeId.value = null;
}
function deleteEdge() {
  if (!selectedEdgeId.value) return;
  setEdges(edges.value.filter((edge) => edge.id !== selectedEdgeId.value));
  selectedEdgeId.value = null;
}
function resetDemo() { template.value = "research"; applyTemplate("research"); localStorage.removeItem(STORAGE_KEY); void nextTick(() => fitView({ padding: 0.15 })); }
async function exportDiagram(format: "svg" | "png") {
  const graphNodes = nodes.value.map((node) => ({ id: node.id, position: node.position, data: node.data }));
  const graphEdges = edges.value.map((edge) => ({ id: edge.id, source: edge.source, target: edge.target, type: edge.type || "default", label: typeof edge.label === "string" ? edge.label : "", sourceHandle: edge.sourceHandle || undefined, targetHandle: edge.targetHandle || undefined, style: edge.style as Record<string, any>, data: edge.data as Record<string, any> }));
  if (format === "svg") await exportSvg("wenxu-flow-demo", graphNodes, graphEdges, { theme: activeTheme.value, background: true });
  else await exportPng("wenxu-flow-demo", graphNodes, graphEdges, { theme: activeTheme.value, background: true });
}
let saveTimer: number | undefined;
watch([nodes, edges], () => {
  window.clearTimeout(saveTimer);
  saveTimer = window.setTimeout(() => {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify({ template: template.value, nodes: nodes.value, edges: edges.value })); } catch { /* storage can be unavailable in private browsing */ }
  }, 180);
}, { deep: true });
onMounted(() => {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
    if (saved && Array.isArray(saved.nodes) && Array.isArray(saved.edges) && saved.nodes.length) {
      template.value = typeof saved.template === "string" && templates[saved.template] ? saved.template : "research";
      setNodes(saved.nodes);
      setEdges(saved.edges);
    } else applyTemplate("research");
  } catch { applyTemplate("research"); }
  void nextTick(() => fitView({ padding: 0.15 }));
});
onBeforeUnmount(() => window.clearTimeout(saveTimer));
</script>

<style scoped>
.demo-page { width: min(100% - 48px, 1280px); margin: auto; padding: 58px 0 0; }.demo-page-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 30px; margin-bottom: 28px; }.demo-page-head h1 { margin: 12px 0 10px; font-size: calc(42px * var(--site-type, 1)); letter-spacing: -.05em; }.demo-page-head p { max-width: 720px; margin: 0; color: var(--site-muted); font-size: 14px; line-height: 1.8; }.showcase-kicker { color: var(--site-accent); font-size: 11px; font-weight: 750; letter-spacing: .14em; }.boundary-badges { display: flex; gap: 8px; flex-shrink: 0; }.boundary-badges span { padding: 7px 10px; border: 1px solid var(--site-border); border-radius: 999px; color: var(--site-muted); background: var(--site-surface); font-size: 11px; }.boundary-badges .real { color: #137a52; border-color: #bde5d3; background: #edf9f3; }
.diagram-workspace { display: grid; grid-template-columns: 300px 1fr; gap: 18px; }.control-panel, .flow-panel { border: 1px solid var(--site-border); border-radius: var(--site-radius); background: var(--site-surface); }.control-panel { padding: 22px; }.panel-title { display: flex; align-items: center; gap: 10px; margin-bottom: 24px; }.panel-title span { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 8px; color: var(--site-on-accent); background: var(--site-accent); font-size: 10px; }.panel-title b { font-size: 14px; }.field-label { display: block; margin: 18px 0 9px; color: var(--site-muted); font-size: 11px; font-weight: 650; }select, input { width: 100%; box-sizing: border-box; min-height: 39px; padding: 0 11px; border: 1px solid var(--site-border); border-radius: 8px; outline: none; color: var(--site-fg); background: var(--site-bg); font: 12px var(--site-font); }input:disabled, select:disabled { opacity: .5; }select:focus, input:focus { border-color: var(--site-accent); }.button-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 18px; }.button-grid button { min-height: 37px; border: 1px solid var(--site-border); border-radius: 8px; color: var(--site-fg); background: var(--site-surface); font-size: 11px; cursor: pointer; }.button-grid button:hover:not(:disabled), .button-grid button.active { color: var(--site-accent); border-color: var(--site-accent); }.button-grid button:disabled { opacity: .4; cursor: not-allowed; }.button-grid .primary { color: var(--site-on-accent); border-color: var(--site-accent); background: var(--site-accent); }.export-grid { margin-top: 12px; }.interaction-hint { margin: 12px 0 0; color: var(--site-muted); font-size: 10px; line-height: 1.7; }.reset-button { width: 100%; min-height: 34px; margin-top: 10px; border: 0; color: var(--site-muted); background: transparent; font-size: 10px; text-decoration: underline; cursor: pointer; }.privacy-note { margin: 12px 0 0; color: var(--site-muted); font-size: 10px; line-height: 1.65; }
.flow-panel { overflow: hidden; }.flow-toolbar { min-height: 64px; padding: 12px 18px; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--site-border); }.flow-toolbar b { display: block; font-size: 13px; }.flow-toolbar small { color: var(--site-muted); font-size: 10px; }.flow-toolbar > span { padding: 6px 9px; border-radius: 999px; color: var(--site-accent); background: color-mix(in srgb, var(--site-accent) 8%, transparent); font-size: 10px; }.flow-canvas { height: 620px; background: #f8fafc; }.flow-canvas :deep(.vue-flow__node) { cursor: grab; }.flow-canvas :deep(.vue-flow__edge.selected .vue-flow__edge-path) { stroke: #246bfd; stroke-width: 3; }
.explain-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-top: 22px; }.explain-grid article { padding: 21px; border: 1px solid var(--site-border); border-radius: var(--site-radius); }.explain-grid span { color: var(--site-accent); font-size: 10px; font-weight: 750; }.explain-grid h3 { margin: 9px 0 7px; font-size: 15px; }.explain-grid p { margin: 0; color: var(--site-muted); font-size: 12px; line-height: 1.75; }.backend-note { margin-top: 18px; padding: 19px 22px; border-left: 3px solid #9aa6b5; border-radius: 0 10px 10px 0; background: color-mix(in srgb, var(--site-surface) 70%, transparent); }.backend-note b { font-size: 12px; }.backend-note p { margin: 5px 0 0; color: var(--site-muted); font-size: 12px; line-height: 1.7; }
@media (max-width: 900px) { .diagram-workspace { grid-template-columns: 1fr; }.control-panel { order: 2; }.demo-page-head { align-items: flex-start; flex-direction: column; }.explain-grid { grid-template-columns: 1fr; } }
@media (max-width: 620px) { .demo-page { width: min(100% - 32px, 1280px); padding-top: 38px; }.demo-page-head h1 { font-size: calc(34px * var(--site-type, 1)); }.flow-canvas { height: 520px; } }
</style>
