<template>
  <div class="dl-page">
    <PageHeader title="三线表" description="识别 DOCX / Excel 表格并转换为论文规范三线表，导出真实 DOCX 文件">
      <template #actions>
        <FileUploadButton label="上传文件" accept=".docx,.xlsx" @uploaded="onUploaded" />
      </template>
    </PageHeader>

    <div class="dl-grid-3">
      <div class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">源文件</div>
          <EmptyState v-if="!files.length" text="暂无文件" hint="上传包含表格的 DOCX 或数据表格 XLSX" />
          <div v-else class="dl-col" style="gap: 8px; max-height: 52vh; overflow: auto">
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
        </div>

        <div class="dl-card">
          <div class="dl-card-title">三线表规范</div>
          <div class="dl-muted" style="line-height: 1.9">
            顶线与底线：1.5 pt<br />
            栏目行下线：0.75 pt<br />
            其余内部框线、左右边线：无<br />
            表内文字默认宋体 / Times New Roman 五号<br />
            不修改单元格内容，只修改边框与字体格式
          </div>
        </div>
      </div>

      <div class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">
            表格识别
            <el-button v-if="selectedFile" size="small" @click="parseTables" :loading="parsing">重新解析</el-button>
          </div>
          <EmptyState v-if="!selectedFile" text="请先选择源文件" />
          <template v-else>
            <div v-if="sheets.length > 1" style="margin-bottom: 10px">
              <span class="dl-label">工作表</span>
              <el-select v-model="activeSheet" class="full-width-control" @change="parseTables">
                <el-option v-for="s in sheets" :key="s" :label="s" :value="s" />
              </el-select>
            </div>
            <EmptyState v-if="!tables.length && !parsing" text="未识别到表格" hint="DOCX 中需包含表格；XLSX 需包含工作表" />
            <div v-else class="dl-col" style="gap: 8px">
              <div
                v-for="t in tables"
                :key="t.element_id"
                class="table-item"
                :class="{ active: selectedTable?.element_id === t.element_id }"
                @click="selectTable(t)"
              >
                <div class="table-name">{{ t.text }}</div>
                <div class="dl-muted">{{ t.row_count }} 行 × {{ t.col_count }} 列</div>
              </div>
            </div>
          </template>
        </div>

        <div v-if="selectedTable" class="dl-card">
          <div class="dl-card-title">表格预览（前 {{ Math.min(selectedTable.rows_preview.length, 12) }} 行）</div>
          <el-table :data="previewData" size="small" max-height="300" border>
            <el-table-column
              v-for="(c, i) in selectedTable.rows_preview[0] || []"
              :key="i"
              :prop="'c' + i"
              :label="c || `列${i + 1}`"
              min-width="100"
              show-overflow-tooltip
            />
          </el-table>
        </div>

        <div v-if="selectedTable" class="dl-card">
          <div class="dl-card-title">转换配置</div>
          <el-form label-position="top">
            <div class="form-grid">
              <el-form-item label="顶线宽度（pt）">
                <el-input-number v-model="config.top_border_pt" :min="0.25" :max="6" :step="0.25" class="full-width-control" />
              </el-form-item>
              <el-form-item label="栏目行下线（pt）">
                <el-input-number v-model="config.header_border_pt" :min="0.25" :max="6" :step="0.25" class="full-width-control" />
              </el-form-item>
              <el-form-item label="底线宽度（pt）">
                <el-input-number v-model="config.bottom_border_pt" :min="0.25" :max="6" :step="0.25" class="full-width-control" />
              </el-form-item>
              <el-form-item label="中文字体">
                <el-select v-model="config.font_cn" class="full-width-control">
                  <el-option v-for="f in FONTS" :key="f" :label="f" :value="f" />
                </el-select>
              </el-form-item>
              <el-form-item label="西文字体">
                <el-select v-model="config.font_en" class="full-width-control">
                  <el-option label="Times New Roman" value="Times New Roman" />
                  <el-option label="Arial" value="Arial" />
                  <el-option label="Calibri" value="Calibri" />
                </el-select>
              </el-form-item>
              <el-form-item label="字号（pt）">
                <el-input-number v-model="config.size_pt" :min="5" :max="24" :step="0.5" class="full-width-control" />
              </el-form-item>
              <el-form-item label="栏目行加粗">
                <el-switch v-model="config.header_bold" />
              </el-form-item>
              <el-form-item label="数字精度（小数位）">
                <el-input-number v-model="config.number_precision" :min="0" :max="6" placeholder="不处理" class="full-width-control" />
              </el-form-item>
              <el-form-item label="表格宽度（%）">
                <el-input-number v-model="config.width_pct" :min="30" :max="100" :step="5" class="full-width-control" />
              </el-form-item>
              <el-form-item label="单元格边距（pt）">
                <el-input-number v-model="config.cell_margin_pt" :min="0" :max="20" :step="0.5" class="full-width-control" />
              </el-form-item>
            </div>
            <div class="dl-toolbar">
              <el-button type="primary" :loading="converting" @click="convert">转换为三线表</el-button>
              <span class="dl-muted">输出为新的 DOCX 文件，不覆盖源文件</span>
            </div>
            <div style="margin-top: 10px">
              <JobProgress v-if="currentJob" :job="currentJob" type-label="三线表转换" />
            </div>
          </el-form>
        </div>
      </div>

      <div class="dl-col dl-col-right">
        <div class="dl-card">
          <div class="dl-card-title">转换结果</div>
          <EmptyState v-if="!result" text="尚未执行转换" hint="选择表格并配置后点击转换" />
          <template v-else>
            <el-result icon="success" title="三线表已生成" :sub-title="result.output_name" />
            <el-button type="primary" class="full-width-control" @click="downloadFile(result.output_file_id, result.output_name)">
              <el-icon style="margin-right: 4px"><Download /></el-icon>下载 DOCX
            </el-button>
            <div class="dl-label">转换报告</div>
            <pre class="dl-pre dl-mono">{{ JSON.stringify(result.report, null, 2) }}</pre>
          </template>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">说明</div>
          <div class="dl-muted" style="line-height: 1.8">
            · DOCX 源：保留原表格内容与图片，仅应用三线边框与文字格式<br />
            · XLSX 源：按当前工作表生成新的 DOCX 三线表<br />
            · 转换后会校验文本内容未发生变化<br />
            · 如需调整，可修改配置后重新转换生成新文件
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { ElMessage } from "element-plus";
import { fileApi, tableApi } from "@/api";
import { downloadFile, formatBytes, pollJob } from "@/api/http";
import type { FileItem, JobInfo, TableElement } from "@/types";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";
import FileUploadButton from "@/components/common/FileUploadButton.vue";
import JobProgress from "@/components/common/JobProgress.vue";

