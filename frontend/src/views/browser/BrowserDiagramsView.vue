<template>
  <div class="dl-page">
    <PageHeader title="流程图" description="浏览器内编辑 · 内存保存 · Dagre 自动布局 · SVG / PNG 真实导出">
      <template #actions>
        <el-tag v-if="dirty" type="warning" effect="plain">未保存</el-tag>
        <el-button @click="newDiagram">新建</el-button>
        <el-button @click="jsonInput?.click()">导入 JSON</el-button>
        <input ref="jsonInput" type="file" accept="application/json,.json" hidden @change="importProject" />
        <el-button @click="exportProject">导出项目</el-button>
        <el-dropdown @command="exportDiagram">
          <el-button>
            <el-icon style="margin-right: 4px"><Download /></el-icon>导出图像
            <el-icon style="margin-left: 4px"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="svg">SVG（矢量）</el-dropdown-item>
              <el-dropdown-item command="png">PNG（{{ pngScale }}×）</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <el-button type="primary" :loading="saving" @click="saveDiagram">保存到本次会话</el-button>
      </template>
    </PageHeader>

    <div class="diagram-workbench" :class="{ focus: focusMode }">
      <aside class="dl-col left-col">
        <div class="dl-card">
          <div class="dl-card-title">节点库</div>
          <div class="node-palette">
            <div v-for="n in NODE_LIBRARY" :key="n.type" class="palette-item" :title="`添加${n.label}`" @click="addNodeOfType(n.type)">
              <svg viewBox="0 0 40 24" class="glyph"><g v-html="paletteGlyph(n.type)" /></svg>
              <span>{{ n.label }}</span>
            </div>
          </div>
          <div class="dl-muted" style="margin-top: 6px">点击添加；白色圆点拖动连线（右/下为输出）。</div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">专业模板</div>
          <div class="template-list">
            <div v-for="t in DIAGRAM_TEMPLATES" :key="t.id" class="template-item" @click="applyTemplate(t)">
              <div class="tpl-name">{{ t.name }}</div>
              <div class="tpl-desc">{{ t.description }}</div>
              <el-tag size="small" effect="plain">{{ themeName(t.theme) }}</el-tag>
            </div>
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">
            本次会话保存
            <el-button size="small" text @click="refreshDiagrams">刷新</el-button>
          </div>
          <div class="session-note">仅保存在当前页面内存中，刷新或关闭后清除。</div>
          <EmptyState v-if="!diagrams.length" text="暂无已保存流程图" />
          <div v-else class="dl-col" style="gap: 6px; max-height: 24vh; overflow: auto">
            <div v-for="d in diagrams" :key="d.id" class="dl-list-item" :class="{ active: currentId === d.id }" @click="loadDiagram(d)">
              <div class="name">{{ d.name }}</div>
              <div class="meta">{{ d.graph_data?.theme ? themeName(d.graph_data.theme) : "Academic" }} · {{ d.graph_data?.nodes?.length || 0 }} 节点</div>
              <el-button class="delete-saved" size="small" text type="danger" @click.stop="removeSaved(d.id)">删除</el-button>
            </div>
          </div>
        </div>
      </aside>

      <main class="dl-col center-col">
        <div class="dl-card" style="padding: 12px">
          <div class="editor-toolbar">
            <el-button :type="focusMode ? 'primary' : 'default'" @click="focusMode = !focusMode">{{ focusMode ? "退出专注" : "专注模式" }}</el-button>
            <el-input v-model="diagramName" placeholder="流程图名称" class="name-input" @focus="beginTextEdit" @blur="endTextEdit" />
            <el-select v-model="themeId" style="width: 168px" @change="onThemeChange">
              <el-option v-for="t in DIAGRAM_THEMES" :key="t.id" :label="t.name" :value="t.id" />
            </el-select>
            <el-select v-model="direction" style="width: 110px">
              <el-option label="自上而下" value="TB" />
              <el-option label="自左向右" value="LR" />
              <el-option label="自下而上" value="BT" />
              <el-option label="自右向左" value="RL" />
            </el-select>
            <el-button @click="autoLayout">自动布局</el-button>
            <el-button @click="requestFit">适应画布</el-button>
            <div class="toolbar-sep" />
            <el-tooltip content="撤销 (Ctrl+Z)"><el-button :disabled="!past.length" @click="undo">↶</el-button></el-tooltip>
            <el-tooltip content="重做 (Ctrl+Y)"><el-button :disabled="!future.length" @click="redo">↷</el-button></el-tooltip>
            <el-tooltip content="复制 (Ctrl+C)"><el-button @click="copySelection">复制</el-button></el-tooltip>
            <el-tooltip content="粘贴 (Ctrl+V)"><el-button :disabled="!clipboard.nodes.length" @click="pasteClipboard">粘贴</el-button></el-tooltip>
            <el-button :disabled="selectedNodes.length < 2" @click="groupSelection">成组</el-button>
            <el-button :disabled="!selectedNode?.parentNode && selectedNode?.data?.nodeType !== 'group'" @click="ungroupSelection">解组</el-button>
            <el-button type="danger" plain @click="deleteSelection">删除</el-button>
          </div>

          <div class="editor-toolbar second">
            <span class="dl-muted">对齐：</span>
            <el-button size="small" :disabled="selectedNodes.length < 2" @click="align('left')">左</el-button>
            <el-button size="small" :disabled="selectedNodes.length < 2" @click="align('hcenter')">水平居中</el-button>
            <el-button size="small" :disabled="selectedNodes.length < 2" @click="align('right')">右</el-button>
            <el-button size="small" :disabled="selectedNodes.length < 2" @click="align('top')">上</el-button>
            <el-button size="small" :disabled="selectedNodes.length < 2" @click="align('vcenter')">垂直居中</el-button>
            <el-button size="small" :disabled="selectedNodes.length < 2" @click="align('bottom')">下</el-button>
            <div class="toolbar-sep" />
            <el-select v-model="defaultEdgeType" size="small" style="width: 118px" @change="updateDefaultEdgeStyle">
              <el-option label="正交连线" value="smoothstep" />
              <el-option label="折线连线" value="step" />
              <el-option label="直线" value="straight" />
              <el-option label="曲线" value="bezier" />
            </el-select>
            <el-select v-model="defaultArrow" size="small" style="width: 108px" @change="updateDefaultEdgeStyle">
              <el-option label="单向箭头" value="end" />
              <el-option label="双向箭头" value="both" />
              <el-option label="无箭头" value="none" />
            </el-select>
            <div class="toolbar-sep" />
            <span class="dl-muted">PNG</span>
            <el-select v-model="pngScale" size="small" style="width: 78px" aria-label="PNG 导出倍率">
              <el-option label="1×" :value="1" />
              <el-option label="2×" :value="2" />
              <el-option label="3×" :value="3" />
              <el-option label="4×" :value="4" />
            </el-select>
            <span class="dl-muted" style="margin-left: auto">{{ nodeCount }} 节点 · {{ edgeCount }} 连线 · {{ selectedNodes.length }} 选中</span>
          </div>

          <div class="dl-flow-wrap">
            <VueFlow
              :node-types="nodeTypes"
              :edge-types="edgeTypes"
              :min-zoom="0.01"
              :max-zoom="2.2"
              :delete-key-code="null"
              :selection-on-drag="true"
              :pan-on-drag="[1, 2]"
              :default-edge-options="{ type: 'dl' }"
              @node-click="onNodeClick"
              @edge-click="onEdgeClick"
              @pane-click="clearSelection"
              @node-drag-start="beginDrag"
              @node-drag-stop="endDrag"
            >
              <Background v-if="showGrid" pattern-color="#DCE3EC" :gap="18" />
              <Controls />
            </VueFlow>
          </div>
        </div>
      </main>

      <aside class="dl-col right-col">
        <div class="dl-card property-card">
          <el-tabs v-model="propTab">
            <el-tab-pane label="节点" name="node">
              <template v-if="selectedNode">
                <div class="selected-head">
                  <span class="mini-badge">{{ nodeDraft.nodeType.slice(0, 2).toUpperCase() }}</span>
                  <span class="dl-muted">{{ selectedNode.id }}</span>
                  <el-button text type="danger" size="small" style="margin-left: auto" @click="deleteSelection">删除</el-button>
                </div>
                <el-form label-position="top" size="small">
                  <el-form-item label="节点类型">
                    <el-select v-model="nodeDraft.nodeType" style="width: 100%" @change="applyNodeType">
                      <el-option v-for="n in NODE_LIBRARY" :key="n.type" :label="n.label" :value="n.type" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="所属分组">
                    <el-select v-model="nodeDraft.parentId" clearable placeholder="画布根层" style="width:100%" @change="applyParent">
                      <el-option v-for="g in availableGroups" :key="g.id" :label="g.data.label || '分组'" :value="g.id" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="节点文字">
                    <el-input v-model="nodeDraft.label" type="textarea" :rows="3" @focus="beginTextEdit" @blur="endTextEdit" @input="applyNodeLabel" />
                  </el-form-item>
                  <el-form-item label="副标题">
                    <el-input v-model="nodeDraft.subtitle" placeholder="技术组件说明（可选）" @focus="beginTextEdit" @blur="endTextEdit" @input="applyNodeLabel" />
                  </el-form-item>
                  <div class="form-grid">
                    <el-form-item label="宽度（px）">
                      <el-input-number v-model="nodeDraft.width" :min="80" :max="640" :step="4" style="width: 100%" @change="applyNodeSize" />
                    </el-form-item>
                    <el-form-item label="高度（px）">
                      <el-input-number v-model="nodeDraft.height" :min="36" :max="480" :step="4" style="width: 100%" @change="applyNodeSize" />
                    </el-form-item>
                    <el-form-item label="字号（px）">
                      <el-input-number v-model="nodeDraft.fontSize" :min="9" :max="28" style="width: 100%" @change="applyNodeStyle" />
                    </el-form-item>
                    <el-form-item label="文字加粗">
                      <el-switch v-model="nodeDraft.bold" @change="applyNodeStyle" />
                    </el-form-item>
                  </div>
                  <div class="color-grid">
                    <div class="color-item"><span class="dl-label">填充</span><el-color-picker v-model="nodeDraft.fill" @change="applyNodeStyle" /></div>
                    <div class="color-item"><span class="dl-label">边框</span><el-color-picker v-model="nodeDraft.stroke" @change="applyNodeStyle" /></div>
                    <div class="color-item"><span class="dl-label">文字</span><el-color-picker v-model="nodeDraft.textColor" @change="applyNodeStyle" /></div>
                  </div>
                  <el-button size="small" text @click="resetNodeColors">恢复主题配色</el-button>
                </el-form>
              </template>
              <template v-else-if="selectedNodes.length > 1">
                <div class="hint-box">已选择 {{ selectedNodes.length }} 个节点，可使用顶部对齐工具批量排列。</div>
              </template>
              <EmptyState v-else text="未选中节点" hint="点击节点编辑文字、尺寸与配色" />
            </el-tab-pane>

            <el-tab-pane label="连线" name="edge">
              <template v-if="selectedEdge">
                <el-form label-position="top" size="small">
                  <el-form-item label="连线文字">
                    <el-input v-model="edgeDraft.label" @focus="beginTextEdit" @blur="endTextEdit" @input="applyEdgeLabel" />
                  </el-form-item>
                  <el-form-item label="连线样式">
                    <el-select v-model="edgeDraft.type" style="width: 100%" @change="applyEdgeStyle">
                      <el-option label="正交连线" value="smoothstep" />
                      <el-option label="折线连线" value="step" />
                      <el-option label="直线" value="straight" />
                      <el-option label="曲线" value="bezier" />
                    </el-select>
                  </el-form-item>
                  <div class="form-grid">
                    <el-form-item label="箭头">
                      <el-select v-model="edgeDraft.arrow" style="width: 100%" @change="applyEdgeStyle">
                        <el-option label="单向" value="end" />
                        <el-option label="双向" value="both" />
                        <el-option label="无" value="none" />
                      </el-select>
                    </el-form-item>
                    <el-form-item label="虚线">
                      <el-switch v-model="edgeDraft.dashed" @change="applyEdgeStyle" />
                    </el-form-item>
                    <el-form-item label="线宽">
                      <el-input-number v-model="edgeDraft.width" :min="0.5" :max="6" :step="0.1" style="width: 100%" @change="applyEdgeStyle" />
                    </el-form-item>
                  </div>
                  <div class="color-item"><span class="dl-label">线条颜色</span><el-color-picker v-model="edgeDraft.color" @change="applyEdgeStyle" /></div>
                  <el-button size="small" text @click="resetEdgeColor">恢复主题线条色</el-button>
                  <el-button type="danger" plain size="small" style="margin-top: 10px" @click="deleteSelection">删除连线</el-button>
                </el-form>
              </template>
              <EmptyState v-else text="未选中连线" hint="点击连线编辑箭头、线型与标签" />
            </el-tab-pane>

            <el-tab-pane label="画布" name="canvas">
              <el-form label-position="top" size="small">
                <el-form-item label="视觉风格">
                  <el-select v-model="themeId" style="width: 100%" @change="onThemeChange">
                    <el-option v-for="t in DIAGRAM_THEMES" :key="t.id" :label="t.name" :value="t.id" />
                  </el-select>
                </el-form-item>
                <div class="hint-box">{{ activeTheme.description }}</div>
                <div class="theme-meta">
                  <span>线宽 {{ activeTheme.strokeWidth }}px</span>
                  <span>圆角 {{ activeTheme.cornerRadius }}px</span>
                  <span>{{ activeTheme.shadow ? "轻阴影" : "无阴影" }}</span>
                </div>
                <el-form-item label="布局方向">
                  <el-select v-model="direction" style="width: 100%">
                    <el-option label="自上而下" value="TB" />
                    <el-option label="自左向右" value="LR" />
                    <el-option label="自下而上" value="BT" />
                    <el-option label="自右向左" value="RL" />
                  </el-select>
                </el-form-item>
                <el-form-item label="背景网格">
                  <el-switch v-model="showGrid" />
                </el-form-item>
                <div class="hint-box">导出自动裁切到内容边界，保留文字、连线与颜色，不含工具栏、选框或光标。</div>
              </el-form>
            </el-tab-pane>
          </el-tabs>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, provide, reactive, ref, watch } from "vue";
