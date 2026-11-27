<template>
  <div class="dl-page">
    <PageHeader title="本地助手" description="基于当前会话文件的确定性导航与摘要，不调用大模型" />
    <div class="dl-grid-2"><div class="dl-card"><div class="dl-card-title">会话摘要</div><EmptyState v-if="!store.files.length" text="尚未导入文件" hint="先回到工作台导入 CSV、XLSX 或 DOCX" /><div v-else class="dl-muted" style="line-height:2">当前会话共有 {{ store.files.length }} 份文件：<br>数据文件 {{ store.dataFiles.length }} 份，DOCX {{ store.documentFiles.length }} 份。<br>所有内容仅在本页内存中。</div><div class="quick-links"><el-button v-for="link in links" :key="link.path" @click="router.push(link.path)">{{ link.label }}</el-button></div></div>
    <div class="dl-card"><div class="dl-card-title">可用规则</div><div class="dl-muted" style="line-height:2">输入“绘图”“流程图”“文档”“三线表”或“统计”可跳转到对应工具。<br>本助手只执行本地规则和导航，不会声称理解论文或生成科研结论。</div></div></div>
  </div>
</template>
<script setup lang="ts">
import { useRouter } from "vue-router";
import { useWorkbenchStore } from "@/stores/workbench";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";
const store=useWorkbenchStore(),router=useRouter();
const links=[{path:"/charts",label:"科研绘图"},{path:"/diagrams",label:"流程图"},{path:"/documents",label:"文档"},{path:"/tables",label:"三线表"},{path:"/data-analysis",label:"统计分析"}];
</script>
<style scoped>.quick-links{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}</style>