const FONTS = ["宋体", "黑体", "楷体", "仿宋", "微软雅黑"];

const files = ref<FileItem[]>([]);
const selectedFile = ref<FileItem | null>(null);
const sheets = ref<string[]>([]);
const activeSheet = ref("");
const tables = ref<TableElement[]>([]);
const selectedTable = ref<TableElement | null>(null);
const parsing = ref(false);
const converting = ref(false);
const currentJob = ref<JobInfo | null>(null);
const result = ref<any>(null);

const config = reactive({
  top_border_pt: 1.5,
  header_border_pt: 0.75,
  bottom_border_pt: 1.5,
  font_cn: "宋体",
  font_en: "Times New Roman",
  size_pt: 10.5,
  header_bold: true,
  alignment: "center",
  numeric_alignment: "center",
  width_pct: 100,
  cell_margin_pt: 3,
  number_precision: null as number | null,
  caption: "",
});

const previewData = computed(() => {
  if (!selectedTable.value) return [];
  const rows = selectedTable.value.rows_preview.slice(1, 12);
  return rows.map((r) => {
    const obj: Record<string, any> = {};
    r.forEach((cell, i) => (obj["c" + i] = cell));
    return obj;
  });
});

async function loadFiles() {
  const all = await fileApi.list();
  files.value = all.filter((f) => /\.(docx|xlsx)$/i.test(f.original_name));
  if (!selectedFile.value && files.value.length) await selectFile(files.value[0]);
}

async function onUploaded(f: FileItem) {
  await loadFiles();
  const found = files.value.find((x) => x.id === f.id);
  if (found) await selectFile(found);
}

async function selectFile(f: FileItem) {
  selectedFile.value = f;
  tables.value = [];
  selectedTable.value = null;
  result.value = null;
  sheets.value = [];
  activeSheet.value = "";
  await parseTables();
}

async function parseTables() {
  if (!selectedFile.value) return;
  parsing.value = true;
  try {
    const res = await tableApi.parse(selectedFile.value.id, activeSheet.value || undefined);
    tables.value = res.tables;
    sheets.value = res.sheets || [];
    if (res.sheets?.length) activeSheet.value = res.sheets.includes(activeSheet.value) ? activeSheet.value : res.sheets[0];
    if (tables.value.length) selectedTable.value = tables.value[0];
  } finally {
    parsing.value = false;
  }
}

function selectTable(t: TableElement) {
  selectedTable.value = t;
}

async function convert() {
  if (!selectedFile.value || !selectedTable.value) return;
  const isXlsx = selectedFile.value.original_name.toLowerCase().endsWith(".xlsx");
  if (isXlsx && !activeSheet.value) {
    ElMessage.warning("请选择工作表");
    return;
  }
  converting.value = true;
  currentJob.value = { id: "", status: "QUEUED", progress: 0 } as JobInfo;
  try {
    const { job } = await tableApi.threeLine({
      file_id: selectedFile.value.id,
      table_index: isXlsx ? 0 : selectedTable.value.table_index ?? 0,
      sheet: isXlsx ? activeSheet.value : undefined,
      config: { ...config, number_precision: config.number_precision ?? null },
    });
    currentJob.value = job;
    const done = await pollJob(job.id, (j) => (currentJob.value = j));
    if (done.status !== "SUCCEEDED") {
      ElMessage.error(done.error_message || "三线表转换失败");
      return;
    }
    result.value = done.result_data;
    ElMessage.success("三线表转换完成");
  } finally {
    converting.value = false;
  }
}

onMounted(loadFiles);
</script>

<style scoped>
.table-item {
  border: 1px solid var(--dl-border);
  border-radius: 8px;
  padding: 10px;
  cursor: pointer;
}

.table-item:hover,
.table-item.active {
  border-color: var(--dl-primary);
  background: #f7f9ff;
}

.table-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--dl-dark);
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 12px;
}
</style>