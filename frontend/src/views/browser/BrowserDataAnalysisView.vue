<template>
  <div class="dl-page browser-analysis-page">
    <PageHeader title="浏览器数据分析" description="字段概览、描述统计、逐对完整行 Pearson 相关与真实分布直方图，全部在内存中计算">
      <template #actions>
        <span class="local-badge">{{ BROWSER_RUNTIME ? "仅本地内存" : "浏览器工作台" }}</span>
        <el-button type="primary" :loading="importing" @click="fileInput?.click()">导入数据</el-button>
        <input ref="fileInput" class="native-file" type="file" accept=".csv,.xlsx,.xls,.tsv" multiple @change="onFileChange" />
      </template>
    </PageHeader>

    <el-alert v-if="errorMessage" :title="errorMessage" type="error" :closable="false" show-icon />
    <div v-if="activeTask" class="dl-card active-task">
      <div class="task-line">
        <strong>{{ activeTask.name }}</strong>
        <span>{{ taskStatusLabel(activeTask.status) }} · {{ activeTask.progress }}%</span>
      </div>
      <el-progress :percentage="activeTask.progress" :status="activeTask.status === 'FAILED' ? 'exception' : activeTask.status === 'SUCCEEDED' ? 'success' : undefined" />
      <div class="dl-muted">{{ activeTask.message }}</div>
    </div>

    <div class="analysis-layout">
      <aside class="dl-col source-column">
        <section class="dl-card">
          <div class="dl-card-title">当前会话数据 <span class="dl-muted">{{ dataFiles.length }} 个</span></div>
          <EmptyState v-if="!dataFiles.length" text="尚未导入数据" hint="支持 CSV、XLSX，文件不会离开浏览器" />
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
            <label class="field-label" for="analysis-sheet">工作表</label>
            <el-select id="analysis-sheet" v-model="activeSheet" style="width: 100%">
              <el-option v-for="sheet in currentDataset.sheets" :key="sheet.name" :label="sheet.name" :value="sheet.name" />
            </el-select>
          </template>
        </section>

        <section v-if="currentSheet" class="dl-card">
          <div class="dl-card-title">分析范围</div>
          <div class="scope-stat"><span>数据行</span><strong>{{ currentSheet.rowCount }}</strong></div>
          <div class="scope-stat"><span>字段</span><strong>{{ currentSheet.columns.length }}</strong></div>
          <div class="scope-stat"><span>数值字段</span><strong>{{ numericColumns.length }}</strong></div>
          <div class="scope-stat"><span>缺失单元格</span><strong>{{ totalMissing }}</strong></div>
          <p class="mapping-hint">所有统计仅使用当前工作表。相关性逐对筛选 X/Y 均有效的行，缺失值不补 0。</p>
        </section>
      </aside>

      <main v-if="currentSheet" class="dl-col analysis-main">
        <section class="dl-card">
          <div class="dl-card-title">
            字段概览
            <span class="dl-muted">{{ currentSheet.name }} · {{ currentSheet.rowCount }} 行</span>
          </div>
          <el-table :data="fieldRows" size="small" stripe max-height="300">
            <el-table-column prop="name" label="字段" min-width="120" show-overflow-tooltip />
            <el-table-column label="类型" width="90">
              <template #default="{ row }">{{ dtypeLabel(row.dtype) }}</template>
            </el-table-column>
            <el-table-column prop="count" label="计数" width="80" />
            <el-table-column prop="missing" label="缺失" width="80" />
            <el-table-column prop="unique" label="唯一值" width="85" />
            <el-table-column prop="numericCount" label="有限数值" width="95" />
            <el-table-column label="样例" min-width="180" show-overflow-tooltip>
              <template #default="{ row }">{{ row.sample }}</template>
            </el-table-column>
          </el-table>
        </section>

        <section class="dl-card">
          <div class="dl-card-title">
            数值描述统计
            <el-button size="small" :disabled="!currentSheet || exporting" @click="downloadReport">下载 CSV 报告</el-button>
          </div>
          <EmptyState v-if="!numericColumns.length" text="没有数值字段" hint="文本列不会强行转换为数值" />
          <el-table v-else :data="statRows" size="small" stripe max-height="340">
            <el-table-column prop="field" label="字段" min-width="110" show-overflow-tooltip />
            <el-table-column prop="count" label="计数" width="70" />
            <el-table-column prop="missing" label="缺失" width="70" />
            <el-table-column prop="mean" label="均值" min-width="90" />
            <el-table-column prop="sd" label="样本 SD" min-width="90" />
            <el-table-column prop="min" label="最小值" min-width="90" />
            <el-table-column prop="q1" label="Q1" min-width="85" />
            <el-table-column prop="median" label="中位数" min-width="90" />
            <el-table-column prop="q3" label="Q3" min-width="85" />
            <el-table-column prop="max" label="最大值" min-width="90" />
          </el-table>
          <p v-if="numericColumns.length" class="mapping-hint">SD 为样本标准差（n−1）；Q1 / 中位数 / Q3 使用排序后的线性插值分位数。</p>
        </section>

        <div ref="chartGridRef" class="dl-grid-2 analysis-charts">
          <section class="dl-card">
            <div class="dl-card-title histogram-title">
              <span>分布直方图</span>
              <div class="chart-controls">
                <el-select v-model="histField" size="small" style="width: 145px" placeholder="选择数值字段">
                  <el-option v-for="column in numericColumns" :key="column.name" :label="column.name" :value="column.name" />
                </el-select>
                <el-input-number v-model="bins" size="small" :min="5" :max="50" aria-label="直方图分箱数" />
              </div>
            </div>
            <div v-if="histOption" ref="histRef" class="analysis-chart" role="img" aria-label="数值字段分布直方图" />
            <EmptyState v-else text="没有可绘制的数值数据" />
            <div v-if="histogramSummary" class="dl-muted histogram-summary">
              {{ histField }} · n={{ histogramSummary.count }} · 范围 {{ formatNumber(histogramSummary.min) }} 至 {{ formatNumber(histogramSummary.max) }} · {{ bins }} 箱
            </div>
          </section>

          <section class="dl-card">
            <div class="dl-card-title">Pearson 相关矩阵 <span class="dl-muted">逐对完整行</span></div>
            <div v-if="correlationOption" ref="corrRef" class="analysis-chart correlation-chart" role="img" aria-label="数值字段 Pearson 相关矩阵" />
            <EmptyState v-else text="数值字段不足" hint="至少需要两个数值字段；常数或配对样本不足时显示为空" />
          </section>
        </div>

        <section v-if="correlationRows.length" class="dl-card">
          <div class="dl-card-title">相关性明细 <span class="dl-muted">r 与有效配对数 n</span></div>
          <el-table :data="correlationRows" size="small" stripe max-height="300">
            <el-table-column prop="fieldA" label="字段 A" min-width="120" show-overflow-tooltip />
            <el-table-column prop="fieldB" label="字段 B" min-width="120" show-overflow-tooltip />
            <el-table-column prop="n" label="有效配对 n" width="105" />
            <el-table-column label="Pearson r" min-width="100">
              <template #default="{ row }">{{ row.value === null ? "—" : formatNumber(row.value, 5) }}</template>
            </el-table-column>
            <el-table-column prop="reason" label="说明" min-width="170" show-overflow-tooltip />
          </el-table>
        </section>

        <section class="dl-card">
          <div class="dl-card-title">数据预览 <span class="dl-muted">前 8 行</span></div>
          <el-table :data="previewRows" size="small" stripe max-height="300">
            <el-table-column v-for="column in currentSheet.columns" :key="column.name" :prop="column.name" :label="column.name" min-width="105" show-overflow-tooltip />
          </el-table>
        </section>
      </main>

      <EmptyState v-else text="请选择数据开始分析" hint="导入 CSV / XLSX 后，统计结果会立即在浏览器中计算" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import * as echarts from "echarts";
