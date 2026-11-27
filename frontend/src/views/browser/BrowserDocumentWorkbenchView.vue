<template>
  <div class="dl-page browser-document-page">
    <PageHeader title="浏览器文档工作台" description="在本地解析、格式化并校验 DOCX；文件内容不会离开浏览器。">
      <template #actions>
        <el-button :loading="inspecting" :disabled="!selectedFile" @click="inspectSelected">
          <el-icon style="margin-right: 4px"><Refresh /></el-icon>重新解析
        </el-button>
        <el-button type="primary" @click="fileInput?.click()">
          <el-icon style="margin-right: 4px"><Upload /></el-icon>导入 DOCX
        </el-button>
      </template>
    </PageHeader>

    <input ref="fileInput" class="native-file-input" type="file" accept=".docx" multiple @change="onFileChange" />

    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />

    <div class="dl-grid-2 workbench-grid">
      <div class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">
            <span>当前会话文档</span>
            <el-tag size="small" effect="plain">{{ docxFiles.length }} 个</el-tag>
          </div>
          <EmptyState v-if="!docxFiles.length" text="暂无 DOCX 文档" hint="使用原生文件选择器导入，文件仅保存在当前页面内存中。">
            <el-button type="primary" size="small" @click="fileInput?.click()">选择 DOCX</el-button>
          </EmptyState>
          <div v-else class="dl-col file-list">
            <div
              v-for="item in docxFiles"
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
              <div class="meta">{{ formatBytes(item.size) }} · DOCX</div>
            </div>
          </div>
        </div>

        <div v-if="inspection" class="dl-card">
          <div class="dl-card-title">结构概况</div>
          <div class="dl-stat-grid compact-stats">
            <div class="dl-stat"><div class="label">段落</div><div class="value">{{ inspection.paragraphCount }}</div></div>
            <div class="dl-stat"><div class="label">标题</div><div class="value">{{ inspection.headingCount }}</div></div>
            <div class="dl-stat"><div class="label">图片</div><div class="value">{{ inspection.imageCount }}</div></div>
            <div class="dl-stat"><div class="label">表格</div><div class="value">{{ inspection.tableCount }}</div></div>
          </div>
          <div class="dl-kv info-kv">
            <span class="k">正文状态</span><span class="v">{{ inspection.hasBodyText ? "包含正文文本" : "正文无文本" }}</span>
            <span class="k">表格状态</span><span class="v">{{ inspection.hasTables ? `包含 ${inspection.tableCount} 个表格` : "无表格" }}</span>
            <span class="k">表格段落</span><span class="v">{{ inspection.tableParagraphCount }} 段（格式处理时保护）</span>
            <span class="k">页眉</span><span class="v">{{ inspection.headers.length }} 个引用/文件</span>
            <span class="k">页脚</span><span class="v">{{ inspection.footers.length }} 个引用/文件</span>
          </div>
        </div>

        <div v-if="inspection?.page" class="dl-card">
          <div class="dl-card-title">页面信息</div>
          <div v-for="section in inspection.sections" :key="section.index" class="page-section">
            <div class="section-title">
              <span>第 {{ section.index }} 节</span>
              <el-tag size="small" effect="plain">{{ section.size || "尺寸未知" }}</el-tag>
              <el-tag size="small" effect="plain">{{ orientationLabel(section.orientation) }}</el-tag>
            </div>
            <div class="dl-kv">
              <span class="k">纸张尺寸</span><span class="v">{{ dimensionLabel(section.widthMm, section.heightMm) }}</span>
              <span class="k">上 / 下</span><span class="v">{{ formatMm(section.margins.topMm) }} / {{ formatMm(section.margins.bottomMm) }}</span>
              <span class="k">左 / 右</span><span class="v">{{ formatMm(section.margins.leftMm) }} / {{ formatMm(section.margins.rightMm) }}</span>
              <span class="k">页眉 / 页脚</span><span class="v">{{ formatMm(section.margins.headerMm) }} / {{ formatMm(section.margins.footerMm) }}</span>
            </div>
          </div>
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
          <EmptyState v-else text="暂无本地任务" hint="解析和格式化任务会在浏览器内立即执行。" />
        </div>
      </div>

      <div class="dl-col">
        <div class="dl-card main-work-card">
          <el-tabs v-model="activeTab">
            <el-tab-pane label="文档结构" name="structure">
              <EmptyState v-if="!inspection" text="请选择并解析一个 DOCX 文档" hint="将展示真实段落文本、标题级别、页面参数与复杂对象提示。" />
              <template v-else>
                <div v-if="inspection.warnings.length" class="dl-col warning-list">
                  <el-alert v-for="warning in inspection.warnings" :key="warning" :title="warning" type="warning" :closable="false" show-icon />
                </div>
                <div class="paragraph-toolbar">
                  <el-input v-model="paragraphQuery" clearable placeholder="搜索段落文本或编号" size="small">
                    <template #prefix><el-icon><Search /></el-icon></template>
                  </el-input>
                  <span class="dl-muted">{{ filteredParagraphs.length }} 段</span>
                </div>
                <div v-if="!filteredParagraphs.length" class="dl-empty">没有匹配的段落</div>
                <div v-else class="paragraph-list">
                  <div v-for="paragraph in pagedParagraphs" :key="paragraph.index" class="paragraph-row">
                    <div class="paragraph-meta">
                      <span class="paragraph-index">P{{ paragraph.index }}</span>
                      <el-tag v-if="paragraph.headingLevel" size="small" type="primary" effect="plain">H{{ paragraph.headingLevel }}</el-tag>
                      <el-tag v-else size="small" effect="plain">正文</el-tag>
                      <el-tag v-if="paragraph.inTable" size="small" effect="plain">表格内</el-tag>
                      <el-tag v-if="paragraph.hasPageBreak" size="small" effect="plain">分页符</el-tag>
                      <el-tag v-if="paragraph.complexObjects.length" size="small" type="warning" effect="plain">复杂对象</el-tag>
                    </div>
                    <div class="paragraph-text" :class="{ empty: !paragraph.text }">{{ paragraph.text || "（空段落）" }}</div>
                    <div v-if="paragraph.complexObjects.length" class="dl-muted complex-note">
                      包含：{{ paragraph.complexObjects.map(complexLabel).join("、") }}
                    </div>
                  </div>
                </div>
                <div v-if="pageCount > 1" class="pagination">
                  <el-button size="small" :disabled="paragraphPage <= 1" @click="paragraphPage -= 1">上一页</el-button>
                  <span class="dl-muted">{{ paragraphPage }} / {{ pageCount }}</span>
                  <el-button size="small" :disabled="paragraphPage >= pageCount" @click="paragraphPage += 1">下一页</el-button>
                </div>
              </template>
            </el-tab-pane>

            <el-tab-pane label="格式处理" name="format">
              <EmptyState v-if="!selectedFile" text="请先选择 DOCX 文档" />
              <template v-else>
                <div class="privacy-note">
                  <el-icon><Lock /></el-icon>
                  <span>直接修改原 ZIP 包中的 word/document.xml，不重建文档，不上传文件。</span>
                </div>

                <div class="form-grid">
                  <label class="field">
                    <span class="dl-label">应用范围</span>
                    <el-select v-model="scope" size="small">
                      <el-option label="全部正文段落" value="all" />
                      <el-option label="仅正文" value="body" />
                      <el-option label="仅标题" value="headings" />
                    </el-select>
                  </label>
                  <label class="field">
                    <span class="dl-label">中文字体</span>
                    <el-select v-model="eastAsiaFont" size="small" clearable filterable allow-create placeholder="不修改">
                      <el-option v-for="font in fonts" :key="font" :label="font" :value="font" />
                    </el-select>
                  </label>
                  <label class="field">
                    <span class="dl-label">西文字体</span>
                    <el-select v-model="latinFont" size="small" clearable filterable allow-create placeholder="不修改">
                      <el-option v-for="font in latinFonts" :key="font" :label="font" :value="font" />
                    </el-select>
                  </label>
                  <label class="field">
                    <span class="dl-label">字号（pt）</span>
                    <el-input-number v-model="fontSizePt" size="small" :min="5" :max="72" :step="0.5" controls-position="right" placeholder="不修改" />
                  </label>
                  <label class="field">
                    <span class="dl-label">加粗</span>
                    <el-select v-model="boldMode" size="small">
                      <el-option label="不修改" value="inherit" />
                      <el-option label="加粗" value="on" />
                      <el-option label="不加粗" value="off" />
                    </el-select>
                  </label>
                  <label class="field">
                    <span class="dl-label">对齐方式</span>
                    <el-select v-model="alignment" size="small" clearable placeholder="不修改">
                      <el-option label="左对齐" value="left" />
                      <el-option label="居中" value="center" />
                      <el-option label="右对齐" value="right" />
                      <el-option label="两端对齐" value="justify" />
                    </el-select>
                  </label>
                  <label class="field">
                    <span class="dl-label">行距倍数</span>
                    <el-input-number v-model="lineSpacing" size="small" :min="0.5" :max="5" :step="0.25" controls-position="right" placeholder="不修改" />
                  </label>
                  <label class="field">
                    <span class="dl-label">段前间距（pt）</span>
                    <el-input-number v-model="beforeSpacingPt" size="small" :min="0" :max="200" :step="0.5" controls-position="right" placeholder="不修改" />
                  </label>
                  <label class="field">
                    <span class="dl-label">段后间距（pt）</span>
                    <el-input-number v-model="afterSpacingPt" size="small" :min="0" :max="200" :step="0.5" controls-position="right" placeholder="不修改" />
                  </label>
                  <label class="field">
                    <span class="dl-label">首行缩进（字符）</span>
                    <el-input-number v-model="firstLineIndentChars" size="small" :min="0" :max="10" :step="0.5" controls-position="right" placeholder="不修改" />
                  </label>
                </div>

                <div class="subsection-title">页边距（留空则不修改）</div>
                <div class="form-grid margin-grid">
                  <label class="field"><span class="dl-label">上边距（mm）</span><el-input-number v-model="marginTop" size="small" :min="0" :max="100" controls-position="right" placeholder="不修改" /></label>
                  <label class="field"><span class="dl-label">下边距（mm）</span><el-input-number v-model="marginBottom" size="small" :min="0" :max="100" controls-position="right" placeholder="不修改" /></label>
                  <label class="field"><span class="dl-label">左边距（mm）</span><el-input-number v-model="marginLeft" size="small" :min="0" :max="100" controls-position="right" placeholder="不修改" /></label>
                  <label class="field"><span class="dl-label">右边距（mm）</span><el-input-number v-model="marginRight" size="small" :min="0" :max="100" controls-position="right" placeholder="不修改" /></label>
                </div>

                <div class="dl-toolbar format-actions">
                  <el-button type="primary" :loading="formatting" :disabled="!inspection" @click="runFormatting">
                    <el-icon style="margin-right: 4px"><MagicStick /></el-icon>执行本地格式处理
                  </el-button>
                  <el-button type="success" :disabled="!outputBlob" @click="downloadOutput">
                    <el-icon style="margin-right: 4px"><Download /></el-icon>下载新 DOCX
                  </el-button>
                  <span class="dl-muted">原文件不会被覆盖</span>
                </div>

                <div v-if="report" class="dl-card result-card">
                  <div class="dl-card-title">真实处理报告</div>
                  <div class="dl-kv report-kv">
                    <span class="k">修改段落</span><span class="v">{{ report.modifiedCount }} 段</span>
                    <span class="k">修改节</span><span class="v">{{ report.pageSectionsModified }} 节</span>
                    <span class="k">跳过复杂段</span><span class="v">{{ report.skipped.length }} 段</span>
                    <span class="k">文本保持</span><span class="v" :class="report.verification.textPreserved ? 'success-text' : 'danger-text'">{{ report.verification.textPreserved ? "完全一致" : "不一致" }}</span>
                    <span class="k">图片数量</span><span class="v">{{ report.verification.imagesBefore }} → {{ report.verification.imagesAfter }}</span>
                    <span class="k">表格数量</span><span class="v">{{ report.verification.tablesBefore }} → {{ report.verification.tablesAfter }}</span>
                    <span class="k">其他 ZIP 条目</span><span class="v" :class="report.verification.packageEntriesPreserved ? 'success-text' : 'danger-text'">{{ report.verification.packageEntriesPreserved ? "逐字节保持" : "发生变化" }}</span>
                    <span class="k">总校验</span><span class="v" :class="report.verification.passed ? 'success-text' : 'danger-text'">{{ report.verification.passed ? "通过" : "未通过" }}</span>
                  </div>
                  <div v-if="report.warnings.length" class="report-warnings">
                    <el-alert v-for="warning in report.warnings" :key="warning" :title="warning" type="warning" :closable="false" show-icon />
                  </div>
                  <div v-if="report.skipped.length" class="skipped-block">
                    <div class="subsection-title">已跳过并原样保留的段落</div>
                    <div v-for="skip in report.skipped" :key="`${skip.paragraphIndex}-${skip.reason}`" class="skipped-item">
                      <div><strong>P{{ skip.paragraphIndex }}</strong> · {{ skip.reason }}</div>
                      <div class="dl-muted skipped-text">{{ skip.textPreview || "（空段落）" }}</div>
                    </div>
                  </div>
                </div>
              </template>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";
