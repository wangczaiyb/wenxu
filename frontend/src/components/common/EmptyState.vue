<template>
  <div class="dl-empty">
    <span class="empty-icon" aria-hidden="true"><el-icon :size="26"><Box /></el-icon></span>
    <div class="empty-title">{{ text }}</div>
    <div v-if="hint" class="dl-muted empty-hint">{{ hint }}</div>
    <div v-if="$slots.default" class="empty-action"><slot /></div>
  </div>
</template>

<script setup lang="ts">
withDefaults(defineProps<{ text?: string; hint?: string }>(), { text: "暂无数据" });
</script>

<style scoped>
.dl-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 36px 20px;
  text-align: center;
}
.empty-icon { width: 52px; height: 52px; display: grid; place-items: center; border-radius: 14px; background: #f0f2f5; color: #777780; }
.empty-title { margin-top: 14px; color: #45454d; font-size: 14px; font-weight: 550; }
.empty-hint { max-width: 360px; margin-top: 6px; line-height: 1.7; }
.empty-action { margin-top: 16px; }
</style>