<template>
  <g class="dl-edge">
    <path
      class="edge-visible"
      :d="path"
      fill="none"
      :stroke="stroke"
      :stroke-width="strokeWidth"
      :stroke-dasharray="dashed ? '6 4' : undefined"
      :marker-end="markerEnd"
      :marker-start="markerStart"
      stroke-linejoin="round"
      stroke-linecap="round"
    />
    <path :d="path" fill="none" stroke="transparent" stroke-width="14" class="edge-hit-area" />
    <defs>
      <marker :id="markerId" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" :fill="stroke" />
      </marker>
    </defs>
    <text
      v-if="labelText"
      :x="route.label.x"
      :y="route.label.y"
      :text-anchor="route.label.anchor"
      font-size="11"
      :fill="labelColor"
      :font-family="family"
    >
      {{ labelText }}
    </text>
  </g>
</template>

<script setup lang="ts">
import { computed, inject, ref, type Ref } from "vue";
import { useVueFlow, type EdgeProps } from "@vue-flow/core";
import { computeRoute, routePath, type EdgeStyle, type RouteBox } from "@/utils/diagramRouting";
import { themeById, type DiagramTheme } from "@/utils/diagramTheme";

const props = defineProps<EdgeProps>();
const { nodes } = useVueFlow();
const theme = inject<Ref<DiagramTheme>>("diagramTheme", ref(themeById("academic")));

function boxOf(node: any): RouteBox {
  const width = Number(node?.data?.width) || node?.dimensions?.width || 168;
  const height = Number(node?.data?.height) || node?.dimensions?.height || 56;
  const x = Number(node?.computedPosition?.x ?? node?.position?.x) || 0;
  const y = Number(node?.computedPosition?.y ?? node?.position?.y) || 0;
  return { x, y, w: width, h: height };
}

function legacyStyle(type: string | undefined, stored: string | undefined): EdgeStyle {
  if (stored === "orthogonal" || stored === "straight" || stored === "bezier") return stored;
  if (type === "straight") return "straight";
  if (type === "bezier" || type === "default") return "bezier";
  return "orthogonal";
}

const route = computed(() =>
  computeRoute(
    boxOf(props.sourceNode),
    boxOf(props.targetNode),
    legacyStyle(props.type, (props.data as any)?.edgeStyle),
    props.sourceHandleId || "bottom",
    props.targetHandleId || "top",
    nodes.value.filter(n => n.data?.nodeType !== 'group').map(boxOf),
  ),
);

const path = computed(() => routePath(route.value.points, route.value.kind));
const stroke = computed(() => (props.style as any)?.stroke || (props.data as any)?.color || theme.value.edge);
const strokeWidth = computed(() => Number((props.style as any)?.strokeWidth || (props.data as any)?.width) || 1.4);
const dashed = computed(() => Boolean((props.data as any)?.dashed || (props.style as any)?.strokeDasharray));
const labelText = computed(() => (typeof props.label === "string" ? props.label : ""));
const labelColor = computed(() => theme.value.edgeLabel);
const family = computed(() => theme.value.fontFamily);
const markerId = computed(() => 'dl-arrow-' + String(props.id).replace(/[^a-zA-Z0-9_-]/g, '_'));
const markerStart = computed(() => (props.data as any)?.arrow === "both" ? `url(#${markerId.value})` : undefined);
const markerEnd = computed(() => ((props.data as any)?.arrow || "end") === "none" ? undefined : `url(#${markerId.value})`);
</script>

<style scoped>
.dl-edge path {
  transition: stroke 0.15s;
}

.dl-edge:hover .edge-visible {
  stroke-width: 2.2;
}
</style>
