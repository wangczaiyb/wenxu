<template>
  <div class="dl-page">
    <PageHeader title="模板中心" description="内置模板为平台示例规范；上传学校模板后可反向解析为可编辑的格式规则">
      <template #actions>
        <el-button @click="parseVisible = true">
          <el-icon class="button-icon"><Upload /></el-icon>上传模板解析
        </el-button>
        <el-button type="primary" @click="createVisible = true">
          <el-icon class="button-icon"><Plus /></el-icon>新建空白模板
        </el-button>
      </template>
    </PageHeader>

    <div class="dl-card">
      <div class="dl-toolbar">
        <el-radio-group v-model="category" class="filter-group" @change="load">
          <el-radio-button value="">全部</el-radio-button>
          <el-radio-button value="undergraduate">本科论文</el-radio-button>
          <el-radio-button value="sci">SCI / 学术</el-radio-button>
          <el-radio-button value="competition">竞赛文档</el-radio-button>
        </el-radio-group>
        <span class="dl-muted result-count">{{ templates.length }} 个模板</span>
      </div>
    </div>

    <EmptyState v-if="!templates.length" text="暂无模板" hint="可以上传 DOCX 模板进行反向解析" />

    <div v-else class="template-grid">
      <div v-for="t in templates" :key="t.id" class="template-card">
        <div class="tpl-head">
          <div class="tpl-name">{{ t.name }}</div>
          <el-tag v-if="t.is_builtin" size="small" type="warning" effect="plain">平台示例</el-tag>
          <el-tag v-else size="small" type="success" effect="plain">我的模板</el-tag>
        </div>
        <div class="tpl-desc">{{ t.description || "无描述" }}</div>
        <div class="tpl-meta">
          <span class="dl-muted">{{ categoryLabel(t.category) }}</span>
          <span class="dl-muted">v{{ t.current_version }}</span>
          <span class="dl-muted">{{ formatTime(t.created_at) }}</span>
        </div>
        <div class="tpl-actions">
          <el-button size="small" @click="openDetail(t)">查看规则</el-button>
          <el-button size="small" @click="copyTemplate(t)">复制</el-button>
          <template v-if="!t.is_builtin">
            <el-button size="small" type="primary" plain @click="editRules(t)">编辑规则</el-button>
            <el-button size="small" type="danger" text @click="removeTemplate(t)">删除</el-button>
          </template>
        </div>
      </div>
    </div>

    <!-- detail drawer -->
    <el-drawer v-model="detailVisible" class="detail-drawer" size="620px" :title="detail?.template.name || '模板规则'">
      <div v-if="detail" class="dl-col">
        <div class="dl-card">
          <div class="dl-kv">
            <span class="k">分类</span><span class="v">{{ categoryLabel(detail.template.category) }}</span>
            <span class="k">来源</span><span class="v">{{ detail.template.is_builtin ? "平台内置示例（非官方规范）" : "我的模板" }}</span>
            <span class="k">当前版本</span><span class="v">v{{ detail.template.current_version }}</span>
          </div>
          <el-alert
            v-if="detail.template.is_builtin"
            class="drawer-alert"
            title="内置模板仅用于演示平台能力，不代表任何学校的官方格式要求。"
            type="warning"
            :closable="false"
            show-icon
          />
        </div>

        <div class="dl-card">
          <div class="dl-card-title">格式规则概览</div>
          <el-table :data="ruleRows" size="small" stripe>
            <el-table-column prop="target" label="目标" width="100" />
            <el-table-column prop="font" label="字体 / 字号" width="150" />
            <el-table-column prop="paragraph" label="段落" min-width="180" />
          </el-table>
          <div v-if="pageRow" class="dl-muted page-note">页面：{{ pageRow }}</div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">规则置信度</div>
          <el-table :data="confidenceRows" size="small">
            <el-table-column prop="target" label="目标" width="110" />
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag size="small" :type="row.status === 'explicit' ? 'success' : row.status === 'inferred' ? 'warning' : 'info'">
                  {{ statusLabel(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="source" label="依据" min-width="180" />
          </el-table>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">规则 JSON</div>
          <pre class="dl-pre dl-mono">{{ JSON.stringify(detail.rule_config, null, 2) }}</pre>
        </div>
      </div>
    </el-drawer>

    <!-- edit rules drawer -->
    <el-drawer v-model="editVisible" class="edit-drawer" size="680px" :title="`编辑规则：${editingTemplate?.name || ''}`">
      <div v-if="editingTemplate" class="dl-col">
        <StyleRuleEditor v-model="editModel" />
        <div class="dl-toolbar save-toolbar">
          <el-button type="primary" :loading="saving" @click="saveRules">保存为新版本</el-button>
          <span class="dl-muted">保存后版本号 +1，历史版本保留</span>
        </div>
      </div>
    </el-drawer>

    <!-- create dialog -->
    <el-dialog v-model="createVisible" title="新建空白模板" width="480px">
      <el-form label-position="top">
        <el-form-item label="模板名称" required>
          <el-input v-model="createForm.name" placeholder="例如：我的学校本科论文规范" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="createForm.category" class="full-width-control">
            <el-option label="本科论文" value="undergraduate" />
            <el-option label="SCI / 学术" value="sci" />
            <el-option label="竞赛文档" value="competition" />
            <el-option label="实验报告" value="lab_report" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="createForm.description" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="createTemplate">创建并编辑规则</el-button>
      </template>
    </el-dialog>

    <!-- parse dialog -->
    <el-dialog v-model="parseVisible" title="上传 DOCX 模板并反向解析" width="520px" @closed="resetParse">
      <el-alert
        class="parse-alert"
        title="解析将提取模板中的标题、正文、题注、表格与页面参数，未识别的属性标记为 missing，不做猜测。"
        type="info"
        :closable="false"
        show-icon
      />
      <el-form label-position="top">
        <el-form-item label="模板文件（.docx）">
          <input ref="fileInputRef" type="file" accept=".docx" class="native-file" @change="onPickFile" />
        </el-form-item>
        <el-form-item label="模板名称">
          <el-input v-model="parseForm.name" placeholder="不填则使用文件名" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="parseForm.category" class="full-width-control">
            <el-option label="本科论文" value="undergraduate" />
            <el-option label="SCI / 学术" value="sci" />
            <el-option label="竞赛文档" value="competition" />
            <el-option label="实验报告" value="lab_report" />
          </el-select>
        </el-form-item>
      </el-form>
      <div v-if="parseResult" class="parse-result">
        <div class="dl-card-title result-title">解析结果</div>
        <div class="dl-tag-row">
          <el-tag v-for="(info, target) in parseResult.parsed.confidence_report" :key="target" size="small" :type="info.status === 'explicit' ? 'success' : info.status === 'inferred' ? 'warning' : 'info'">
            {{ target }}：{{ statusLabel(info.status) }}
          </el-tag>
        </div>
        <div v-if="parseResult.parsed.stats" class="dl-muted result-stats">
          统计：{{ JSON.stringify(parseResult.parsed.stats) }}
        </div>
      </div>
      <template #footer>
        <el-button @click="parseVisible = false">关闭</el-button>
        <el-button :disabled="!parseFile" :loading="parsing" @click="doParse(false)">仅解析预览</el-button>
        <el-button type="primary" :disabled="!parseFile" :loading="parsing" @click="doParse(true)">解析并保存为模板</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { templateApi } from "@/api";
import { formatTime } from "@/api/http";
import type { ConfidenceInfo, TemplateDetail, TemplateInfo } from "@/types";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";
import StyleRuleEditor from "@/components/document/StyleRuleEditor.vue";

const templates = ref<TemplateInfo[]>([]);
const category = ref("");

const detailVisible = ref(false);
const detail = ref<TemplateDetail | null>(null);

const editVisible = ref(false);
const editingTemplate = ref<TemplateInfo | null>(null);
const editModel = ref<any>({ styles: {} });
const saving = ref(false);

const createVisible = ref(false);
const creating = ref(false);
const createForm = reactive({ name: "", category: "undergraduate", description: "" });

const parseVisible = ref(false);
const parsing = ref(false);
const parseFile = ref<File | null>(null);
const parseForm = reactive({ name: "", category: "undergraduate" });
const parseResult = ref<any>(null);
const fileInputRef = ref<HTMLInputElement>();

const TARGET_LABELS: Record<string, string> = {
  title: "标题",
  heading_1: "一级标题",
  heading_2: "二级标题",
  heading_3: "三级标题",
  body: "正文",
  figure_caption: "图注",
  table_caption: "表注",
  table: "表格",
  references: "参考文献",
  page: "页面",
};

function categoryLabel(c: string) {
  return (
    ({ undergraduate: "本科论文", master: "硕士论文", sci: "SCI / 学术", competition: "竞赛文档", lab_report: "实验报告", chinese_academic: "中文学术" } as Record<string, string>)[c] || c
  );
}

function statusLabel(s: string) {
  return ({ explicit: "显式", inferred: "推断", missing: "缺失" } as Record<string, string>)[s] || s;
}

const ruleRows = computed(() => {
  const styles = detail.value?.rule_config?.styles || {};
  return Object.entries(styles).map(([key, s]: [string, any]) => {
    const fontParts: string[] = [];
    if (s.font?.east_asia) fontParts.push(s.font.east_asia);
    if (s.font?.latin) fontParts.push(s.font.latin);
    if (s.font?.size_pt) fontParts.push(`${s.font.size_pt}pt`);
    if (s.font?.bold) fontParts.push("加粗");
    const paraParts: string[] = [];
    if (s.paragraph?.alignment) paraParts.push(({ left: "左对齐", center: "居中", right: "右对齐", justify: "两端对齐" } as Record<string, string>)[s.paragraph.alignment] || s.paragraph.alignment);
    if (s.paragraph?.line_spacing_multiple) paraParts.push(`行距 ${s.paragraph.line_spacing_multiple}`);
    if (s.paragraph?.line_spacing_pt) paraParts.push(`固定行距 ${s.paragraph.line_spacing_pt}pt`);
    if (s.paragraph?.first_line_indent_chars) paraParts.push(`首行缩进 ${s.paragraph.first_line_indent_chars} 字符`);
    return { target: TARGET_LABELS[key] || key, font: fontParts.join(" / ") || "未指定", paragraph: paraParts.join(" · ") || "未指定" };
  });
});

const pageRow = computed(() => {
  const p = detail.value?.rule_config?.page;
  if (!p) return "";
  return `${p.size || "A4"} ${p.orientation === "landscape" ? "横向" : "纵向"} · 上 ${p.margin_top_mm ?? "?"}mm 下 ${p.margin_bottom_mm ?? "?"}mm 左 ${p.margin_left_mm ?? "?"}mm 右 ${p.margin_right_mm ?? "?"}mm`;
});

const confidenceRows = computed(() => {
  const report = detail.value?.confidence_report || {};
  return Object.entries(report).map(([target, info]: [string, any]) => ({
    target: TARGET_LABELS[target] || target,
    status: typeof info === "string" ? info : (info as ConfidenceInfo).status,
    source: typeof info === "string" ? "" : (info as ConfidenceInfo).source || (info as ConfidenceInfo).detail || "",
  }));
});

async function load() {
  templates.value = await templateApi.list(category.value || undefined);
}

async function openDetail(t: TemplateInfo) {
  detail.value = await templateApi.get(t.id);
  detailVisible.value = true;
}

async function copyTemplate(t: TemplateInfo) {
  const copied = await templateApi.copy(t.id);
  ElMessage.success("已复制为我的模板");
  await load();
  void copied;
}

async function removeTemplate(t: TemplateInfo) {
  try {
    await ElMessageBox.confirm(`确认删除模板「${t.name}」？所有版本记录会一并删除。`, "删除模板", { type: "warning" });
  } catch {
    return;
  }
  await templateApi.remove(t.id);
  ElMessage.success("模板已删除");
  await load();
}

async function editRules(t: TemplateInfo) {
  const data = await templateApi.rules(t.id);
  editingTemplate.value = t;
  editModel.value = JSON.parse(JSON.stringify(data.rule_config || { styles: {} }));
  editVisible.value = true;
}

async function saveRules() {
  if (!editingTemplate.value) return;
  saving.value = true;
  try {
    const res = await templateApi.updateRules(editingTemplate.value.id, editModel.value);
    ElMessage.success(`已保存为版本 v${res.template.current_version}`);
    editingTemplate.value = res.template;
    editVisible.value = false;
    await load();
  } finally {
    saving.value = false;
  }
}

async function createTemplate() {
  if (!createForm.name.trim()) {
    ElMessage.warning("请输入模板名称");
    return;
  }
  creating.value = true;
  try {
    const t = await templateApi.create({
      name: createForm.name.trim(),
      category: createForm.category,
      description: createForm.description,
      rule_config: { styles: {} },
    });
    ElMessage.success("模板已创建");
    createVisible.value = false;
    await load();
    await editRules(t);
  } finally {
    creating.value = false;
  }
}

function onPickFile(e: Event) {
  const input = e.target as HTMLInputElement;
  parseFile.value = input.files?.[0] || null;
  parseResult.value = null;
  if (parseFile.value && !parseForm.name) {
    parseForm.name = parseFile.value.name.replace(/\.docx$/i, "");
  }
}

async function doParse(save: boolean) {
  if (!parseFile.value) return;
  parsing.value = true;
  try {
    const res = await templateApi.parse(parseFile.value, {
      name: parseForm.name || undefined,
      category: parseForm.category,
      save,
    });
    parseResult.value = res;
    if (save) {
      ElMessage.success("模板已解析并保存");
      await load();
    } else {
      ElMessage.success("解析完成（未保存）");
    }
  } finally {
    parsing.value = false;
  }
}

function resetParse() {
  parseFile.value = null;
  parseResult.value = null;
  parseForm.name = "";
  parseForm.category = "undergraduate";
  if (fileInputRef.value) fileInputRef.value.value = "";
}

onMounted(load);
</script>

<style scoped>
.dl-page {
  width: 100%;
  max-width: 1600px;
  margin-inline: auto;
}

.button-icon {
  margin-right: var(--dl-space-1);
}

.full-width-control {
  width: 100%;
}

.result-count {
  margin-left: auto;
}

.template-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(320px, 100%), 1fr));
  gap: var(--dl-space-4);
}