import { useWorkbenchStore } from "@/stores/workbench";
import type { SessionFile, SessionTask } from "@/stores/workbench";
import { formatDocx, inspectDocx } from "@/runtime/document";
import type { DocxAlignment, DocxFormatRules, DocxFormatReport, DocxInspection, DocxPageMargins } from "@/runtime/document";
import { downloadBlob, safeFileName } from "@/utils/download";

const store = useWorkbenchStore();
const docxFiles = computed(() => store.documentFiles);
const selectedId = ref("");
const selectedFile = computed(() => selectedId.value ? store.fileById(selectedId.value) : undefined);
const fileInput = ref<HTMLInputElement | null>(null);
const activeTab = ref("structure");
const inspection = ref<DocxInspection | null>(null);
const inspecting = ref(false);
const formatting = ref(false);
const error = ref("");
const activeTask = ref<SessionTask | null>(null);
const outputBlob = ref<Blob | null>(null);
const outputName = ref("");
const report = ref<DocxFormatReport | null>(null);

const fonts = ["宋体", "黑体", "楷体", "仿宋", "微软雅黑", "思源宋体"];
const latinFonts = ["Times New Roman", "Arial", "Calibri", "Cambria"];
const scope = ref<DocxFormatRules["scope"]>("body");
const eastAsiaFont = ref("");
const latinFont = ref("");
const fontSizePt = ref<number | null>(null);
const boldMode = ref<"inherit" | "on" | "off">("inherit");
const alignment = ref<DocxAlignment | "">("");
const lineSpacing = ref<number | null>(null);
const beforeSpacingPt = ref<number | null>(null);
const afterSpacingPt = ref<number | null>(null);
const firstLineIndentChars = ref<number | null>(null);
const marginTop = ref<number | null>(null);
const marginBottom = ref<number | null>(null);
const marginLeft = ref<number | null>(null);
const marginRight = ref<number | null>(null);