import { onBeforeRouteLeave, useRoute } from "vue-router";
import { absolutePosition, descendants, flattenNodes, parentFirst, restoreNodes } from "@/utils/diagramModel";
import { ElMessage, ElMessageBox } from "element-plus";
import { VueFlow, useVueFlow, MarkerType } from "@vue-flow/core";
import { Background } from "@vue-flow/background";
import { Controls } from "@vue-flow/controls";
import "@vue-flow/core/dist/style.css";
import "@vue-flow/core/dist/theme-default.css";
import "@vue-flow/controls/dist/style.css";
import * as dagre from "dagre";
import { downloadBlob, downloadText, safeFileName } from "@/utils/download";
import { useWorkbenchStore } from "@/stores/workbench";
import type { SessionDiagram } from "@/stores/workbench";
import { validateGraphProject } from "@/runtime/figure";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";
import { DIAGRAM_THEMES, NODE_LIBRARY, nodeDefaults, nodeTokens, themeById } from "@/utils/diagramTheme";
import { DIAGRAM_TEMPLATES, type DiagramTemplate } from "@/utils/diagramTemplates";
import { buildDiagramSvg, exportSvg } from "@/utils/diagramExport";

import StartNode from "@/components/diagram/nodes/StartNode.vue";
import EndNode from "@/components/diagram/nodes/EndNode.vue";
import ProcessNode from "@/components/diagram/nodes/ProcessNode.vue";
import DecisionNode from "@/components/diagram/nodes/DecisionNode.vue";
import InputNode from "@/components/diagram/nodes/InputNode.vue";
import OutputNode from "@/components/diagram/nodes/OutputNode.vue";
import DatabaseNode from "@/components/diagram/nodes/DatabaseNode.vue";
import ModelNode from "@/components/diagram/nodes/ModelNode.vue";
import ServiceNode from "@/components/diagram/nodes/ServiceNode.vue";
import GroupNode from "@/components/diagram/nodes/GroupNode.vue";
import NoteNode from "@/components/diagram/nodes/NoteNode.vue";
import DiagramEdge from "@/components/diagram/DiagramEdge.vue";

