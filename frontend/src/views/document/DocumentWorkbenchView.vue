<template>
  <div class="dl-page">
    <PageHeader title="文档工作台" description="结构识别 → 模板规则 → 格式差异 → 真实修改 DOCX → 下载与质量检查">
      <template #actions>
        <el-button :disabled="!selectedFile" @click="reanalyze" :loading="analyzing">
          <el-icon style="margin-right: 4px"><Refresh /></el-icon>重新解析
        </el-button>
        <el-button type="primary" :disabled="!selectedFile" @click="activeTab = 'format'">配置格式规则</el-button>
      </template>
    </PageHeader>

    <div class="dl-grid-3">
      <!-- left: files -->
      <div class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">
            DOCX 文档
            <FileUploadButton label="上传" accept=".docx" size="small" @uploaded="onUploaded" />
          </div>
          <EmptyState v-if="!docxFiles.length" text="暂无 DOCX 文档" hint="上传 .docx 文件后自动出现在这里" />
          <div v-else class="dl-col" style="gap: 8px; max-height: 60vh; overflow: auto">
            <div
              v-for="f in docxFiles"
              :key="f.id"
              class="dl-list-item"
              :class="{ active: selectedFile?.id === f.id }"
              @click="selectFile(f)"
            >
              <div class="name">{{ f.original_name }}</div>
              <div class="meta">{{ formatBytes(f.file_size) }} · {{ formatTime(f.created_at) }}</div>
            </div>
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">操作提示</div>
          <div class="dl-muted" style="line-height: 1.8">
            1. 上传格式不统一的论文 DOCX<br />
            2. 系统按「大纲级别 → 内置样式 → 名称 → 编号 → 字体特征」识别结构，并记录置信度<br />
            3. 从模板中心选择学校规范或手动配置规则<br />
            4. 先计算差异，再一键执行；原始文件永远不会被覆盖<br />
            5. 质量检查基于确定性规则，不依赖 AI 模型
          </div>
        </div>
      </div>

      <!-- middle: work area -->
      <div class="dl-col">
        <div class="dl-card" style="padding-bottom: 8px">
          <el-tabs v-model="activeTab">
            <el-tab-pane label="结构识别" name="structure">
              <StructureViewer
                v-if="structure"
                :structure="structure"
                :file-id="selectedFile!.id"
                :selected="selectedElement"
                @select="selectedElement = $event"
                @corrected="structure = $event"
              />
              <EmptyState v-else text="请先在左侧选择并解析一个 DOCX 文档" hint="解析后展示文档结构、页面参数与置信度" />
            </el-tab-pane>

            <el-tab-pane label="格式规范化" name="format">
              <div v-if="!selectedFile" class="dl-empty">请先选择文档</div>
              <div v-else-if="!structure" class="dl-empty">请先在「结构识别」中解析文档，格式差异计算依赖结构识别结果</div>
              <div v-else class="dl-col">
                <div class="dl-card" style="padding: 14px">
                  <div class="dl-card-title" style="margin-bottom: 10px">规则来源</div>
                  <div class="dl-toolbar">
                    <el-select v-model="templateId" placeholder="选择模板（内置示例或我的模板）" clearable filterable style="flex: 1; min-width: 220px" @change="loadTemplateRules">
                      <el-option v-for="t in templates" :key="t.id" :label="t.name + (t.is_builtin ? '（平台示例）' : '')" :value="t.id" />
                    </el-select>
                    <el-select v-model="scope" style="width: 150px">
                      <el-option label="全部范围" value="all" />
                      <el-option label="仅标题" value="headings" />
                      <el-option label="仅正文" value="body" />
                      <el-option label="仅图表题注" value="captions" />
                      <el-option label="仅表格" value="tables" />
                      <el-option label="仅参考文献" value="references" />
                      <el-option label="仅论文标题" value="title" />
                    </el-select>
                  </div>
                  <div class="dl-muted" style="margin-top: 8px">
                    内置模板为平台示例规范，不代表任何学校的官方格式；请以学校最新要求为准。
                  </div>
                </div>

                <StyleRuleEditor v-model="ruleset" />

                <div class="dl-toolbar">
                  <el-button type="primary" :loading="diffLoading" @click="computeDiffNow">
                    <el-icon style="margin-right: 4px"><DataLine /></el-icon>计算格式差异
                  </el-button>
                  <el-button type="success" :loading="applying" :disabled="!structure" @click="applyFormat">
                    <el-icon style="margin-right: 4px"><MagicStick /></el-icon>一键执行格式处理
                  </el-button>
                  <span v-if="diffResult" class="dl-muted">共 {{ diffResult.diff_count }} 处差异（高 {{ diffResult.high_count }}）</span>
                </div>

                <div v-if="diffResult" class="dl-card" style="padding: 12px">
                  <div class="dl-card-title" style="margin-bottom: 8px">格式差异明细</div>
                  <el-table :data="diffResult.diffs" size="small" max-height="360" stripe>
                    <el-table-column prop="element_id" label="元素" width="76" />
                    <el-table-column prop="element_type" label="类型" width="86" />
                    <el-table-column prop="property_label" label="属性" width="110" />
                    <el-table-column label="当前 → 目标" width="180">
                      <template #default="{ row }">
                        <span class="dl-mono">{{ row.current_value }} → {{ row.target_value }}</span>
                      </template>
                    </el-table-column>
                    <el-table-column prop="suggested_action" label="建议动作" min-width="160" show-overflow-tooltip />
                    <el-table-column label="级别" width="72">
                      <template #default="{ row }">
                        <el-tag size="small" :type="row.severity === 'high' ? 'danger' : row.severity === 'medium' ? 'warning' : 'info'">
                          {{ row.severity }}
                        </el-tag>
                      </template>
                    </el-table-column>
                  </el-table>
                </div>

                <div v-if="applyResult?.report" class="dl-card" style="padding: 12px">
                  <div class="dl-card-title" style="margin-bottom: 8px">处理结果验证</div>
                  <div class="dl-kv">
                    <span class="k">修改段落</span><span class="v">{{ applyResult.report.modified }} 处</span>
                    <span class="k">跳过段落</span><span class="v">{{ applyResult.report.skipped?.length || 0 }} 处（复杂对象保护）</span>
                    <span class="k">剩余差异</span><span class="v">{{ applyResult.report.remaining_diff_count ?? "-" }} 处</span>
                    <span class="k">文本保持</span>
                    <span class="v">{{ applyResult.report.verification?.text_preserved ? "✓ 完全一致" : "✗ 不一致" }}</span>
                    <span class="k">图片保持</span>
                    <span class="v">
                      {{ applyResult.report.verification?.images_before }} → {{ applyResult.report.verification?.images_after }}
                    </span>
                    <span class="k">表格保持</span>
                    <span class="v">
                      {{ applyResult.report.verification?.tables_before }} → {{ applyResult.report.verification?.tables_after }}
                    </span>
                    <span class="k">媒体保持</span>
                    <span class="v">{{ applyResult.report.verification?.media_preserved ? "✓" : "✗" }}</span>
                  </div>
                  <div style="margin-top: 10px">
                    <el-button type="primary" size="small" @click="downloadFile(applyResult.output_file_id, applyResult.output_name)">
                      <el-icon style="margin-right: 4px"><Download /></el-icon>下载处理后的 DOCX
                    </el-button>
                  </div>
                </div>
              </div>
            </el-tab-pane>

            <el-tab-pane label="质量检查" name="audit">
              <div v-if="!selectedFile" class="dl-empty">请先选择文档</div>
              <div v-else class="dl-col">
                <div class="dl-toolbar">
                  <el-button type="primary" :loading="auditRunning" @click="runAudit">
                    <el-icon style="margin-right: 4px"><Search /></el-icon>执行自动检查
                  </el-button>
                  <el-button :disabled="!currentReport" @click="exportReport">
                    <el-icon style="margin-right: 4px"><Download /></el-icon>导出检查报告
                  </el-button>
                  <el-select v-model="issueSeverity" placeholder="严重程度" clearable size="default" style="width: 130px" @change="loadIssues">
                    <el-option label="高" value="high" />
                    <el-option label="中" value="medium" />
                    <el-option label="低" value="low" />
                  </el-select>
                  <el-select v-model="issueStatus" placeholder="修复状态" clearable size="default" style="width: 130px" @change="loadIssues">
                    <el-option label="待处理" value="pending" />
                    <el-option label="已修复" value="fixed" />
                    <el-option label="已忽略" value="ignored" />
                  </el-select>
                </div>

                <div v-if="currentReport" class="audit-stats">
                  <div class="audit-stat"><span>{{ currentReport.issue_count }}</span>总问题</div>
                  <div class="audit-stat high"><span>{{ currentReport.high_count }}</span>高</div>
                  <div class="audit-stat medium"><span>{{ currentReport.medium_count }}</span>中</div>
                  <div class="audit-stat low"><span>{{ currentReport.low_count }}</span>低</div>
                  <div class="audit-stat fixed"><span>{{ currentReport.fixed_count }}</span>已修复</div>
                  <div class="audit-stat"><span>{{ currentReport.ignored_count }}</span>已忽略</div>
                </div>

                <el-alert
                  v-if="!currentReport"
                  title="尚未对该文档执行质量检查。检查内容包括：标点使用、标题编号、图表编号与引用、格式一致性（确定性规则，无需 AI）。"
                  type="info"
                  :closable="false"
                  show-icon
                />

                <div v-else-if="!issues.length" class="dl-empty">当前筛选条件下没有问题</div>

                <div v-else class="issue-list">
                  <div v-for="issue in issues" :key="issue.issue_id" class="issue-card">
                    <div class="issue-head">
                      <el-tag size="small" :type="issue.severity === 'high' ? 'danger' : issue.severity === 'medium' ? 'warning' : 'info'">
                        {{ severityLabel(issue.severity) }}
                      </el-tag>
                      <span class="issue-type">{{ typeLabel(issue.issue_type) }}</span>
                      <span class="dl-muted">段落 {{ issue.paragraph_index }}</span>
                      <el-tag v-if="issue.fix_status === 'fixed'" size="small" type="success">已修复</el-tag>
                      <el-tag v-else-if="issue.fix_status === 'ignored'" size="small" type="info">已忽略</el-tag>
                      <el-button size="small" text @click="locateIssue(issue)">定位</el-button>
                    </div>
                    <div class="issue-desc">{{ issue.problem_description }}</div>
                    <div class="issue-text">{{ issue.original_text }}</div>
                    <div class="issue-foot">
                      <span class="dl-muted">建议：{{ issue.suggestion }}</span>
                      <span class="dl-tag-row">
                        <el-button
                          v-if="issue.fix_status === 'pending'"
                          size="small"
                          type="primary"
                          :disabled="!issue.can_auto_fix"
                          :loading="fixingId === issue.issue_id"
                          @click="fixIssue(issue)"
                        >
                          确认修复
                        </el-button>
                        <el-button
                          v-if="issue.fix_status === 'pending'"
                          size="small"
                          text
                          @click="ignoreIssue(issue)"
                        >
                          忽略
                        </el-button>
                        <el-button
                          v-if="issue.fix_status === 'fixed' && issue.fixed_file_id"
                          size="small"
                          text
                          type="primary"
                          @click="downloadFile(issue.fixed_file_id, '修复稿.docx')"
                        >
                          下载修复稿
                        </el-button>
                      </span>
                    </div>
                    <div v-if="!issue.can_auto_fix" class="dl-muted" style="margin-top: 4px">
                      该问题需要人工处理，暂不支持自动修复
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>

      <!-- right: info panel -->
      <div class="dl-col dl-col-right">
        <div class="dl-card">
          <div class="dl-card-title">当前任务</div>
          <JobProgress v-if="currentJob" :job="currentJob" :type-label="currentJobLabel" />
          <EmptyState v-else text="暂无进行中的任务" />
        </div>

        <div v-if="structure" class="dl-card">
          <div class="dl-card-title">解析概况</div>
          <div class="dl-kv">
            <span class="k">文档</span><span class="v">{{ selectedFile?.original_name }}</span>
            <span class="k">段落</span><span class="v">{{ structure.stats.paragraphs }}</span>
            <span class="k">标题</span><span class="v">{{ structure.stats.headings }}</span>
            <span class="k">图片</span><span class="v">{{ structure.stats.images }}</span>
            <span class="k">表格</span><span class="v">{{ structure.stats.tables }}</span>
            <span class="k">纸张</span><span class="v">{{ structure.page.size }} / {{ structure.page.orientation === 'landscape' ? '横向' : '纵向' }}</span>
            <span class="k">低置信标题</span>
            <span class="v">{{ lowConfidenceCount }} 个</span>
          </div>
          <el-divider style="margin: 10px 0" />
          <div class="dl-muted" style="line-height: 1.7">
            置信度说明：高 = 依据大纲级别或内置样式；中 = 依据样式名称或编号模式；低 = 仅依据字体特征推测，建议人工确认。
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">版本记录</div>
          <EmptyState v-if="!versions.length" text="暂无处理版本" hint="执行格式处理后生成新版本" />
          <div v-else class="dl-col" style="gap: 8px">
            <div v-for="v in versions" :key="v.id" class="version-row">
              <div>
                <div style="font-size: 13px; font-weight: 600">v{{ v.version_number }}</div>
                <div class="dl-muted">{{ formatTime(v.created_at) }}</div>
              </div>
              <el-button size="small" text type="primary" @click="downloadFile(v.output_file.id, v.output_file.original_name)">
                下载
              </el-button>
            </div>
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">检查历史（当前文档）</div>
          <EmptyState v-if="!fileReports.length" text="暂无检查记录" />
          <div v-else class="dl-col" style="gap: 8px">
            <div
              v-for="r in fileReports"
              :key="r.id"
              class="dl-list-item"
              :class="{ active: currentReport?.id === r.id }"
              @click="selectReport(r)"
            >
              <div class="name">{{ formatTime(r.created_at) }}</div>
              <div class="meta">问题 {{ r.issue_count }} · 已修复 {{ r.fixed_count }}</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import { ElMessage } from "element-plus";
