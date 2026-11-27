<template>
  <div class="dl-page">
    <PageHeader title="项目管理" description="按项目组织论文、数据与处理结果，文件与数据严格隔离">
      <template #actions>
        <el-button type="primary" @click="openCreate">
          <el-icon class="button-icon"><Plus /></el-icon>新建项目
        </el-button>
      </template>
    </PageHeader>

    <div class="dl-card">
      <div class="dl-toolbar">
        <el-input v-model="query" class="search-input" placeholder="搜索项目名称" clearable @keyup.enter="load" @clear="load">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="typeFilter" class="type-select" placeholder="项目类型" clearable @change="load">
          <el-option label="毕业论文" value="thesis" />
          <el-option label="SCI 论文" value="sci" />
          <el-option label="竞赛文档" value="competition" />
          <el-option label="报告" value="report" />
        </el-select>
        <el-button @click="load" :loading="loading">查询</el-button>
        <span class="dl-muted result-count">{{ projects.length }} 个项目</span>
      </div>
    </div>

    <EmptyState v-if="!loading && !projects.length" text="还没有项目" hint="点击右上角「新建项目」开始">
      <div class="empty-action">
        <el-button type="primary" @click="openCreate">新建项目</el-button>
      </div>
    </EmptyState>

    <div v-else class="project-grid">
      <div v-for="p in projects" :key="p.id" class="project-card" @click="openDetail(p)">
        <div class="project-head">
          <div class="project-name">{{ p.name }}</div>
          <el-dropdown trigger="click" @command="(cmd: string) => onCommand(cmd, p)" @click.stop>
            <el-icon class="more" @click.stop><MoreFilled /></el-icon>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="open">查看详情</el-dropdown-item>
                <el-dropdown-item command="delete" divided>删除项目</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
        <div class="project-desc">{{ p.description || "暂无描述" }}</div>
        <div class="project-meta">
          <el-tag size="small" effect="plain">{{ typeLabel(p.project_type) }}</el-tag>
          <span class="dl-muted">{{ p.file_count }} 个文件</span>
          <span class="dl-muted">更新 {{ formatTime(p.updated_at) }}</span>
        </div>
      </div>
    </div>

    <el-dialog v-model="createVisible" title="新建项目" width="480px">
      <el-form :model="createForm" label-position="top">
        <el-form-item label="项目名称" required>
          <el-input v-model="createForm.name" placeholder="例如：毕业论文格式规范化" maxlength="200" />
        </el-form-item>
        <el-form-item label="项目类型">
          <el-select v-model="createForm.project_type" class="full-width-control">
            <el-option label="毕业论文" value="thesis" />
            <el-option label="SCI 论文" value="sci" />
            <el-option label="竞赛文档" value="competition" />
            <el-option label="报告" value="report" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="createForm.description" type="textarea" :rows="3" maxlength="2000" show-word-limit />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="create">创建</el-button>
      </template>
    </el-dialog>

    <el-drawer v-model="detailVisible" class="project-drawer" size="640px" :title="detail?.project.name || '项目详情'">
      <div v-if="detail" class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">
            项目文件
            <FileUploadButton :project-id="detail.project.id" label="上传到项目" size="small" @uploaded="onUploaded" />
          </div>
          <EmptyState v-if="!detail.files.length" text="项目内暂无文件" hint="上传 DOCX / XLSX / CSV 文件" />
          <div v-else class="dl-col file-list">
            <div v-for="f in detail.files" :key="f.id" class="file-row">
              <el-icon class="file-icon"><Document /></el-icon>
              <div class="file-main">
                <div class="file-name">{{ f.original_name }}</div>
                <div class="dl-muted">{{ formatBytes(f.file_size) }} · {{ formatTime(f.created_at) }}</div>
              </div>
              <el-button class="file-download" size="small" text type="primary" @click="downloadFile(f.id, f.original_name)">下载</el-button>
              <el-button class="file-delete" size="small" text type="danger" @click="removeFile(f.id)">删除</el-button>
            </div>
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">最近任务</div>
          <EmptyState v-if="!detail.jobs.length" text="暂无任务" hint="执行文档或图表处理后展示" />
          <div v-else>
            <div v-for="j in detail.jobs" :key="j.id" class="dl-job-row">
              <span class="dl-mono">{{ j.job_type }}</span>
              <span class="dl-muted">{{ formatTime(j.created_at) }}</span>
              <el-tag size="small" :type="jobTag(j.status)">{{ jobLabel(j.status) }}</el-tag>
            </div>
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-kv">
            <span class="k">项目 ID</span><span class="v dl-mono">{{ detail.project.id }}</span>
            <span class="k">创建时间</span><span class="v">{{ formatTime(detail.project.created_at) }}</span>
            <span class="k">更新时间</span><span class="v">{{ formatTime(detail.project.updated_at) }}</span>
            <span class="k">状态</span><span class="v">{{ detail.project.status === "archived" ? "已归档" : "进行中" }}</span>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { fileApi, projectApi } from "@/api";