const edgeTypes: any = { dl: DiagramEdge };

const nodeTypes: any = {
  "dl-start": StartNode,
  "dl-end": EndNode,
  "dl-process": ProcessNode,
  "dl-decision": DecisionNode,
  "dl-input": InputNode,
  "dl-output": OutputNode,
  "dl-database": DatabaseNode,
  "dl-model": ModelNode,
  "dl-service": ServiceNode,
  "dl-group": GroupNode,
  "dl-note": NoteNode,
};

const { nodes, edges, addNodes, addEdges, setNodes, setEdges, onConnect, fitView, getSelectedNodes, screenToFlowCoordinate } = useVueFlow();

const routerRoute = useRoute();
const figureMetadata = ref<any>(null);
const themeId = ref("academic");
const activeTheme = computed(() => themeById(themeId.value));
provide("diagramTheme", activeTheme);

const workbench = useWorkbenchStore();
const diagrams = computed(() => workbench.listDiagrams());
const currentId = ref("");
const diagramName = ref("未命名流程图");
const saving = ref(false);
const jsonInput = ref<HTMLInputElement>();
const pngScale = ref(2);
const propTab = ref("node");
const direction = ref<"TB" | "LR" | "BT" | "RL">("TB");
const showGrid = ref(true);
const focusMode = ref(false);
const defaultEdgeType = ref("smoothstep");
const defaultArrow = ref<"end" | "both" | "none">("end");
const selectedNode = ref<any>(null);
const selectedEdge = ref<any>(null);
const nodeDraft = reactive<any>({ nodeType: "process", label: "", subtitle: "", width: 168, height: 56, fontSize: null, bold: false, fill: null, stroke: null, textColor: null, parentId: "" });
const edgeDraft = reactive<any>({ label: "", type: "smoothstep", arrow: "end", width: 1.4, color: null, dashed: false });
const past = ref<string[]>([]);
const future = ref<string[]>([]);
const clipboard = reactive<{ nodes: any[]; edges: any[] }>({ nodes: [], edges: [] });
let seq = 1;
let loadEpoch = 0;
let restoring = false;
let pendingBefore: string | null = null;
let pendingToken = 0;
let interactionBefore: string | null = null;
let interactionActive = false;
const savedFingerprint = ref("");
const dirty = computed(() => documentFingerprint() !== savedFingerprint.value);
const availableGroups = computed(() => {
  const excluded = descendants(nodes.value as any[], new Set(selectedNode.value ? [selectedNode.value.id] : []));
  return (nodes.value as any[]).filter((n) => n.data?.nodeType === "group" && !excluded.has(n.id));
});
function documentFingerprint() {
  const state = JSON.parse(snapshot());
  delete state.currentId;
  return JSON.stringify(state);
}
function recordBefore(before: string) {
  if (before === snapshot()) return;
  if (past.value[past.value.length - 1] !== before) past.value.push(before);
  if (past.value.length > 60) past.value.shift();
  future.value = [];
}
function flushHistory() {
  pendingToken++;
  if (pendingBefore !== null) { const before = pendingBefore; pendingBefore = null; recordBefore(before); }
}
function beginInteraction() {
  flushHistory();
  if (!interactionActive) { interactionBefore = snapshot(); interactionActive = true; }
}
function endInteraction() {
  if (!interactionActive) return;
  interactionActive = false;
  const before = interactionBefore;
  interactionBefore = null;
  if (before) recordBefore(before);
}
function beginTextEdit() { beginInteraction(); }
function endTextEdit() { endInteraction(); }
function beginDrag() { beginInteraction(); }
function endDrag() { endInteraction(); }
watch(snapshot, (_current, previous) => {
  if (restoring || interactionActive) return;
  if (pendingBefore === null) pendingBefore = previous;
  const token = ++pendingToken;
  queueMicrotask(() => { if (token === pendingToken) flushHistory(); });
}, { flush: "sync" });
function suspendHistory(action: () => void) {
  restoring = true;
  pendingBefore = null;
  pendingToken++;
  interactionActive = false;
  interactionBefore = null;
  try { action(); } finally { restoring = false; }
}
async function confirmDiscard(): Promise<boolean> {
  endInteraction(); flushHistory();
  if (!dirty.value) return true;
  try { await ElMessageBox.confirm("当前流程图有未保存修改，继续将放弃这些修改。", "未保存修改", { type: "warning", confirmButtonText: "放弃修改", cancelButtonText: "继续编辑" }); return true; }
  catch { return false; }
}
function beforeUnload(event: BeforeUnloadEvent) {
  if (dirty.value) { event.preventDefault(); event.returnValue = ""; }
}
onBeforeRouteLeave(() => confirmDiscard());

const nodeCount = computed(() => nodes.value.length);
const edgeCount = computed(() => edges.value.length);
const selectedNodes = computed(() => (getSelectedNodes.value || []) as any[]);

function themeName(id: string) {
  return themeById(id).name.split(" ")[0];
}

function paletteGlyph(type: string) {
  const t = activeTheme.value;
  const tk = nodeTokens(t, type);
  const common = `fill="${tk.fill}" stroke="${tk.stroke}" stroke-width="1"`;
  switch (type) {
    case "start":
    case "end":
      return `<rect x="4" y="7" width="32" height="10" rx="5" ${common}/>`;
    case "decision":
      return `<polygon points="20,4 36,12 20,20 4,12" ${common}/>`;
    case "input":
    case "output":
      return `<polygon points="9,7 36,7 31,17 4,17" ${common}/>`;
    case "database":
      return `<rect x="8" y="6" width="24" height="13" ${common}/><ellipse cx="20" cy="6" rx="12" ry="3" ${common}/>`;
    case "model":
      return `<polygon points="10,6 30,6 36,12 30,18 10,18 4,12" ${common}/>`;
    case "service":
      return `<rect x="5" y="5" width="30" height="14" rx="2" ${common}/><line x1="5" y1="10" x2="35" y2="10" stroke="${tk.accent || tk.stroke}" stroke-width="2"/>`;
    case "group":
      return `<rect x="4" y="5" width="32" height="14" rx="3" fill="none" stroke="${tk.stroke}" stroke-width="1" stroke-dasharray="3 2"/>`;
    case "note":
      return `<path d="M6,5 L28,5 L34,11 L34,19 L6,19 Z" ${common}/>`;
    default:
      return `<rect x="6" y="6" width="28" height="12" rx="2" ${common}/>`;
  }
}

