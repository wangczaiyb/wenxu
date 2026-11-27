<template>
  <div ref="rootRef" id="top" class="home-page">
    <a class="skip-link" href="#main-content">跳转到主要内容</a>
    <HomeHeader />

    <main id="main-content">
      <section class="hero" aria-labelledby="hero-title">
        <div class="hero-mesh" aria-hidden="true"></div>
        <div class="container hero-grid">
          <div class="hero-copy">
            <p class="eyebrow">DOCUMENT ENGINEERING <span>×</span> SCIENTIFIC VISUALS</p>
            <h1 id="hero-title">让文档有序，<br /><span>让研究清晰。</span></h1>
            <p class="hero-lead">文序 Wenxu 将论文文档、科研绘图和技术流程图整合为一个工作空间。从内容导入、视觉生成到质量检查与导出，让数据、文字和图形始终保持一致。</p>
            <div class="hero-actions">
              <a class="button button-primary" :href="SHOWCASE_ONLY ? '/showcase' : primaryHref">
                {{ SHOWCASE_ONLY ? "立即体验演示" : BROWSER_RUNTIME ? "进入工作台" : auth.isLoggedIn ? "进入工作台" : "免费开始" }}
                <svg viewBox="0 0 18 18" fill="none" aria-hidden="true"><path d="M3.5 9h11m-4-4 4 4-4 4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" /></svg>
              </a>
              <a class="button button-secondary" :href="BROWSER_RUNTIME ? '#capabilities' : SHOWCASE_ONLY ? '/showcase?workspace=unavailable' : '#capabilities'">{{ BROWSER_RUNTIME ? "查看产品能力" : SHOWCASE_ONLY ? "进入工作台" : "查看产品能力" }}</a>
            </div>
            <div class="hero-facts" aria-label="支持的文件与导出格式">
              <span><i class="fact-dot"></i>DOCX / XLSX / CSV</span>
              <span><i class="fact-dot"></i>SVG / PNG · 300 DPI</span>
            </div>
          </div>
          <HeroProductStage :parallax="heroParallax" />
        </div>
        <div class="container hero-baseline">
          <span>让文档有序，让研究清晰。</span>
          <div aria-label="产品模块">
            <span>Document Engineering</span><i></i><span>Scientific Studio</span><i></i><span>Diagram Studio</span><i></i><span>Quality Review</span>
          </div>
        </div>
      </section>

      <section id="capabilities" class="section capabilities-section" aria-labelledby="capabilities-title" data-reveal>
        <div class="container">
          <div class="section-heading">
            <div>
              <span class="section-kicker">CORE CAPABILITIES</span>
              <h2 id="capabilities-title">不是工具的集合，<br />是一条完整的表达链路。</h2>
            </div>
            <p>从论文结构到实验数据，从技术示意到出版规范，文序把科研工作中最耗时、最容易出错的细节，放进同一个清晰的工作流。</p>
          </div>

          <div class="bento-grid">
            <article v-for="capability in capabilities" :key="capability.variant" class="capability-card" :class="`cap-card--${capability.variant}`">
              <div class="cap-card-copy">
                <div class="cap-card-meta"><span>{{ capability.index }}</span><b>{{ capability.category }}</b></div>
                <h3>{{ capability.title }}</h3>
                <p>{{ capability.description }}</p>
                <div class="cap-tags"><span v-for="tag in capability.tags" :key="tag">{{ tag }}</span></div>
              </div>
              <CapabilityVisual :variant="capability.variant" :context="capability.visualContext" />
            </article>
          </div>
        </div>
      </section>

      <section id="workflow" class="section workflow-section" aria-labelledby="workflow-title" data-reveal>
        <div class="container">
          <div class="section-heading workflow-heading">
            <div>
              <span class="section-kicker">HOW IT WORKS</span>
              <h2 id="workflow-title">从原始材料，到可发布成果。</h2>
            </div>
            <p>不必在多个软件之间来回切换。每一步都保留可追溯的内容与清晰的下一步。</p>
          </div>
          <WorkflowSteps />
        </div>
      </section>

      <section id="preview" class="section preview-section" aria-labelledby="preview-title" data-reveal>
        <div class="container">
          <h2 id="preview-title" class="sr-only">产品界面预览</h2>
          <ProductPreview />
        </div>
      </section>

      <section class="section final-section" aria-labelledby="final-title" data-reveal>
        <div class="container">
          <div class="final-cta">
            <div class="cta-mesh" aria-hidden="true"></div>
            <div class="cta-copy">
              <span class="section-kicker">START WITH CLARITY</span>
              <h2 id="final-title">让下一份研究成果，<br />从更清晰的表达开始。</h2>
              <p>创建工作空间，把文档、数据与科学视觉放在一起。</p>
              <div class="cta-actions">
                <a class="button button-primary" :href="SHOWCASE_ONLY ? '/showcase' : primaryHref">{{ SHOWCASE_ONLY ? "立即体验演示" : BROWSER_RUNTIME ? "进入工作台" : auth.isLoggedIn ? "进入工作台" : "免费创建工作空间" }}</a>
                <a class="button button-quiet" :href="BROWSER_RUNTIME ? '#preview' : SHOWCASE_ONLY ? '/showcase?workspace=unavailable' : '#preview'">{{ BROWSER_RUNTIME ? "查看产品预览" : SHOWCASE_ONLY ? "进入工作台" : "查看产品预览" }}</a>
              </div>
            </div>
            <div class="cta-art" aria-hidden="true">
              <div class="cta-grid"></div>
              <div class="cta-document">
                <div class="cta-document-head"><i></i><i></i><i></i></div>
                <span class="cta-doc-label">RESEARCH NOTES</span>
                <b>From data<br />to discovery.</b>
                <div class="cta-doc-lines"><i></i><i></i><i></i><i></i></div>
                <svg viewBox="0 0 180 80" fill="none"><path d="M10 67V12M10 67h160" stroke="currentColor" stroke-width="1" opacity=".35" /><path d="M18 57 51 48 84 52 117 30 150 34 170 15" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" /><g fill="currentColor"><circle cx="18" cy="57" r="3" /><circle cx="51" cy="48" r="3" /><circle cx="84" cy="52" r="3" /><circle cx="117" cy="30" r="3" /><circle cx="150" cy="34" r="3" /><circle cx="170" cy="15" r="3" /></g></svg>
              </div>
              <div class="cta-flow">
                <span>数据</span><i></i><span>分析</span><i></i><span>表达</span>
              </div>
              <div class="cta-seal"><BrandMark size="lg" /><span><b>文序</b><small>WENXU · RESEARCH, WELL EXPRESSED.</small></span></div>
            </div>
          </div>
        </div>
      </section>
    </main>

    <footer class="site-footer">
      <div class="container footer-main">
        <div class="footer-brand">
          <a class="brand" href="#top" aria-label="返回文序 Wenxu 首页"><BrandMark /><span class="brand-name">文序</span></a>
          <p>文序 Wenxu 是面向科研文档与科学可视化的整合工作台，让复杂内容拥有清晰、专业的表达。</p>
        </div>
        <nav class="footer-links" aria-label="页脚导航">
          <div><h2>产品</h2><a href="#capabilities">核心能力</a><a href="#workflow">工作流程</a><a href="#preview">产品预览</a></div>
          <div><h2>访问</h2><template v-if="BROWSER_RUNTIME"><a href="/dashboard">进入工作台</a><a href="#capabilities">产品能力</a></template><template v-else-if="SHOWCASE_ONLY"><a href="/showcase">公开演示</a><a href="/showcase?workspace=unavailable">工作台状态</a></template><template v-else><a href="/login">登录</a><a href="/register">注册</a></template><a href="#top">返回顶部</a></div>
        </nav>
      </div>
      <div class="container footer-bottom">
        <p>产品说明：文序整合文档规范化、科研绘图、论文配图、流程图、数据分析与论文质量检查。</p>
        <span>© {{ currentYear }} 文序 Wenxu</span>
      </div>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useAuthStore } from "@/stores/auth";