import { downloadFile, formatBytes, formatTime } from "@/api/http";
import type { FileItem, JobInfo, Project } from "@/types";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";
import FileUploadButton from "@/components/common/FileUploadButton.vue";

const projects = ref<Project[]>([]);
const loading = ref(false);
const query = ref("");
const typeFilter = ref("");

const createVisible = ref(false);
const creating = ref(false);
const createForm = reactive({ name: "", project_type: "thesis", description: "" });

const detailVisible = ref(false);
const detail = ref<{ project: Project; files: FileItem[]; jobs: JobInfo[] } | null>(null);

const typeLabel = (t: string) =>
  ({ thesis: "毕业论文", sci: "SCI 论文", competition: "竞赛文档", report: "报告" } as Record<string, string>)[t] || t;

function jobLabel(s: string) {
  return (
    ({
      QUEUED: "排队中",
      RUNNING: "处理中",
      SUCCEEDED: "已完成",
      FAILED: "失败",
      CANCELLED: "已取消",
      WAITING_CONFIRMATION: "待确认",
    } as Record<string, string>)[s] || s
  );
}

function jobTag(s: string) {
  return ({ QUEUED: "info", RUNNING: "warning", SUCCEEDED: "success", FAILED: "danger", CANCELLED: "info", WAITING_CONFIRMATION: "warning" } as Record<string, any>)[s] || "info";
}

async function load() {
  loading.value = true;
  try {
    projects.value = await projectApi.list({ q: query.value || undefined, project_type: typeFilter.value || undefined });
  } finally {
    loading.value = false;
  }
}

function openCreate() {
  createForm.name = "";
  createForm.project_type = "thesis";
  createForm.description = "";
  createVisible.value = true;
}

async function create() {
  if (!createForm.name.trim()) {
    ElMessage.warning("请输入项目名称");
    return;
  }
  creating.value = true;
  try {
    const p = await projectApi.create({ ...createForm, name: createForm.name.trim() });
    ElMessage.success("项目已创建");
    createVisible.value = false;
    await load();
    await openDetail(p);
  } finally {
    creating.value = false;
  }
}

async function openDetail(p: Project) {
  detail.value = await projectApi.get(p.id);
  detailVisible.value = true;
}

async function onUploaded(_f: FileItem) {
  if (detail.value) {
    detail.value = await projectApi.get(detail.value.project.id);
  }
  await load();
}

async function removeFile(fileId: string) {
  try {
    await ElMessageBox.confirm("删除后不可恢复（被引用的文件会拒绝删除），确认继续？", "删除文件", { type: "warning" });
  } catch {
    return;
  }
  await fileApi.remove(fileId);
  ElMessage.success("文件已删除");
  await onUploaded({} as FileItem);
}