const paragraphQuery = ref("");
const paragraphPage = ref(1);
const paragraphPageSize = 50;
const filteredParagraphs = computed(() => {
  const query = paragraphQuery.value.trim().toLowerCase();
  if (!query) return inspection.value?.paragraphs || [];
  return (inspection.value?.paragraphs || []).filter((paragraph) =>
    paragraph.text.toLowerCase().includes(query) || String(paragraph.index).includes(query),
  );
});
const pageCount = computed(() => Math.max(1, Math.ceil(filteredParagraphs.value.length / paragraphPageSize)));
const pagedParagraphs = computed(() => filteredParagraphs.value.slice(
  (paragraphPage.value - 1) * paragraphPageSize,
  paragraphPage.value * paragraphPageSize,
));
watch([paragraphQuery, () => inspection.value?.paragraphCount], () => { paragraphPage.value = 1; });
watch(pageCount, (count) => {
  if (paragraphPage.value > count) paragraphPage.value = count;
});

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatMm(value: number | null): string {
  return value === null ? "未知" : `${value} mm`;
}

function dimensionLabel(width: number | null, height: number | null): string {
  return width === null || height === null ? "未知" : `${width} × ${height} mm`;
}

function orientationLabel(value: "portrait" | "landscape" | null): string {
  return value === "landscape" ? "横向" : value === "portrait" ? "纵向" : "方向未知";
}

