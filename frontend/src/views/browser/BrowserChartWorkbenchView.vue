<template>
  <div class="dl-page browser-chart-page">
    <PageHeader title="浏览器图表工作台" description="CSV / XLSX 在当前会话内解析，使用真实 ECharts 渲染与 SVG / PNG 导出">
      <template #actions>
        <span class="local-badge">{{ BROWSER_RUNTIME ? "仅本地内存" : "浏览器工作台" }}</span>
        <el-button :loading="importing" @click="fileInput?.click()">导入数据</el-button>
        <input ref="fileInput" class="native-file" type="file" accept=".csv,.xlsx,.xls,.tsv" multiple @change="onFileChange" />
      </template>
    </PageHeader>

    <el-alert v-if="errorMessage" :title="errorMessage" type="error" :closable="false" show-icon />

    <div class="chart-workbench">
      <aside class="dl-col side-column">
        <section class="dl-card">
          <div class="dl-card-title">
            当前会话数据
            <span class="dl-muted">{{ dataFiles.length }} 个文件</span>
          </div>
          <EmptyState v-if="!dataFiles.length" text="尚未导入数据" hint="支持 CSV、XLSX，也可选择已解析的 XLS / TSV" />
          <div v-else class="file-list">
            <button
              v-for="file in dataFiles"
              :key="file.id"
              type="button"
              class="dl-list-item file-item"
              :class="{ active: selectedFileId === file.id }"
              @click="activateFile(file.id)"
            >
              <span class="file-name">{{ file.name }}</span>
              <span class="dl-muted">{{ formatBytes(file.size) }} · {{ store.dataset(file.id)?.sheets.length || 0 }} 个工作表</span>
            </button>
          </div>
          <template v-if="currentDataset">
            <label class="field-label" for="chart-sheet">工作表</label>
            <el-select id="chart-sheet" v-model="activeSheet" style="width: 100%" placeholder="选择工作表">
              <el-option v-for="sheet in currentDataset.sheets" :key="sheet.name" :label="sheet.name" :value="sheet.name" />
            </el-select>
          </template>
        </section>

        <section class="dl-card">
          <div class="dl-card-title">字段映射</div>
          <label class="field-label" for="chart-x">X 字段</label>
          <el-select id="chart-x" v-model="mapping.xField" filterable clearable style="width: 100%" placeholder="选择 X 字段">
            <el-option v-for="column in currentSheet?.columns || []" :key="column.name" :label="`${column.name} · ${dtypeLabel(column.dtype)}`" :value="column.name" />
          </el-select>

          <label class="field-label" for="chart-y">Y 数值字段（可多选）</label>
          <el-select id="chart-y" v-model="mapping.yFields" multiple filterable style="width: 100%" placeholder="选择一个或多个数值字段">
            <el-option v-for="column in numericColumns" :key="column.name" :label="column.name" :value="column.name" />
          </el-select>

          <label class="field-label" for="chart-group">分组字段（可选）</label>
          <el-select id="chart-group" v-model="mapping.groupField" filterable clearable style="width: 100%" placeholder="不分组">
            <el-option v-for="column in currentSheet?.columns || []" :key="column.name" :label="column.name" :value="column.name" />
          </el-select>
          <p class="mapping-hint">{{ mappingHint }}</p>
        </section>

        <section class="dl-card">
          <div class="dl-card-title">任务状态</div>
          <EmptyState v-if="!store.tasks.length" text="暂无本地任务" />
          <div v-else class="task-list">
            <div v-for="task in store.tasks.slice(0, 5)" :key="task.id" class="task-item">
              <div class="task-head">
                <span>{{ task.name }}</span>
                <span :class="['task-status', task.status.toLowerCase()]">{{ taskStatusLabel(task.status) }}</span>
              </div>
              <el-progress :percentage="task.progress" :status="task.status === 'FAILED' ? 'exception' : task.status === 'SUCCEEDED' ? 'success' : undefined" :stroke-width="4" />
              <div class="dl-muted task-message">{{ task.message }}</div>
            </div>
          </div>
        </section>
      </aside>

      <main class="dl-col main-column">
        <section class="dl-card preview-card">
          <div class="preview-toolbar">
            <div>
              <div class="section-title">实时图表预览</div>
              <div class="dl-muted">{{ chartTypeLabel }} · {{ settings.width }} × {{ settings.height }} px</div>
            </div>
            <div class="export-actions">
              <el-select v-model="dpi" style="width: 116px" aria-label="导出 DPI">
                <el-option :value="150" label="150 DPI" />
                <el-option :value="300" label="300 DPI" />
                <el-option :value="600" label="600 DPI" />
              </el-select>
              <el-button :disabled="!canExport" :loading="exporting" @click="runExport('svg')">导出 SVG</el-button>
              <el-button type="primary" :disabled="!canExport" :loading="exporting" @click="runExport('png')">导出 PNG</el-button>
            </div>
          </div>

          <div v-if="currentSheet" ref="previewRef" class="chart-preview" :style="{ aspectRatio: `${settings.width} / ${settings.height}` }" role="img" aria-label="真实数据图表预览" />
          <EmptyState v-else text="选择数据后显示图表" hint="图表选项完全由当前工作表与字段映射生成" />

          <div v-if="currentSheet" class="render-summary">
            <span>源行 {{ chartResult?.stats.sourceRows || 0 }}</span>
            <span>有效行 {{ chartResult?.stats.validRows || 0 }}</span>
            <span>排除 {{ chartResult?.stats.excludedRows || 0 }}</span>
            <span>系列 {{ chartResult?.stats.seriesCount || 0 }}</span>
            <span v-if="chartResult?.stats.boxCount != null">箱体 {{ chartResult.stats.boxCount }}</span>
            <span v-if="chartResult?.stats.heatmapCells != null">有效单元格 {{ chartResult.stats.heatmapCells }}</span>
            <span>PNG {{ pngSize.width }} × {{ pngSize.height }} px</span>
          </div>
          <div v-if="chartResult?.warnings.length" class="warning-list">
            <p v-for="warning in chartResult.warnings" :key="warning">{{ warning }}</p>
          </div>
          <div v-if="lastExport" class="dl-muted export-result">上次导出：{{ lastExport }}</div>
        </section>

        <section v-if="currentSheet" class="dl-card">
          <div class="dl-card-title">
            数据概览
            <span class="dl-muted">{{ currentSheet.rowCount }} 行 × {{ currentSheet.columns.length }} 列 · 缺失 {{ totalMissing }} 个单元格</span>
          </div>
          <el-table :data="fieldRows" size="small" stripe max-height="240">
            <el-table-column prop="name" label="字段" min-width="120" show-overflow-tooltip />
            <el-table-column label="类型" width="90">
              <template #default="{ row }">{{ dtypeLabel(row.dtype) }}</template>
            </el-table-column>
            <el-table-column prop="count" label="计数" width="75" />
            <el-table-column prop="missing" label="缺失" width="75" />
            <el-table-column prop="unique" label="唯一值" width="80" />
            <el-table-column prop="numericCount" label="有限数值" width="90" />
          </el-table>
        </section>

        <section v-if="currentSheet" class="dl-card">
          <div class="dl-card-title">真实数据预览 <span class="dl-muted">前 8 行</span></div>
          <el-table :data="previewRows" size="small" stripe max-height="300">
            <el-table-column v-for="column in currentSheet.columns" :key="column.name" :prop="column.name" :label="column.name" min-width="105" show-overflow-tooltip />
          </el-table>
        </section>
      </main>

      <aside class="dl-col side-column settings-column">
        <section class="dl-card">
          <div class="dl-card-title">图表类型</div>
          <el-radio-group v-model="chartType" class="chart-type-group">
            <el-radio-button v-for="type in chartTypes" :key="type.value" :value="type.value">{{ type.label }}</el-radio-button>
          </el-radio-group>
          <p class="mapping-hint">{{ chartTypeDescription }}</p>
        </section>

        <section class="dl-card">
          <div class="dl-card-title">标题与尺寸</div>
          <label class="field-label" for="chart-title">图内标题</label>
          <el-input id="chart-title" v-model="settings.title" clearable placeholder="可选" />
          <div class="two-columns">
            <div>
              <label class="field-label" for="chart-width">宽度 px</label>
              <el-input-number id="chart-width" v-model="settings.width" :min="320" :max="1600" :step="20" style="width: 100%" />
            </div>
            <div>
              <label class="field-label" for="chart-height">高度 px</label>
              <el-input-number id="chart-height" v-model="settings.height" :min="240" :max="1200" :step="20" style="width: 100%" />
            </div>
          </div>
          <p class="mapping-hint">PNG 按 96 CSS px / inch 换算；{{ dpi }} DPI 输出 {{ pngSize.width }} × {{ pngSize.height }} px。</p>
        </section>

        <section class="dl-card">
          <div class="dl-card-title">颜色与样式</div>
          <label class="field-label" for="chart-palette">调色板</label>
          <el-select id="chart-palette" v-model="paletteName" style="width: 100%" @change="applyPalette">
            <el-option v-for="palette in palettes" :key="palette.name" :label="palette.name" :value="palette.name" />
          </el-select>
          <div class="color-row">
            <input v-for="(color, index) in settings.palette" :key="index" type="color" :value="color" :aria-label="`调色板颜色 ${index + 1}`" @input="updateColor(index, $event)" />
          </div>
          <div class="switch-row">
            <span>显示图例 / 色带</span>
            <el-switch v-model="settings.showLegend" />
          </div>
          <div class="switch-row">
            <span>显示网格线</span>
            <el-switch v-model="settings.showGrid" />
          </div>
          <template v-if="chartType !== 'heatmap'">
            <label class="field-label" for="point-size">点大小</label>
            <el-input-number id="point-size" v-model="settings.pointSize" :min="2" :max="24" style="width: 100%" />
          </template>
          <template v-if="chartType === 'line' || chartType === 'box'">
            <label class="field-label" for="line-width">线宽</label>
            <el-input-number id="line-width" v-model="settings.lineWidth" :min="0.5" :max="6" :step="0.5" style="width: 100%" />
          </template>
        </section>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import * as echarts from "echarts";
