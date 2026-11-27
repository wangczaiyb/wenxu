<template>
  <div class="dl-page">
    <PageHeader title="论文配图" description="本地规则解析用户内容 · 可编辑模块与关系 · 真实 SVG / PNG 导出">
      <template #actions>
        <el-button :disabled="!modules.length" @click="enterEditor">进入节点编辑器</el-button>
        <el-dropdown :disabled="!modules.length" @command="exportImage">
          <el-button :disabled="!modules.length"><el-icon style="margin-right:4px"><Download /></el-icon>导出图形</el-button>
          <template #dropdown><el-dropdown-item command="svg">SVG 矢量</el-dropdown-item><el-dropdown-item command="png">PNG 位图</el-dropdown-item></template>
        </el-dropdown>
      </template>
    </PageHeader>

    <el-alert title="本地规则模式" description="仅根据你输入的文本提取模块和顺序，不调用大模型、不上传原文，也不生成实验结论。所有模块和关系都可继续编辑。" type="info" :closable="false" show-icon style="margin-bottom:16px" />

    <div class="figure-grid">
      <aside class="dl-col">
        <div class="dl-card">
          <div class="dl-card-title">研究内容</div>
          <label class="import-label">导入 TXT / DOCX<input type="file" accept=".txt,.docx" @change="importText" /></label>
          <el-input v-model="title" placeholder="配图名称" style="margin:12px 0" />
          <el-input v-model="sourceText" type="textarea" :rows="10" maxlength="24000" show-word-limit placeholder="粘贴摘要或方法。建议每行一个模块，使用「模块名：说明」；也可写 A → B。" />
          <el-button type="primary" style="width:100%;margin-top:12px" :disabled="!sourceText.trim()" @click="analyze">解析内容并生成</el-button>
        </div>
        <div class="dl-card">
          <div class="dl-card-title">构图与视觉</div>
          <el-form label-position="top" size="small">
            <el-form-item label="布局方向"><el-select v-model="direction" style="width:100%"><el-option v-for="d in directions" :key="d.value" :label="d.label" :value="d.value" /></el-select></el-form-item>
            <el-form-item label="配色"><el-select v-model="palette" style="width:100%"><el-option v-for="p in FIGURE_PALETTES" :key="p.id" :label="p.name" :value="p.id" /></el-select></el-form-item>
            <el-form-item label="画布比例"><el-select v-model="aspect" style="width:100%"><el-option label="16:9 横向" :value="16/9" /><el-option label="4:3 标准" :value="4/3" /><el-option label="1:1 方形" :value="1" /><el-option label="3:4 纵向" :value="3/4" /></el-select></el-form-item>
            <el-form-item label="印刷宽度 / mm"><el-input-number v-model="widthMm" :min="40" :max="300" :step="5" style="width:100%" /></el-form-item>
            <el-form-item label="PNG DPI"><el-select v-model="dpi" style="width:100%"><el-option v-for="n in [150,300,600]" :key="n" :label="`${n} DPI`" :value="n" /></el-select></el-form-item>
          </el-form>
          <div class="dl-muted">PNG 尺寸：{{ pixelWidth }} × {{ Math.round(pixelWidth / aspect) }} px</div>
        </div>
      </aside>

      <main class="dl-col">
        <div class="dl-card preview-card">
          <div class="preview-head"><b>{{ title || "未命名配图" }}</b><span class="dl-muted">{{ modules.length }} 个模块 · {{ relations.length }} 条关系</span></div>
          <div v-if="svgUrl" class="figure-preview"><img :src="svgUrl" alt="根据当前内容生成的矢量配图" /></div>
          <EmptyState v-else text="输入你的研究内容后生成配图" hint="这里不会使用固定示例替换你的输入" />
        </div>
        <div v-if="notices.length" class="dl-card"><el-alert v-for="notice in notices" :key="notice" :title="notice" type="warning" :closable="false" /></div>
        <div v-if="modules.length" class="dl-card">
          <div class="dl-card-title">模块与关系</div>
          <div v-for="(module,index) in modules" :key="module.id" class="module-row">
            <span>{{ index + 1 }}</span>
            <el-input v-model="module.label" placeholder="模块名称" />
            <el-input v-model="module.subtitle" placeholder="说明" />
            <el-select v-model="module.role" style="width:105px"><el-option v-for="role in roleOptions" :key="role" :label="role" :value="role" /></el-select>
            <el-checkbox v-model="module.emphasis" aria-label="强调此模块" />
            <el-button text type="danger" :disabled="modules.length <= 2" @click="removeModule(index)">删除</el-button>
          </div>
          <el-button text :disabled="modules.length >= 24" @click="addModule">＋ 添加模块</el-button>
          <label class="dl-label" style="display:block;margin-top:12px">有向关系（模块编号，例如 1→2, 2→3）</label>
          <el-input v-model="relationsText" placeholder="留空则按模块顺序连接" />
          <el-button type="primary" style="margin-top:12px" @click="applyRelations">应用关系并更新</el-button>
        </div>
        <div v-if="modules.length" class="dl-card">
          <div class="dl-card-title">生成提示词 <el-button size="small" @click="downloadPrompt">下载 TXT</el-button></div>
          <el-input :model-value="prompt" type="textarea" :rows="10" readonly />
        </div>
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { buildDiagramSvg } from "@/utils/diagramExport";
import { themeById } from "@/utils/diagramTheme";
import { downloadBlob, downloadText, safeFileName } from "@/utils/download";
import { useWorkbenchStore } from "@/stores/workbench";
import { buildFigurePrompt, extractLocalText, FIGURE_PALETTES, layoutFigureGraph, parseMethodText, type FigureModule, type FigureRelation, type LayoutDirection } from "@/runtime/figure";
import PageHeader from "@/components/common/PageHeader.vue";
import EmptyState from "@/components/common/EmptyState.vue";

