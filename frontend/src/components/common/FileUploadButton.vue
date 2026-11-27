<template>
  <el-button :type="type" :plain="plain" :loading="uploading" :size="size" :disabled="disabled" @click="pick">
    <el-icon style="margin-right: 4px"><Upload /></el-icon>
    {{ label }}
  </el-button>
  <input
    ref="inputRef"
    type="file"
    :accept="accept"
    aria-label="选择上传文件"
    tabindex="-1"
    style="position: absolute; width: 1px; height: 1px; opacity: 0; overflow: hidden"
    @change="onChange"
  />
</template>

<script setup lang="ts">
import { ref } from "vue";
import { ElMessage } from "element-plus";
import { fileApi } from "@/api";
import type { FileItem } from "@/types";

const props = withDefaults(
  defineProps<{
    label?: string;
    accept?: string;
    projectId?: string;
    type?: "primary" | "success" | "warning" | "info" | "danger" | "default";
    plain?: boolean;
    size?: "large" | "default" | "small";
    disabled?: boolean;
  }>(),
  { label: "上传文件", accept: ".docx,.csv,.xlsx", type: "primary", size: "default", plain: false },
);

const emit = defineEmits<{ (e: "uploaded", file: FileItem): void }>();

const inputRef = ref<HTMLInputElement>();
const uploading = ref(false);

function pick() {
  inputRef.value?.click();
}

async function onChange(e: Event) {
  const input = e.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = "";
  if (!file) return;
  uploading.value = true;
  try {
    const uploaded = await fileApi.upload(file, props.projectId);
    ElMessage.success(`已上传：${uploaded.original_name}`);
    emit("uploaded", uploaded);
  } catch {
    // interceptor already showed the error
  } finally {
    uploading.value = false;
  }
}
</script>