import BrandMark from "@/components/home/BrandMark.vue";
import HomeHeader from "@/components/home/HomeHeader.vue";
import HeroProductStage from "@/components/home/HeroProductStage.vue";
import CapabilityVisual from "@/components/home/CapabilityVisual.vue";
import WorkflowSteps from "@/components/home/WorkflowSteps.vue";
import ProductPreview from "@/components/home/ProductPreview.vue";
import { SHOWCASE_ONLY } from "@/config/site";
import { BROWSER_RUNTIME } from "@/config/runtime";

const capabilities = [
  {
    index: "01",
    category: "DOCUMENT ENGINEERING",
    title: "文档规范化",
    description: "从模板提取规则，解析标题、正文、图表与参考文献，定位格式差异并应用到原始 DOCX。",
    tags: ["结构解析", "格式差异", "一键应用"],
    variant: "document",
    visualContext: "文档工作台 / 论文格式",
  },
  {
    index: "02",
    category: "SCIENTIFIC STUDIO",
    title: "Scientific Studio 科研绘图",
    description: "将 CSV / XLSX 数据转化为折线、散点、箱线与热力图，以统一主题输出 SVG 和 300 DPI PNG。",
    tags: ["五类图表", "统一主题", "矢量导出"],
    variant: "chart",
    visualContext: "Scientific Studio / 实验图表",
  },
  {
    index: "03",
    category: "DIAGRAM STUDIO",
    title: "Diagram Studio 流程图",
    description: "用节点、连线与自动对齐构建技术流程图，清楚表达实验步骤、系统结构与研究逻辑。",
    tags: ["节点连线", "自动布局", "视觉统一"],
    variant: "diagram",
    visualContext: "Diagram Studio / 研究方法",
  },
  {
    index: "04",
    category: "FIGURE COMPOSER",
    title: "论文配图与提示词",
    description: "把研究结论转成配图说明，组合多面板图形，统一坐标轴、字号与期刊配色。",
    tags: ["提示词生成", "多面板", "出版规范"],
    variant: "figure",
    visualContext: "论文配图 / 多面板设计",
  },
  {
    index: "05",
    category: "DATA ANALYSIS",
    title: "数据分析",
    description: "集中查看样本、字段与缺失情况，通过摘要统计和趋势预览，为绘图与研究结论提供数据基础。",
    tags: ["数据预览", "摘要统计", "趋势检查"],
    variant: "data",
    visualContext: "数据分析 / 实验数据表",
  },
  {
    index: "06",
    category: "QUALITY REVIEW",
    title: "论文质量检查",
    description: "检查标点、编号、图表引用与格式一致性，定位原文、逐项确认修复并导出检查报告。",
    tags: ["规则检查", "问题定位", "修复建议"],
    variant: "audit",
    visualContext: "质量检查 / manuscript.docx",
  },
] as const;

