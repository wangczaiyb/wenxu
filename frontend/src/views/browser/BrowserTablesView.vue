<template>
  <div class="dl-page browser-tables-page">
    <PageHeader title="浏览器三线表工作台" description="导入 CSV / XLSX / DOCX，编辑真实单元格，并导出真实 CSV 或三线表 DOCX。">
      <template #actions>
        <el-button type="primary" @click="fileInput?.click()">
          <el-icon style="margin-right: 4px"><Upload /></el-icon>导入表格文件
        </el-button>
      </template>
    </PageHeader>

    <input ref="fileInput" class="native-file-input" type="file" accept=".csv,.xlsx,.xls,.docx" multiple @change="onFileChange" />
    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />

    <div class="tables-grid">
      <div class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">
            <span>当前会话文件</span>
            <el-tag size="small" effect="plain">{{ tableFiles.length }} 个</el-tag>
          </div>
          <EmptyState v-if="!tableFiles.length" text="暂无表格文件" hint="支持 CSV、XLSX、XLS 和 DOCX；所有解析均在本地完成。">
            <el-button type="primary" size="small" @click="fileInput?.click()">选择文件</el-button>
          </EmptyState>
          <div v-else class="dl-col file-list">
            <div
              v-for="item in tableFiles"
              :key="item.id"
              class="dl-list-item"
              :class="{ active: selectedFile?.id === item.id }"
              role="button"
              tabindex="0"
              @click="selectFile(item)"
              @keydown.enter="selectFile(item)"
              @keydown.space.prevent="selectFile(item)"
            >
              <div class="name">{{ item.name }}</div>
              <div class="meta">{{ formatBytes(item.size) }} · {{ fileKind(item.name) }}</div>
            </div>
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">三线表配置</div>
          <div class="config-grid">
            <label class="field"><span class="dl-label">顶线（pt）</span><el-input-number v-model="config.topBorderPt" size="small" :min="0.25" :max="6" :step="0.25" controls-position="right" /></label>
            <label class="field"><span class="dl-label">栏目线（pt）</span><el-input-number v-model="config.headerBorderPt" size="small" :min="0.25" :max="6" :step="0.25" controls-position="right" /></label>
            <label class="field"><span class="dl-label">底线（pt）</span><el-input-number v-model="config.bottomBorderPt" size="small" :min="0.25" :max="6" :step="0.25" controls-position="right" /></label>
            <label class="field"><span class="dl-label">字号（pt）</span><el-input-number v-model="config.fontSizePt" size="small" :min="5" :max="24" :step="0.5" controls-position="right" /></label>
          </div>
          <label class="field">
            <span class="dl-label">中文字体</span>
            <el-select v-model="config.fontEastAsia" size="small" filterable allow-create>
              <el-option v-for="font in chineseFonts" :key="font" :label="font" :value="font" />
            </el-select>
          </label>
          <label class="field">
            <span class="dl-label">西文字体</span>
            <el-select v-model="config.fontLatin" size="small" filterable allow-create>
              <el-option v-for="font in latinFonts" :key="font" :label="font" :value="font" />
            </el-select>
          </label>
          <label class="field">
            <span class="dl-label">单元格对齐</span>
            <el-select v-model="config.alignment" size="small">
              <el-option label="居中" value="center" />
              <el-option label="左对齐" value="left" />
              <el-option label="右对齐" value="right" />
              <el-option label="两端对齐" value="justify" />
            </el-select>
          </label>
          <label class="field">
            <span class="dl-label">单元格边距（pt）</span>
            <el-input-number v-model="config.cellMarginPt" size="small" :min="0" :max="20" :step="0.5" controls-position="right" />
          </label>
          <div class="switch-row">
            <span class="dl-label">栏目行加粗</span>
            <el-switch v-model="config.headerBold" size="small" />
          </div>
          <div class="dl-muted config-note">顶线、栏目线与底线可独立调整；左右边线和内部框线始终关闭。</div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">本地任务</div>
          <div v-if="activeTask" class="task-status">
            <div class="task-head">
              <span>{{ activeTask.name }}</span>
              <el-tag size="small" :type="taskTagType(activeTask.status)">{{ taskStatusLabel(activeTask.status) }}</el-tag>
            </div>
            <el-progress :percentage="activeTask.progress" :status="progressStatus(activeTask.status)" :stroke-width="6" />
            <div class="dl-muted task-message">{{ activeTask.message }}</div>
          </div>
          <EmptyState v-else text="暂无本地任务" hint="导出 DOCX 时会在浏览器内生成并立即下载。" />
        </div>
      </div>

      <div class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">
            <span>单元格编辑</span>
            <span v-if="rows.length" class="dl-muted">{{ rows.length }} 行 × {{ columnCount }} 列</span>
          </div>
          <EmptyState v-if="!selectedFile" text="请先选择表格文件" />
          <EmptyState v-else-if="parsing" text="正在本地解析第一个工作表或表格…" />
          <EmptyState v-else-if="!rows.length" text="没有可编辑的数据" hint="空工作表无法生成三线表；DOCX 文件需要包含至少一个表格。" />
          <template v-else>
            <div class="source-strip">
              <el-icon><Document /></el-icon>
              <div>
                <div class="source-name">{{ selectedFile?.name }}</div>
                <div class="dl-muted">{{ sourceLabel }}</div>
              </div>
            </div>
            <div class="dl-toolbar editor-toolbar">
              <el-button size="small" @click="addRow">添加行</el-button>
              <el-button size="small" @click="addColumn">添加列</el-button>
              <el-button size="small" :disabled="rows.length <= 1" @click="removeRow((editorPage - 1) * editorPageSize)">删除当前页首行</el-button>
              <el-button size="small" :disabled="columnCount <= 1" @click="removeColumn(columnCount - 1)">删除末列</el-button>
            </div>
            <div class="grid-scroll">
              <table class="cell-editor">
                <thead>
                  <tr>
                    <th class="row-number-head">行</th>
                    <th v-for="(_, column) in columnCount" :key="column">
                      <div class="column-head">
                        <span>列 {{ column + 1 }}</span>
                        <el-button v-if="columnCount > 1" size="small" text type="danger" :aria-label="`删除列 ${column + 1}`" @click="removeColumn(column)">×</el-button>
                      </div>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(row, rowIndex) in pagedRows" :key="(editorPage - 1) * editorPageSize + rowIndex">
                    <th class="row-number">
                      <span>{{ (editorPage - 1) * editorPageSize + rowIndex + 1 }}</span>
                      <el-button v-if="rows.length > 1" size="small" text type="danger" :aria-label="`删除第 ${(editorPage - 1) * editorPageSize + rowIndex + 1} 行`" @click="removeRow((editorPage - 1) * editorPageSize + rowIndex)">×</el-button>
                    </th>
                    <td v-for="(_, column) in columnCount" :key="column">
                      <input
                        v-model="rows[(editorPage - 1) * editorPageSize + rowIndex][column]"
                        type="text"
                        :aria-label="`第 ${(editorPage - 1) * editorPageSize + rowIndex + 1} 行第 ${column + 1} 列`"
                        placeholder="空单元格"
                      />
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div v-if="editorPageCount > 1" class="pagination">
              <el-button size="small" :disabled="editorPage <= 1" @click="editorPage -= 1">上一页</el-button>
              <span class="dl-muted">{{ editorPage }} / {{ editorPageCount }} · 每页 {{ editorPageSize }} 行</span>
              <el-button size="small" :disabled="editorPage >= editorPageCount" @click="editorPage += 1">下一页</el-button>
            </div>
          </template>
        </div>

        <div v-if="rows.length" class="dl-card">
          <div class="dl-card-title">
            <span>实际数据预览</span>
            <el-tag size="small" effect="plain">首行为栏目行</el-tag>
          </div>
          <div class="preview-scroll">
            <table
              class="three-line-preview"
              :style="{
                fontFamily: previewFontFamily,
                fontSize: `${config.fontSizePt}pt`,
                borderTopWidth: `${config.topBorderPt}pt`,
                borderBottomWidth: `${config.bottomBorderPt}pt`,
              }"
            >
              <thead>
                <tr>
                  <th
                    v-for="(cell, column) in rows[0]"
                    :key="column"
                    :style="{
                      fontWeight: config.headerBold ? 700 : 400,
                      borderBottomWidth: `${config.headerBorderPt}pt`,
                      padding: `${config.cellMarginPt}pt`,
                      textAlign: config.alignment,
                    }"
                  >{{ cell || " " }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(row, rowIndex) in rows.slice(1)" :key="rowIndex">
                  <td
                    v-for="(cell, column) in row"
                    :key="column"
                    :style="{ padding: `${config.cellMarginPt}pt`, textAlign: config.alignment }"
                  >{{ cell || " " }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="dl-muted preview-note">预览与导出使用同一份已编辑数据；不进行四舍五入或内容替换。</div>
        </div>

        <div class="dl-card export-card">
          <div class="dl-card-title">导出</div>
          <div class="dl-toolbar">
            <el-button :disabled="!rows.length" @click="exportCsv">
              <el-icon style="margin-right: 4px"><Download /></el-icon>导出 CSV
            </el-button>
            <el-button type="primary" :loading="exportingDocx" :disabled="!rows.length" @click="exportDocx">
              <el-icon style="margin-right: 4px"><Download /></el-icon>生成并下载三线表 DOCX
            </el-button>
          </div>
          <div v-if="lastExportName" class="dl-muted last-export">最近生成：{{ lastExportName }}</div>
          <div class="dl-muted export-note">DOCX 由当前编辑数据重新生成，不是重命名文件；原始文件不会被覆盖。</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";
import { useWorkbenchStore } from "@/stores/workbench";
import type { SessionFile, SessionTask } from "@/stores/workbench";
import { readLocalDataset, rowsToCsv } from "@/runtime/data";
import { createThreeLineDocx, extractDocxTables } from "@/runtime/document";
import type { DocxAlignment, ThreeLineTableConfig } from "@/runtime/document";
import { downloadBlob, downloadText, safeFileName } from "@/utils/download";

const store = useWorkbenchStore();
const tableFiles = computed(() => store.tableFiles);
const selectedId = ref("");
const selectedFile = computed(() => selectedId.value ? store.fileById(selectedId.value) : undefined);
const fileInput = ref<HTMLInputElement | null>(null);
const rows = ref<string[][]>([]);
const sourceLabel = ref("");
const parsing = ref(false);
const exportingDocx = ref(false);
const error = ref("");
const activeTask = ref<SessionTask | null>(null);
const lastExportName = ref("");

const chineseFonts = ["宋体", "黑体", "楷体", "仿宋", "微软雅黑", "思源宋体"];
const latinFonts = ["Times New Roman", "Arial", "Calibri", "Cambria"];
const config = reactive({
  topBorderPt: 1.5,
  headerBorderPt: 0.75,
  bottomBorderPt: 1.5,
  fontEastAsia: "宋体",
  fontLatin: "Times New Roman",
  fontSizePt: 10.5,
  headerBold: true,
  alignment: "center" as DocxAlignment,
  cellMarginPt: 3,
});

const editorPageSize = 50;
const editorPage = ref(1);
const columnCount = computed(() => rows.value.reduce((maximum, row) => Math.max(maximum, row.length), 0));
const editorPageCount = computed(() => Math.max(1, Math.ceil(rows.value.length / editorPageSize)));
const pagedRows = computed(() => rows.value.slice((editorPage.value - 1) * editorPageSize, editorPage.value * editorPageSize));
const previewFontFamily = computed(() => `"${config.fontLatin}", "${config.fontEastAsia}", serif`);
watch(editorPageCount, (count) => {
  if (editorPage.value > count) editorPage.value = count;
});

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function fileKind(name: string): string {
  const extension = name.split(".").pop()?.toUpperCase();
  return extension === "DOCX" ? "DOCX 表格" : extension || "表格";
}

function cellText(value: unknown): string {
  if (value === null || value === undefined) return "";
  if (value instanceof Date) return Number.isNaN(value.getTime()) ? "" : value.toISOString();
  return String(value);
}

function taskStatusLabel(status: SessionTask["status"]): string {
  return ({ RUNNING: "运行中", SUCCEEDED: "已完成", FAILED: "失败", CANCELLED: "已取消" } as const)[status];
}

function taskTagType(status: SessionTask["status"]): "primary" | "success" | "danger" | "info" {
  return ({ RUNNING: "primary", SUCCEEDED: "success", FAILED: "danger", CANCELLED: "info" } as const)[status];
}

function progressStatus(status: SessionTask["status"]): "success" | "exception" | undefined {
  return status === "SUCCEEDED" ? "success" : status === "FAILED" ? "exception" : undefined;
}

async function onFileChange(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement;
  const incoming = Array.from(input.files || []).filter((file) => /\.(csv|xlsx|xls|docx)$/i.test(file.name));
  input.value = "";
  if (!incoming.length) {
    error.value = "请选择 CSV、XLSX、XLS 或 DOCX 文件。";
    return;
  }
  error.value = "";
  try {
    const added = await store.importFiles(incoming);
    if (added[0]) await selectFile(added[0]);
    ElMessage.success(`已在本地导入 ${added.length} 个文件`);
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "文件导入失败。";
    ElMessage.error(error.value);
  }
}

async function selectFile(item: SessionFile): Promise<void> {
  if (parsing.value || exportingDocx.value) return;
  selectedId.value = item.id;
  rows.value = [];
  sourceLabel.value = "";
  error.value = "";
  lastExportName.value = "";
  editorPage.value = 1;
  await parseSelected();
}

async function parseSelected(): Promise<void> {
  const item = selectedFile.value;
  if (!item || parsing.value) return;
  parsing.value = true;
  error.value = "";
  try {
    if (/\.docx$/i.test(item.name)) {
      const tables = await extractDocxTables(item.file);
      const first = tables[0];
      if (!first || !first.rows.length) throw new Error("DOCX 中没有可读取的表格。");
      rows.value = first.rows.map((row) => row.map(cellText));
      sourceLabel.value = `DOCX · 第 1 个表格（共 ${tables.length} 个）`;
    } else {
      const dataset = await readLocalDataset(item.file);
      const sheet = dataset.sheets[0];
      if (!sheet) throw new Error("文件中没有可读取的工作表。");
      if (!sheet.columns.length) throw new Error("第一个工作表为空，无法生成表格。");
      const header = sheet.columns.map((column) => column.name);
      const body = sheet.rawRows.map((row) => header.map((_, index) => cellText(row[index])));
      rows.value = [header, ...body];
      sourceLabel.value = `${sheet.name} · 第 1 个工作表（共 ${dataset.sheets.length} 个）`;
    }
    normalizeRows();
    editorPage.value = 1;
    ElMessage.success("已读取第一个表格/工作表");
  } catch (cause) {
    rows.value = [];
    sourceLabel.value = "";
    const message = cause instanceof Error ? cause.message : "表格解析失败。";
    error.value = message;
    ElMessage.error(message);
  } finally {
    parsing.value = false;
  }
}

function normalizeRows(): void {
  const width = Math.max(1, ...rows.value.map((row) => row.length));
  rows.value = rows.value.map((row) => {
    const copy = row.slice(0, width);
    while (copy.length < width) copy.push("");
    return copy;
  });
}

function addRow(): void {
  rows.value.push(Array.from({ length: Math.max(1, columnCount.value) }, () => ""));
  editorPage.value = editorPageCount.value;
}

function removeRow(index: number): void {
  if (rows.value.length <= 1 || index < 0 || index >= rows.value.length) return;
  rows.value.splice(index, 1);
  editorPage.value = Math.min(editorPage.value, editorPageCount.value);
}

function addColumn(): void {
  rows.value.forEach((row) => row.push(""));
}

function removeColumn(index: number): void {
  if (columnCount.value <= 1 || index < 0 || index >= columnCount.value) return;
  rows.value.forEach((row) => row.splice(index, 1));
}

function baseName(): string {
  const name = selectedFile.value?.name || "table";
  return safeFileName(name.replace(/\.(csv|xlsx|xls|docx)$/i, "") || "table");
}

function exportCsv(): void {
  if (!rows.value.length) return;
  try {
    const csv = rowsToCsv(rows.value);
    downloadText(`\uFEFF${csv}`, `${baseName()}.csv`, "text/csv;charset=utf-8");
    lastExportName.value = `${baseName()}.csv`;
    ElMessage.success("CSV 已从当前编辑数据生成");
  } catch (cause) {
    const message = cause instanceof Error ? cause.message : "CSV 导出失败。";
    error.value = message;
    ElMessage.error(message);
  }
}

function runtimeConfig(): ThreeLineTableConfig {
  return {
    topBorderPt: config.topBorderPt,
    headerBorderPt: config.headerBorderPt,
    bottomBorderPt: config.bottomBorderPt,
    fontEastAsia: config.fontEastAsia,
    fontLatin: config.fontLatin,
    fontSizePt: config.fontSizePt,
    headerBold: config.headerBold,
    alignment: config.alignment,
    cellMarginPt: config.cellMarginPt,
  };
}

async function exportDocx(): Promise<void> {
  if (!rows.value.length || exportingDocx.value) return;
  exportingDocx.value = true;
  error.value = "";
  const task = store.startTask("生成三线表 DOCX", "TABLE_DOCX_EXPORT");
  activeTask.value = task;
  store.updateTask(task, 25, "根据当前单元格数据生成 OOXML");
  try {
    const blob = await createThreeLineDocx(rows.value, runtimeConfig());
    store.updateTask(task, 90, "生成 DOCX 包并准备下载");
    const name = `${baseName()}-三线表.docx`;
    downloadBlob(blob, name);
    lastExportName.value = name;
    store.updateTask(task, 100, "DOCX 已生成");
    store.finishTask(task, "SUCCEEDED", `已生成 ${rows.value.length} 行 × ${columnCount.value} 列三线表`);
    ElMessage.success("三线表 DOCX 已生成并下载");
  } catch (cause) {
    const message = cause instanceof Error ? cause.message : "三线表 DOCX 生成失败。";
    error.value = message;
    store.finishTask(task, "FAILED", message);
    ElMessage.error(message);
  } finally {
    exportingDocx.value = false;
  }
}

onMounted(() => {
  const first = tableFiles.value[0];
  if (first) void selectFile(first);
});
</script>

<style scoped>
.native-file-input {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
  pointer-events: none;
}

.tables-grid {
  display: grid;
  grid-template-columns: minmax(280px, 340px) minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.file-list {
  max-height: 38vh;
  overflow: auto;
  gap: 8px;
}

.config-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 12px;
  margin-bottom: 10px;
}

.field {
  display: flex;
  flex-direction: column;
  min-width: 0;
  margin-bottom: 10px;
}

.field .dl-label {
  margin: 0 0 4px;
}

.field :deep(.el-select),
.field :deep(.el-input-number) {
  width: 100%;
}

.switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 2px;
}

.switch-row .dl-label {
  margin: 0;
}

.config-note {
  margin-top: 10px;
  line-height: 1.7;
}

.task-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
  font-size: 13px;
}