import { ElMessage } from "element-plus";
import { BROWSER_RUNTIME } from "@/config/runtime";
import { useWorkbenchStore } from "@/stores/workbench";
import type { SessionTask } from "@/stores/workbench";
import type { SheetColumn } from "@/runtime/data";
import {
  buildBrowserChartOption,
  chartPixelSize,
  defaultChartPalette,
  renderChartToPng,
  renderChartToSvg,
} from "@/runtime/charts";
import type { BrowserChartType, ChartAppearance, ChartFieldMapping } from "@/runtime/charts";
import { downloadBlob, safeFileName } from "@/utils/download";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";

const store = useWorkbenchStore();
const dataFiles = computed(() => store.dataFiles);
const selectedFileId = ref("");
const activeSheet = ref("");
const datasetRevision = ref(0);
const chartType = ref<BrowserChartType>("bar");
const dpi = ref(300);
const importing = ref(false);
const exporting = ref(false);
const errorMessage = ref("");
const lastExport = ref("");
const fileInput = ref<HTMLInputElement>();
const previewRef = ref<HTMLDivElement>();
let previewChart: echarts.ECharts | null = null;
let resizeObserver: ResizeObserver | null = null;

const mapping = reactive<ChartFieldMapping>({ xField: "", yFields: [], groupField: "" });
const settings = reactive<ChartAppearance>({
  title: "",
  width: 960,
  height: 540,
  palette: defaultChartPalette(),
  showLegend: true,
  showGrid: true,
  pointSize: 7,
  lineWidth: 2,
});