import { auditApi, documentApi, fileApi, templateApi } from "@/api";
import { downloadFile, formatBytes, formatTime, pollJob } from "@/api/http";
import type { AuditIssue, AuditReportInfo, FileItem, JobInfo, RuleSetConfig, StructureElement, StructureResult, TemplateInfo } from "@/types";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";
import FileUploadButton from "@/components/common/FileUploadButton.vue";
import JobProgress from "@/components/common/JobProgress.vue";
import StructureViewer from "@/components/document/StructureViewer.vue";
import StyleRuleEditor from "@/components/document/StyleRuleEditor.vue";

const route = useRoute();

const docxFiles = ref<FileItem[]>([]);
const selectedFile = ref<FileItem | null>(null);
const structure = ref<StructureResult | null>(null);
const selectedElement = ref<StructureElement | null>(null);
const analyzing = ref(false);
const activeTab = ref((route.query.tab as string) === "audit" ? "audit" : "structure");

const templates = ref<TemplateInfo[]>([]);
const templateId = ref("");
const ruleset = ref<RuleSetConfig>({ styles: {} });
const scope = ref("all");
const diffResult = ref<any>(null);
const diffLoading = ref(false);
const applying = ref(false);
const applyResult = ref<any>(null);
const versions = ref<any[]>([]);

