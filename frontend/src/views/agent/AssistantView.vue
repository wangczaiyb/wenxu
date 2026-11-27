<template>
  <div class="dl-page">
    <PageHeader title="AI 助手" description="自然语言 → 执行计划 → 用户确认 → 真实业务工具执行（无模型 Key 时使用确定性规划器）">
      <template #actions>
        <el-tag :type="llm?.configured ? 'success' : 'warning'" effect="plain">
          {{ llm?.configured ? `模型：${llm.model}` : "AI 模型未配置" }}
        </el-tag>
      </template>
    </PageHeader>

    <div class="assistant-layout">
      <!-- left: files + history -->
      <div class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">
            上下文文件
            <el-button size="small" text @click="loadFiles">刷新</el-button>
          </div>
          <EmptyState v-if="!files.length" text="暂无文件" hint="先上传 DOCX / 数据文件" />
          <el-checkbox-group v-else v-model="selectedFileIds" class="file-checks">
            <el-checkbox v-for="f in files.slice(0, 30)" :key="f.id" :value="f.id" class="file-check">
              <span class="file-check-name">{{ f.original_name }}</span>
            </el-checkbox>
          </el-checkbox-group>
          <div class="dl-muted" style="margin-top: 8px">
            未选择文件时，将使用最近上传的 10 个文件作为上下文。
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">
            任务历史
            <el-button size="small" text @click="loadTasks">刷新</el-button>
          </div>
          <EmptyState v-if="!tasks.length" text="暂无任务" />
          <div v-else class="dl-col" style="gap: 8px; max-height: 48vh; overflow: auto">
            <div
              v-for="t in tasks"
              :key="t.job.id"
              class="dl-list-item"
              :class="{ active: activeTaskId === t.job.id }"
              @click="openTask(t)"
            >
              <div class="name">{{ t.run?.instruction || "任务" }}</div>
              <div class="meta">
                <el-tag size="small" :type="jobTag(t.job.status)">{{ jobLabel(t.job.status) }}</el-tag>
                <span style="margin-left: 6px">{{ formatTime(t.job.created_at) }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- middle: conversation -->
      <div class="dl-col">
        <div class="dl-card chat-panel">
          <div class="dl-card-title">对话与执行</div>
          <div ref="scrollRef" class="chat-scroll">
            <div v-if="!activeTask" class="dl-empty">
              <div>输入指令开始，例如：</div>
              <div class="examples">
                <el-tag v-for="e in examples" :key="e" class="example" @click="instruction = e">{{ e }}</el-tag>
              </div>
            </div>

            <div v-else class="dl-chat">
              <div class="dl-chat-item">
                <div class="dl-chat-avatar user">我</div>
                <div class="dl-chat-bubble user">{{ activeTask.run?.instruction }}</div>
              </div>

              <div class="dl-chat-item">
                <div class="dl-chat-avatar">文</div>
                <div class="dl-chat-bubble" style="width: 88%">
                  <div style="font-weight: 600; margin-bottom: 6px">
                    执行计划
                    <el-tag size="small" effect="plain" style="margin-left: 6px">{{ activeTask.run?.model_name }}</el-tag>
                  </div>
                  <div v-for="s in activeTask.run?.execution_plan?.steps || []" :key="s.step" class="dl-step">
                    <div class="step-title">
                      <span>
                        步骤 {{ s.step }} · {{ s.title }}
                        <span class="dl-mono dl-muted" style="margin-left: 6px; font-weight: 400">{{ s.tool }}</span>
                      </span>
                      <el-tag v-if="stepStatus(s.step) === 'succeeded'" size="small" type="success">完成</el-tag>
                      <el-tag v-else-if="stepStatus(s.step) === 'failed'" size="small" type="danger">失败</el-tag>
                      <el-tag v-else-if="stepStatus(s.step) === 'running'" size="small" type="warning">执行中</el-tag>
                      <el-tag v-else size="small" type="info">待执行</el-tag>
                    </div>
                    <el-collapse style="margin-top: 6px">
                      <el-collapse-item title="参数" :name="s.step">
                        <pre class="dl-pre dl-mono" style="max-height: 160px">{{ JSON.stringify(s.params, null, 2) }}</pre>
                      </el-collapse-item>
                    </el-collapse>
                  </div>
                  <div v-if="activeTask.run?.execution_plan?.notes?.length" class="notes">
                    <div v-for="(n, i) in activeTask.run!.execution_plan.notes" :key="i">※ {{ n }}</div>
                  </div>
                  <div class="dl-toolbar" style="margin-top: 8px">
                    <template v-if="activeTask.job.status === 'WAITING_CONFIRMATION'">
                      <el-button type="primary" size="small" :loading="confirming" @click="confirmTask">确认执行</el-button>
                      <el-button size="small" @click="cancelTask">取消</el-button>
                    </template>
                    <template v-else-if="['QUEUED', 'RUNNING'].includes(activeTask.job.status)">
                      <el-button size="small" disabled loading>执行中…</el-button>
                    </template>
                    <el-tag :type="jobTag(activeTask.job.status)" size="small">{{ jobLabel(activeTask.job.status) }}</el-tag>
                  </div>
                </div>
              </div>

              <div v-if="events.length" class="dl-chat-item">
                <div class="dl-chat-avatar">文</div>
                <div class="dl-chat-bubble" style="width: 88%">
                  <div style="font-weight: 600; margin-bottom: 6px">执行日志</div>
                  <div v-for="(e, i) in events" :key="i" class="event-row">
                    <el-tag size="small" :type="eventTag(e.status)">{{ e.status }}</el-tag>
                    <span class="dl-mono">{{ e.tool }}</span>
                    <span class="event-summary">{{ e.summary }}</span>
                  </div>
                </div>
              </div>

              <div v-if="activeTask.job.error_message" class="dl-chat-item">
                <div class="dl-chat-avatar" style="background: var(--dl-danger)">!</div>
                <div class="dl-chat-bubble" style="color: var(--dl-danger)">{{ activeTask.job.error_message }}</div>
              </div>

              <div v-if="outputs.length" class="dl-chat-item">
                <div class="dl-chat-avatar" style="background: var(--dl-success)">✓</div>
                <div class="dl-chat-bubble" style="width: 88%">
                  <div style="font-weight: 600; margin-bottom: 6px">产出文件</div>
                  <div v-for="oid in outputs" :key="oid" class="output-row">
                    <span class="dl-mono dl-muted">{{ oid }}</span>
                    <el-button size="small" text type="primary" @click="downloadOutput(oid)">下载</el-button>
                  </div>
                </div>
              </div>

              <div v-if="resultSummary.length" class="dl-chat-item">
                <div class="dl-chat-avatar">文</div>
                <div class="dl-chat-bubble" style="width: 88%">
                  <div style="font-weight: 600; margin-bottom: 6px">结果摘要</div>
                  <div class="dl-kv">
                    <template v-for="(v, k) in resultSummaryObj" :key="k">
                      <span class="k">{{ k }}</span><span class="v">{{ v }}</span>
                    </template>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="chat-input">
            <el-input
              v-model="instruction"
              type="textarea"
              :rows="2"
              placeholder="例如：按照模板修改这篇论文的格式；使用 Excel 数据生成柱状图；检查图表编号"
              @keydown.enter.exact.prevent="send"
            />
            <el-button type="primary" :loading="sending" :disabled="!instruction.trim()" @click="send">发送</el-button>
          </div>
        </div>
      </div>

      <!-- right: status + tools -->
      <div class="dl-col dl-col-right">
        <div class="dl-card">
          <div class="dl-card-title">模型状态</div>
          <el-alert
            :title="llm?.configured ? '大模型已配置' : 'AI 模型尚未配置'"
            :description="llm?.notice"
            :type="llm?.configured ? 'success' : 'warning'"
            :closable="false"
            show-icon
          />
          <div class="dl-muted" style="margin-top: 8px; line-height: 1.7">
            未配置模型时，规划器使用确定性规则生成执行计划，所有基础工具仍可真实运行。
            配置方式：在项目根目录 `.env` 中设置 LLM_PROVIDER / LLM_API_KEY / LLM_BASE_URL / LLM_MODEL 后重启后端。Key 仅保存在服务器端。
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">内置工具</div>
          <div class="tool-list">
            <div v-for="t in TOOLS" :key="t.name" class="tool-item">
              <div class="tool-name dl-mono">{{ t.name }}</div>
              <div class="tool-desc">{{ t.desc }}</div>
            </div>
          </div>
        </div>

        <div class="dl-card">
          <div class="dl-card-title">安全约束</div>
          <div class="dl-muted" style="line-height: 1.8">
            · 只能调用已注册的业务工具<br />
            · 执行前需要用户确认计划<br />
            · 不提供任意 Shell / SQL / 文件路径访问<br />
            · 不覆盖原始文件，产出为新文件<br />
            · 用户上传内容视为不可信数据
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { agentApi, fileApi } from "@/api";
import { downloadFile, formatTime, pollJob } from "@/api/http";
import type { AgentEvent, AgentTask, FileItem, LlmStatus } from "@/types";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";

const TOOLS = [
  { name: "document.inspect", desc: "读取 DOCX 结构、样式与页面参数" },
  { name: "template.extract", desc: "反向解析模板为格式规则" },
  { name: "format.diff", desc: "计算文档与规则的格式差异" },
  { name: "format.apply", desc: "按规则真实修改 DOCX 并验证" },
  { name: "chart.generate", desc: "由真实数据生成科研图表" },
  { name: "table.convert", desc: "将表格转换为三线表 DOCX" },
  { name: "data.profile", desc: "CSV / XLSX 字段画像与统计" },
  { name: "audit.run", desc: "确定性质量检查并生成报告" },
  { name: "export.document", desc: "整理并导出处理结果文件" },
];

const examples = [
  "按照模板修改这篇论文的格式。",
  "使用 Excel 数据生成柱状图。",
  "检查全文的图表编号。",
  "将这份表格转换为三线表。",
  "将一级标题改为黑体三号居中，正文宋体小四，1.5 倍行距。",
];

const llm = ref<LlmStatus | null>(null);
const files = ref<FileItem[]>([]);
const selectedFileIds = ref<string[]>([]);
const tasks = ref<AgentTask[]>([]);
const activeTaskId = ref("");
const activeTask = ref<AgentTask | null>(null);
const events = ref<AgentEvent[]>([]);
const instruction = ref("");
const sending = ref(false);
const confirming = ref(false);
const scrollRef = ref<HTMLDivElement>();

const outputs = computed<string[]>(() => activeTask.value?.job.result_data?.outputs || []);

const resultSummaryObj = computed<Record<string, string>>(() => {
  const rd = activeTask.value?.job.result_data || {};
  const out: Record<string, string> = {};
  if (rd.report_id) out["检查报告"] = rd.report_id;
  if (rd.template_id) out["模板"] = rd.template_id;
  if (rd.chart_id) out["图表"] = rd.chart_id;
  if (typeof rd.issue_count === "number") out["问题数量"] = String(rd.issue_count);
  if (rd.summary) out["摘要"] = String(rd.summary);
  return out;
});
const resultSummary = computed(() => Object.keys(resultSummaryObj.value));

function jobLabel(s: string) {
  return (
    ({
      QUEUED: "排队中",
      RUNNING: "执行中",
      WAITING_CONFIRMATION: "待确认",
      SUCCEEDED: "已完成",
      FAILED: "失败",
      CANCELLED: "已取消",
    } as Record<string, string>)[s] || s
  );
}

function jobTag(s: string) {
  return ({ QUEUED: "info", RUNNING: "warning", WAITING_CONFIRMATION: "warning", SUCCEEDED: "success", FAILED: "danger", CANCELLED: "info" } as Record<string, any>)[s] || "info";
}

function eventTag(s: string) {
  return ({ running: "warning", succeeded: "success", failed: "danger" } as Record<string, any>)[s] || "info";
}

function stepStatus(step: number) {
  const related = events.value.filter((e) => e.step === step);
  const failed = related.find((e) => e.status === "failed");
  if (failed) return "failed";
  const ok = related.find((e) => e.status === "succeeded");
  if (ok) return "succeeded";
  if (related.length) return "running";
  return "pending";
}

async function loadStatus() {
  llm.value = await agentApi.status();
}

async function loadFiles() {
  files.value = await fileApi.list();
}

async function loadTasks() {
  tasks.value = await agentApi.tasks();
}

async function openTask(t: AgentTask) {
  activeTaskId.value = t.job.id;
  const full = await agentApi.task(t.job.id);
  activeTask.value = full;
  const ev = await agentApi.events(t.job.id);
  events.value = ev.events || [];
  await scrollBottom();
}

async function send() {
  const text = instruction.value.trim();
  if (!text) return;
  sending.value = true;
  try {
    const task = await agentApi.createTask(text, selectedFileIds.value);
    activeTaskId.value = task.job.id;
    activeTask.value = task;
    events.value = [];
    instruction.value = "";
    await loadTasks();
    await scrollBottom();
    ElMessage.success("执行计划已生成，请确认后执行");
  } finally {
    sending.value = false;
  }
}

async function confirmTask() {
  if (!activeTask.value) return;
  confirming.value = true;
  try {
    const task = await agentApi.confirm(activeTask.value.job.id);
    activeTask.value = task;
    const done = await pollJob(task.job.id, async (j) => {
      activeTask.value = { ...activeTask.value!, job: j };
      const ev = await agentApi.events(j.id);
      events.value = ev.events || [];
      await scrollBottom();
    });
    activeTask.value = await agentApi.task(done.id);
    const ev = await agentApi.events(done.id);
    events.value = ev.events || [];
    if (done.status === "SUCCEEDED") ElMessage.success("任务执行完成");
    else if (done.status === "FAILED") ElMessage.error(done.error_message || "任务执行失败");
    await loadTasks();
    await scrollBottom();
  } finally {
    confirming.value = false;
  }
}

async function cancelTask() {
  if (!activeTask.value) return;
  const task = await agentApi.cancel(activeTask.value.job.id);
  activeTask.value = task;
  ElMessage.success("任务已取消");
  await loadTasks();
}

async function downloadOutput(fileId: string) {
  try {
    const f = await fileApi.get(fileId);
    await downloadFile(fileId, f.original_name);
  } catch {
    await downloadFile(fileId);
  }
}

async function scrollBottom() {
  await nextTick();
  if (scrollRef.value) scrollRef.value.scrollTop = scrollRef.value.scrollHeight;
}

onMounted(async () => {
  await Promise.all([loadStatus(), loadFiles(), loadTasks()]);
});
</script>

<style scoped>
.assistant-layout {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr) 320px;
  gap: 16px;
  align-items: start;
}