import type { EChartsOption } from "echarts";
import { ElMessage } from "element-plus";
import { BROWSER_RUNTIME } from "@/config/runtime";
import { useWorkbenchStore } from "@/stores/workbench";
import type { SessionTask } from "@/stores/workbench";
import { histogram, pearson, rowsToCsv, summarizeNumeric, toFiniteNumber } from "@/runtime/data";
import type { SheetColumn } from "@/runtime/data";
import { downloadText, safeFileName } from "@/utils/download";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";

interface CorrelationCell {
  value: number | null;
  n: number;
  reason: string;
}

interface CorrelationRow extends CorrelationCell {
  fieldA: string;
  fieldB: string;
}

const store = useWorkbenchStore();
const dataFiles = computed(() => store.dataFiles);
const selectedFileId = ref("");
const activeSheet = ref("");
const datasetRevision = ref(0);
const histField = ref("");
const bins = ref(10);
const importing = ref(false);
const exporting = ref(false);
const errorMessage = ref("");
const fileInput = ref<HTMLInputElement>();
const histRef = ref<HTMLDivElement>();
const corrRef = ref<HTMLDivElement>();
const chartGridRef = ref<HTMLDivElement>();
let histChart: echarts.ECharts | null = null;
let corrChart: echarts.ECharts | null = null;
let resizeObserver: ResizeObserver | null = null;