const auth = useAuthStore();
const rootRef = ref<HTMLElement | null>(null);
const heroParallax = ref(0);
const primaryHref = computed(() => (BROWSER_RUNTIME ? "/dashboard" : auth.isLoggedIn ? "/dashboard" : "/register"));
const currentYear = new Date().getFullYear();

let revealObserver: IntersectionObserver | null = null;
let scrollFrame: number | null = null;

function updateHeroParallax() {
  scrollFrame = null;
  const canParallax = window.matchMedia("(min-width: 1025px) and (prefers-reduced-motion: no-preference)").matches;
  heroParallax.value = canParallax ? Math.min(window.scrollY * 0.025, 18) : 0;
}

function handleScroll() {
  if (scrollFrame !== null) return;
  scrollFrame = window.requestAnimationFrame(updateHeroParallax);
}

onMounted(() => {
  const elements = rootRef.value?.querySelectorAll<HTMLElement>("[data-reveal]") ?? [];
  if (!("IntersectionObserver" in window) || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    elements.forEach((element) => element.classList.add("is-visible"));
  } else {
    revealObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("is-visible");
          revealObserver?.unobserve(entry.target);
        });
      },
      { threshold: 0.1, rootMargin: "0px 0px -48px 0px" },
    );
    elements.forEach((element) => revealObserver?.observe(element));
  }

  updateHeroParallax();
  window.addEventListener("scroll", handleScroll, { passive: true });
});

onBeforeUnmount(() => {
  revealObserver?.disconnect();
  window.removeEventListener("scroll", handleScroll);
  if (scrollFrame !== null) window.cancelAnimationFrame(scrollFrame);
});
</script>

<style scoped>
.home-page {
  min-width: 0;
  overflow: clip;
  background: var(--dl-bg);
}

.container {
  width: min(calc(100% - 64px), 1280px);
  margin-inline: auto;
}

.skip-link {
  position: fixed;
  z-index: var(--dl-z-dialog);
  top: 10px;
  left: 16px;
  padding: 10px 14px;
  border-radius: var(--dl-radius-sm);
  color: var(--dl-card);
  background: var(--dl-primary);
  font-size: var(--dl-text-sm);
  text-decoration: none;
  transform: translateY(-160%);
  transition: transform var(--dl-motion-fast);
}