.template-card {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--dl-space-3);
  padding: var(--dl-space-5);
  background: var(--dl-card);
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-lg);
  box-shadow: var(--dl-shadow-sm);
  transition: border-color var(--dl-motion-fast), box-shadow var(--dl-motion-normal);
}

.template-card:hover {
  border-color: var(--dl-border);
  box-shadow: var(--dl-shadow-md);
}

.tpl-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--dl-space-2);
}

.tpl-name {
  min-width: 0;
  font-size: var(--dl-text-base);
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--dl-text);
  overflow-wrap: anywhere;
}

.tpl-desc {
  min-height: 42px;
  font-size: var(--dl-text-sm);
  line-height: 1.6;
  color: var(--dl-text-secondary);
  overflow-wrap: anywhere;
}

.tpl-meta {
  display: flex;
  gap: var(--dl-space-2) var(--dl-space-3);
  flex-wrap: wrap;
  font-size: var(--dl-text-xs);
}

.tpl-actions {
  display: flex;
  gap: var(--dl-space-2);
  flex-wrap: wrap;
  margin-top: auto;
  padding-top: var(--dl-space-3);
  border-top: 1px solid var(--dl-border-subtle);
}

.tpl-actions :deep(.el-button) {
  margin-left: 0;
}

.detail-drawer {
  width: min(620px, 100vw) !important;
}