const currentDataset = computed(() => {
  void datasetRevision.value;
  return selectedFileId.value ? store.dataset(selectedFileId.value) : undefined;
});
const currentSheet = computed(() => currentDataset.value?.sheets.find((sheet) => sheet.name === activeSheet.value));
const numericColumns = computed(() => currentSheet.value?.columns.filter((column) => column.dtype === "numeric") || []);
const totalMissing = computed(() => currentSheet.value?.columns.reduce((sum, column) => sum + column.missing, 0) || 0);
const activeTask = computed<SessionTask | null>(() => store.tasks.find((task) => task.status === "RUNNING") || store.tasks[0] || null);

const fieldRows = computed(() => currentSheet.value?.columns.map((column) => ({
  name: column.name,
  dtype: column.dtype,
  count: currentSheet.value!.rowCount - column.missing,
  missing: column.missing,
  unique: column.unique,
  numericCount: column.numericValues.length,
  sample: column.values.filter((value) => value != null && String(value).trim() !== "").slice(0, 3).map((value) => String(value)).join(" / ") || "—",
})) || []);

const statRows = computed(() => numericColumns.value.map((column) => {
  const summary = summarizeNumeric(column.numericValues, currentSheet.value!.rowCount);
  return { field: column.name, ...summary, mean: formatNumber(summary.mean), sd: formatNumber(summary.sd), min: formatNumber(summary.min), q1: formatNumber(summary.q1), median: formatNumber(summary.median), q3: formatNumber(summary.q3), max: formatNumber(summary.max) };
}));

const correlationMatrix = computed<CorrelationCell[][]>(() => {
  const sheet = currentSheet.value;
  const columns = numericColumns.value;
  if (!sheet || columns.length < 2) return [];
  return columns.map((columnA, rowIndex) => columns.map((columnB, columnIndex) => {
    const xs: number[] = [];
    const ys: number[] = [];
    for (const row of sheet.rows) {
      const x = toFiniteNumber(row[columnA.name]);
      const y = toFiniteNumber(row[columnB.name]);
      if (x === null || y === null) continue;
      xs.push(x);
      ys.push(y);
    }
    const value = pearson(xs, ys);
    const reason = xs.length < 2 ? "有效配对不足（n<2）" : value === null ? "方差为 0 或无法计算" : rowIndex === columnIndex ? "同一字段" : "逐对完整行";
    return { value, n: xs.length, reason };
  }));
});

const correlationRows = computed<CorrelationRow[]>(() => {
  const fields = numericColumns.value.map((column) => column.name);
  const rows: CorrelationRow[] = [];
  correlationMatrix.value.forEach((matrixRow, rowIndex) => matrixRow.forEach((cell, columnIndex) => {
    if (columnIndex <= rowIndex) return;
    rows.push({ fieldA: fields[rowIndex], fieldB: fields[columnIndex], ...cell });
  }));
  return rows;
});

