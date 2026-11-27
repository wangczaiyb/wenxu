<template>
  <div class="dl-page">
    <PageHeader title="设置" description="浏览器评审模式的运行信息与本次会话管理" />
    <div class="dl-grid-2">
      <div class="dl-card">
        <div class="dl-card-title">运行模式</div>
        <div class="dl-kv"><span class="k">模式</span><span class="v"><el-tag type="success">浏览器本地处理</el-tag></span><span class="k">登录</span><span class="v">不需要</span><span class="k">文件上传</span><span class="v">关闭</span><span class="k">服务端数据库</span><span class="v">不使用</span><span class="k">持久化存储</span><span class="v">不使用 localStorage / IndexedDB / sessionStorage</span><span class="k">数据生命周期</span><span class="v">仅当前页面内存，刷新或关闭后清空</span></div>
        <el-alert title="文件在浏览器本地处理，刷新后清空；请及时下载结果。" type="info" :closable="false" show-icon style="margin-top:14px" />
      </div>
      <div class="dl-card">
        <div class="dl-card-title">本次会话</div>
        <div class="dl-stat-grid"><div class="dl-stat"><div class="label">文件</div><div class="value">{{ store.files.length }}</div></div><div class="dl-stat"><div class="label">任务</div><div class="value">{{ store.tasks.length }}</div></div><div class="dl-stat"><div class="label">流程图</div><div class="value">{{ store.diagramsState.length }}</div></div></div>
        <el-button type="danger" plain :disabled="!store.files.length && !store.tasks.length && !store.diagramsState.length" @click="clear">清空本次会话</el-button>
        <div class="dl-muted" style="margin-top:14px;line-height:1.8">正式服务版的账号、数据库与 Worker 代码仍保留在服务端运行模式中。本页面不会查询登录状态、健康检查或模型配置。</div>
      </div>
      <div class="dl-card">
        <div class="dl-card-title">支持与边界</div>
        <div class="dl-muted" style="line-height:1.9">· CSV / XLSX：SheetJS 0.20.3 本地解析<br>· DOCX：JSZip + OOXML 原位修改，保留原包内容<br>· 图形：ECharts / Vue Flow 与真实 SVG、PNG 编码<br>· 复杂公式、域代码和嵌入对象：跳过并报告<br>· PDF / TIFF：浏览器评审版不提供，避免伪造格式<br>· 配图：本地规则解析，不冒充大模型语义分析</div>
      </div>
    </div>
  </div>
</template>
<script setup lang="ts">
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { useWorkbenchStore } from "@/stores/workbench";
import PageHeader from "@/components/common/PageHeader.vue";
const store = useWorkbenchStore(); const router = useRouter();
async function clear(){try{await ElMessageBox.confirm("清除当前页面的文件、任务和流程图？","清空会话",{type:"warning"});store.clearSession();ElMessage.success("已清空");await router.push("/dashboard");}catch{/* cancelled */}}
</script>