function complexLabel(value: string): string {
  const labels: Record<string, string> = {
    object: "嵌入对象", pict: "旧式图形", oMath: "数学公式", fldSimple: "复杂域",
    instrText: "域指令", fldChar: "域标记", altChunk: "外部内容", AlternateContent: "备用内容",
    sdt: "内容控件", txbxContent: "文本框",
  };
  return labels[value] || value;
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
  const incoming = Array.from(input.files || []).filter((file) => /\.docx$/i.test(file.name));
  input.value = "";
  if (!incoming.length) {
    error.value = "请选择 .docx 文件。";
    return;
  }
  error.value = "";
  try {
    const added = await store.importFiles(incoming);
    if (added[0]) await selectFile(added[0]);
    ElMessage.success(`已在本地导入 ${added.length} 个 DOCX 文件`);
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "文件导入失败。";
    ElMessage.error(error.value);
  }
}

async function selectFile(item: SessionFile): Promise<void> {
  if (inspecting.value || formatting.value) return;
  selectedId.value = item.id;
  inspection.value = null;
  outputBlob.value = null;
  outputName.value = "";
  report.value = null;
  error.value = "";
  activeTab.value = "structure";
  await inspectSelected();
}

async function inspectSelected(): Promise<void> {
  const file = selectedFile.value;
  if (!file || inspecting.value) return;
  inspecting.value = true;
  error.value = "";
  const task = store.startTask("解析 DOCX 结构", "DOCX_INSPECT");
  activeTask.value = task;
  store.updateTask(task, 15, "读取本地 DOCX 包");
  try {
    const result = await inspectDocx(file.file);
    store.updateTask(task, 90, "提取段落、页面与对象信息");
    inspection.value = result;
    store.updateTask(task, 100, "解析完成");
    store.finishTask(task, "SUCCEEDED", `已解析 ${result.paragraphCount} 个段落`);
    ElMessage.success("文档结构解析完成");
  } catch (cause) {
    const message = cause instanceof Error ? cause.message : "DOCX 解析失败。";
    inspection.value = null;
    error.value = message;
    store.finishTask(task, "FAILED", message);
    ElMessage.error(message);
  } finally {
    inspecting.value = false;
  }
}