function makeNode(nodeType: string, label: string, position = { x: 120, y: 80 }, overrides: any = {}) {
  const d = nodeDefaults(nodeType);
  const width = Number(overrides.width) || d.width;
  const height = Number(overrides.height) || d.height;
  return {
    id: `n${Date.now().toString(36)}${seq++}`,
    type: `dl-${nodeType}`,
    position,
    data: {
      label,
      nodeType,
      subtitle: overrides.subtitle || "",
      width,
      height,
      fontSize: overrides.fontSize || null,
      bold: !!overrides.bold,
      fill: overrides.fill || null,
      stroke: overrides.stroke || null,
      textColor: overrides.textColor || null,
    },
    style: { width: `${width}px`, height: `${height}px` },
  };
}

function edgeStyleFromLegacy(type: string): "orthogonal" | "straight" | "bezier" {
  if (type === "straight") return "straight";
  if (type === "bezier") return "bezier";
  return "orthogonal";
}

function legacyFromEdgeStyle(style: string | undefined, fallback: string): string {
  if (style === "straight") return "straight";
  if (style === "bezier") return "bezier";
  if (style === "orthogonal") return "smoothstep";
  return fallback;
}

function markerFor(arrow: string) {
  if (arrow === "none") return { markerEnd: undefined as any, markerStart: undefined as any };
  if (arrow === "both") return { markerEnd: MarkerType.ArrowClosed, markerStart: MarkerType.ArrowClosed };
  return { markerEnd: MarkerType.ArrowClosed, markerStart: undefined as any };
}

function handlesFor(dir: string) {
  switch (dir) {
    case "LR":
      return { source: "right", target: "left" };
    case "BT":
      return { source: "top", target: "bottom" };
    case "RL":
      return { source: "left", target: "right" };
    default:
      return { source: "bottom", target: "top" };
  }
}

function makeEdge(source: string, target: string, label = "", opts: any = {}) {
  const arrow = opts.arrow || defaultArrow.value;
  const type = opts.type || defaultEdgeType.value;
  const handles = handlesFor(direction.value);
  return {
    id: `e-${source}-${target}-${Date.now().toString(36)}${seq++}`,
    source,
    target,
    type: "dl",
    label,
    sourceHandle: opts.sourceHandle ?? handles.source,
    targetHandle: opts.targetHandle ?? handles.target,
    ...markerFor(arrow),
    style: {
      stroke: opts.color || activeTheme.value.edge,
      strokeWidth: Number(opts.width) || 1.4,
      strokeDasharray: opts.dashed ? "6 4" : undefined,
    },
    data: { arrow, dashed: !!opts.dashed, width: opts.width || null, color: opts.color || null, edgeStyle: edgeStyleFromLegacy(type) },
  };
}

onConnect((params: any) => {
  if (edges.value.length >= 400) { ElMessage.warning("每张流程图最多400条连线，请先删减连线。"); return; }
  addEdges([makeEdge(params.source, params.target, "", { sourceHandle: params.sourceHandle, targetHandle: params.targetHandle })]);
});

function addNodeOfType(type: string) {
  if (nodes.value.length >= 200) { ElMessage.warning("每张流程图最多200个节点，请先删减节点。"); return; }
  const rect = document.querySelector(".dl-flow-wrap")?.getBoundingClientRect();
  const center = rect
    ? screenToFlowCoordinate({ x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 })
    : { x: 160 + (nodes.value.length % 4) * 190, y: 80 + Math.floor(nodes.value.length / 4) * 120 };
  const def = nodeDefaults(type);
  const node = makeNode(type, def.label, { x: Math.round(center.x - def.width / 2), y: Math.round(center.y - def.height / 2) });
  addNodes([node]);
  setTimeout(() => onNodeClick({ node }), 30);
}

function onNodeClick({ node }: any) {
  selectedNode.value = node;
  selectedEdge.value = null;
  propTab.value = "node";
  Object.assign(nodeDraft, {
    nodeType: node.data?.nodeType || "process",
    label: node.data?.label || "",
    subtitle: node.data?.subtitle || "",
    parentId: node.parentNode || "",
    width: Number(node.data?.width) || nodeDefaults(node.data?.nodeType).width,
    height: Number(node.data?.height) || nodeDefaults(node.data?.nodeType).height,
    fontSize: node.data?.fontSize || null,
    bold: !!node.data?.bold,
    fill: node.data?.fill || null,
    stroke: node.data?.stroke || null,
    textColor: node.data?.textColor || null,
  });
}

function onEdgeClick({ edge }: any) {
  selectedEdge.value = edge;
  selectedNode.value = null;
  propTab.value = "edge";
  Object.assign(edgeDraft, {
    label: typeof edge.label === "string" ? edge.label : "",
    type: legacyFromEdgeStyle(edge.data?.edgeStyle, edge.type === "dl" ? "smoothstep" : edge.type || "smoothstep"),
    arrow: edge.data?.arrow || "end",
    width: Number(edge.data?.width) || Number(edge.style?.strokeWidth) || 1.4,
    color: edge.data?.color || null,
    dashed: !!edge.data?.dashed,
  });
}

function clearSelection() {
  selectedNode.value = null;
  selectedEdge.value = null;
}

function findNode() {
  return (nodes.value as any[]).find((n) => n.id === selectedNode.value?.id);
}

function applyNodeType() {
  const node = findNode();
  if (!node) return;
  if (node.data?.nodeType === "group" && nodeDraft.nodeType !== "group") {
    const all = nodes.value as any[];
    const positions = new Map(all.map((n) => [n.id, absolutePosition(all, n.id)]));
    for (const child of all.filter((n) => n.parentNode === node.id)) {
      child.position = positions.get(child.id); delete child.parentNode; delete child.extent; delete child.expandParent;
    }
  }
  const def = nodeDefaults(nodeDraft.nodeType);
  node.type = `dl-${nodeDraft.nodeType}`;
  node.data = { ...node.data, nodeType: nodeDraft.nodeType, width: def.width, height: def.height };
  node.style = { ...(node.style || {}), width: `${def.width}px`, height: `${def.height}px` };
  nodeDraft.width = def.width;
  nodeDraft.height = def.height;
  setNodes([...nodes.value] as any);
}

function applyNodeLabel() {
  const node = findNode();
  if (!node) return;
  node.data = { ...node.data, label: nodeDraft.label, subtitle: nodeDraft.subtitle };
}

function applyNodeSize() {
  const node = findNode();
  if (!node) return;
  node.data = { ...node.data, width: nodeDraft.width, height: nodeDraft.height };
  node.style = { ...(node.style || {}), width: `${nodeDraft.width}px`, height: `${nodeDraft.height}px` };
  setNodes([...nodes.value] as any);
}

function applyNodeStyle() {
  const node = findNode();
  if (!node) return;
  node.data = {
    ...node.data,
    fontSize: nodeDraft.fontSize || null,
    bold: !!nodeDraft.bold,
    fill: nodeDraft.fill || null,
    stroke: nodeDraft.stroke || null,
    textColor: nodeDraft.textColor || null,
  };
}

function resetNodeColors() {
  nodeDraft.fill = null;
  nodeDraft.stroke = null;
  nodeDraft.textColor = null;
  applyNodeStyle();
}

function applyEdgeLabel() {
  const edge = (edges.value as any[]).find((e) => e.id === selectedEdge.value?.id);
  if (edge) edge.label = edgeDraft.label;
}

