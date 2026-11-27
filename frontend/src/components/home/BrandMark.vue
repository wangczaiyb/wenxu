<template>
  <span class="brand-mark" :class="`brand-mark--${size}`" aria-hidden="true">
    <img src="/branding/wenxu-mark.png" alt="" />
  </span>
</template>

<script setup lang="ts">
withDefaults(defineProps<{ size?: "sm" | "md" | "lg" }>(), {
  size: "md",
});
</script>

<style scoped>
.brand-mark {
  display: inline-flex;
  flex: none;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: var(--dl-primary);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--dl-card) 18%, transparent), 0 7px 18px color-mix(in srgb, var(--dl-primary) 18%, transparent);
}

.brand-mark img {
  display: block;
  width: 82%;
  height: 82%;
  object-fit: contain;
  filter: brightness(0) invert(1);
}

.brand-mark--sm {
  width: 30px;
  height: 30px;
  border-radius: 9px;
}

.brand-mark--md {
  width: 34px;
  height: 34px;
  border-radius: 10px;
}

.brand-mark--lg {
  width: 42px;
  height: 42px;
  border-radius: 13px;
}
</style>
