<template>
  <div class="dl-page">
    <PageHeader title="工作台" description="导入本地文件，选择工具，在浏览器内完成处理并下载结果">
      <template #actions><el-button :disabled="!store.files.length && !store.tasks.length" @click="clearSession">清空本次会话</el-button></template>
    </PageHeader>

    <el-alert title="文件在浏览器本地处理，刷新后清空；请及时下载结果。" description="无需登录，不上传文件，不写入 localStorage、IndexedDB 或 sessionStorage。当前会话只保存在本页内存中。" type="success" :closable="false" show-icon style="margin-bottom:16px" />

    <div class="import-card" @dragover.prevent @drop.prevent="onDrop">
      <div><h2>快速导入文件</h2><p>支持 CSV / XLSX / DOCX，可一次选择多份文件。</p></div>
      <el-button type="primary" :loading="importing" @click="fileInput?.click()"><el-icon style="margin-right:5px"><Upload /></el-icon>选择本地文件</el-button>
      <input ref="fileInput" type="file" accept=".csv,.tsv,.xlsx,.xls,.docx" multiple hidden @change="onFiles" />
    </div>

    <div class="dl-card" style="margin-top:16px">
      <div class="dl-card-title">开始一个任务 <el-button size="small" text @click="loadSamples">载入示例数据（可选）</el-button></div>
      <div class="module-grid">
        <button v-for="module in modules" :key="module.path" class="module-card" @click="router.push(module.path)">
          <span class="module-icon"><el-icon :size="22"><component :is="module.icon" /></el-icon></span>
          <span><b>{{ module.title }}</b><small>{{ module.description }}</small></span>
          <el-icon class="module-arrow"><ArrowRight /></el-icon>
        </button>
      </div>
    </div>

    <div class="dl-grid-2" style="margin-top:16px">
      <div class="dl-card">
        <div class="dl-card-title">当前会话文件 <span class="dl-muted">{{ store.files.length }} 份</span></div>
        <EmptyState v-if="!store.files.length" text="尚未导入文件" hint="点击上方按钮或拖放文件到导入区域" />
        <div v-else class="dl-col session-list">
          <div v-for="file in store.files" :key="file.id" class="dl-list-item session-row">
            <div class="name">{{ file.name }}</div><div class="meta">{{ formatBytes(file.size) }} · {{ formatTime(file.createdAt) }}</div>
            <el-button size="small" text type="primary" @click="openFile(file)">使用</el-button>
            <el-button size="small" text type="danger" @click="store.removeFile(file.id)">移除</el-button>
          </div>
        </div>
      </div>
      <div class="dl-card">
        <div class="dl-card-title">当前会话任务 <span class="dl-muted">{{ store.tasks.length }} 个</span></div>
        <EmptyState v-if="!store.tasks.length" text="暂无处理任务" hint="执行导出或文档处理后显示真实状态" />
        <div v-else class="dl-col session-list">
          <div v-for="task in store.tasks" :key="task.id" class="task-row">
            <div><b>{{ task.name }}</b><small>{{ task.message }}</small></div>
            <el-tag size="small" :type="task.status === 'SUCCEEDED' ? 'success' : task.status === 'FAILED' ? 'danger' : task.status === 'RUNNING' ? 'warning' : 'info'">{{ taskLabel(task.status) }}</el-tag>
          </div>
        </div>
      </div>
    </div>

    <div class="dl-card" style="margin-top:16px">
      <div class="dl-card-title">三步完成</div>
      <div class="steps"><div><span>01</span><b>导入你的材料</b><p>文件只留在当前页面内存，不会上传。</p></div><div><span>02</span><b>选择工具并编辑</b><p>字段、格式、节点和关系都由你控制。</p></div><div><span>03</span><b>下载真实结果</b><p>SVG、PNG、DOCX、CSV 或工程 JSON。</p></div></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { useWorkbenchStore } from "@/stores/workbench";
import { formatBytes, formatTime } from "@/api/http";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";

const router = useRouter();
const store = useWorkbenchStore();
const fileInput = ref<HTMLInputElement | null>(null);
const importing = ref(false);
const modules = [
  { path: "/documents", title: "文档工作台", description: "读取 DOCX、应用格式、保留复杂对象", icon: "Document" },
  { path: "/charts", title: "科研绘图", description: "CSV / XLSX 生成五类真实图表", icon: "TrendCharts" },
  { path: "/figures", title: "论文配图", description: "从你的方法文本生成可编辑矢量图", icon: "Picture" },
  { path: "/diagrams", title: "流程图", description: "Vue Flow 节点编辑与工程 JSON", icon: "Share" },
  { path: "/data-analysis", title: "数据分析", description: "描述统计、相关矩阵与直方图", icon: "DataAnalysis" },
  { path: "/tables", title: "三线表", description: "导入、编辑并导出规范表格", icon: "Grid" },
];
const taskLabel = (status: string) => ({ RUNNING: "处理中", SUCCEEDED: "已完成", FAILED: "失败", CANCELLED: "已取消" }[status] || status);

