<template>
  <BaseDiagramNode :data="data" :selected="selected" />
</template>

<script setup lang="ts">
import BaseDiagramNode from "./BaseDiagramNode.vue";

defineProps<{ data: any; selected?: boolean }>();
</script>
