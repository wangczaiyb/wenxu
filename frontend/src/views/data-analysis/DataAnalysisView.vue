<template>
  <div class="dl-page">
    <PageHeader title="数据分析" description="字段概览、缺失统计、分布直方图与相关性矩阵，全部来自真实上传数据">
      <template #actions>
        <FileUploadButton label="上传数据" accept=".csv,.xlsx" @uploaded="onUploaded" />
      </template>
    </PageHeader>

    <div class="analysis-layout">
      <div class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">数据文件</div>
          <EmptyState v-if="!files.length" text="暂无数据文件" hint="上传 .csv 或 .xlsx" />
          <div v-else class="dl-col" style="gap: 8px; max-height: 56vh; overflow: auto">
            <div
              v-for="f in files"
              :key="f.id"
              class="dl-list-item"
              :class="{ active: selectedFile?.id === f.id }"
              @click="selectFile(f)"
            >
              <div class="name">{{ f.original_name }}</div>
              <div class="meta">{{ formatBytes(f.file_size) }}</div>
            </div>
          </div>
          <div v-if="profile" style="margin-top: 10px">
            <span class="dl-label">工作表</span>
            <el-select v-model="activeSheet" style="width: 100%" @change="switchSheet">
              <el-option v-for="s in profile.sheet_names" :key="s" :label="s" :value="s" />
            </el-select>
          </div>
        </div>
      </div>

      <div class="dl-col">
        <template v-if="profile">
          <div class="stat-row">
            <div class="dl-stat">
              <div class="label">数据行数</div>
              <div class="value">{{ profile.row_count }}</div>
            </div>
            <div class="dl-stat">
              <div class="label">字段数</div>
              <div class="value">{{ profile.col_count }}</div>
            </div>
            <div class="dl-stat">
              <div class="label">数值字段</div>
              <div class="value">{{ numericFields.length }}</div>
            </div>
            <div class="dl-stat">
              <div class="label">缺失单元格</div>
              <div class="value" :style="{ color: profile.total_missing ? 'var(--dl-warning)' : 'inherit' }">
                {{ profile.total_missing }}
              </div>
            </div>
          </div>

          <div class="dl-card">
            <div class="dl-card-title">字段概览</div>
            <el-table :data="profile.fields" size="small" stripe max-height="260">
              <el-table-column prop="name" label="字段" min-width="110" show-overflow-tooltip />
              <el-table-column label="类型" width="90">
                <template #default="{ row }">
                  <el-tag size="small" :type="row.dtype === 'numeric' ? 'success' : row.dtype === 'datetime' ? 'warning' : 'info'" effect="plain">
                    {{ row.dtype === "numeric" ? "数值" : row.dtype === "datetime" ? "日期" : "文本" }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="missing" label="缺失" width="70" />
              <el-table-column prop="unique" label="唯一值" width="80" />
              <el-table-column label="样例" min-width="180">
                <template #default="{ row }">
                  <span class="dl-muted">{{ (row.sample || []).slice(0, 3).join(" / ") }}</span>
                </template>
              </el-table-column>
            </el-table>
          </div>

          <div class="dl-grid-2">
            <div class="dl-card">
              <div class="dl-card-title">
                分布直方图
                <el-select v-model="histField" size="small" style="width: 150px">
                  <el-option v-for="f in numericFields" :key="f" :label="f" :value="f" />
                </el-select>
              </div>
              <div ref="histRef" class="chart-box"></div>
            </div>
            <div class="dl-card">
              <div class="dl-card-title">相关性矩阵</div>
              <div v-if="!profile.correlation || !profile.correlation.fields.length" class="dl-empty">数值字段不足，无法计算相关性</div>
              <div v-else ref="corrRef" class="chart-box"></div>
            </div>
          </div>

          <div class="dl-card">
            <div class="dl-card-title">数值统计</div>
            <el-table :data="statRows" size="small" stripe max-height="240">
              <el-table-column prop="field" label="字段" min-width="110" />
              <el-table-column prop="mean" label="均值" />
              <el-table-column prop="std" label="标准差" />
              <el-table-column prop="min" label="最小值" />
              <el-table-column prop="median" label="中位数" />
              <el-table-column prop="max" label="最大值" />
              <el-table-column prop="missing" label="缺失" width="70" />
            </el-table>
          </div>

          <div class="dl-card">
            <div class="dl-card-title">数据预览（前 {{ profile.preview_row_limit }} 行）</div>
            <el-table :data="previewRows" size="small" max-height="300" stripe>
              <el-table-column v-for="c in profile.preview_columns" :key="c" :prop="c" :label="c" min-width="100" show-overflow-tooltip />
            </el-table>
          </div>
        </template>
        <EmptyState v-else text="请选择数据文件开始分析" hint="分析结果直接来自后端数据引擎" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import * as echarts from "echarts";
import { chartApi, fileApi } from "@/api";
import { formatBytes } from "@/api/http";
import type { FileItem, ProfileResult } from "@/types";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";
import FileUploadButton from "@/components/common/FileUploadButton.vue";

const files = ref<FileItem[]>([]);
const selectedFile = ref<FileItem | null>(null);
const profile = ref<ProfileResult | null>(null);
const activeSheet = ref("");
const histField = ref("");
const histRef = ref<HTMLDivElement>();
const corrRef = ref<HTMLDivElement>();
let histChart: echarts.ECharts | null = null;
let corrChart: echarts.ECharts | null = null;

const numericFields = computed(() => profile.value?.fields.filter((f) => f.dtype === "numeric").map((f) => f.name) || []);
const previewRows = computed(() => {
  if (!profile.value) return [];
  return profile.value.preview_rows.map((row) => {
    const obj: Record<string, any> = {};
    profile.value!.preview_columns.forEach((c, i) => (obj[c] = row[i]));
    return obj;
  });
});
const statRows = computed(() => {
  const stats = profile.value?.numeric_stats || {};
  return Object.entries(stats).map(([field, s]) => ({
    field,
    mean: round(s.mean),
    std: round(s.std),
    min: round(s.min),
    median: round(s.median),
    max: round(s.max),
    missing: typeof s.count === "number" ? (profile.value?.row_count || 0) - s.count : "-",
  }));
});

function round(v: any, digits = 4) {
  if (typeof v !== "number" || Number.isNaN(v)) return v ?? "-";
  return Number(v.toFixed(digits));
}

async function loadFiles() {
  const all = await fileApi.list();
  files.value = all.filter((f) => /\.(csv|xlsx)$/i.test(f.original_name));
  if (!selectedFile.value && files.value.length) await selectFile(files.value[0]);
}

async function onUploaded(f: FileItem) {
  await loadFiles();
  const found = files.value.find((x) => x.id === f.id);
  if (found) await selectFile(found);
}

async function selectFile(f: FileItem) {
  selectedFile.value = f;
  profile.value = await chartApi.profile(f.id);
  activeSheet.value = profile.value.active_sheet;
  histField.value = numericFields.value[0] || "";
}

async function switchSheet(sheet: string) {
  if (!selectedFile.value) return;
  profile.value = await chartApi.profile(selectedFile.value.id, sheet);
  histField.value = numericFields.value[0] || "";
}

function renderHist() {
  if (!histRef.value || !profile.value) return;
  if (!histChart) histChart = echarts.init(histRef.value);
  const h = profile.value.histograms?.[histField.value];
  const cats = h ? h.edges.slice(0, -1).map((e, i) => `${round(e, 1)}~${round(h.edges[i + 1], 1)}`) : [];
  histChart.setOption(
    {
      grid: { left: 44, right: 16, top: 24, bottom: 46 },
      tooltip: { trigger: "axis" },
      xAxis: {
        type: "category",
        data: cats,
        name: histField.value,
        axisLabel: { fontSize: 9, rotate: 30 },
      },
      yAxis: { type: "value", name: "频数", axisLabel: { fontSize: 10 } },
      series: [
        {
          type: "bar",
          data: h ? h.counts : [],
          itemStyle: { color: "#245BDB", borderRadius: [3, 3, 0, 0] },
        },
      ],
    },
    true,
  );
}

function renderCorr() {
  if (!corrRef.value || !profile.value?.correlation) return;
  if (!corrChart) corrChart = echarts.init(corrRef.value);
  const fields = profile.value.correlation.fields;
  const matrix = profile.value.correlation.matrix;
  const data: any[] = [];
  matrix.forEach((row, i) => row.forEach((v, j) => data.push([j, i, v === null ? "-" : v])));
  corrChart.setOption(
    {
      grid: { left: 80, right: 40, top: 20, bottom: 70 },
      tooltip: {
        formatter: (p: any) => {
          const [x, y, v] = p.data;
          return `${fields[y]} × ${fields[x]}: ${v}`;
        },
      },
      xAxis: { type: "category", data: fields, axisLabel: { fontSize: 10, rotate: 30 } },
      yAxis: { type: "category", data: fields, axisLabel: { fontSize: 10 } },
      visualMap: {
        min: -1,
        max: 1,
        calculable: false,
        orient: "horizontal",
        left: "center",
        bottom: 0,
        inRange: { color: ["#d94a4a", "#ffffff", "#245bdb"] },
        textStyle: { fontSize: 10 },
      },
      series: [
        {
          type: "heatmap",
          data,
          label: { show: true, fontSize: 9, formatter: (p: any) => (typeof p.data[2] === "number" ? p.data[2].toFixed(2) : "-") },
        },
      ],
    },
    true,
  );
}

function renderAll() {
  nextTick(() => {
    renderHist();
    renderCorr();
  });
}

function onResize() {
  histChart?.resize();
  corrChart?.resize();
}

watch(profile, renderAll);
watch(histField, renderHist);

onMounted(async () => {
  await loadFiles();
  window.addEventListener("resize", onResize);
});

onBeforeUnmount(() => {
  window.removeEventListener("resize", onResize);
  histChart?.dispose();
  corrChart?.dispose();
});
</script>

<style scoped>
.analysis-layout {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.stat-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

@media (max-width: 1280px) {
  .analysis-layout {
    grid-template-columns: minmax(0, 1fr);
  }
  .stat-row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.chart-box {
  height: 300px;
  width: 100%;
}
</style>