.task-message {
  margin-top: 6px;
  line-height: 1.6;
}

.source-strip {
  display: flex;
  align-items: center;
  gap: 10px;
  border: 1px solid var(--dl-border-subtle);
  border-radius: var(--dl-radius-sm);
  background: var(--dl-bg);
  padding: 10px 12px;
  margin-bottom: 10px;
}

.source-strip .el-icon {
  font-size: 20px;
  color: var(--dl-primary);
}

.source-name {
  font-size: 13px;
  font-weight: 600;
  word-break: break-all;
}

.editor-toolbar {
  margin-bottom: 10px;
}

.grid-scroll,
.preview-scroll {
  max-width: 100%;
  overflow: auto;
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-sm);
}

.cell-editor {
  border-collapse: separate;
  border-spacing: 0;
  min-width: 100%;
  width: max-content;
  font-size: 12px;
}

.cell-editor th,
.cell-editor td {
  border-right: 1px solid var(--dl-border-subtle);
  border-bottom: 1px solid var(--dl-border-subtle);
  padding: 0;
  background: #fff;
}

.cell-editor thead th {
  position: sticky;
  top: 0;
  z-index: 2;
  min-width: 150px;
  background: #f7f8fa;
  padding: 6px 8px;
  text-align: left;
  font-weight: 600;
  color: var(--dl-text-secondary);
}