.skip-link:focus { transform: translateY(0); }

.hero {
  position: relative;
  padding: 154px 0 0;
  isolation: isolate;
}

.hero-mesh {
  position: absolute;
  z-index: -2;
  inset: 0;
  overflow: hidden;
  background:
    radial-gradient(ellipse 42% 42% at 82% 24%, color-mix(in srgb, var(--dl-primary) 12%, transparent), transparent 70%),
    radial-gradient(ellipse 36% 38% at 63% 52%, color-mix(in srgb, var(--dl-teal) 8%, transparent), transparent 72%),
    radial-gradient(ellipse 36% 35% at 8% 38%, color-mix(in srgb, var(--dl-primary) 5%, transparent), transparent 74%);
}

.hero-mesh::after {
  content: "";
  position: absolute;
  inset: 0;
  opacity: 0.28;
  background-image: linear-gradient(color-mix(in srgb, var(--dl-border) 22%, transparent) 1px, transparent 1px), linear-gradient(90deg, color-mix(in srgb, var(--dl-border) 22%, transparent) 1px, transparent 1px);
  background-size: 72px 72px;
  -webkit-mask-image: radial-gradient(ellipse at 60% 35%, var(--dl-text), transparent 72%);
  mask-image: radial-gradient(ellipse at 60% 35%, var(--dl-text), transparent 72%);
}

.hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 0.92fr) minmax(0, 1.08fr);
  align-items: center;
  gap: 48px;
  min-height: 568px;
}

.hero-copy { position: relative; z-index: 2; padding-bottom: 10px; }
.eyebrow { display: flex; align-items: center; gap: 9px; margin: 0 0 25px; color: var(--dl-primary); font-size: 10px; font-weight: 740; letter-spacing: 0.145em; line-height: 1.6; }
.eyebrow span { color: var(--dl-text-tertiary); font-weight: 400; }
.hero h1 { margin: 0; color: var(--dl-text); font-size: clamp(46px, 5vw, 70px); font-weight: 660; line-height: 1.09; letter-spacing: -0.062em; }
.hero h1 > span { color: var(--dl-primary); }
.hero-lead { max-width: 530px; margin: 26px 0 0; color: var(--dl-text-secondary); font-size: var(--dl-text-lg); line-height: 1.85; letter-spacing: -0.012em; }
.hero-actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 31px; }
.button { display: inline-flex; align-items: center; justify-content: center; gap: 9px; min-height: 48px; padding: 0 23px; border: 1px solid transparent; border-radius: var(--dl-radius-sm); font-size: var(--dl-text-sm); font-weight: 620; line-height: 1; text-decoration: none; transition: background var(--dl-motion-fast), border-color var(--dl-motion-fast), color var(--dl-motion-fast), transform var(--dl-motion-fast) var(--dl-ease), box-shadow var(--dl-motion-fast); }
.button svg { width: 17px; height: 17px; }
.button-primary { color: var(--dl-card); background: var(--dl-primary); border-color: var(--dl-primary); box-shadow: 0 12px 26px color-mix(in srgb, var(--dl-primary) 20%, transparent); }
.button-primary:hover { background: color-mix(in srgb, var(--dl-primary) 88%, var(--dl-text)); border-color: color-mix(in srgb, var(--dl-primary) 88%, var(--dl-text)); box-shadow: 0 15px 32px color-mix(in srgb, var(--dl-primary) 25%, transparent); transform: translateY(-2px); }
.button-primary:active { transform: translateY(0); }
.button-secondary { color: var(--dl-text); background: color-mix(in srgb, var(--dl-card) 62%, transparent); border-color: var(--dl-border); }
.button-secondary:hover { color: var(--dl-primary); background: var(--dl-card); border-color: color-mix(in srgb, var(--dl-primary) 30%, var(--dl-border)); transform: translateY(-1px); }
.button-quiet { color: var(--dl-card); background: color-mix(in srgb, var(--dl-card) 9%, transparent); border-color: color-mix(in srgb, var(--dl-card) 30%, transparent); }
.button-quiet:hover { background: color-mix(in srgb, var(--dl-card) 16%, transparent); border-color: color-mix(in srgb, var(--dl-card) 45%, transparent); transform: translateY(-1px); }
.hero-facts { display: flex; flex-wrap: wrap; gap: 20px; margin-top: 25px; color: var(--dl-text-tertiary); font-family: var(--dl-font-mono); font-size: 10px; }
.hero-facts span { display: inline-flex; align-items: center; gap: 7px; }
.fact-dot { width: 4px; height: 4px; border-radius: 50%; background: var(--dl-success); }
.hero-baseline { display: flex; align-items: center; justify-content: space-between; gap: 24px; min-height: 76px; margin-top: 26px; border-top: 1px solid var(--dl-border); color: var(--dl-text-tertiary); font-size: 10px; }
.hero-baseline > span { font-weight: 580; letter-spacing: 0.08em; }
.hero-baseline > div { display: flex; align-items: center; gap: 18px; font-size: 10px; letter-spacing: 0.02em; }
.hero-baseline i { width: 3px; height: 3px; border-radius: 50%; background: var(--dl-border); }