const correlationOption = computed<EChartsOption | null>(() => {
  const fields = numericColumns.value.map((column) => column.name);
  const matrix = correlationMatrix.value;
  if (fields.length < 2) return null;
  const data = matrix.flatMap((row, rowIndex) => row.map((cell, columnIndex) => [columnIndex, rowIndex, cell.value, cell.n, cell.reason]));
  return {
    animation: false,
    backgroundColor: "#ffffff",
    grid: { left: 72, right: 24, top: 20, bottom: 76, containLabel: true },
    tooltip: {
      trigger: "item",
      confine: true,
      formatter: (params: unknown) => {
        const point = params as { data?: [number, number, number | null, number, string] };
        const tuple = point.data;
        if (!tuple) return "无数据";
        return `${fields[tuple[1]]} × ${fields[tuple[0]]}<br/>${tuple[2] === null ? "r = —" : `r = ${formatNumber(tuple[2], 5)}`}<br/>n = ${tuple[3]}<br/>${tuple[4]}`;
      },
    },
    xAxis: { type: "category", data: fields, axisLabel: { color: "#4b5563", fontSize: 10, rotate: 32 }, splitLine: { show: false } },
    yAxis: { type: "category", data: fields, axisLabel: { color: "#4b5563", fontSize: 10 }, splitLine: { show: false } },
    visualMap: {
      min: -1,
      max: 1,
      show: true,
      orient: "horizontal",
      left: "center",
      bottom: 4,
      calculable: false,
      textStyle: { fontSize: 10, color: "#4b5563" },
      inRange: { color: ["#C2413B", "#F7F7F8", "#245BDB"] },
    },
    series: [{
      type: "heatmap",
      data,
      label: { show: true, fontSize: 9, color: "#1f2937", formatter: (params: unknown) => {
        const point = params as { data?: [number, number, number | null] };
        return point.data?.[2] == null ? "—" : formatNumber(point.data[2], 2);
      } },
      itemStyle: { borderColor: "#ffffff", borderWidth: 1 },
    }],
  };
});

const selectedNumericColumn = computed(() => numericColumns.value.find((column) => column.name === histField.value));
const histogramResult = computed(() => selectedNumericColumn.value ? histogram(selectedNumericColumn.value.numericValues, bins.value) : null);
const histogramSummary = computed(() => selectedNumericColumn.value ? summarizeNumeric(selectedNumericColumn.value.numericValues, currentSheet.value!.rowCount) : null);
const histOption = computed<EChartsOption | null>(() => {
  const result = histogramResult.value;
  const column = selectedNumericColumn.value;
  if (!result || !column || !result.counts.length) return null;
  const constant = result.edges.length === 2 && result.edges[0] === result.edges[1];
  const categories = result.counts.map((_, index) => constant
    ? `${formatNumber(result.edges[0])}（单值）`
    : `${formatNumber(result.edges[index])} – ${formatNumber(result.edges[index + 1])}`);
  return {
    animation: false,
    backgroundColor: "#ffffff",
    grid: { left: 48, right: 18, top: 24, bottom: 58, containLabel: true },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter: (params: unknown) => {
        const items = params as Array<{ name?: string; value?: number }>;
        const item = items[0];
        return `${item?.name || ""}<br/>频数 ${item?.value ?? 0}`;
      },
    },
    xAxis: { type: "category", data: categories, name: column.name, nameLocation: "middle", nameGap: 36, axisLabel: { color: "#4b5563", fontSize: 9, rotate: categories.length > 8 ? 28 : 0, interval: "auto" }, splitLine: { show: false } },
    yAxis: { type: "value", name: "频数", minInterval: 1, axisLabel: { color: "#4b5563", fontSize: 10 }, splitLine: { show: true, lineStyle: { color: "#e8ebef" } } },
    series: [{ name: "频数", type: "bar", data: result.counts, barMaxWidth: 46, itemStyle: { color: "#245BDB", borderRadius: [3, 3, 0, 0] }, emphasis: { itemStyle: { color: "#0F8A83" } } }],
  };
});