const currentJob = ref<JobInfo | null>(null);
const currentJobLabel = ref("");
const auditRunning = ref(false);
const fileReports = ref<AuditReportInfo[]>([]);
const currentReport = ref<AuditReportInfo | null>(null);
const issues = ref<AuditIssue[]>([]);
const issueSeverity = ref("");
const issueStatus = ref("");
const fixingId = ref("");

const lowConfidenceCount = computed(
  () => structure.value?.elements.filter((e) => e.element_type.startsWith("heading") && e.recognition_confidence === "low").length || 0,
);

const ISSUE_LABELS: Record<string, string> = {
  extra_spaces: "多余空格",
  punctuation_mix: "中英标点混用",
  consecutive_punctuation: "连续标点",
  english_period: "英文句点",
  heading_level_skip: "标题层级跳跃",
  heading_sequence: "标题编号不连续",
  caption_number_gap: "图表编号缺失",
  missing_citation: "图表未被引用",
  dangling_reference: "引用了不存在的图表",
  missing_caption: "图片缺少题注",
  format_inconsistent: "格式不一致",
  low_confidence_heading: "标题识别置信度低",
  no_headings: "未识别到标题",
};

const typeLabel = (t: string) => ISSUE_LABELS[t] || t;
const severityLabel = (s: string) => ({ high: "高", medium: "中", low: "低" } as Record<string, string>)[s] || s;