.section { position: relative; padding: 118px 0; scroll-margin-top: 74px; }
.section-heading { display: grid; grid-template-columns: minmax(0, 1.12fr) minmax(0, 0.88fr); align-items: end; gap: 72px; margin-bottom: 48px; }
.section-kicker { display: inline-block; margin-bottom: 14px; color: var(--dl-primary); font-size: 10px; font-weight: 740; letter-spacing: 0.16em; }
.section-heading h2 { margin: 0; color: var(--dl-text); font-size: clamp(34px, 3.8vw, 50px); font-weight: 640; line-height: 1.18; letter-spacing: -0.05em; }
.section-heading > p { max-width: 465px; margin: 0 0 3px; color: var(--dl-text-secondary); font-size: var(--dl-text-base); line-height: 1.85; }
.capabilities-section { padding-top: 112px; }

.bento-grid { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 18px; align-items: stretch; }
.capability-card { min-width: 0; min-height: 454px; display: flex; flex-direction: column; padding: 25px; border: 1px solid var(--dl-border); border-radius: var(--dl-radius-xl); background: color-mix(in srgb, var(--dl-card) 92%, transparent); box-shadow: var(--dl-shadow-sm); transition: border-color var(--dl-motion-normal), box-shadow var(--dl-motion-normal), transform var(--dl-motion-normal) var(--dl-ease); }
.capability-card:hover { border-color: color-mix(in srgb, var(--dl-primary) 24%, var(--dl-border)); box-shadow: var(--dl-shadow-md); transform: translateY(-3px); }
.cap-card--document { grid-column: span 7; }
.cap-card--chart { grid-column: span 5; }
.cap-card--diagram { grid-column: span 5; min-height: 494px; }
.cap-card--figure { grid-column: span 7; min-height: 494px; }
.cap-card--data { grid-column: span 5; }
.cap-card--audit { grid-column: span 7; }
.cap-card--chart { background: linear-gradient(145deg, color-mix(in srgb, var(--dl-primary) 3%, var(--dl-card)), var(--dl-card) 56%); }
.cap-card--diagram { background: linear-gradient(155deg, color-mix(in srgb, var(--dl-teal) 4%, var(--dl-card)), var(--dl-card) 58%); }
.cap-card-copy { position: relative; z-index: 1; }
.cap-card-meta { display: flex; align-items: center; gap: 11px; margin-bottom: 12px; }
.cap-card-meta > span { display: grid; width: 27px; height: 27px; place-items: center; border: 1px solid color-mix(in srgb, var(--dl-primary) 18%, var(--dl-border)); border-radius: 50%; color: var(--dl-primary); background: var(--dl-state-hover); font-family: var(--dl-font-mono); font-size: 9px; font-weight: 650; }
.cap-card-meta b { color: var(--dl-text-tertiary); font-size: 9px; font-weight: 650; letter-spacing: 0.12em; }
.capability-card h3 { margin: 0; color: var(--dl-text); font-size: 25px; font-weight: 640; line-height: 1.3; letter-spacing: -0.035em; }
.capability-card p { max-width: 590px; margin: 11px 0 0; color: var(--dl-text-secondary); font-size: var(--dl-text-sm); line-height: 1.8; }
.cap-tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 15px; }
.cap-tags span { padding: 5px 8px; border: 1px solid var(--dl-border-subtle); border-radius: 5px; color: var(--dl-text-secondary); background: color-mix(in srgb, var(--dl-bg) 62%, transparent); font-size: 10px; }
.capability-card :deep(.cap-visual) { margin-top: auto; }

