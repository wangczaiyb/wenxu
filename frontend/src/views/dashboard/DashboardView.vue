<template>
  <div class="dl-page" :aria-busy="loading">
    <PageHeader title="工作台" description="文档格式工程、科研绘图、质量检查与智能助手，从同一个工作空间开始">
      <template #actions>
        <el-button @click="load" :loading="loading"><el-icon style="margin-right: 4px"><Refresh /></el-icon>刷新</el-button>
        <el-button type="primary" @click="router.push('/documents')">规范化论文</el-button>
      </template>
    </PageHeader>

    <el-alert v-if="loadError" title="工作台数据暂时无法加载" :description="loadError" type="error" :closable="false" show-icon class="dashboard-error">
      <el-button size="small" @click="load">重试</el-button>
    </el-alert>

    <div class="dl-stat-grid">
      <div class="dl-stat">
        <div class="label">我的项目</div>
        <div class="value">{{ loading && !data ? "—" : data?.projects.length ?? 0 }}</div>
        <div class="hint">近期活跃项目</div>
      </div>
      <div class="dl-stat">
        <div class="label">最近文件</div>
        <div class="value">{{ loading && !data ? "—" : data?.files.length ?? 0 }}</div>
        <div class="hint">DOCX / XLSX / CSV</div>
      </div>
      <div class="dl-stat">
        <div class="label">成功任务</div>
        <div class="value">{{ loading && !data ? "—" : succeededCount }}</div>
        <div class="hint">共 {{ data?.jobs.length ?? 0 }} 个近期任务</div>
      </div>
      <div class="dl-stat">
        <div class="label">AI 模型状态</div>
        <div class="value status-value" :class="data?.llm_configured ? 'is-on' : 'is-off'">
          {{ data?.llm_configured ? "已配置" : "未配置" }}
        </div>
        <div class="hint">确定性功能始终可用</div>
      </div>
    </div>

    <div class="quick-row">
      <button v-for="q in quickLinks" :key="q.path" type="button" class="quick-card" @click="router.push(q.path)">
        <span class="quick-icon"><el-icon :size="20"><component :is="q.icon" /></el-icon></span>
        <span class="quick-copy"><span class="quick-title">{{ q.title }}</span><span class="quick-desc">{{ q.desc }}</span></span>
        <el-icon class="quick-arrow"><ArrowRight /></el-icon>
      </button>
    </div>

    <div class="dl-grid-2">
      <div class="dl-card">
        <div class="dl-card-title">
          最近项目
          <el-button text type="primary" size="small" @click="router.push('/projects')">全部项目</el-button>
        </div>
        <EmptyState v-if="!data?.projects.length" text="还没有项目" hint="在项目管理中创建第一个项目" />
        <div v-else class="dl-col" style="gap: 8px">
          <div v-for="p in data.projects" :key="p.id" class="dl-list-item" @click="router.push('/projects')">
            <div class="name">{{ p.name }}</div>
            <div class="meta">
              {{ typeLabel(p.project_type) }} · {{ p.file_count }} 个文件 · 更新于 {{ formatTime(p.updated_at) }}
            </div>
          </div>
        </div>
      </div>

      <div class="dl-card">
        <div class="dl-card-title">最近任务</div>
        <EmptyState v-if="!data?.jobs.length" text="暂无任务记录" hint="执行格式处理或图表生成后会出现在这里" />
        <div v-else>
          <div v-for="j in data.jobs" :key="j.id" class="dl-job-row">
            <span class="dl-mono">{{ jobTypeLabel(j.job_type) }}</span>
            <span class="dl-muted">{{ formatTime(j.created_at) }}</span>
            <el-tag size="small" :type="jobTag(j.status)">{{ jobStatusLabel(j.status) }}</el-tag>
          </div>
        </div>
      </div>
    </div>

    <div class="dl-card">
      <div class="dl-card-title">三个完整演示场景</div>
      <div class="scenario-grid">
        <div class="scenario">
          <div class="scenario-num">01</div>
          <div class="scenario-title">一键规范化毕业论文</div>
          <p>上传格式不统一的 DOCX，解析结构、提取模板规则、计算格式差异并真实修改原始文件，下载新版本。</p>
          <el-button size="small" type="primary" plain @click="router.push('/documents')">进入文档工作台</el-button>
        </div>
        <div class="scenario">
          <div class="scenario-num">02</div>
          <div class="scenario-title">SCI 科研图表生成</div>
          <p>上传实验数据，生成柱状图 / 折线图 / 散点图 / 箱线图 / 热力图，应用统一主题并导出 SVG 与 300 DPI PNG。</p>
          <el-button size="small" type="primary" plain @click="router.push('/charts')">进入科研绘图</el-button>
        </div>
        <div class="scenario">
          <div class="scenario-num">03</div>
          <div class="scenario-title">论文质量检查与智能修改</div>
          <p>自动检查标点、编号与图表引用问题，定位原文、确认修复、重新检查并导出检查报告。</p>
          <el-button size="small" type="primary" plain @click="router.push('/documents?tab=audit')">开始质量检查</el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { dashboardApi } from "@/api";