async function loadFiles() {
  const all = await fileApi.list();
  docxFiles.value = all.filter((f) => f.original_name.toLowerCase().endsWith(".docx"));
  const initialId = typeof route.query.file_id === "string" ? route.query.file_id : "";
  const target = docxFiles.value.find((f) => f.id === initialId) || docxFiles.value[0];
  if (target && !selectedFile.value) await selectFile(target);
  else if (selectedFile.value) {
    const still = docxFiles.value.find((f) => f.id === selectedFile.value?.id);
    if (!still) {
      selectedFile.value = null;
      structure.value = null;
    }
  }
}

async function onUploaded(f: FileItem) {
  await loadFiles();
  const found = docxFiles.value.find((x) => x.id === f.id);
  if (found) await selectFile(found);
}

async function selectFile(f: FileItem) {
  selectedFile.value = f;
  structure.value = null;
  selectedElement.value = null;
  diffResult.value = null;
  applyResult.value = null;
  versions.value = [];
  currentReport.value = null;
  issues.value = [];
  await analyze();
  await Promise.all([loadVersions(), loadAudits()]);
}

async function analyze() {
  if (!selectedFile.value) return;
  analyzing.value = true;
  try {
    const data = await documentApi.analyze(selectedFile.value.id);
    structure.value = data.structure;
    ElMessage.success("文档解析完成");
  } catch {
    structure.value = null;
  } finally {
    analyzing.value = false;
  }
}

