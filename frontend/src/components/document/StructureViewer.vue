<template>
  <div class="dl-col">
    <div class="dl-card">
      <div class="dl-card-title">
        文档结构
        <span class="dl-muted">
          段落 {{ structure.stats.paragraphs }} · 标题 {{ structure.stats.headings }} · 图片 {{ structure.stats.images }} · 表格
          {{ structure.stats.tables }}
        </span>
      </div>
      <div class="dl-tag-row" style="margin-bottom: 10px">
        <el-tag size="small" effect="plain">纸张 {{ structure.page.size }}</el-tag>
        <el-tag size="small" effect="plain">{{ structure.page.orientation === "landscape" ? "横向" : "纵向" }}</el-tag>
        <el-tag size="small" effect="plain">上 {{ structure.page.margin_top_mm }}mm</el-tag>
        <el-tag size="small" effect="plain">下 {{ structure.page.margin_bottom_mm }}mm</el-tag>
        <el-tag size="small" effect="plain">左 {{ structure.page.margin_left_mm }}mm</el-tag>
        <el-tag size="small" effect="plain">右 {{ structure.page.margin_right_mm }}mm</el-tag>
        <el-tag size="small" :type="structure.has_header ? 'success' : 'info'" effect="plain">
          页眉{{ structure.has_header ? "有" : "无" }}
        </el-tag>
        <el-tag size="small" :type="structure.has_footer ? 'success' : 'info'" effect="plain">
          页脚{{ structure.has_footer ? "有" : "无" }}
        </el-tag>
      </div>
      <el-alert v-if="structure.preview_note" :title="structure.preview_note" type="info" :closable="false" show-icon style="margin-bottom: 10px" />
      <el-alert v-for="(w, i) in structure.warnings" :key="i" :title="w" type="warning" :closable="false" show-icon style="margin-bottom: 8px" />

      <div v-if="selected" class="selected-panel">
        <div class="dl-card-title" style="margin-bottom: 8px">
          元素 {{ selected.element_id }} 详情
          <el-button text size="small" @click="emit('select', null)">关闭</el-button>
        </div>
        <div class="dl-kv">
          <span class="k">识别类型</span><span class="v">{{ typeLabel(selected.element_type) }}</span>
          <span class="k">识别依据</span><span class="v">{{ selected.recognition_basis }}</span>
          <span class="k">置信度</span>
          <span class="v">
            <el-tag size="small" :type="confidenceTag(selected.recognition_confidence)">
              {{ confidenceLabel(selected.recognition_confidence) }}
            </el-tag>
          </span>
          <span class="k">样式 ID</span><span class="v dl-mono">{{ selected.style_id || "（无显式样式）" }}</span>
          <span class="k">字体</span>
          <span class="v">
            中文 {{ selected.effective_style.font.east_asia || "未知" }} ／ 西文
            {{ selected.effective_style.font.latin || "未知" }} ／ {{ selected.effective_style.font.size_pt ?? "未知" }}pt
            <span v-if="selected.effective_style.font.bold">／ 加粗</span>
          </span>
          <span class="k">段落</span>
          <span class="v">
            {{ alignmentLabel(selected.effective_style.paragraph.alignment) }} ／ 行距
            {{ selected.effective_style.paragraph.line_spacing_multiple ?? selected.effective_style.paragraph.line_spacing_pt ?? "未知" }}
            ／ 首行缩进 {{ selected.effective_style.paragraph.first_line_indent_chars ?? 0 }} 字符
          </span>
          <span class="k">内容</span><span class="v">{{ selected.text || "（无文本）" }}</span>
        </div>
        <div v-if="!selected.has_complex_objects" class="correct-row">
          <span class="dl-muted">人工修正类型：</span>
          <el-select v-model="correctType" size="small" style="width: 160px">
            <el-option v-for="t in correctTargets" :key="t.value" :label="t.label" :value="t.value" />
          </el-select>
          <el-button size="small" type="primary" :loading="correcting" @click="doCorrect">保存修正</el-button>
        </div>
        <el-alert v-else title="该段落包含公式或域代码，系统不会自动修改其格式" type="info" :closable="false" style="margin-top: 8px" />
      </div>

      <div class="element-list">
        <div
          v-for="el in structure.elements"
          :key="el.element_id"
          class="dl-el-line"
          :class="{ active: selected?.element_id === el.element_id }"
          @click="emit('select', el)"
        >
          <span class="dl-element-type">{{ shortType(el.element_type) }}</span>
          <span class="el-text">{{ el.text || (el.element_type === "figure" ? "［图片］" : el.element_type === "table" ? "［表格］" : "（空段落）") }}</span>
          <el-tag v-if="el.recognition_confidence === 'low' && el.element_type.startsWith('heading')" size="small" type="warning" effect="plain" style="margin-left: 6px">
            低置信
          </el-tag>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import { ElMessage } from "element-plus";