function applyEdgeStyle() {
  const edge = (edges.value as any[]).find((e) => e.id === selectedEdge.value?.id);
  if (!edge) return;
  edge.type = "dl";
  const marks = markerFor(edgeDraft.arrow);
  edge.markerEnd = marks.markerEnd;
  edge.markerStart = marks.markerStart;
  edge.style = {
    ...(edge.style || {}),
    stroke: edgeDraft.color || activeTheme.value.edge,
    strokeWidth: edgeDraft.width,
    strokeDasharray: edgeDraft.dashed ? "6 4" : undefined,
  };
  edge.data = { ...(edge.data || {}), arrow: edgeDraft.arrow, dashed: edgeDraft.dashed, width: edgeDraft.width, color: edgeDraft.color || null, edgeStyle: edgeStyleFromLegacy(edgeDraft.type) };
}

function resetEdgeColor() {
  edgeDraft.color = null;
  applyEdgeStyle();
}

function updateDefaultEdgeStyle() {
  if (selectedEdge.value) {
    edgeDraft.type = defaultEdgeType.value;
    edgeDraft.arrow = defaultArrow.value;
    applyEdgeStyle();
  }
}

function deleteSelection() {
  let ids = new Set(selectedNodes.value.map((n) => n.id));
  if (selectedNode.value) ids.add(selectedNode.value.id);
  if (!ids.size && !selectedEdge.value) return;
  ids = descendants(nodes.value as any[], ids);
  if (ids.size) {
    setNodes((nodes.value as any[]).filter((n) => !ids.has(n.id)) as any);
    setEdges((edges.value as any[]).filter((e) => !ids.has(e.source) && !ids.has(e.target)) as any);
  }
  if (selectedEdge.value) {
    setEdges((edges.value as any[]).filter((e) => e.id !== selectedEdge.value.id) as any);
  }
  clearSelection();
}

function snapshot() {
  return JSON.stringify({
    diagramName: diagramName.value,
    currentId: currentId.value,
    figureMetadata: figureMetadata.value,
    theme: themeId.value,
    direction: direction.value,
    showGrid: showGrid.value,
    nodes: (nodes.value as any[]).map((n) => ({
      id: n.id,
      type: n.type,
      parentNode: n.parentNode,
      expandParent: !!n.parentNode,
      position: { x: n.position.x, y: n.position.y },
      data: { ...n.data },
      style: { ...(n.style || {}) },
    })),
    edges: (edges.value as any[]).map((e) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      type: e.type,
      label: e.label || "",
      sourceHandle: e.sourceHandle,
      targetHandle: e.targetHandle,
      style: { ...(e.style || {}) },
      data: { ...(e.data || {}) },
    })),
  });
}

function restore(json: string) {
  const data = JSON.parse(json);
  suspendHistory(() => {
    diagramName.value = data.diagramName || "未命名流程图";
    currentId.value = data.currentId || "";
    figureMetadata.value = data.figureMetadata || null;
    themeId.value = data.theme || "academic";
    direction.value = data.direction || "TB";
    showGrid.value = data.showGrid ?? true;
    setNodes(parentFirst(data.nodes) as any);
    setEdges(data.edges.map((e: any) => ({ ...e, type: "dl", ...markerFor(e.data?.arrow || "end") })) as any);
  });
  clearSelection();
}
function undo() {
  endInteraction(); flushHistory();
  const prev = past.value.pop();
  if (!prev) return;
  future.value.push(snapshot()); restore(prev);
}
function redo() {
  endInteraction(); flushHistory();
  const next = future.value.pop();
  if (!next) return;
  past.value.push(snapshot()); restore(next);
}

function copySelection() {
  const selected = selectedNodes.value.length ? selectedNodes.value : selectedNode.value ? [selectedNode.value] : [];
  const all = nodes.value as any[];
  const ids = descendants(all, new Set(selected.map((n) => n.id)));
  if (!ids.size) return;
  clipboard.nodes = all.filter((n) => ids.has(n.id)).map((n) => ({
    oldId: n.id, type: n.type, parentNode: ids.has(n.parentNode) ? n.parentNode : undefined,
    position: ids.has(n.parentNode) ? { ...n.position } : absolutePosition(all, n.id), data: JSON.parse(JSON.stringify(n.data)),
  }));
  clipboard.edges = (edges.value as any[]).filter((e) => ids.has(e.source) && ids.has(e.target)).map((e) => JSON.parse(JSON.stringify({
    sourceOld: e.source, targetOld: e.target, label: e.label || "", sourceHandle: e.sourceHandle, targetHandle: e.targetHandle,
    style: e.style, data: { ...e.data, edgeStyle: e.data?.edgeStyle || edgeStyleFromLegacy(e.type) },
  })));
  ElMessage.success(`已复制 ${clipboard.nodes.length} 个节点`);
}
function pasteClipboard() {
  if (!clipboard.nodes.length) return;
  if (nodes.value.length + clipboard.nodes.length > 200 || edges.value.length + clipboard.edges.length > 400) { ElMessage.warning("粘贴后将超出200节点/400连线上限，请缩小选择范围。"); return; }
  const idMap = new Map<string, string>();
  for (const n of clipboard.nodes) idMap.set(n.oldId, `n${Date.now().toString(36)}${seq++}`);
  const newNodes = clipboard.nodes.map((n) => {
    const copied = makeNode(n.data.nodeType || "process", n.data.label, {
      x: n.position.x + (n.parentNode ? 0 : 36), y: n.position.y + (n.parentNode ? 0 : 36),
    }, n.data) as any;
    copied.id = idMap.get(n.oldId);
    if (n.parentNode) { copied.parentNode = idMap.get(n.parentNode); copied.expandParent = true; }
    return copied;
  });
  addNodes(parentFirst(newNodes) as any);
  const newEdges = clipboard.edges.map((e) => ({
    ...makeEdge(idMap.get(e.sourceOld)!, idMap.get(e.targetOld)!, e.label, {
      type: legacyFromEdgeStyle(e.data?.edgeStyle, "smoothstep"), ...e.data,
      sourceHandle: e.sourceHandle, targetHandle: e.targetHandle,
    }), style: { ...e.style }, data: { ...e.data },
  }));
  if (newEdges.length) addEdges(newEdges as any);
  ElMessage.success(`已粘贴 ${newNodes.length} 个节点`);
}