async function reanalyze() {
  if (!selectedFile.value) return;
  await Promise.all([analyze(), loadVersions(), loadAudits()]);
}

async function loadTemplates() {
  templates.value = await templateApi.list();
}

async function loadTemplateRules() {
  if (!templateId.value) {
    ruleset.value = { styles: {} };
    return;
  }
  const detail = await templateApi.get(templateId.value);
  ruleset.value = JSON.parse(JSON.stringify(detail.rule_config || { styles: {} }));
  ElMessage.success("模板规则已载入，可继续调整");
}

function bodyForRules() {
  return {
    ruleset: ruleset.value,
    template_id: templateId.value || undefined,
    scope: scope.value,
  };
}

async function computeDiffNow() {
  if (!selectedFile.value) return;
  diffLoading.value = true;
  try {
    diffResult.value = await documentApi.diff(selectedFile.value.id, bodyForRules());
    ElMessage.success(`差异计算完成：${diffResult.value.diff_count} 处`);
  } catch {
    diffResult.value = null;
  } finally {
    diffLoading.value = false;
  }
}

async function applyFormat() {
  if (!selectedFile.value) return;
  applying.value = true;
  currentJobLabel.value = "DOCX 格式处理";
  currentJob.value = { id: "", status: "QUEUED", progress: 0 } as JobInfo;
  try {
    const { job } = await documentApi.apply(selectedFile.value.id, bodyForRules());
    currentJob.value = job;
    const done = await pollJob(job.id, (j) => (currentJob.value = j));
    if (done.status !== "SUCCEEDED") {
      ElMessage.error(done.error_message || "格式处理失败");
      return;
    }
    applyResult.value = done.result_data;
    ElMessage.success(`格式处理完成：修改 ${done.result_data?.report?.modified ?? 0} 处`);
    if (diffResult.value) await computeDiffNow();
    await loadVersions();
  } finally {
    applying.value = false;
  }
}

async function loadVersions() {
  if (!selectedFile.value) return;
  try {
    versions.value = await documentApi.versions(selectedFile.value.id);
  } catch {
    versions.value = [];
  }
}

async function loadAudits() {
  if (!selectedFile.value) return;
  fileReports.value = (await auditApi.list()).filter((r) => r.file_id === selectedFile.value?.id);
  if (fileReports.value.length) await selectReport(fileReports.value[0]);
}