import type { StructureElement, StructureResult } from "@/types";
import { documentApi } from "@/api";

const props = defineProps<{ structure: StructureResult; fileId: string; selected: StructureElement | null }>();
const emit = defineEmits<{
  (e: "select", el: StructureElement | null): void;
  (e: "corrected", structure: StructureResult): void;
}>();

const correctType = ref("body");
const correcting = ref(false);

const correctTargets = [
  { value: "title", label: "标题" },
  { value: "heading_1", label: "一级标题" },
  { value: "heading_2", label: "二级标题" },
  { value: "heading_3", label: "三级标题" },
  { value: "body", label: "正文" },
  { value: "figure_caption", label: "图注" },
  { value: "table_caption", label: "表注" },
  { value: "references", label: "参考文献" },
  { value: "figure", label: "图片" },
  { value: "empty", label: "空段落" },
];

const TYPE_LABELS: Record<string, string> = {
  title: "标题",
  heading_1: "一级标题",
  heading_2: "二级标题",
  heading_3: "三级标题",
  body: "正文",
  figure: "图片",
  figure_caption: "图注",
  table: "表格",
  table_caption: "表注",
  references: "参考文献",
  empty: "空段落",
};

const SHORT_LABELS: Record<string, string> = {
  title: "标题",
  heading_1: "H1",
  heading_2: "H2",
  heading_3: "H3",
  body: "正文",
  figure: "图",
  figure_caption: "图注",
  table: "表",
  table_caption: "表注",
  references: "文献",
  empty: "空",
};

const typeLabel = (t: string) => TYPE_LABELS[t] || t;
const shortType = (t: string) => SHORT_LABELS[t] || t;

function confidenceTag(c: string) {
  return c === "high" ? "success" : c === "medium" ? "warning" : "danger";
}
function confidenceLabel(c: string) {
  return c === "high" ? "高" : c === "medium" ? "中" : "低";
}
function alignmentLabel(a?: string | null) {
  return ({ left: "左对齐", center: "居中", right: "右对齐", justify: "两端对齐" } as Record<string, string>)[a || ""] || a || "左对齐";
}

watch(
  () => props.selected,
  (el) => {
    if (el) correctType.value = el.element_type;
  },
);

async function doCorrect() {
  if (!props.selected) return;
  correcting.value = true;
  try {
    const updated = await documentApi.correct(props.fileId, props.selected.element_id, correctType.value);
    ElMessage.success("已保存人工修正");
    const fixed = updated.elements.find((e) => e.element_id === props.selected?.element_id) || null;
    emit("select", fixed);
    emit("corrected", updated);
  } finally {
    correcting.value = false;
  }
}
</script>

<style scoped>
.selected-panel {
  background: #f7f9fc;
  border: 1px solid var(--dl-border);
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 12px;
}

.correct-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
}

.element-list {
  max-height: 46vh;
  overflow: auto;
  border-top: 1px solid var(--dl-border);
  padding-top: 8px;
}

.el-text {
  word-break: break-all;
}
</style>