function groupSelection() {
  if (nodes.value.length >= 200) { ElMessage.warning("新建分组会超出200节点上限，请先删减节点。"); return; }
  const list = selectedNodes.value;
  if (list.length < 2) return;
  const all = nodes.value as any[];
  const ids = new Set(list.map((n) => n.id));
  const roots = list.filter((n) => !n.parentNode || !ids.has(n.parentNode));
  const absolute = roots.map((n) => ({ node: n, position: absolutePosition(all, n.id) }));
  const x = Math.min(...absolute.map((n) => n.position.x)) - 24;
  const y = Math.min(...absolute.map((n) => n.position.y)) - 42;
  const width = Math.max(...absolute.map((n) => n.position.x + Number(n.node.data.width))) - x + 24;
  const height = Math.max(...absolute.map((n) => n.position.y + Number(n.node.data.height))) - y + 24;
  const group = makeNode("group", "分组", { x, y }, { width, height }) as any;
  for (const item of absolute) {
    item.node.parentNode = group.id;
    delete item.node.extent; item.node.expandParent = true;
    item.node.position = { x: item.position.x - x, y: item.position.y - y };
  }
  setNodes(parentFirst([group, ...all]) as any);
  requestFit();
  onNodeClick({ node: group });
}
function ungroupSelection() {
  const all = nodes.value as any[];
  const node = findNode();
  if (!node) return;
  if (node.data.nodeType === "group") {
    const positions = new Map(all.map((n) => [n.id, absolutePosition(all, n.id)]));
    for (const child of all.filter((n) => n.parentNode === node.id)) {
      child.position = positions.get(child.id);
      delete child.parentNode; delete child.extent; delete child.expandParent;
    }
    setNodes(all.filter((n) => n.id !== node.id) as any);
    setEdges((edges.value as any[]).filter((e) => e.source !== node.id && e.target !== node.id) as any);
    clearSelection();
  } else {
    node.position = absolutePosition(all, node.id);
    delete node.parentNode; delete node.extent; delete node.expandParent;
    nodeDraft.parentId = "";
    setNodes(parentFirst(all) as any);
  }
}
function applyParent() {
  const all = nodes.value as any[];
  const node = findNode();
  if (!node) return;
  const abs = absolutePosition(all, node.id);
  const parent = availableGroups.value.find((g) => g.id === nodeDraft.parentId);
  if (!parent) {
    delete node.parentNode; delete node.extent; delete node.expandParent; node.position = abs;
  } else {
    const parentPos = absolutePosition(all, parent.id);
    node.parentNode = parent.id; delete node.extent; node.expandParent = true;
    node.position = { x: Math.max(24, abs.x - parentPos.x), y: Math.max(42, abs.y - parentPos.y) };
    const siblings = all.filter((n) => n.id !== node.id && n.parentNode === parent.id);
    for (let attempt = 0; attempt <= siblings.length; attempt++) {
      const hit = siblings.find((s) => node.position.x < s.position.x + Number(s.data.width) + 12
        && node.position.x + Number(node.data.width) + 12 > s.position.x
        && node.position.y < s.position.y + Number(s.data.height) + 12
        && node.position.y + Number(node.data.height) + 12 > s.position.y);
      if (!hit) break;
      node.position.y = hit.position.y + Number(hit.data.height) + 16;
    }
    parent.data = { ...parent.data, width: Math.max(parent.data.width, node.position.x + node.data.width + 24), height: Math.max(parent.data.height, node.position.y + node.data.height + 24) };
    parent.style = { ...parent.style, width: `${parent.data.width}px`, height: `${parent.data.height}px` };
  }
  setNodes(parentFirst(all) as any);
}

function align(mode: "left" | "hcenter" | "right" | "top" | "vcenter" | "bottom") {
  const list = selectedNodes.value;
  if (list.length < 2) return;
  const all = nodes.value as any[];
  const ids = new Set(list.map((n) => n.id));
  const boxes = list.filter((n) => !n.parentNode || !ids.has(n.parentNode)).map((n) => ({
    node: n, position: absolutePosition(all, n.id), width: Number(n.data.width), height: Number(n.data.height),
  }));
  const minX = Math.min(...boxes.map((b) => b.position.x));
  const maxX = Math.max(...boxes.map((b) => b.position.x + b.width));
  const minY = Math.min(...boxes.map((b) => b.position.y));
  const maxY = Math.max(...boxes.map((b) => b.position.y + b.height));
  for (const b of boxes) {
    let { x, y } = b.position;
    if (mode === "left") x = minX;
    if (mode === "right") x = maxX - b.width;
    if (mode === "hcenter") x = (minX + maxX) / 2 - b.width / 2;
    if (mode === "top") y = minY;
    if (mode === "bottom") y = maxY - b.height;
    if (mode === "vcenter") y = (minY + maxY) / 2 - b.height / 2;
    const parent = b.node.parentNode ? absolutePosition(all, b.node.parentNode) : { x: 0, y: 0 };
    b.node.position = { x: Math.round(x - parent.x), y: Math.round(y - parent.y) };
  }
  setNodes(parentFirst(all) as any);
}

function onThemeChange() {
  const handles = handlesFor(direction.value);
  setEdges(
    (edges.value as any[]).map((e) => ({
      ...e,
      sourceHandle: e.sourceHandle || handles.source,
      targetHandle: e.targetHandle || handles.target,
      style: { ...(e.style || {}), stroke: e.data?.color || activeTheme.value.edge },
    })) as any,
  );
  setNodes([...nodes.value] as any);
}

function autoLayout() {
  if (!nodes.value.length) return;
  const list = (nodes.value as any[]).map((n) => ({ ...n, data: { ...n.data }, position: { ...n.position } }));
  const byId = new Map(list.map((n) => [n.id, n]));
  const graphEdges = edges.value as any[];
  const scopeLayout = (parentId?: string) => {
    const members = list.filter((n) => (n.parentNode || undefined) === parentId);
    for (const n of members) if (n.data.nodeType === "group") scopeLayout(n.id);
    if (!members.length) return;
    const g = new dagre.graphlib.Graph();
    g.setGraph({ rankdir: direction.value, nodesep: 48, ranksep: 62, marginx: 24, marginy: parentId ? 42 : 24 });
    g.setDefaultEdgeLabel(() => ({}));
    members.forEach((n) => g.setNode(n.id, { width: n.data.width, height: n.data.height }));
    const representative = (id: string): string | undefined => {
      let n = byId.get(id);
      const seen = new Set<string>();
      while (n && (n.parentNode || undefined) !== parentId && !seen.has(n.id)) {
        seen.add(n.id); n = byId.get(n.parentNode);
      }
      return n?.id;
    };
    for (const e of graphEdges) {
      const source = representative(e.source), target = representative(e.target);
      if (source && target && source !== target && g.hasNode(source) && g.hasNode(target)) g.setEdge(source, target);
    }
    dagre.layout(g);
    for (const n of members) {
      const p = g.node(n.id);
      n.position = { x: Math.round(p.x - n.data.width / 2), y: Math.round(p.y - n.data.height / 2) };
    }
    if (parentId) {
      const parent = byId.get(parentId)!;
      parent.data.width = Math.max(300, ...members.map((n) => n.position.x + n.data.width + 24));
      parent.data.height = Math.max(190, ...members.map((n) => n.position.y + n.data.height + 24));
      parent.style = { ...parent.style, width: `${parent.data.width}px`, height: `${parent.data.height}px` };
    }
  };
  scopeLayout();
  const handles = handlesFor(direction.value);
  const absolute = new Map(flattenNodes(list).map((n) => [n.id, n]));
  const laidEdges = graphEdges.map((e) => {
    const source = absolute.get(e.source), target = absolute.get(e.target);
    if (!source || !target) return e;
    const sx = source.position.x + source.data.width / 2, sy = source.position.y + source.data.height / 2;
    const tx = target.position.x + target.data.width / 2, ty = target.position.y + target.data.height / 2;
    const vertical = direction.value === "TB" || direction.value === "BT";
    const forward = direction.value === "TB" ? ty >= sy : direction.value === "BT" ? ty <= sy : direction.value === "LR" ? tx >= sx : tx <= sx;
    if (forward) return { ...e, type: "dl", sourceHandle: handles.source, targetHandle: handles.target };
    return { ...e, type: "dl", sourceHandle: vertical ? "right" : "bottom", targetHandle: vertical ? "right" : "bottom" };
  });
  setNodes(parentFirst(list) as any);
  setEdges(laidEdges as any);
  requestFit();
}

function requestFit() {
  setTimeout(() => {
    try {
      fitView({ padding: 0.08, minZoom: 0.01, maxZoom: 1.1 });
    } catch {
      // viewport not ready
    }
  }, 80);
}