async function selectReport(r: AuditReportInfo) {
  currentReport.value = r;
  await loadIssues();
}

async function loadIssues() {
  if (!currentReport.value) return;
  issues.value = await auditApi.issues(currentReport.value.id, {
    severity: issueSeverity.value || undefined,
    status: issueStatus.value || undefined,
  });
}

async function runAudit() {
  if (!selectedFile.value) return;
  auditRunning.value = true;
  currentJobLabel.value = "确定性质量检查";
  currentJob.value = { id: "", status: "QUEUED", progress: 0 } as JobInfo;
  try {
    const { job } = await auditApi.run(selectedFile.value.id);
    currentJob.value = job;
    const done = await pollJob(job.id, (j) => (currentJob.value = j));
    if (done.status !== "SUCCEEDED") {
      ElMessage.error(done.error_message || "质量检查失败");
      return;
    }
    ElMessage.success(`检查完成：发现 ${done.result_data?.issue_count ?? 0} 个问题`);
    await loadAudits();
  } finally {
    auditRunning.value = false;
  }
}

async function refreshReportAfterChange() {
  if (!currentReport.value || !selectedFile.value) return;
  const reportId = currentReport.value.id;
  currentReport.value = (await auditApi.get(reportId)).report;
  const fresh = (await auditApi.list()).filter((r) => r.file_id === selectedFile.value?.id);
  fileReports.value = fresh;
  await loadIssues();
}

async function fixIssue(issue: AuditIssue) {
  if (!currentReport.value) return;
  fixingId.value = issue.issue_id;
  try {
    await auditApi.fix(currentReport.value.id, issue.issue_id);
    ElMessage.success("修复已应用，已生成新文件");
    await refreshReportAfterChange();
    await loadVersions();
  } finally {
    fixingId.value = "";
  }
}

async function ignoreIssue(issue: AuditIssue) {
  if (!currentReport.value) return;
  await auditApi.ignore(currentReport.value.id, issue.issue_id);
  await refreshReportAfterChange();
}

async function exportReport() {
  if (!currentReport.value) return;
  const res = await auditApi.export(currentReport.value.id);
  await downloadFile(res.file_id, res.file_name);
}

function locateIssue(issue: AuditIssue) {
  if (!structure.value) {
    ElMessage.warning("请先解析文档结构");
    return;
  }
  const el = structure.value.elements.find((e) => e.element_id === issue.element_id);
  if (!el) {
    ElMessage.warning("未在当前结构中找到该段落，请重新解析文档后再试");
    return;
  }
  selectedElement.value = el;
  activeTab.value = "structure";
}

onMounted(async () => {
  await Promise.all([loadFiles(), loadTemplates()]);
});
</script>

<style scoped>
.version-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-sm);
  padding: 8px 10px;
}

.audit-stats {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 8px;
}

.audit-stat {
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-sm);
  padding: 10px;
  font-size: 12px;
  color: var(--dl-text-secondary);
  text-align: center;
}

.audit-stat span {
  display: block;
  font-size: 20px;
  font-weight: 700;
  color: var(--dl-dark);
}

.audit-stat.high span {
  color: var(--dl-danger);
}

.audit-stat.medium span {
  color: var(--dl-warning);
}

.audit-stat.low span {
  color: var(--dl-text-secondary);
}

.audit-stat.fixed span {
  color: var(--dl-success);
}

.issue-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-height: 52vh;
  overflow: auto;
}

.issue-card {
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-md);
  padding: 12px;
}

.issue-head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.issue-type {
  font-size: 13px;
  font-weight: 600;
  color: var(--dl-dark);
}

.issue-desc {
  margin-top: 8px;
  font-size: 13px;
  color: var(--dl-text);
}

.issue-text {
  margin-top: 6px;
  background: var(--dl-bg);
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-sm);
  padding: 8px 10px;
  font-size: 12px;
  color: var(--dl-text-secondary);
  line-height: 1.7;
  word-break: break-all;
}

.issue-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 8px;
  flex-wrap: wrap;
}

@media (max-width: 640px) {
  .audit-stats { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .issue-foot { align-items: stretch; flex-direction: column; }
  .issue-foot :deep(.el-button) { width: 100%; margin-left: 0; }
}
</style>