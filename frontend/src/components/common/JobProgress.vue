<template>
  <div v-if="job" class="job-box">
    <div class="job-head">
      <span class="job-type">{{ typeLabel }}</span>
      <el-tag size="small" :type="tagType">{{ statusLabel }}</el-tag>
    </div>
    <el-progress
      :percentage="job.status === 'SUCCEEDED' ? 100 : Math.max(job.progress || 0, running ? 3 : 0)"
      :status="progressStatus"
      :stroke-width="8"
    />
    <div v-if="job.error_message" class="job-err">{{ job.error_message }}</div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import type { JobInfo } from "@/types";

const props = defineProps<{ job: JobInfo | null; typeLabel?: string }>();

const running = computed(() => ["QUEUED", "RUNNING", "CREATED"].includes(props.job?.status || ""));

const statusLabel = computed(() => {
  const map: Record<string, string> = {
    CREATED: "已创建",
    QUEUED: "排队中",
    RUNNING: "处理中",
    WAITING_CONFIRMATION: "待确认",
    SUCCEEDED: "已完成",
    FAILED: "失败",
    CANCELLED: "已取消",
  };
  return map[props.job?.status || ""] || props.job?.status || "";
});

const tagType = computed(() => {
  const map: Record<string, string> = {
    QUEUED: "info",
    RUNNING: "warning",
    WAITING_CONFIRMATION: "warning",
    SUCCEEDED: "success",
    FAILED: "danger",
    CANCELLED: "info",
  };
  return (map[props.job?.status || ""] || "info") as any;
});

const progressStatus = computed(() => {
  if (props.job?.status === "SUCCEEDED") return "success";
  if (props.job?.status === "FAILED") return "exception";
  return undefined;
});
</script>

<style scoped>
.job-box {
  background: #f7f9fc;
  border: 1px solid var(--dl-border);
  border-radius: 8px;
  padding: 10px 12px;
}

.job-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.job-type {
  font-size: 12px;
  color: var(--dl-text-secondary);
}

.job-err {
  margin-top: 8px;
  font-size: 12px;
  color: var(--dl-danger);
  word-break: break-all;
}
</style>