function applyTemplate(tpl: DiagramTemplate) {
  if (nodes.value.length) {
    ElMessageBox.confirm(`应用模板「${tpl.name}」将替换当前画布内容，继续？`, "应用模板", { type: "warning" })
      .then(() => doApplyTemplate(tpl))
      .catch(() => undefined);
    return;
  }
  doApplyTemplate(tpl);
}

function doApplyTemplate(tpl: DiagramTemplate) {
  loadEpoch++;
  clearSelection();
  currentId.value = "";
  figureMetadata.value = null;
  diagramName.value = tpl.name;
  themeId.value = tpl.theme;
  direction.value = tpl.direction;
  const idMap = new Map<string, string>();
  const built = tpl.nodes.map((n, idx) => {
    const node = makeNode(n.type, n.label, { x: 80 + (idx % 3) * 220, y: 60 + Math.floor(idx / 3) * 120 }, { subtitle: n.subtitle });
    idMap.set(n.id, node.id);
    return node;
  });
  const builtEdges = tpl.edges.map((e) =>
    makeEdge(idMap.get(e.source)!, idMap.get(e.target)!, e.label || "", { arrow: e.arrow || "end", dashed: !!e.dashed }),
  );
  setNodes(built as any);
  setEdges(builtEdges as any);
  autoLayout();
}

async function newDiagram() {
  if (!await confirmDiscard()) return;
  loadEpoch++;
  suspendHistory(() => {
  currentId.value = "";
  setNodes([] as any);
  setEdges([] as any);
  diagramName.value = "未命名流程图";
  doApplyTemplate(DIAGRAM_TEMPLATES[0]);
  });
  past.value = [];
  future.value = [];
  savedFingerprint.value = "";
}

function refreshDiagrams() {
  // The computed list reacts directly to the in-memory store.
  void workbench.listDiagrams();
}

async function loadDiagram(d: SessionDiagram, initial = false) {
  if (!initial && !await confirmDiscard()) return;
  const graph = validateGraphProject(d.graph_data);
  const epoch = ++loadEpoch;
  suspendHistory(() => {
    currentId.value = d.id;
    diagramName.value = d.name;
    figureMetadata.value = graph.figure_studio || null;
    themeId.value = graph.theme || "academic";
    direction.value = graph.direction || "TB";
    showGrid.value = graph.showGrid ?? true;
    const loadedNodes = graph.nodes.map((n: any) => {
      const nodeType = n.data?.nodeType || String(n.type || "process").replace(/^dl-/, "");
      const def = nodeDefaults(nodeType);
      const width = Number(n.data?.width) || def.width;
      const height = Number(n.data?.height) || def.height;
      return {
        ...n,
        id: n.id,
        parentId: n.parentId,
        parentNode: n.parentId,
        type: String(n.type || "").startsWith("dl-") ? n.type : `dl-${nodeType}`,
        position: n.position || { x: 0, y: 0 },
        data: { ...n.data, nodeType, width, height, label: n.data?.label || n.label || "" },
        style: { ...(n.style || {}), width: `${width}px`, height: `${height}px` },
      };
    });
    const handles = handlesFor(direction.value);
    const loadedEdges = graph.edges.map((e: any) => {
      const marks = markerFor(e.data?.arrow || "end");
      return {
        ...e,
        type: "dl",
        label: e.label || "",
        sourceHandle: e.sourceHandle || handles.source,
        targetHandle: e.targetHandle || handles.target,
        ...marks,
        style: {
          ...(e.style || {}),
          stroke: e.data?.color || activeTheme.value.edge,
          strokeWidth: Number(e.data?.width) || 1.4,
          strokeDasharray: e.data?.dashed ? "6 4" : undefined,
        },
        data: { ...(e.data || {}), edgeStyle: e.data?.edgeStyle || edgeStyleFromLegacy(e.type || "smoothstep") },
      };
    });
    setNodes(restoreNodes(loadedNodes, true) as any);
    setEdges(loadedEdges as any);
    clearSelection();
    past.value = [];
    future.value = [];
  });
  savedFingerprint.value = documentFingerprint();
  requestFit();
  return epoch;
}

function serializeGraph() {
  return {
    ...(figureMetadata.value ? { figure_studio: figureMetadata.value } : {}),
    version: 3,
    coordinate_space: "absolute",
    theme: themeId.value,
    direction: direction.value,
    nodes: flattenNodes(nodes.value as any[]).map((n) => ({
      id: n.id, type: n.type, parentId: n.parentId,
      position: { x: Math.round(n.position.x), y: Math.round(n.position.y) },
      data: { ...n.data },
    })),
    edges: (edges.value as any[]).map((e) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      type: e.type,
      label: e.label || "",
      sourceHandle: e.sourceHandle,
      targetHandle: e.targetHandle,
      data: { ...(e.data || {}) },
    })),
  };
}

async function saveDiagram() {
  if (!diagramName.value.trim()) {
    ElMessage.warning("请输入流程图名称");
    return;
  }
  saving.value = true;
  try {
    endInteraction(); flushHistory();
    const graph = serializeGraph();
    const saved = workbench.saveDiagram(diagramName.value.trim(), graph, currentId.value || undefined);
    currentId.value = saved.id;
    savedFingerprint.value = documentFingerprint();
    ElMessage.success("流程图已保存到本次会话");
  } finally {
    saving.value = false;
  }
}

function exportProject() {
  if (!nodes.value.length && !edges.value.length) {
    ElMessage.warning("画布为空，无法导出项目");
    return;
  }
  const project = validateGraphProject({ ...serializeGraph(), name: diagramName.value, theme: themeId.value, direction: direction.value, showGrid: showGrid.value });
  downloadText(JSON.stringify(project, null, 2), `${safeFileName(project.name, "diagram")}.json`, "application/json;charset=utf-8");
  ElMessage.success("可编辑 JSON 项目已下载");
}

async function importProject(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = "";
  if (!file) return;
  if (file.size > 8 * 1024 * 1024) { ElMessage.error("JSON 文件不能超过8MB"); return; }
  try {
    const parsed = JSON.parse(await file.text());
    const graph = validateGraphProject(parsed);
    if (!await confirmDiscard()) return;
    const imported: SessionDiagram = {
      id: "", name: graph.name, graph_data: graph,
      createdAt: new Date().toISOString(), updatedAt: new Date().toISOString(),
    };
    await loadDiagram(imported, true);
    ElMessage.success(`已导入 ${graph.nodes.length} 个节点、${graph.edges.length} 条连线`);
  } catch (error: any) {
    ElMessage.error(error?.message || "JSON 导入失败");
  }
}

function removeSaved(id: string) {
  workbench.removeDiagram(id);
  if (id === currentId.value) ElMessage.info("已删除会话记录；画布仍保留，再次保存将创建新记录。");
}