async function onCommand(cmd: string, p: Project) {
  if (cmd === "open") return openDetail(p);
  if (cmd === "delete") {
    try {
      await ElMessageBox.confirm(`确认删除项目「${p.name}」？项目内的文件与任务记录会一并删除。`, "删除项目", {
        type: "warning",
      });
    } catch {
      return;
    }
    await projectApi.remove(p.id);
    ElMessage.success("项目已删除");
    await load();
  }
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

.search-input {
  width: 240px;
  max-width: 100%;
}

.type-select {
  width: 150px;
  max-width: 100%;
}

.full-width-control {
  width: 100%;
}

.result-count {
  margin-left: auto;
}

.empty-action {
  margin-top: var(--dl-space-3);
}

.project-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(300px, 100%), 1fr));
  gap: var(--dl-space-4);
}

.project-card {
  min-width: 0;
  padding: var(--dl-space-5);
  background: var(--dl-card);
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-lg);
  box-shadow: var(--dl-shadow-sm);
  cursor: pointer;
  transition: border-color var(--dl-motion-fast), box-shadow var(--dl-motion-normal), transform var(--dl-motion-normal) var(--dl-ease);
}

.project-card:hover {
  border-color: var(--dl-primary);
  box-shadow: var(--dl-shadow-md);
  transform: translateY(-2px);
}

.project-card:focus-visible {
  outline: 3px solid var(--dl-state-focus);
  outline-offset: 3px;
}

.project-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--dl-space-2);
}

.project-name {
  min-width: 0;
  font-size: var(--dl-text-base);
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--dl-text);
  overflow-wrap: anywhere;
}

.more {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  flex: none;
  border-radius: var(--dl-radius-sm);
  color: var(--dl-text-secondary);
  cursor: pointer;
  transition: background-color var(--dl-motion-fast), color var(--dl-motion-fast);
}

.more:hover {
  background: var(--dl-state-hover);
  color: var(--dl-primary);
}

.project-desc {
  min-height: 42px;
  margin: var(--dl-space-2) 0 var(--dl-space-3);
  font-size: var(--dl-text-sm);
  line-height: 1.6;
  color: var(--dl-text-secondary);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  overflow-wrap: anywhere;
}

.project-meta {
  display: flex;
  align-items: center;
  gap: var(--dl-space-2) var(--dl-space-3);
  flex-wrap: wrap;
  font-size: var(--dl-text-xs);
}

.project-meta > * {
  min-width: 0;
}

.project-drawer {
  width: min(640px, 100vw) !important;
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

:deep(.el-dialog__footer) {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: var(--dl-space-2);
}

:deep(.el-dialog__footer .el-button) {
  margin-left: 0;
}

.file-list {
  gap: var(--dl-space-2) !important;
}

.file-row {
  display: flex;
  align-items: center;
  gap: var(--dl-space-2) var(--dl-space-3);
  min-width: 0;
  padding: var(--dl-space-3);
  background: var(--dl-card);
  border: 1px solid var(--dl-border-subtle);
  border-radius: var(--dl-radius-md);
}

.file-icon {
  flex: none;
  font-size: 18px;
  color: var(--dl-primary);
}

.file-main {
  flex: 1;
  min-width: 0;
}

.file-name {
  font-size: var(--dl-text-sm);
  font-weight: 500;
  color: var(--dl-text);
  overflow-wrap: anywhere;
}

.file-row :deep(.el-button) {
  flex: none;
  margin-left: 0;
}

.dl-job-row {
  flex-wrap: wrap;
  font-size: var(--dl-text-xs);
}

.dl-job-row > * {
  min-width: 0;
  overflow-wrap: anywhere;
}

@media (max-width: 640px) {
  .search-input,
  .type-select {
    width: 100%;
  }

  .result-count {
    width: 100%;
    margin-left: 0;
    text-align: right;
  }

  .project-card {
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

  .file-row {
    display: grid;
    grid-template-columns: 20px minmax(0, 1fr) auto;
    gap: var(--dl-space-1) var(--dl-space-2);
  }

  .file-icon {
    grid-column: 1;
    grid-row: 1;
  }

  .file-main {
    grid-column: 2 / 4;
    grid-row: 1;
  }

  .file-download {
    grid-column: 2;
    grid-row: 2;
    justify-self: start;
  }

  .file-delete {
    grid-column: 3;
    grid-row: 2;
    justify-self: end;
  }
}
</style>