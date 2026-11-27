<template>
  <div class="figure-stage" ref="stageRef" :class="{ dragging }">
    <div class="toolbar">
      <span class="hint">{{ hint }}</span>
      <span class="spacer" />
      <button class="tool" title="缩小" @click="zoomBy(0.85)">−</button>
      <span class="zoom">{{ Math.round(zoom * 100) }}%</span>
      <button class="tool" title="放大" @click="zoomBy(1.18)">+</button>
      <button class="tool wide" title="适应宽度" @click="fit">适应</button>
    </div>
    <div
      class="viewport"
      ref="viewportRef"
      @wheel.prevent="onWheel"
      @mousedown="startDrag"
      @mousemove="onDrag"
      @mouseup="endDrag"
      @mouseleave="endDrag"
    >
      <img
        v-if="src"
        :src="src"
        class="figure"
        :style="{ transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})` }"
        alt="图表预览"
        draggable="false"
      />
      <div v-else class="empty">
        <el-icon :size="30"><Picture /></el-icon>
        <div style="margin-top: 8px">生成后在此预览真实渲染结果</div>
        <div class="dl-muted" style="margin-top: 4px">支持滚轮缩放、拖拽平移</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import { Picture } from "@element-plus/icons-vue";

const props = defineProps<{ src: string; hint?: string }>();

const stageRef = ref<HTMLDivElement>();
const viewportRef = ref<HTMLDivElement>();
const zoom = ref(1);
const pan = ref({ x: 0, y: 0 });
const dragging = ref(false);
let start = { x: 0, y: 0, px: 0, py: 0 };

function zoomBy(factor: number) {
  zoom.value = Math.min(4, Math.max(0.2, zoom.value * factor));
}

function fit() {
  zoom.value = 1;
  pan.value = { x: 0, y: 0 };
}

function onWheel(e: WheelEvent) {
  const factor = e.deltaY < 0 ? 1.08 : 0.92;
  zoom.value = Math.min(4, Math.max(0.2, zoom.value * factor));
}

function startDrag(e: MouseEvent) {
  dragging.value = true;
  start = { x: e.clientX, y: e.clientY, px: pan.value.x, py: pan.value.y };
}

function onDrag(e: MouseEvent) {
  if (!dragging.value) return;
  pan.value = { x: start.px + (e.clientX - start.x), y: start.py + (e.clientY - start.y) };
}

function endDrag() {
  dragging.value = false;
}

watch(
  () => props.src,
  () => {
    fit();
  },
);
</script>

<style scoped>
.figure-stage {
  border: 1px solid var(--dl-border);
  border-radius: 10px;
  background: #f8fafc;
  overflow: hidden;
}

.figure-stage.dragging .viewport {
  cursor: grabbing;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 10px;
  border-bottom: 1px solid var(--dl-border);
  background: #fff;
  font-size: 12px;
  color: var(--dl-text-secondary);
}

.spacer {
  flex: 1;
}

.tool {
  border: 1px solid var(--dl-border);
  background: #fff;
  border-radius: 6px;
  width: 26px;
  height: 24px;
  cursor: pointer;
  color: var(--dl-text);
  font-size: 13px;
  line-height: 1;
}

.tool.wide {
  width: auto;
  padding: 0 8px;
  font-size: 12px;
}

.tool:hover {
  border-color: var(--dl-primary);
  color: var(--dl-primary);
}

.zoom {
  min-width: 44px;
  text-align: center;
  font-variant-numeric: tabular-nums;
}

.viewport {
  height: 520px;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: grab;
  background: repeating-conic-gradient(#f1f5f9 0% 25%, #ffffff 0% 50%) 50% / 24px 24px;
}

.figure {
  max-width: 92%;
  max-height: calc(100% - 28px);
  width: auto;
  height: auto;
  transform-origin: center center;
  box-shadow: 0 4px 18px rgba(23, 43, 77, 0.1);
  background: #fff;
  user-select: none;
}

.empty {
  margin: auto;
  text-align: center;
  color: var(--dl-text-secondary);
  font-size: 13px;
}
</style>