const palettes = [
  { name: "清晰蓝", colors: ["#245BDB", "#0F8A83", "#D97706", "#7C3AED", "#DC2626", "#0891B2"] },
  { name: "自然绿", colors: ["#237A57", "#6A8E3A", "#B7791F", "#3A7CA5", "#8E5EA2", "#C05640"] },
  { name: " publication", colors: ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2", "#B279A2"] },
  { name: "暖色", colors: ["#C2410C", "#EA580C", "#D97706", "#B45309", "#9A3412", "#7C2D12"] },
];
const paletteName = ref(palettes[0].name);
const chartTypes: Array<{ value: BrowserChartType; label: string; description: string }> = [
  { value: "bar", label: "柱状图", description: "按 X 类别展示一个或多个数值字段；同类别记录取有效值均值。" },
  { value: "line", label: "折线图", description: "数值 X 保留每个真实观测点；文本 X 按类别均值连线。" },
  { value: "scatter", label: "散点图", description: "仅绘制 X/Y 均为有限数值的观测，可按字段拆分系列。" },
  { value: "box", label: "箱线图", description: "计算真实 Q1 / 中位数 / Q3，须线为 1.5×IQR 范围内的最远观测。" },
  { value: "heatmap", label: "热力图", description: "按 X 类别与行字段聚合均值；无有效数据的单元格遮蔽，不补 0。" },
];

const currentDataset = computed(() => {
  void datasetRevision.value;
  return selectedFileId.value ? store.dataset(selectedFileId.value) : undefined;
});
const currentSheet = computed(() => currentDataset.value?.sheets.find((sheet) => sheet.name === activeSheet.value));
const numericColumns = computed(() => currentSheet.value?.columns.filter((column) => column.dtype === "numeric") || []);
const totalMissing = computed(() => currentSheet.value?.columns.reduce((sum, column) => sum + column.missing, 0) || 0);
const fieldRows = computed(() => currentSheet.value?.columns.map((column) => ({
  name: column.name,
  dtype: column.dtype,
  count: currentSheet.value!.rowCount - column.missing,
  missing: column.missing,
  unique: column.unique,
  numericCount: column.numericValues.length,
})) || []);
const previewRows = computed(() => currentSheet.value?.rows.slice(0, 8) || []);
const appearance = computed<ChartAppearance>(() => ({ ...settings, palette: [...settings.palette] }));
const chartResult = computed(() => currentSheet.value
  ? buildBrowserChartOption(currentSheet.value, chartType.value, { ...mapping, yFields: [...mapping.yFields] }, appearance.value)
  : null);
const chartOption = computed(() => chartResult.value?.option || null);
const canExport = computed(() => Boolean(currentSheet.value && chartOption.value && !exporting.value));
const pngSize = computed(() => chartPixelSize(settings.width, settings.height, dpi.value));
const chartTypeLabel = computed(() => chartTypes.find((type) => type.value === chartType.value)?.label || "");
const chartTypeDescription = computed(() => chartTypes.find((type) => type.value === chartType.value)?.description || "");
const mappingHint = computed(() => {
  if (chartType.value === "scatter") return "散点图仅使用 X/Y 均为有限数值的行；文本 X 会产生空图。";
  if (chartType.value === "box") return "分组字段优先作为箱体分类；未分组时使用 X 字段，未选 X 时按 Y 字段分箱。";
  if (chartType.value === "heatmap") return "X 为列分类，Y 字段为行分类；选择分组字段时扩展为“分组 · Y 字段”行。";
  return "缺失 X、Y 或分组值会被排除；无效数值永远不会替换为 0。";
});

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function dtypeLabel(dtype: SheetColumn["dtype"]): string {
  return dtype === "numeric" ? "数值" : dtype === "text" ? "文本" : "空列";
}

function taskStatusLabel(status: SessionTask["status"]): string {
  return status === "RUNNING" ? "进行中" : status === "SUCCEEDED" ? "已完成" : status === "FAILED" ? "失败" : "已取消";
}

function configureMapping() {
  const sheet = currentSheet.value;
  if (!sheet) {
    mapping.xField = "";
    mapping.yFields = [];
    mapping.groupField = "";
    return;
  }
  const names = new Set(sheet.columns.map((column) => column.name));
  const numeric = sheet.columns.filter((column) => column.dtype === "numeric").map((column) => column.name);
  if (!mapping.xField || !names.has(mapping.xField)) {
    mapping.xField = sheet.columns.find((column) => column.dtype === "text")?.name || sheet.columns[0]?.name || "";
  }
  mapping.yFields = mapping.yFields.filter((name) => numeric.includes(name));
  if (!mapping.yFields.length) mapping.yFields = numeric.slice(0, 2);
  if (mapping.groupField && !names.has(mapping.groupField)) mapping.groupField = "";
}

function activateFile(fileId: string) {
  selectedFileId.value = fileId;
  const dataset = store.dataset(fileId);
  activeSheet.value = dataset?.sheets[0]?.name || "";
  mapping.xField = "";
  mapping.yFields = [];
  mapping.groupField = "";
  errorMessage.value = "";
  configureMapping();
}

async function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = Array.from(input.files || []);
  input.value = "";
  if (!files.length || importing.value) return;
  importing.value = true;
  errorMessage.value = "";
  const task = store.startTask(`导入 ${files.length} 个数据文件`, "IMPORT");
  try {
    store.updateTask(task, 5, "正在读取 CSV / XLSX");
    const added = await store.importFiles(files);
    datasetRevision.value += 1;
    store.updateTask(task, 85, "数据已解析，正在更新工作台");
    if (added[0]) activateFile(added[0].id);
    store.finishTask(task, "SUCCEEDED", `已在内存中导入 ${added.length} 个文件`);
    ElMessage.success(`已导入 ${added.length} 个文件`);
  } catch (error) {
    const message = error instanceof Error ? error.message : "文件解析失败";
    store.finishTask(task, "FAILED", message);
    errorMessage.value = message;
    ElMessage.error(message);
  } finally {
    importing.value = false;
  }
}

