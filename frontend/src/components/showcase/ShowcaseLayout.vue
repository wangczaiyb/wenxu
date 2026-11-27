<template>
  <div class="showcase-shell">
    <header class="showcase-header">
      <div class="showcase-header-inner">
        <RouterLink class="showcase-brand" to="/showcase" aria-label="文序公开演示中心">
          <BrandMark size="sm" />
          <span>文序</span>
          <small>公开演示</small>
        </RouterLink>
        <nav class="showcase-nav" aria-label="演示功能导航">
          <RouterLink to="/showcase">概览</RouterLink>
          <RouterLink to="/showcase/figures">论文配图</RouterLink>
          <RouterLink to="/showcase/diagrams">流程图</RouterLink>
          <RouterLink to="/showcase/charts">科研绘图</RouterLink>
          <RouterLink to="/showcase/documents">文档规范</RouterLink>
        </nav>
        <RouterLink class="showcase-home-link" to="/">产品首页</RouterLink>
      </div>
    </header>
    <main><RouterView /></main>
    <footer class="showcase-footer">
      <div>
        <strong>文序 Wenxu</strong>
        <span>让文档有序，让研究清晰。</span>
      </div>
      <p>公开演示仅使用原创或合成样例。所有本地修改只保留在当前浏览器，不会上传或云端保存。</p>
    </footer>
  </div>
</template>

<script setup lang="ts">
import BrandMark from "@/components/home/BrandMark.vue";
</script>

<style scoped>
.showcase-shell { min-height: 100vh; color: var(--site-fg); background: var(--site-bg); font-family: var(--site-font); }
.showcase-header { position: sticky; top: 0; z-index: 30; border-bottom: 1px solid var(--site-border); background: color-mix(in srgb, var(--site-bg) 86%, transparent); backdrop-filter: blur(18px); }
.showcase-header-inner { width: min(100% - 48px, 1280px); min-height: 72px; margin: auto; display: flex; align-items: center; gap: 28px; }
.showcase-brand { display: inline-flex; align-items: center; gap: 9px; color: var(--site-fg); text-decoration: none; font-weight: 700; letter-spacing: -.03em; white-space: nowrap; }
.showcase-brand small { margin-left: 3px; padding: 4px 7px; border-radius: 999px; color: var(--site-accent); background: color-mix(in srgb, var(--site-accent) 9%, transparent); font-size: 11px; font-weight: 650; letter-spacing: 0; }
.showcase-nav { display: flex; align-items: center; gap: 4px; margin-left: auto; }
.showcase-nav a { padding: 9px 12px; border-radius: 9px; color: var(--site-muted); font-size: 13px; font-weight: 550; text-decoration: none; transition: color var(--site-motion), background var(--site-motion); }
.showcase-nav a:hover, .showcase-nav a.router-link-exact-active { color: var(--site-fg); background: var(--site-surface); }
.showcase-home-link { color: var(--site-muted); font-size: 13px; text-decoration: none; white-space: nowrap; }
.showcase-home-link:hover { color: var(--site-accent); }
.showcase-footer { width: min(100% - 48px, 1280px); margin: 72px auto 0; padding: 28px 0 34px; border-top: 1px solid var(--site-border); display: flex; align-items: flex-start; justify-content: space-between; gap: 32px; color: var(--site-muted); font-size: 12px; line-height: 1.7; }
.showcase-footer div { display: grid; gap: 3px; }
.showcase-footer strong { color: var(--site-fg); font-size: 14px; }
.showcase-footer p { max-width: 570px; margin: 0; text-align: right; }
@media (max-width: 900px) {
  .showcase-header-inner { width: min(100% - 32px, 1280px); flex-wrap: wrap; gap: 8px 16px; padding: 12px 0; }
  .showcase-nav { order: 3; width: 100%; overflow-x: auto; margin-left: 0; padding-bottom: 2px; }
  .showcase-nav a { white-space: nowrap; }
  .showcase-home-link { margin-left: auto; }
  .showcase-footer { width: min(100% - 32px, 1280px); flex-direction: column; gap: 10px; }
  .showcase-footer p { text-align: left; }
}
</style>