const previewRows = computed(() => currentSheet.value?.rows.slice(0, 8) || []);

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatNumber(value: number | null | undefined, digits = 4): string {
  if (value == null || !Number.isFinite(value)) return "—";
  if (value !== 0 && (Math.abs(value) >= 100000 || Math.abs(value) < 0.0001)) return value.toExponential(3);
  return Number(value.toFixed(digits)).toString();
}

function dtypeLabel(dtype: SheetColumn["dtype"]): string {
  return dtype === "numeric" ? "数值" : dtype === "text" ? "文本" : "空列";
}

function taskStatusLabel(status: SessionTask["status"]): string {
  return status === "RUNNING" ? "进行中" : status === "SUCCEEDED" ? "已完成" : status === "FAILED" ? "失败" : "已取消";
}

function configureSelection() {
  const sheet = currentSheet.value;
  const numericNames = numericColumns.value.map((column) => column.name);
  if (!histField.value || !numericNames.includes(histField.value)) histField.value = numericNames[0] || "";
}

function activateFile(fileId: string) {
  selectedFileId.value = fileId;
  const dataset = store.dataset(fileId);
  activeSheet.value = dataset?.sheets[0]?.name || "";
  histField.value = "";
  errorMessage.value = "";
  configureSelection();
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
    store.updateTask(task, 85, "数据已解析，正在更新分析范围");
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

function renderHistogram() {
  if (!histRef.value || !histOption.value) {
    histChart?.clear();
    return;
  }
  if (!histChart) histChart = echarts.init(histRef.value);
  histChart.setOption(histOption.value, true);
  histChart.resize();
}

function renderCorrelation() {
  if (!corrRef.value || !correlationOption.value) {
    corrChart?.clear();
    return;
  }
  if (!corrChart) corrChart = echarts.init(corrRef.value);
  corrChart.setOption(correlationOption.value, true);
  corrChart.resize();
}

function renderCharts() {
  void nextTick(() => {
    if (chartGridRef.value && !resizeObserver) {
      resizeObserver = new ResizeObserver(() => {
        histChart?.resize();
        corrChart?.resize();
      });
      resizeObserver.observe(chartGridRef.value);
    }
    renderHistogram();
    renderCorrelation();
  });
}

async function downloadReport() {
  const sheet = currentSheet.value;
  if (!sheet || exporting.value) return;
  exporting.value = true;
  errorMessage.value = "";
  const task = store.startTask("导出数据分析 CSV 报告", "REPORT_CSV");
  try {
    store.updateTask(task, 10, "正在汇总当前工作表的真实统计");
    await nextTick();
    await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()));
    const rows: unknown[][] = [
      ["文序浏览器数据分析报告"],
      ["文件", currentDataset.value?.fileName || ""],
      ["工作表", sheet.name],
      ["生成时间", new Date().toISOString()],
      [],
      ["字段概览"],
      ["字段", "类型", "计数", "缺失", "唯一值", "有限数值"],
      ...fieldRows.value.map((row) => [row.name, dtypeLabel(row.dtype), row.count, row.missing, row.unique, row.numericCount]),
      [],
      ["数值描述统计"],
      ["字段", "计数", "缺失", "均值", "样本SD", "最小值", "Q1", "中位数", "Q3", "最大值"],
      ...numericColumns.value.map((column) => {
        const stats = summarizeNumeric(column.numericValues, sheet.rowCount);
        return [column.name, stats.count, stats.missing, stats.mean, stats.sd, stats.min, stats.q1, stats.median, stats.q3, stats.max];
      }),
      [],
      ["Pearson相关（逐对完整行）"],
      ["字段A", "字段B", "有效配对数n", "Pearson_r", "说明"],
      ...correlationRows.value.map((row) => [row.fieldA, row.fieldB, row.n, row.value, row.reason]),
      [],
      ["直方图"],
      ["字段", "分箱", "下限", "上限", "计数"],
      ...(histogramResult.value?.counts.map((count, index) => {
        const constant = histogramResult.value!.edges.length === 2 && histogramResult.value!.edges[0] === histogramResult.value!.edges[1];
        return [histField.value, index + 1, histogramResult.value!.edges[index], constant ? histogramResult.value!.edges[index + 1] : histogramResult.value!.edges[index + 1], count];
      }) || []),
    ];
    store.updateTask(task, 80, "统计已完成，正在编码 CSV");
    const csv = rowsToCsv(rows);
    const fileName = `${safeFileName(`${currentDataset.value?.fileName || "data"}-${sheet.name}-analysis`)}.csv`;
    downloadText(csv, fileName, "text/csv;charset=utf-8");
    store.finishTask(task, "SUCCEEDED", `已生成 ${correlationRows.value.length} 组相关分析与 ${numericColumns.value.length} 个字段统计`);
    ElMessage.success("CSV 分析报告已导出");
  } catch (error) {
    const message = error instanceof Error ? error.message : "报告导出失败";
    store.finishTask(task, "FAILED", message);
    errorMessage.value = message;
    ElMessage.error(message);
  } finally {
    exporting.value = false;
  }
}