import { formatTime } from "@/api/http";
import type { DashboardSummary } from "@/types";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";

const router = useRouter();
const loading = ref(false);
const loadError = ref("");
const data = ref<DashboardSummary | null>(null);

const succeededCount = computed(() => (data.value?.jobs || []).filter((j) => j.status === "SUCCEEDED").length);

const quickLinks = [
  { path: "/documents", title: "文档工作台", desc: "解析 · 模板规则 · 格式差异 · 一键应用", icon: "Document" },
  { path: "/charts", title: "科研绘图", desc: "五类图表 · 主题 · SVG / PNG 导出", icon: "TrendCharts" },
  { path: "/tables", title: "三线表", desc: "DOCX / Excel 表格转论文三线表", icon: "Grid" },
  { path: "/assistant", title: "AI 助手", desc: "自然语言驱动真实业务工具", icon: "MagicStick" },
];

const typeLabel = (t: string) =>
  ({ thesis: "毕业论文", sci: "SCI 论文", competition: "竞赛文档", report: "报告" } as Record<string, string>)[t] || t;

function jobTypeLabel(t: string) {
  return (
    ({
      format_apply: "DOCX 格式处理",
      chart_generate: "科研图表生成",
      table_convert: "三线表转换",
      audit_run: "质量检查",
      agent_task: "AI 助手任务",
    } as Record<string, string>)[t] || t
  );
}

function jobStatusLabel(s: string) {
  return (
    ({
      QUEUED: "排队中",
      RUNNING: "处理中",
      WAITING_CONFIRMATION: "待确认",
      SUCCEEDED: "已完成",
      FAILED: "失败",
      CANCELLED: "已取消",
    } as Record<string, string>)[s] || s
  );
}

function jobTag(s: string) {
  return (
    ({ QUEUED: "info", RUNNING: "warning", WAITING_CONFIRMATION: "warning", SUCCEEDED: "success", FAILED: "danger", CANCELLED: "info" } as Record<string, any>)[
      s
    ] || "info"
  );
}

async function load() {
  loading.value = true;
  loadError.value = "";
  try {
    data.value = await dashboardApi.summary();
  } catch (error: any) {
    loadError.value = error?.response?.data?.message || "请检查网络或后端服务后重试。";
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<style scoped>
.dashboard-error { border-radius: var(--dl-radius-md); }
.dashboard-error :deep(.el-alert__content) { align-items: center; gap: 16px; }
.quick-row { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--dl-space-4); }
.quick-card { min-width: 0; display: flex; align-items: center; gap: 12px; padding: 18px 16px; border: 1px solid var(--dl-border); border-radius: var(--dl-radius-md); background: var(--dl-card); color: inherit; font: inherit; text-align: left; cursor: pointer; box-shadow: var(--dl-shadow-sm); transition: transform var(--dl-motion-normal) var(--dl-ease), border-color var(--dl-motion-fast), box-shadow var(--dl-motion-normal); }
.quick-card:hover { border-color: #b7d3ed; box-shadow: var(--dl-shadow-md); transform: translateY(-2px); }
.quick-card:active { transform: scale(0.985); }
.quick-card:focus-visible { outline: 3px solid var(--dl-state-focus); outline-offset: 3px; }
.quick-icon { width: 42px; height: 42px; flex: none; display: grid; place-items: center; border-radius: 11px; background: #edf5fc; color: var(--dl-primary); }
.quick-copy { min-width: 0; display: flex; flex: 1; flex-direction: column; }
.quick-title { color: var(--dl-text); font-size: 14px; font-weight: 600; letter-spacing: -0.01em; }
.quick-desc { margin-top: 4px; color: var(--dl-text-secondary); font-size: 11px; line-height: 1.5; }
.quick-arrow { flex: none; color: var(--dl-text-tertiary); transition: transform var(--dl-motion-fast); }
.quick-card:hover .quick-arrow { color: var(--dl-primary); transform: translateX(3px); }
.status-value { font-size: 22px !important; letter-spacing: -0.03em; }
.status-value.is-on { color: var(--dl-success); }
.status-value.is-off { color: var(--dl-warning); }
.scenario-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--dl-space-4); }
.scenario { padding: 20px; border: 1px solid var(--dl-border-subtle); border-radius: var(--dl-radius-md); background: #fafafb; }
.scenario-num { color: var(--dl-primary); font-size: 11px; font-weight: 700; letter-spacing: 0.08em; }
.scenario-title { margin: 10px 0 8px; color: var(--dl-text); font-size: 15px; font-weight: 600; letter-spacing: -0.015em; }
.scenario p { margin: 0 0 16px; color: var(--dl-text-secondary); font-size: 12px; line-height: 1.8; }

@media (max-width: 1200px) {
  .quick-row, .scenario-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 640px) {
  .quick-row, .scenario-grid { grid-template-columns: minmax(0, 1fr); }
  .quick-card { min-height: 76px; }
}
</style>