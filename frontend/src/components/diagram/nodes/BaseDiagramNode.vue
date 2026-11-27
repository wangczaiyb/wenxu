<template>
  <div class="dl-node" :class="{ selected }" :style="rootStyle">
    <svg class="shape-layer" :viewBox="`0 0 ${w} ${h}`" preserveAspectRatio="none">
      <g v-html="shapeSvg" />
    </svg>
    <svg class="text-layer" :viewBox="`0 0 ${w} ${h}`">
      <text v-for="(line,index) in textLines" :key="index" :x="line.x" :y="line.y"
        :font-size="line.size" :font-weight="line.bold ? 700 : 400" :fill="textColor"
        :opacity="line.subtitle ? .78 : 1" :text-anchor="line.anchor">{{ line.text }}</text>
    </svg>
    <Handle id="left" type="target" :position="Position.Left" class="dl-handle" />
    <Handle id="right" type="source" :position="Position.Right" class="dl-handle" />
    <Handle id="top" type="target" :position="Position.Top" class="dl-handle" />
    <Handle id="bottom" type="source" :position="Position.Bottom" class="dl-handle" />
  </div>
</template>

<script setup lang="ts">
import { computed, inject, ref, type Ref } from "vue";
import { Handle, Position } from "@vue-flow/core";
import { nodeShapeSvg, nodeTextLayout } from "@/utils/diagramGeometry";
import { nodeDefaults, nodeTokens, themeById, type DiagramTheme } from "@/utils/diagramTheme";

const props = defineProps<{ data: any; selected?: boolean }>();
const theme = inject<Ref<DiagramTheme>>("diagramTheme", ref(themeById("academic")));

const defaults = computed(() => nodeDefaults(props.data.nodeType || "process"));
const w = computed(() => Number(props.data.width) || defaults.value.width);
const h = computed(() => Number(props.data.height) || defaults.value.height);
const tokens = computed(() => nodeTokens(theme.value, props.data.nodeType || "process"));
const textColor = computed(() => props.data.textColor || tokens.value.text);

const rootStyle = computed(() => ({
  width: `${w.value}px`,
  height: `${h.value}px`,
  fontFamily: props.data.fontFamily || theme.value.fontFamily,
  fontSize: `${Number(props.data.fontSize) || theme.value.fontSize}px`,
}));

const textLines = computed(() => nodeTextLayout(props.data.nodeType || "process", w.value, h.value, props.data, theme.value));
const shapeSvg = computed(() => nodeShapeSvg(props.data.nodeType || "process", w.value, h.value, props.data, theme.value));
</script>

<style scoped>
.dl-node {
  position: relative;
  width: 100%;
  height: 100%;
  box-sizing: border-box;
}

.shape-layer, .text-layer {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  overflow: visible;
}

.text-layer { pointer-events: none; font-family: inherit; }

.dl-node.selected .shape-layer, .text-layer {
  filter: drop-shadow(0 0 0 2px rgba(36, 91, 219, 0.28));
}

:deep(.dl-handle) {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #fff;
  border: 1.4px solid #245bdb;
  opacity: 0;
  transition: opacity 0.15s;
}

:deep(.vue-flow__node:hover .dl-handle),
:deep(.vue-flow__node.selected .dl-handle) {
  opacity: 1;
}
</style>