async function exportDiagram(format: string) {
  if (!nodes.value.length) {
    ElMessage.warning("画布为空，无法导出");
    return;
  }
  if (pngScale.value > 2 && nodeCount.value > 80) {
    ElMessage.warning("大型流程图建议使用1×或2×，避免浏览器画布内存不足");
    return;
  }
  try {
    const list = flattenNodes(nodes.value as any[]).map((n) => ({ id: n.id, parentId: n.parentId, position: n.position, data: n.data }));
    const edgeList = (edges.value as any[]).map((e) => ({
      id: e.id, source: e.source, target: e.target, type: e.type, label: e.label || "",
      sourceHandle: e.sourceHandle, targetHandle: e.targetHandle, style: e.style, data: e.data,
    }));
    const options = { theme: activeTheme.value, background: true };
    let ok = false;
    if (format === "svg") ok = await exportSvg(diagramName.value, list, edgeList, options);
    else if (format === "png") {
      const built = buildDiagramSvg(list, edgeList, options);
      if (!built) throw new Error("没有可导出的图形");
      const width = Math.round(built.width * pngScale.value);
      const height = Math.round(built.height * pngScale.value);
      if (width * height > 40_000_000) throw new Error("导出像素超过4000万，请降低 PNG 倍率");
      const url = URL.createObjectURL(new Blob([built.svg], { type: "image/svg+xml;charset=utf-8" }));
      try {
        const image = new Image();
        await new Promise<void>((resolve, reject) => { image.onload = () => resolve(); image.onerror = () => reject(new Error("SVG 渲染失败")); image.src = url; });
        const canvas = document.createElement("canvas");
        canvas.width = width; canvas.height = height;
        const context = canvas.getContext("2d");
        if (!context) throw new Error("当前浏览器无法创建画布");
        context.fillStyle = activeTheme.value.background;
        context.fillRect(0, 0, width, height);
        context.drawImage(image, 0, 0, width, height);
        const blob = await new Promise<Blob>((resolve, reject) => canvas.toBlob((value) => value && value.size > 0 ? resolve(value) : reject(new Error("PNG 编码失败")), "image/png"));
        downloadBlob(blob, `${safeFileName(diagramName.value, "diagram")}.png`);
        ok = true;
      } finally { URL.revokeObjectURL(url); }
    }
    if (ok) ElMessage.success(`${format.toUpperCase()} 已开始下载`);
  } catch (err: any) {
    ElMessage.error(err?.message || "导出失败");
  }
}

function onKeyDown(e: KeyboardEvent) {
  const target = e.target as HTMLElement;
  if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.isContentEditable)) return;
  const meta = e.ctrlKey || e.metaKey;
  if (meta && e.key.toLowerCase() === "z" && !e.shiftKey) {
    e.preventDefault();
    undo();
  } else if (meta && (e.key.toLowerCase() === "y" || (e.shiftKey && e.key.toLowerCase() === "z"))) {
    e.preventDefault();
    redo();
  } else if (meta && e.key.toLowerCase() === "c") {
    e.preventDefault();
    copySelection();
  } else if (meta && e.key.toLowerCase() === "v") {
    e.preventDefault();
    pasteClipboard();
  } else if (e.key === "Delete" || e.key === "Backspace") {
    if (selectedNode.value || selectedEdge.value || selectedNodes.value.length) {
      e.preventDefault();
      deleteSelection();
    }
  }
}

onMounted(() => {
  refreshDiagrams();
  const requestedId = String(routerRoute.query.id || "");
  const requested = requestedId ? workbench.diagram(requestedId) : undefined;
  if (requested) void loadDiagram(requested, true);
  else if (requestedId) ElMessage.warning("该流程图不在本次会话中，可能已清空会话或来自上一页面。请导入 JSON 项目。");
  else if (diagrams.value.length) void loadDiagram(diagrams.value[0], true);
  else doApplyTemplate(DIAGRAM_TEMPLATES[0]);
  window.addEventListener("keydown", onKeyDown);
  window.addEventListener("beforeunload", beforeUnload);
});

watch(() => routerRoute.query.id, (id, previous) => {
  if (!id || id === previous || currentId.value === id) return;
  const requested = workbench.diagram(String(id));
  if (requested) void loadDiagram(requested);
});

onBeforeUnmount(() => {
  loadEpoch++;
  window.removeEventListener("keydown", onKeyDown);
  window.removeEventListener("beforeunload", beforeUnload);
});
</script>

<style scoped>
.diagram-workbench {
  display: grid;
  grid-template-columns: 200px minmax(340px, 1fr) 280px;
  gap: 16px;
  align-items: start;
}

.session-note {
  color: var(--dl-text-secondary);
  font-size: 11px;
  line-height: 1.5;
  margin-bottom: 8px;
}

.dl-list-item { position: relative; }
.dl-list-item .delete-saved {
  position: absolute;
  right: 4px;
  bottom: 4px;
  opacity: 0;
}
.dl-list-item:hover .delete-saved,
.dl-list-item:focus-within .delete-saved { opacity: 1; }

.diagram-workbench.focus {
  grid-template-columns: minmax(0, 1fr);
}

.diagram-workbench.focus .left-col,
.diagram-workbench.focus .right-col {
  display: none;
}

.diagram-workbench.focus .dl-flow-wrap {
  height: calc(100vh - 270px);
}

@media (max-width: 1250px) {
  .diagram-workbench {
    grid-template-columns: 170px minmax(300px, 1fr) 260px;
  }

}

@media (max-width: 1100px) {
  .diagram-workbench {
    grid-template-columns: minmax(0, 1fr);
  }
  .right-col {
    grid-column: auto;
  }
}

.node-palette {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
}

.palette-item {
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-sm);
  padding: 6px 4px;
  text-align: center;
  cursor: pointer;
  font-size: 11px;
  color: var(--dl-text);
  background: var(--dl-card);
  transition: border-color var(--dl-motion-fast), background-color var(--dl-motion-fast), transform var(--dl-motion-fast);
}

.palette-item:hover {
  border-color: var(--dl-primary);
  background: var(--dl-state-hover);
}

.palette-item:active { transform: scale(0.97); }
.palette-item:focus-visible, .template-item:focus-visible { outline: 3px solid var(--dl-state-focus); outline-offset: 2px; }

.glyph {
  width: 40px;
  height: 24px;
  display: block;
  margin: 0 auto 2px;
}

.template-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 42vh;
  overflow: auto;
}

.template-item {
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-sm);
  padding: 7px 9px;
  cursor: pointer;
  background: var(--dl-card);
  transition: border-color var(--dl-motion-fast), background-color var(--dl-motion-fast);
}

.template-item:hover {
  border-color: var(--dl-primary);
  background: var(--dl-state-hover);
}

.tpl-name {
  font-size: 12px;
  font-weight: 600;
  color: var(--dl-dark);
}

.tpl-desc {
  font-size: 11px;
  color: var(--dl-text-secondary);
  margin: 2px 0 4px;
  line-height: 1.5;
}

.editor-toolbar {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.editor-toolbar.second {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--dl-border);
}

.name-input {
  width: 200px;
  max-width: 100%;
}

.toolbar-sep {
  width: 1px;
  height: 20px;
  background: var(--dl-border);
  margin: 0 4px;
}

.dl-flow-wrap {
  height: calc(100vh - 330px);
  min-height: 430px;
  margin-top: 10px;
  border: 1px solid var(--dl-border);
  border-radius: 10px;
  overflow: hidden;
  background: #fbfcfe;
}

.left-col { max-height: calc(100vh - 160px); overflow: auto; }

.property-card {
  padding: 6px 14px 14px;
  max-height: calc(100vh - 150px);
  overflow: auto;
}

.selected-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.mini-badge {
  min-width: 24px;
  height: 20px;
  padding: 0 4px;
  border-radius: 5px;
  background: var(--dl-primary);
  color: #fff;
  font-size: 10px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 10px;
}

.color-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 4px;
}

.color-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.hint-box {
  font-size: 12px;
  color: var(--dl-text-secondary);
  background: var(--dl-bg);
  border: 1px dashed var(--dl-border);
  border-radius: var(--dl-radius-sm);
  padding: 8px 10px;
  line-height: 1.7;
  margin: 6px 0;
}

.theme-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 12px;
  font-size: 12px;
  color: var(--dl-text-secondary);
  margin: 4px 0 10px;
}
</style>