const router = useRouter();
const store = useWorkbenchStore();
const title = ref("论文方法概览");
const sourceText = ref("");
const modules = ref<FigureModule[]>([]);
const relations = ref<FigureRelation[]>([]);
const relationsText = ref("");
const notices = ref<string[]>([]);
const direction = ref<LayoutDirection>("TB");
const palette = ref("academic");
const aspect = ref(16 / 9);
const widthMm = ref(180);
const dpi = ref(300);
const svgUrl = ref("");
const roleOptions = ["input", "process", "model", "output", "database", "decision"];
const directions = [{ label: "自上而下", value: "TB" as const }, { label: "自左向右", value: "LR" as const }, { label: "自下而上", value: "BT" as const }, { label: "自右向左", value: "RL" as const }];
const pixelWidth = computed(() => Math.round(widthMm.value / 25.4 * dpi.value));
const prompt = computed(() => buildFigurePrompt(sourceText.value, modules.value, relations.value, direction.value, palette.value, widthMm.value, aspect.value, dpi.value));
const currentGraph = () => layoutFigureGraph(modules.value, relations.value, direction.value, palette.value);
const svg = computed(() => {
  if (!modules.value.length) return "";
  const graph = currentGraph();
  const built = buildDiagramSvg(graph.nodes, graph.edges, { theme: themeById(palette.value), title: title.value });
  return built?.svg || "";
});

watch(svg, (value) => {
  if (svgUrl.value) URL.revokeObjectURL(svgUrl.value);
  svgUrl.value = value ? URL.createObjectURL(new Blob([value], { type: "image/svg+xml;charset=utf-8" })) : "";
});
watch([direction, palette, widthMm, aspect, dpi], () => { /* svg computed refreshes the real preview */ });

function analyze() {
  try {
    const result = parseMethodText(sourceText.value);
    modules.value = result.modules;
    relations.value = result.relations;
    notices.value = result.notices;
    relationsText.value = result.relations.map((relation) => `${modules.value.findIndex((item) => item.id === relation.source) + 1}→${modules.value.findIndex((item) => item.id === relation.target) + 1}`).join(", ");
    if (!modules.value.length) ElMessage.warning("未识别到模块，请补充内容");
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : "内容解析失败");
  }
}

function applyRelations() {
  if (!relationsText.value.trim()) {
    relations.value = modules.value.slice(1).map((module, index) => ({ id: `relation-${index + 1}`, source: modules.value[index].id, target: module.id, label: "" }));
  } else {
    const next: FigureRelation[] = [];
    relationsText.value.split(/[,，;；\n]+/).forEach((part) => {
      const match = part.trim().match(/^(\d+)\s*(?:→|->|>)\s*(\d+)$/);
      if (!match) throw new Error(`无法识别关系：${part}，请使用 1→2`);
      const sourceIndex = Number(match[1]) - 1, targetIndex = Number(match[2]) - 1;
      if (!modules.value[sourceIndex] || !modules.value[targetIndex] || sourceIndex === targetIndex) throw new Error(`关系编号无效：${part}`);
      next.push({ id: `relation-${next.length + 1}`, source: modules.value[sourceIndex].id, target: modules.value[targetIndex].id, label: "" });
    });
    relations.value = next;
  }
  ElMessage.success("关系已应用");
}