function buildRules(): DocxFormatRules {
  const rules: DocxFormatRules = { scope: scope.value };
  if (eastAsiaFont.value.trim()) rules.eastAsiaFont = eastAsiaFont.value.trim();
  if (latinFont.value.trim()) rules.latinFont = latinFont.value.trim();
  if (fontSizePt.value !== null) rules.fontSizePt = fontSizePt.value;
  if (boldMode.value !== "inherit") rules.bold = boldMode.value === "on";
  if (alignment.value) rules.alignment = alignment.value;
  if (lineSpacing.value !== null) rules.lineSpacing = lineSpacing.value;
  if (beforeSpacingPt.value !== null) rules.beforeSpacingPt = beforeSpacingPt.value;
  if (afterSpacingPt.value !== null) rules.afterSpacingPt = afterSpacingPt.value;
  if (firstLineIndentChars.value !== null) rules.firstLineIndentChars = firstLineIndentChars.value;
  const margins: DocxPageMargins = {};
  if (marginTop.value !== null) margins.topMm = marginTop.value;
  if (marginRight.value !== null) margins.rightMm = marginRight.value;
  if (marginBottom.value !== null) margins.bottomMm = marginBottom.value;
  if (marginLeft.value !== null) margins.leftMm = marginLeft.value;
  if (Object.keys(margins).length) rules.pageMargins = margins;
  return rules;
}