async function onFiles(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = Array.from(input.files || []);
  if (!files.length) return;
  importing.value = true;
  try { const added = await store.importFiles(files); ElMessage.success(`已在本地读取 ${added.length} 份文件`); }
  catch (error) { ElMessage.error(error instanceof Error ? error.message : "文件读取失败"); }
  finally { importing.value = false; input.value = ""; }
}

async function onDrop(event: DragEvent) {
  const files = Array.from(event.dataTransfer?.files || []);
  if (!files.length) return;
  importing.value = true;
  try { await store.importFiles(files); ElMessage.success("文件已导入当前会话"); }
  catch (error) { ElMessage.error(error instanceof Error ? error.message : "文件读取失败"); }
  finally { importing.value = false; }
}

function openFile(file: { name: string }) {
  const path = /\.docx$/i.test(file.name) ? "/documents" : /\.(csv|tsv|xlsx|xls)$/i.test(file.name) ? "/charts" : "/tables";
  void router.push(path);
}

async function loadSamples() {
  const csv = new File(["group,value,score\nA,12.5,0.8\nA,15.0,0.6\nB,9.5,0.4\nB,11.0,0.7\nC,18.0,0.9"], "wenxu-sample.csv", { type: "text/csv" });
  try { await store.importFiles([csv]); ElMessage.success("示例 CSV 已载入，可替换为你的文件"); } catch (error) { ElMessage.error(error instanceof Error ? error.message : "示例载入失败"); }
}

async function clearSession() {
  try {
    await ElMessageBox.confirm("将清除当前页面的文件、任务和流程图。已下载的文件不受影响。", "清空本次会话？", { type: "warning", confirmButtonText: "清空", cancelButtonText: "继续使用" });
    store.clearSession(); ElMessage.success("当前会话已清空");
  } catch { /* user cancelled */ }
}

function beforeUnload(event: BeforeUnloadEvent) {
  if (store.files.length || store.tasks.some((task) => task.status === "RUNNING")) { event.preventDefault(); event.returnValue = ""; }
}
onMounted(() => window.addEventListener("beforeunload", beforeUnload));
onBeforeUnmount(() => window.removeEventListener("beforeunload", beforeUnload));
</script>

<style scoped>
.import-card{display:flex;align-items:center;justify-content:space-between;gap:20px;padding:24px;border:1px dashed #a9c7e6;border-radius:var(--dl-radius-md);background:#f5faff}.import-card h2{margin:0 0 6px;font-size:17px}.import-card p{margin:0;color:var(--dl-text-secondary);font-size:12px}.module-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.module-card{display:flex;align-items:center;gap:12px;min-width:0;padding:16px;border:1px solid var(--dl-border);border-radius:10px;background:#fff;color:inherit;font:inherit;text-align:left;cursor:pointer}.module-card:hover{border-color:#a9c7e6;background:#f8fbff}.module-icon{width:42px;height:42px;flex:none;display:grid;place-items:center;border-radius:10px;background:#eaf3fc;color:var(--dl-primary)}.module-card>span:nth-child(2){display:flex;flex:1;min-width:0;flex-direction:column}.module-card b{font-size:13px}.module-card small{margin-top:5px;color:var(--dl-text-secondary);font-size:11px;line-height:1.5}.module-arrow{color:var(--dl-text-tertiary)}.session-list{max-height:320px;overflow:auto}.session-row{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:8px;align-items:center}.session-row .meta{grid-column:1}.task-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 0;border-bottom:1px solid var(--dl-border-subtle)}.task-row>div{display:flex;flex-direction:column}.task-row b{font-size:12px}.task-row small{margin-top:4px;color:var(--dl-text-secondary);font-size:10px}.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}.steps span{color:var(--dl-primary);font-size:11px;font-weight:700}.steps b{display:block;margin:8px 0 5px;font-size:13px}.steps p{margin:0;color:var(--dl-text-secondary);font-size:11px;line-height:1.6}@media(max-width:1000px){.module-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:640px){.import-card{align-items:flex-start;flex-direction:column}.module-grid,.steps{grid-template-columns:1fr}.session-row{grid-template-columns:minmax(0,1fr) auto}.session-row .el-button:last-child{grid-column:2}}
</style>