async function importText(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  try { sourceText.value = await extractLocalText(file); } catch (error) { ElMessage.error(error instanceof Error ? error.message : "文本读取失败"); }
  finally { input.value = ""; }
}

function addModule() {
  modules.value.push({ id: `module-${Date.now()}`, label: "新模块", subtitle: "", role: "process", emphasis: false });
}

function removeModule(index: number) {
  const id = modules.value[index].id;
  modules.value.splice(index, 1);
  relations.value = relations.value.filter((relation) => relation.source !== id && relation.target !== id);
  relationsText.value = relations.value.map((relation) => `${modules.value.findIndex((item) => item.id === relation.source) + 1}→${modules.value.findIndex((item) => item.id === relation.target) + 1}`).join(", ");
}

async function exportImage(format: string) {
  if (!svg.value) return;
  try {
    if (format === "svg") {
      downloadBlob(new Blob([svg.value], { type: "image/svg+xml;charset=utf-8" }), `${safeFileName(title.value, "figure")}.svg`);
    } else {
      const width = pixelWidth.value, height = Math.round(width / aspect.value);
      if (width * height > 50_000_000) throw new Error("位图尺寸超过 5000 万像素，请降低 DPI 或印刷宽度");
      const image = new Image();
      const url = URL.createObjectURL(new Blob([svg.value], { type: "image/svg+xml" }));
      await new Promise<void>((resolve, reject) => { image.onload = () => resolve(); image.onerror = () => reject(new Error("SVG 栅格化失败")); image.src = url; });
      const canvas = document.createElement("canvas"); canvas.width = width; canvas.height = height;
      const context = canvas.getContext("2d"); if (!context) throw new Error("浏览器不支持 Canvas 2D");
      context.fillStyle = "#fff"; context.fillRect(0, 0, width, height); context.drawImage(image, 0, 0, width, height); URL.revokeObjectURL(url);
      const blob = await new Promise<Blob>((resolve, reject) => canvas.toBlob((value) => value ? resolve(value) : reject(new Error("PNG 编码失败")), "image/png"));
      downloadBlob(blob, `${safeFileName(title.value, "figure")}-${dpi.value}dpi.png`);
    }
  } catch (error) { ElMessage.error(error instanceof Error ? error.message : "导出失败"); }
}

function enterEditor() {
  if (!modules.value.length) return;
  const graph = { ...currentGraph(), figure_studio: { title: title.value, source_text: sourceText.value, modules: modules.value.map((module) => ({ ...module })), relations: relations.value.map((relation) => ({ ...relation })), direction: direction.value, palette: palette.value, width_mm: widthMm.value, aspect: aspect.value, dpi: dpi.value } };
  const saved = store.saveDiagram(title.value, graph);
  void router.push({ path: "/diagrams", query: { id: saved.id } });
}

function downloadPrompt() { downloadText(prompt.value, `${safeFileName(title.value, "figure")}-prompt.txt`); }
onBeforeUnmount(() => { if (svgUrl.value) URL.revokeObjectURL(svgUrl.value); });
</script>

<style scoped>
.figure-grid{display:grid;grid-template-columns:320px minmax(0,1fr);gap:16px;align-items:start}.import-label{display:inline-block;color:var(--dl-primary);font-size:12px;cursor:pointer}.import-label input{display:none}.preview-card{padding:14px}.preview-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:12px}.figure-preview{padding:20px;background:#f3f5f7;border-radius:10px;min-height:320px;display:flex;align-items:center;justify-content:center}.figure-preview img{display:block;width:100%;max-height:620px;object-fit:contain;background:#fff}.module-row{display:grid;grid-template-columns:24px minmax(100px,1fr) minmax(120px,1.3fr) 105px 28px 52px;gap:7px;align-items:center;margin-bottom:8px}.module-row>span{font-size:11px;color:var(--dl-text-secondary)}@media(max-width:1000px){.figure-grid{grid-template-columns:1fr}.module-row{grid-template-columns:20px 1fr 1fr 95px 25px 45px}}@media(max-width:640px){.module-row{grid-template-columns:20px 1fr 90px 24px 44px}.module-row :nth-child(3){grid-column:2/4}.preview-head{align-items:flex-start;flex-direction:column}}
</style>