async function runFormatting(): Promise<void> {
  const file = selectedFile.value;
  if (!file || formatting.value) return;
  formatting.value = true;
  error.value = "";
  outputBlob.value = null;
  outputName.value = "";
  report.value = null;
  const task = store.startTask("格式化 DOCX", "DOCX_FORMAT");
  activeTask.value = task;
  store.updateTask(task, 20, "在原 DOCX 包中应用格式规则");
  try {
    const result = await formatDocx(file.file, buildRules());
    report.value = result.report;
    store.updateTask(task, 90, "校验文本、图片、表格与其他 ZIP 条目");
    if (result.report.verification.passed) {
      outputBlob.value = result.blob;
      outputName.value = result.fileName;
      store.updateTask(task, 100, "格式处理与校验完成");
      store.finishTask(task, "SUCCEEDED", `修改 ${result.report.modifiedCount} 段，跳过 ${result.report.skipped.length} 段`);
      ElMessage.success("DOCX 格式处理完成，校验通过");
    } else {
      store.finishTask(task, "FAILED", "输出校验未通过，已禁止下载");
      error.value = "输出校验未通过，未开放下载。请查看处理报告并缩小格式范围。";
      ElMessage.error(error.value);
    }
  } catch (cause) {
    const message = cause instanceof Error ? cause.message : "DOCX 格式处理失败。";
    error.value = message;
    store.finishTask(task, "FAILED", message);
    ElMessage.error(message);
  } finally {
    formatting.value = false;
  }
}

function downloadOutput(): void {
  if (!outputBlob.value) return;
  downloadBlob(outputBlob.value, safeFileName(outputName.value || "document-formatted.docx"));
}

onMounted(() => {
  const first = docxFiles.value[0];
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

.workbench-grid {
  grid-template-columns: minmax(280px, 360px) minmax(0, 1fr);
}

.file-list {
  max-height: 42vh;
  overflow: auto;
  gap: 8px;
}

.compact-stats {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.compact-stats .dl-stat {
  padding: 10px;
}

.compact-stats .value {
  font-size: 20px;
}

.info-kv {
  margin-top: 14px;
}

.page-section + .page-section {
  border-top: 1px solid var(--dl-border-subtle);
  margin-top: 12px;
  padding-top: 12px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
  font-size: 13px;
  font-weight: 600;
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

.main-work-card {
  min-height: 520px;
}

.warning-list {
  gap: 8px;
  margin-bottom: 12px;
}

.paragraph-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.paragraph-toolbar .el-input {
  max-width: 420px;
}

.paragraph-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 58vh;
  overflow: auto;
  padding-right: 4px;
}

.paragraph-row {
  border: 1px solid var(--dl-border-subtle);
  border-radius: var(--dl-radius-sm);
  padding: 10px 12px;
  background: #fff;
}

.paragraph-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.paragraph-index {
  font-family: var(--dl-font-mono);
  font-size: 11px;
  color: var(--dl-text-secondary);
}

.paragraph-text {
  margin-top: 7px;
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}

.paragraph-text.empty {
  color: var(--dl-text-tertiary);
  font-style: italic;
}

.complex-note {
  margin-top: 6px;
}

.pagination {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-top: 12px;
}

.privacy-note {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  border: 1px solid #cfe3f7;
  border-radius: var(--dl-radius-sm);
  background: #f2f8fe;
  color: #285b89;
  padding: 10px 12px;
  margin-bottom: 14px;
  font-size: 12px;
  line-height: 1.6;
}

.privacy-note .el-icon {
  flex: none;
  margin-top: 2px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px 12px;
}

.field {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.field .dl-label {
  margin: 0 0 4px;
}

.field :deep(.el-select),
.field :deep(.el-input-number) {
  width: 100%;
}

.margin-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.subsection-title {
  margin: 16px 0 8px;
  font-size: 13px;
  font-weight: 600;
  color: var(--dl-dark);
}

.format-actions {
  margin-top: 16px;
}

.result-card {
  margin-top: 16px;
  padding: 14px;
  box-shadow: none;
}

.report-kv {
  grid-template-columns: 110px minmax(0, 1fr);
}

.success-text {
  color: var(--dl-success);
  font-weight: 600;
}

.danger-text {
  color: var(--dl-danger);
  font-weight: 600;
}

.report-warnings,
.skipped-block {
  margin-top: 12px;
}

.report-warnings {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.skipped-item {
  border: 1px solid var(--dl-border-subtle);
  border-radius: var(--dl-radius-sm);
  padding: 8px 10px;
  font-size: 12px;
}

.skipped-item + .skipped-item {
  margin-top: 6px;
}

.skipped-text {
  margin-top: 4px;
  white-space: pre-wrap;
  word-break: break-word;
}

@media (max-width: 1024px) {
  .workbench-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 720px) {
  .form-grid,
  .margin-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .compact-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