function applyPalette(name: string) {
  const palette = palettes.find((item) => item.name === name);
  if (palette) settings.palette = [...palette.colors];
}

function updateColor(index: number, event: Event) {
  settings.palette[index] = (event.target as HTMLInputElement).value;
}

function renderPreview() {
  if (!previewRef.value || !chartOption.value) {
    previewChart?.clear();
    return;
  }
  if (!previewChart) previewChart = echarts.init(previewRef.value);
  if (!resizeObserver) {
    resizeObserver = new ResizeObserver(() => previewChart?.resize());
    resizeObserver.observe(previewRef.value);
  }
  previewChart.setOption(chartOption.value, true);
  previewChart.resize();
}

async function runExport(format: "svg" | "png") {
  const option = chartOption.value;
  const sheet = currentSheet.value;
  if (!option || !sheet || exporting.value) return;
  exporting.value = true;
  errorMessage.value = "";
  const task = store.startTask(`导出 ${chartTypeLabel.value} ${format.toUpperCase()}`, `EXPORT_${format.toUpperCase()}`);
  const width = settings.width;
  const height = settings.height;
  const exportDpi = dpi.value;
  try {
    store.updateTask(task, 10, "正在准备独立导出渲染器");
    await nextTick();
    await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()));
    store.updateTask(task, 30, format === "svg" ? "正在渲染 SVG 矢量图" : `正在渲染 ${exportDpi} DPI PNG`);
    const baseName = safeFileName(`${sheet.name}-${chartType.value}-${format === "png" ? `${exportDpi}dpi` : "vector"}`);
    if (format === "svg") {
      const svg = renderChartToSvg(option, width, height);
      store.updateTask(task, 85, "矢量内容已生成，正在下载");
      downloadBlob(new Blob([svg], { type: "image/svg+xml;charset=utf-8" }), `${baseName}.svg`);
      lastExport.value = `${baseName}.svg · ${width} × ${height} px 矢量画布`;
    } else {
      const result = await renderChartToPng(option, width, height, exportDpi);
      store.updateTask(task, 85, "PNG 已编码，正在下载");
      downloadBlob(result.blob, `${baseName}.png`);
      lastExport.value = `${baseName}.png · ${result.width} × ${result.height} px · ${exportDpi} DPI`;
    }
    store.finishTask(task, "SUCCEEDED", "导出文件已生成");
    ElMessage.success(`${format.toUpperCase()} 已导出`);
  } catch (error) {
    const message = error instanceof Error ? error.message : "导出失败";
    store.finishTask(task, "FAILED", message);
    errorMessage.value = message;
    ElMessage.error(message);
  } finally {
    exporting.value = false;
  }
}