.edit-drawer {
  width: min(680px, 100vw) !important;
}

:deep(.el-drawer__body) {
  padding: var(--dl-space-6);
  background: var(--dl-bg);
  color: var(--dl-text);
}

:deep(.el-tag) {
  border-radius: var(--dl-radius-sm);
  font-size: var(--dl-text-xs);
  line-height: 1.5;
}

:deep(.el-alert) {
  border-radius: var(--dl-radius-md);
}

:deep(.el-alert__title) {
  font-size: var(--dl-text-sm);
  line-height: 1.5;
}

:deep(.el-alert__description) {
  font-size: var(--dl-text-xs);
}

:deep(.el-table) {
  --el-table-border-color: var(--dl-border-subtle);
  --el-table-header-bg-color: var(--dl-bg);
  --el-table-header-text-color: var(--dl-text-secondary);
  --el-table-row-hover-bg-color: var(--dl-state-hover);
  color: var(--dl-text);
  font-size: var(--dl-text-sm);
}

:deep(.el-table th.el-table__cell) {
  font-size: var(--dl-text-xs);
}

:deep(.el-table .cell) {
  line-height: 1.55;
}

.drawer-alert,
.parse-alert {
  margin-top: var(--dl-space-3);
}

.parse-alert {
  margin-top: 0;
  margin-bottom: var(--dl-space-4);
}