@media (max-width: 1360px) {
  .assistant-layout {
    grid-template-columns: 280px minmax(0, 1fr);
  }
  .assistant-layout > .dl-col:last-child {
    grid-column: 1 / -1;
  }
}

@media (max-width: 1100px) {
  .assistant-layout {
    grid-template-columns: minmax(0, 1fr);
  }
  .assistant-layout > .dl-col:last-child {
    grid-column: auto;
  }
  .chat-panel {
    height: 640px;
  }
}

.file-checks {
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-height: 34vh;
  overflow: auto;
}

.file-check {
  height: auto;
  margin-right: 0;
}

.file-check-name {
  font-size: 12px;
  word-break: break-all;
}

.chat-panel {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 160px);
  min-height: 520px;
}

.chat-scroll {
  flex: 1;
  overflow: auto;
  padding-right: 6px;
}

.chat-input {
  display: flex;
  gap: 8px;
  align-items: flex-end;
  border-top: 1px solid var(--dl-border);
  padding-top: 12px;
}

.examples {
  display: flex;
  flex-direction: column;
  gap: 8px;
  align-items: center;
  margin-top: 10px;
}

.example {
  cursor: pointer;
}

.notes {
  margin-top: 8px;
  font-size: 12px;
  color: var(--dl-warning);
}

.event-row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  padding: 4px 0;
  border-bottom: 1px dashed var(--dl-border);
}

.event-summary {
  color: var(--dl-text-secondary);
  word-break: break-all;
}

.output-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 4px 0;
}

.tool-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.tool-item {
  border: 1px solid var(--dl-border);
  border-radius: 8px;
  padding: 8px 10px;
}

.tool-name {
  font-size: 12px;
  font-weight: 600;
  color: var(--dl-dark);
}

.tool-desc {
  font-size: 12px;
  color: var(--dl-text-secondary);
  margin-top: 2px;
}
</style>