watch([selectedFileId, activeSheet], configureSelection);
watch(() => store.tasks, () => { datasetRevision.value += 1; }, { deep: true });
watch([histOption, correlationOption], renderCharts, { deep: true, flush: "post" });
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
    if (chartGridRef.value) {
      resizeObserver = new ResizeObserver(() => {
        histChart?.resize();
        corrChart?.resize();
      });
      resizeObserver.observe(chartGridRef.value);
    }
    renderCharts();
  });
});

onBeforeUnmount(() => {
  resizeObserver?.disconnect();
  histChart?.dispose();
  corrChart?.dispose();
  histChart = null;
  corrChart = null;
});
</script>

<style scoped>
.analysis-layout {
  display: grid;
  grid-template-columns: 270px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}
.source-column { position: sticky; top: 12px; }
.analysis-main { min-width: 0; }
.native-file { display: none; }
.local-badge {
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--dl-border);
  border-radius: 999px;
  padding: 4px 9px;
  color: var(--dl-text-secondary);
  background: var(--dl-card);
  font-size: 12px;
}
.file-list { display: flex; flex-direction: column; gap: 7px; max-height: 46vh; overflow: auto; }
.file-item { display: flex; flex-direction: column; gap: 4px; width: 100%; text-align: left; cursor: pointer; background: var(--dl-card); color: var(--dl-text); font: inherit; }
.file-item.active { border-color: var(--dl-primary); background: var(--dl-state-hover); }
.file-name { font-weight: 600; overflow-wrap: anywhere; }
.field-label { display: block; margin: 14px 0 5px; color: var(--dl-text-secondary); font-size: 12px; }
.scope-stat { display: flex; align-items: baseline; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid var(--dl-border-subtle); }
.scope-stat span { color: var(--dl-text-secondary); font-size: 13px; }
.scope-stat strong { font-size: 18px; }
.mapping-hint { margin: 10px 0 0; color: var(--dl-text-secondary); font-size: 12px; line-height: 1.65; }
.active-task { padding: 12px 16px; }
.task-line { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 6px; font-size: 13px; }
.analysis-chart { width: 100%; height: 340px; }
.correlation-chart { min-height: 340px; }
.histogram-title { align-items: flex-start; flex-direction: column; }
.chart-controls { display: flex; gap: 7px; width: 100%; }
.chart-controls :deep(.el-input-number) { width: 74px; flex: none; }
.histogram-summary { margin-top: 8px; }
@media (max-width: 1120px) {
  .analysis-layout { grid-template-columns: minmax(0, 1fr); }
  .source-column { position: static; }
  .file-list { max-height: 220px; }
}
@media (max-width: 640px) {
  .analysis-chart { height: 300px; }
  .chart-controls { flex-wrap: wrap; }
}
</style>