.workflow-section { border-block: 1px solid var(--dl-border-subtle); background: color-mix(in srgb, var(--dl-card) 58%, var(--dl-bg)); }
.workflow-heading { margin-bottom: 42px; }
.workflow-heading h2 { font-size: clamp(34px, 3.5vw, 47px); }

.preview-section { padding-top: 124px; padding-bottom: 124px; }
.final-section { padding-top: 0; padding-bottom: 104px; }
.final-cta { position: relative; display: grid; grid-template-columns: 1.05fr 0.95fr; align-items: center; gap: 40px; min-height: 450px; padding: 64px 68px; overflow: hidden; border: 1px solid color-mix(in srgb, var(--dl-card) 13%, var(--dl-primary)); border-radius: 30px; color: var(--dl-card); background: color-mix(in srgb, var(--dl-primary) 91%, #062b52); box-shadow: 0 30px 80px color-mix(in srgb, var(--dl-primary) 18%, transparent); }
.cta-mesh { position: absolute; inset: 0; background: radial-gradient(ellipse at 80% 20%, color-mix(in srgb, var(--dl-teal) 38%, transparent), transparent 43%), radial-gradient(ellipse at 18% 100%, color-mix(in srgb, var(--dl-card) 13%, transparent), transparent 52%); }
.cta-copy { position: relative; z-index: 2; }
.cta-copy .section-kicker { color: color-mix(in srgb, var(--dl-card) 75%, transparent); }
.cta-copy h2 { margin: 0; color: var(--dl-card); font-size: clamp(35px, 3.6vw, 49px); font-weight: 620; line-height: 1.2; letter-spacing: -0.045em; }
.cta-copy p { margin: 20px 0 0; color: color-mix(in srgb, var(--dl-card) 76%, transparent); font-size: var(--dl-text-base); line-height: 1.8; }
.cta-actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 30px; }
.cta-copy .button-primary { color: var(--dl-primary); background: var(--dl-card); border-color: var(--dl-card); box-shadow: 0 12px 28px color-mix(in srgb, var(--dl-text) 15%, transparent); }
.cta-copy .button-primary:hover { background: color-mix(in srgb, var(--dl-card) 92%, var(--dl-bg)); border-color: var(--dl-card); }
.cta-art { position: relative; min-height: 320px; }
.cta-grid { position: absolute; inset: -40px; opacity: 0.22; background-image: linear-gradient(color-mix(in srgb, var(--dl-card) 28%, transparent) 1px, transparent 1px), linear-gradient(90deg, color-mix(in srgb, var(--dl-card) 28%, transparent) 1px, transparent 1px); background-size: 28px 28px; -webkit-mask-image: radial-gradient(ellipse, var(--dl-text), transparent 68%); mask-image: radial-gradient(ellipse, var(--dl-text), transparent 68%); }
.cta-document { position: absolute; top: 5px; left: 9%; width: 68%; min-height: 245px; padding: 20px 23px; border: 1px solid color-mix(in srgb, var(--dl-card) 40%, transparent); border-radius: 13px; color: var(--dl-primary); background: color-mix(in srgb, var(--dl-card) 94%, transparent); box-shadow: 0 24px 60px color-mix(in srgb, var(--dl-text) 20%, transparent); transform: rotate(-4deg); }
.cta-document-head { display: flex; gap: 5px; }
.cta-document-head i { width: 6px; height: 6px; border-radius: 50%; background: var(--dl-border); }
.cta-doc-label { display: block; margin-top: 16px; font-size: 7px; font-weight: 700; letter-spacing: 0.15em; }
.cta-document > b { display: block; margin-top: 6px; color: var(--dl-text); font-family: Georgia, serif; font-size: 23px; line-height: 1.05; letter-spacing: -0.035em; }
.cta-doc-lines { display: flex; flex-direction: column; gap: 5px; margin-top: 13px; }
.cta-doc-lines i { width: 82%; height: 3px; border-radius: 3px; background: var(--dl-border-subtle); }
.cta-doc-lines i:nth-child(2) { width: 68%; }
.cta-doc-lines i:nth-child(3) { width: 76%; }
.cta-doc-lines i:nth-child(4) { width: 45%; }
.cta-document svg { display: block; width: 100%; height: 65px; margin-top: 7px; }
.cta-flow { position: absolute; z-index: 2; right: 0; bottom: 28px; display: flex; align-items: center; gap: 7px; padding: 11px 13px; border: 1px solid color-mix(in srgb, var(--dl-card) 34%, transparent); border-radius: 10px; color: var(--dl-text); background: color-mix(in srgb, var(--dl-card) 92%, transparent); box-shadow: var(--dl-shadow-md); transform: rotate(3deg); }
.cta-flow span { font-size: 9px; font-weight: 620; }
.cta-flow i { width: 13px; height: 1px; background: var(--dl-border); }
.cta-seal { position: absolute; z-index: 3; left: 0; bottom: 2px; display: flex; align-items: center; gap: 10px; padding: 10px 13px; border: 1px solid color-mix(in srgb, var(--dl-card) 30%, transparent); border-radius: 12px; background: color-mix(in srgb, var(--dl-card) 90%, transparent); box-shadow: var(--dl-shadow-md); transform: rotate(2deg); }
.cta-seal > span { display: flex; flex-direction: column; gap: 3px; }
.cta-seal b { color: var(--dl-text); font-size: 13px; letter-spacing: -0.03em; }
.cta-seal small { color: var(--dl-text-tertiary); font-size: 6px; letter-spacing: 0.07em; }

.site-footer { border-top: 1px solid var(--dl-border); background: color-mix(in srgb, var(--dl-card) 58%, var(--dl-bg)); }
.footer-main { display: grid; grid-template-columns: 1fr auto; gap: 80px; padding: 54px 0 45px; }
.brand { display: inline-flex; align-items: center; gap: 10px; min-height: 44px; color: var(--dl-text); text-decoration: none; }
.brand-name { font-size: 19px; line-height: 1; font-weight: 680; letter-spacing: -0.045em; }
.footer-brand p { max-width: 430px; margin: 16px 0 0; color: var(--dl-text-secondary); font-size: var(--dl-text-sm); line-height: 1.8; }
.footer-links { display: flex; gap: 76px; }
.footer-links > div { display: flex; flex-direction: column; align-items: flex-start; gap: 10px; min-width: 82px; }
.footer-links h2 { margin: 0 0 5px; color: var(--dl-text); font-size: 11px; font-weight: 650; }
.footer-links a { display: inline-flex; align-items: center; min-height: 30px; color: var(--dl-text-secondary); font-size: var(--dl-text-sm); text-decoration: none; transition: color var(--dl-motion-fast); }
.footer-links a:hover { color: var(--dl-primary); }
.footer-bottom { display: flex; align-items: center; justify-content: space-between; gap: 30px; min-height: 70px; border-top: 1px solid var(--dl-border-subtle); color: var(--dl-text-tertiary); font-size: 10px; }
.footer-bottom p { margin: 0; line-height: 1.7; }
.footer-bottom > span { flex: none; }

[data-reveal] { opacity: 0; transform: translateY(24px); transition: opacity var(--dl-motion-slow) var(--dl-ease), transform var(--dl-motion-slow) var(--dl-ease); }
[data-reveal].is-visible { opacity: 1; transform: translateY(0); }
.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }

@media (min-width: 1600px) {
  .hero { padding-top: 174px; }
  .hero-grid { min-height: 620px; gap: 70px; }
  .hero h1 { font-size: 76px; }
  .hero-lead { font-size: 18px; }
  .section { padding-block: 136px; }
  .capability-card { min-height: 480px; }
  .cap-card--diagram, .cap-card--figure { min-height: 520px; }
  .final-section { padding-top: 0; }
}

@media (max-width: 1180px) {
  .hero-grid { grid-template-columns: minmax(0, 0.88fr) minmax(0, 1.12fr); gap: 24px; }
  .hero h1 { font-size: clamp(43px, 5vw, 58px); }
  .hero-lead { font-size: 16px; }
  .hero-baseline > div { gap: 12px; font-size: 9px; }
  .capability-card { padding: 21px; }
  .capability-card h3 { font-size: 22px; }
  .final-cta { padding: 54px 48px; }
}

@media (max-width: 1024px) {
  .container { width: min(calc(100% - 48px), 900px); }
  .hero { padding-top: 132px; }
  .hero-grid { grid-template-columns: 1fr; gap: 34px; }
  .hero-copy { max-width: 730px; }
  .hero h1 { font-size: clamp(48px, 7.5vw, 68px); }
  .hero-lead { max-width: 650px; font-size: 17px; }
  .hero-baseline { margin-top: 30px; }
  .hero-baseline > div { flex-wrap: wrap; justify-content: flex-end; }
  .section { padding-block: 96px; }
  .section-heading { gap: 40px; }
  .bento-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
  .capability-card { grid-column: auto; min-height: 460px; }
  .cap-card--diagram, .cap-card--figure { min-height: 490px; }
  .final-cta { grid-template-columns: 1fr 0.8fr; padding: 48px 40px; }
  .cta-art { transform: scale(0.9); transform-origin: right center; }
}