.cell-editor .row-number-head,
.cell-editor .row-number {
  position: sticky;
  left: 0;
  z-index: 1;
  min-width: 66px;
  width: 66px;
  background: #f7f8fa;
  text-align: center;
  color: var(--dl-text-secondary);
}

.cell-editor thead .row-number-head {
  z-index: 3;
}

.cell-editor .row-number {
  padding: 4px;
}

.cell-editor .row-number span {
  display: block;
  margin-bottom: 2px;
}

.cell-editor input {
  width: 100%;
  min-width: 150px;
  height: 34px;
  border: 0;
  outline: 0;
  padding: 6px 8px;
  color: var(--dl-text);
  background: transparent;
  font: inherit;
}

.cell-editor input:focus {
  box-shadow: inset 0 0 0 2px var(--dl-primary);
  background: #f8fbff;
}

.column-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 4px;
}

.column-head :deep(.el-button) {
  margin-left: 0;
  min-height: 20px;
  padding: 0 4px;
}

.pagination {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-top: 12px;
}

.preview-scroll {
  max-height: 460px;
  padding: 18px;
  background: #fff;
}

.three-line-preview {
  border-collapse: collapse;
  border-top: 1.5pt solid #111;
  border-bottom: 1.5pt solid #111;
  border-left: 0;
  border-right: 0;
  min-width: 100%;
  width: max-content;
  color: #111;
}

.three-line-preview th,
.three-line-preview td {
  border: 0;
  white-space: pre-wrap;
  min-width: 90px;
  vertical-align: middle;
}

.three-line-preview thead th {
  border-bottom: 0.75pt solid #111;
}

.preview-note {
  margin-top: 8px;
  line-height: 1.6;
}

.export-card {
  border-color: #cfe3f7;
  background: #f8fbff;
}

.last-export {
  margin-top: 10px;
  color: var(--dl-success);
  word-break: break-all;
}

.export-note {
  margin-top: 8px;
  line-height: 1.7;
}

@media (max-width: 1024px) {
  .tables-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 560px) {
  .config-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
