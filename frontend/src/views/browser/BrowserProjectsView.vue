<template>
  <div class="dl-page">
    <PageHeader title="当前会话" description="浏览器评审版不建立服务端项目；导入的文件统称为本次会话材料">
      <template #actions><el-button type="primary" @click="router.push('/dashboard')">返回工作台导入</el-button></template>
    </PageHeader>
    <el-alert title="项目数据仅保存在当前页面内存中" description="刷新或关闭页面后清空，不会与其他评委共享。" type="info" :closable="false" show-icon />
    <div class="dl-card" style="margin-top:16px"><div class="dl-card-title">会话文件</div><EmptyState v-if="!store.files.length" text="暂无文件" /><div v-else class="dl-col"><div v-for="file in store.files" :key="file.id" class="dl-list-item"><div class="name">{{ file.name }}</div><div class="meta">{{ formatBytes(file.size) }} · {{ formatTime(file.createdAt) }}</div><el-button size="small" text @click="store.removeFile(file.id)">移除</el-button></div></div></div>
    <div class="dl-card" style="margin-top:16px"><div class="dl-card-title">会话流程图</div><EmptyState v-if="!store.diagramsState.length" text="暂无流程图" /><div v-else class="dl-col"><div v-for="item in store.diagramsState" :key="item.id" class="dl-list-item"><div class="name">{{ item.name }}</div><div class="meta">{{ item.graph_data.nodes?.length || 0 }} 个节点</div><el-button size="small" text type="primary" @click="router.push({path:'/diagrams',query:{id:item.id}})">打开</el-button></div></div></div>
  </div>
</template>
<script setup lang="ts">
import { useRouter } from "vue-router";
import { useWorkbenchStore } from "@/stores/workbench";
import { formatBytes, formatTime } from "@/api/http";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";
const store=useWorkbenchStore(),router=useRouter();
</script>
