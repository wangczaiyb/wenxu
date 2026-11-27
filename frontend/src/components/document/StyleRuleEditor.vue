<template>
  <div class="dl-col" style="gap: 10px">
    <div class="dl-card-title" style="margin: 0">
      格式规则配置
      <span class="dl-tag-row">
        <el-select v-model="addTarget" size="small" placeholder="添加样式目标" style="width: 150px" @change="onAdd">
          <el-option v-for="t in missingTargets" :key="t.key" :label="t.label" :value="t.key" />
        </el-select>
      </span>
    </div>

    <el-collapse v-model="openPanels">
      <el-collapse-item v-for="t in activeTargets" :key="t.key" :name="t.key">
        <template #title>
          <span class="target-title">
            {{ t.label }}
            <el-tag size="small" effect="plain" class="target-tag">{{ summarize(t.key) }}</el-tag>
          </span>
        </template>
        <div class="target-form" v-if="t.key !== 'full_page'">
          <div class="field">
            <span class="dl-label">中文字体</span>
            <el-select v-model="styleOf(t.key).font!.east_asia" size="small" clearable filterable allow-create style="width: 100%">
              <el-option v-for="f in CN_FONTS" :key="f" :label="f" :value="f" />
            </el-select>
          </div>
          <div class="field">
            <span class="dl-label">字号（pt）</span>
            <el-input-number v-model="styleOf(t.key).font!.size_pt" size="small" :min="5" :max="72" :step="0.5" style="width: 100%" />
          </div>
          <div class="field">
            <span class="dl-label">加粗</span>
            <el-switch v-model="styleOf(t.key).font!.bold" size="small" />
          </div>
          <div class="field">
            <span class="dl-label">对齐</span>
            <el-select v-model="styleOf(t.key).paragraph!.alignment" size="small" clearable style="width: 100%">
              <el-option label="左对齐" value="left" />
              <el-option label="居中" value="center" />
              <el-option label="右对齐" value="right" />
              <el-option label="两端对齐" value="justify" />
            </el-select>
          </div>
          <div class="field">
            <span class="dl-label">行距倍数</span>
            <el-input-number v-model="styleOf(t.key).paragraph!.line_spacing_multiple" size="small" :min="0.5" :max="5" :step="0.25" style="width: 100%" />
          </div>
          <div class="field">
            <span class="dl-label">首行缩进（字符）</span>
            <el-input-number v-model="styleOf(t.key).paragraph!.first_line_indent_chars" size="small" :min="0" :max="10" :step="0.5" style="width: 100%" />
          </div>
        </div>
        <div v-else class="target-form">
          <div class="field" v-if="ruleset.page">
            <span class="dl-label">纸张</span>
            <el-select v-model="ruleset.page.size" size="small" style="width: 100%">
              <el-option label="A4" value="A4" />
              <el-option label="A3" value="A3" />
              <el-option label="Letter" value="Letter" />
            </el-select>
          </div>
          <div class="field" v-if="ruleset.page">
            <span class="dl-label">上边距（mm）</span>
            <el-input-number v-model="ruleset.page.margin_top_mm" size="small" :min="0" :max="100" style="width: 100%" />
          </div>
          <div class="field" v-if="ruleset.page">
            <span class="dl-label">下边距（mm）</span>
            <el-input-number v-model="ruleset.page.margin_bottom_mm" size="small" :min="0" :max="100" style="width: 100%" />
          </div>
          <div class="field" v-if="ruleset.page">
            <span class="dl-label">左边距（mm）</span>
            <el-input-number v-model="ruleset.page.margin_left_mm" size="small" :min="0" :max="100" style="width: 100%" />
          </div>
          <div class="field" v-if="ruleset.page">
            <span class="dl-label">右边距（mm）</span>
            <el-input-number v-model="ruleset.page.margin_right_mm" size="small" :min="0" :max="100" style="width: 100%" />
          </div>
        </div>
        <div class="remove-row">
          <el-button size="small" text type="danger" @click="removeTarget(t.key)">移除该目标</el-button>
        </div>
      </el-collapse-item>
    </el-collapse>
    <div class="dl-muted">空值表示「未指定」，系统不会对未指定的属性做猜测或修改。</div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type { RuleSetConfig, StyleTargetConfig } from "@/types";