.page-note,
.result-stats {
  margin-top: var(--dl-space-2);
  line-height: 1.6;
  overflow-wrap: anywhere;
}

.save-toolbar {
  padding: var(--dl-space-4);
  background: var(--dl-card);
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-md);
}

.native-file {
  width: 100%;
  min-width: 0;
  padding: var(--dl-space-3);
  background: var(--dl-bg);
  border: 1px dashed var(--dl-border);
  border-radius: var(--dl-radius-sm);
  color: var(--dl-text-secondary);
  font-size: var(--dl-text-xs);
}

.native-file::file-selector-button {
  margin-right: var(--dl-space-3);
  padding: var(--dl-space-1) var(--dl-space-2);
  background: var(--dl-card);
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-sm);
  color: var(--dl-primary);
  font: inherit;
  cursor: pointer;
}

.native-file:focus-visible {
  outline: 3px solid var(--dl-state-focus);
  outline-offset: 3px;
  border-color: var(--dl-primary);
}

.parse-result {
  padding: var(--dl-space-4);
  background: var(--dl-bg);
  border: 1px solid var(--dl-border-subtle);
  border-radius: var(--dl-radius-md);
}

.result-title {
  margin-bottom: var(--dl-space-2);
}

:deep(.el-dialog__footer) {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: var(--dl-space-2);
}

:deep(.el-dialog__footer .el-button) {
  margin-left: 0;
}

@media (max-width: 640px) {
  .filter-group :deep(.el-radio-group) {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--dl-space-2);
    width: 100%;
  }

  .filter-group :deep(.el-radio-button) {
    min-width: 0;
  }

  .filter-group :deep(.el-radio-button__inner) {
    width: 100%;
    padding-inline: var(--dl-space-2);
    border-radius: var(--dl-radius-sm);
    box-shadow: none;
  }

  .filter-group :deep(.el-radio-button.is-active .el-radio-button__inner) {
    box-shadow: inset 0 0 0 1px var(--dl-primary);
  }

  .result-count {
    width: 100%;
    margin-left: 0;
    text-align: right;
  }

  .template-card {
    padding: var(--dl-space-4);
  }

  :deep(.el-drawer__body) {
    padding: var(--dl-space-4);
  }

  :deep(.el-dialog__footer) {
    justify-content: stretch;
  }

  :deep(.el-dialog__footer .el-button) {
    flex: 1;
    margin: 0;
  }

  .save-toolbar {
    padding: var(--dl-space-3);
  }
}
</style>