watch([selectedFileId, activeSheet], configureMapping);
watch(() => store.tasks, () => { datasetRevision.value += 1; }, { deep: true });
watch(chartOption, () => void nextTick(renderPreview), { deep: true, flush: "post" });
watch(() => dataFiles.value.length, () => {
  if (!dataFiles.value.some((file) => file.id === selectedFileId.value)) {
    const first = dataFiles.value[0];
    if (first) activateFile(first.id);
    else {
      selectedFileId.value = "";
      activeSheet.value = "";
    }
  }
});

onMounted(() => {
  const first = dataFiles.value[0];
  if (first) activateFile(first.id);
  void nextTick(() => {
    if (previewRef.value) {
      previewChart = echarts.init(previewRef.value);
      resizeObserver = new ResizeObserver(() => previewChart?.resize());
      resizeObserver.observe(previewRef.value);
      renderPreview();
    }
  });
});

onBeforeUnmount(() => {
  resizeObserver?.disconnect();
  previewChart?.dispose();
  previewChart = null;
});
</script>

<style scoped>
.chart-workbench {
  display: grid;
  grid-template-columns: 250px minmax(340px, 1fr) 285px;
  gap: 16px;
  align-items: start;
}
.side-column,
.main-column { min-width: 0; }
.settings-column { position: sticky; top: 12px; }
.native-file { display: none; }
.local-badge,
.meta-chip {
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--dl-border);
  border-radius: 999px;
  padding: 4px 9px;
  color: var(--dl-text-secondary);
  background: var(--dl-card);
  font-size: 12px;
}
.file-list,
.task-list { display: flex; flex-direction: column; gap: 7px; }
.file-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
  text-align: left;
  cursor: pointer;
  background: var(--dl-card);
  color: var(--dl-text);
  font: inherit;
}
.file-item.active { border-color: var(--dl-primary); background: var(--dl-state-hover); }
.file-name { font-weight: 600; overflow-wrap: anywhere; }
.field-label {
  display: block;
  margin: 12px 0 5px;
  color: var(--dl-text-secondary);
  font-size: 12px;
}
.dl-card-title + .field-label { margin-top: 0; }
.mapping-hint {
  margin: 9px 0 0;
  color: var(--dl-text-secondary);
  font-size: 12px;
  line-height: 1.65;
}
.task-item { border-bottom: 1px solid var(--dl-border-subtle); padding: 7px 0; }
.task-item:last-child { border-bottom: 0; }
.task-head { display: flex; justify-content: space-between; gap: 8px; font-size: 12px; }
.task-status { flex: none; font-weight: 600; }
.task-status.running { color: var(--dl-primary); }
.task-status.succeeded { color: var(--dl-success); }
.task-status.failed { color: var(--dl-danger); }
.task-status.cancelled { color: var(--dl-text-secondary); }
.task-message { margin-top: 3px; overflow-wrap: anywhere; }
.preview-card { padding: 14px; }
.preview-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 12px; }
.section-title { font-size: 15px; font-weight: 600; margin-bottom: 3px; }
.export-actions { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; }
.chart-preview { width: 100%; min-height: 280px; border: 1px solid var(--dl-border-subtle); border-radius: 8px; background: #fff; overflow: hidden; }
.render-summary { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.render-summary span { border: 1px solid var(--dl-border); border-radius: 999px; padding: 3px 8px; color: var(--dl-text-secondary); background: var(--dl-bg); font-size: 11px; }
.warning-list { margin: 10px 0 0; padding: 8px 11px; border-left: 3px solid var(--dl-warning); background: #fff8eb; color: #7c5312; font-size: 12px; line-height: 1.6; }
.warning-list p { margin: 2px 0; }
.export-result { margin-top: 8px; }
.chart-type-group { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); width: 100%; }
.chart-type-group :deep(.el-radio-button) { flex: 1; }
.chart-type-group :deep(.el-radio-button__inner) { width: 100%; padding-left: 6px; padding-right: 6px; }
.two-columns { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 9px; }
.color-row { display: flex; gap: 6px; flex-wrap: wrap; margin: 10px 0 14px; }
.color-row input { width: 29px; height: 29px; padding: 2px; border: 1px solid var(--dl-border); border-radius: 6px; background: #fff; cursor: pointer; }
.switch-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 7px 0; font-size: 13px; }
@media (max-width: 1180px) {
  .chart-workbench { grid-template-columns: 230px minmax(0, 1fr); }
  .settings-column { position: static; grid-column: 1 / -1; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
}
@media (max-width: 820px) {
  .chart-workbench { grid-template-columns: minmax(0, 1fr); }
  .settings-column { grid-column: auto; grid-template-columns: minmax(0, 1fr); }
  .main-column { order: -1; }
  .preview-toolbar { align-items: flex-start; }
  .chart-preview { min-height: 240px; }
}
</style>