const ruleset = defineModel<RuleSetConfig>({ required: true });

const CN_FONTS = ["宋体", "黑体", "楷体", "仿宋", "微软雅黑", "思源宋体", "Times New Roman", "Arial"];
const TARGETS: { key: string; label: string }[] = [
  { key: "title", label: "论文标题" },
  { key: "heading_1", label: "一级标题" },
  { key: "heading_2", label: "二级标题" },
  { key: "heading_3", label: "三级标题" },
  { key: "body", label: "正文" },
  { key: "figure_caption", label: "图注" },
  { key: "table_caption", label: "表注" },
  { key: "table", label: "表格" },
  { key: "references", label: "参考文献" },
];

const openPanels = ref<string[]>([]);
const addTarget = ref("");

const activeTargets = computed(() => {
  const list = TARGETS.filter((t) => ruleset.value.styles && t.key in ruleset.value.styles);
  if (ruleset.value.page) list.push({ key: "full_page", label: "页面参数" });
  return list;
});

const missingTargets = computed(() => TARGETS.filter((t) => !ruleset.value.styles || !(t.key in ruleset.value.styles)));

function ensureStyle(key: string) {
  if (!ruleset.value.styles) ruleset.value.styles = {};
  if (!ruleset.value.styles[key]) ruleset.value.styles[key] = {};
  const s = ruleset.value.styles[key] as StyleTargetConfig;
  if (!s.font) s.font = {};
  if (!s.paragraph) s.paragraph = {};
  return s;
}

function onAdd(key: string) {
  if (!key) return;
  if (key === "full_page") {
    ruleset.value.page = ruleset.value.page || { size: "A4", margin_top_mm: 25, margin_bottom_mm: 25, margin_left_mm: 30, margin_right_mm: 25 };
  } else {
    ensureStyle(key);
    openPanels.value.push(key);
  }
  addTarget.value = "";
}

function styleOf(key: string): StyleTargetConfig {
  return ensureStyle(key);
}

function removeTarget(key: string) {
  if (key === "full_page") {
    ruleset.value.page = undefined;
    return;
  }
  delete ruleset.value.styles[key];
}

function summarize(key: string) {
  if (key === "full_page") {
    const p = ruleset.value.page;
    return p ? `${p.size || "A4"} · 上${p.margin_top_mm ?? "-"} 左${p.margin_left_mm ?? "-"}` : "未设置";
  }
  const s = ruleset.value.styles[key];
  if (!s) return "未设置";
  const parts: string[] = [];
  if (s.font?.east_asia) parts.push(s.font.east_asia);
  if (s.font?.size_pt) parts.push(`${s.font.size_pt}pt`);
  if (s.font?.bold) parts.push("加粗");
  if (s.paragraph?.alignment) {
    parts.push(({ left: "左", center: "居中", right: "右", justify: "两端" } as Record<string, string>)[s.paragraph.alignment] || s.paragraph.alignment);
  }
  if (s.paragraph?.line_spacing_multiple) parts.push(`${s.paragraph.line_spacing_multiple}倍行距`);
  return parts.join(" · ") || "未指定";
}

watch(
  ruleset,
  (rs) => {
    if (!rs) return;
    if (!rs.styles) rs.styles = {};
    for (const key of Object.keys(rs.styles)) {
      const s = rs.styles[key];
      if (!s.font) s.font = {};
      if (!s.paragraph) s.paragraph = {};
    }
  },
  { immediate: true },
);
</script>

<style scoped>
.target-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 600;
}

.target-tag {
  font-weight: 400;
}

.target-form {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px 12px;
}

.field {
  display: flex;
  flex-direction: column;
}

.page-fields {
  display: contents;
}

.remove-row {
  grid-column: 1 / -1;
  text-align: right;
}
</style>