@media (max-width: 820px) {
  .section-heading { grid-template-columns: 1fr; gap: 18px; }
  .section-heading > p { max-width: 640px; }
  .workflow-heading { margin-bottom: 34px; }
  .final-cta { grid-template-columns: 1fr; }
  .cta-art { display: none; }
  .footer-main { gap: 40px; }
  .footer-links { gap: 40px; }
  .footer-bottom { align-items: flex-start; flex-direction: column; gap: 8px; padding-block: 18px; }
}

@media (max-width: 680px) {
  .container { width: calc(100% - 36px); }
  .hero { padding-top: 122px; }
  .hero-grid { gap: 28px; min-height: 0; }
  .eyebrow { max-width: 330px; margin-bottom: 20px; font-size: 8.5px; letter-spacing: 0.12em; }
  .hero h1 { font-size: clamp(40px, 11vw, 56px); line-height: 1.12; letter-spacing: -0.055em; }
  .hero-lead { margin-top: 21px; font-size: 15px; line-height: 1.8; }
  .hero-actions { margin-top: 25px; }
  .button { min-height: 46px; padding-inline: 19px; }
  .hero-facts { gap: 12px; margin-top: 20px; font-size: 9px; }
  .hero-baseline { align-items: flex-start; flex-direction: column; justify-content: center; gap: 10px; min-height: 94px; margin-top: 24px; }
  .hero-baseline > div { justify-content: flex-start; gap: 8px; font-size: 8px; line-height: 1.7; }
  .section { padding-block: 78px; scroll-margin-top: 62px; }
  .section-heading { margin-bottom: 30px; }
  .section-heading h2, .workflow-heading h2 { font-size: 34px; }
  .section-heading > p { font-size: 14px; }
  .bento-grid { grid-template-columns: 1fr; gap: 14px; }
  .capability-card { min-height: 0; padding: 20px; border-radius: 19px; }
  .cap-card--diagram, .cap-card--figure { min-height: 0; }
  .capability-card h3 { font-size: 23px; }
  .capability-card p { font-size: 13px; }
  .capability-card :deep(.cap-visual) { margin-top: 22px; }
  .cap-tags { margin-top: 13px; }
  .final-section { padding-top: 0; padding-bottom: 74px; }
  .final-cta { min-height: 0; padding: 38px 26px; border-radius: 22px; }
  .cta-copy h2 { font-size: 34px; }
  .cta-copy p { font-size: 14px; }
  .cta-actions { align-items: stretch; flex-direction: column; }
  .cta-actions .button { width: 100%; }
  .footer-main { grid-template-columns: 1fr; gap: 30px; padding-block: 38px; }
  .footer-links { gap: 64px; }
  .footer-bottom { font-size: 9px; }
}

@media (max-width: 430px) {
  .container { width: calc(100% - 28px); }
  .hero { padding-top: 114px; }
  .hero-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; }
  .hero-actions .button { width: 100%; min-height: 46px; padding-inline: 12px; font-size: 12px; }
  .hero-facts { flex-direction: column; gap: 7px; }
  .hero-baseline > div i { display: none; }
  .hero-baseline > div { display: grid; grid-template-columns: 1fr 1fr; gap: 2px 14px; }
  .section { padding-block: 68px; }
  .section-heading h2, .workflow-heading h2 { font-size: 31px; }
  .capability-card { padding: 17px; }
  .cap-card-meta b { font-size: 8px; }
  .capability-card h3 { font-size: 22px; }
  .final-cta { padding: 34px 23px; }
  .cta-copy h2 { font-size: 30px; }
  .footer-links { justify-content: space-between; gap: 30px; }
}

@media (max-width: 1024px) {
  .product-stage { transform: none; }
}

@media (prefers-reduced-motion: reduce) {
  [data-reveal] { opacity: 1; transform: none; transition: none; }
  .capability-card:hover, .button:hover, .product-stage { transform: none; }
}
</style>
