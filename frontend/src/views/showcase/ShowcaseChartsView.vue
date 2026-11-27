<template>
  <div class="demo-page">
    <section class="demo-page-head">
      <div><span class="showcase-kicker">03 · SCIENTIFIC STUDIO</span><h1>科研绘图演示</h1><p>输入：明确标注的合成样本数据。切换图表类型、配色与误差线，实时查看前端图表并下载 PNG。</p></div>
      <div class="boundary-badges"><span class="real">本地真实交互</span><span>示例数据</span></div>
    </section>
    <div class="data-banner"><b>示例数据</b><span>以下 12 个样本为程序合成的演示数据，不代表真实实验结果，也不能用于科研结论。</span></div>
    <div class="chart-workspace">
      <aside class="control-panel">
        <div class="panel-title"><span>01</span><b>图表设置</b></div>
        <label class="field-label">图表类型</label>
        <div class="segmented"><button v-for="item in types" :key="item.id" :class="{ active: type === item.id }" @click="type = item.id">{{ item.label }}</button></div>
        <label class="field-label">配色主题</label>
        <select v-model="theme"><option value="blue">学术蓝</option><option value="green">生态绿</option><option value="purple">期刊紫</option></select>
        <label class="switch-row"><input v-model="showError" type="checkbox" />显示误差线</label>
        <label class="switch-row"><input v-model="showPoints" type="checkbox" />显示数据点</label>
        <label class="field-label" for="chart-title">图表标题</label><input id="chart-title" v-model="title" maxlength="40" />
        <button class="showcase-button primary full" @click="downloadPng">下载交互预览 PNG</button>
        <p class="privacy-note">ECharts 在当前浏览器渲染，不会请求 localhost 或私人接口。</p>
      </aside>
      <section class="chart-panel">
        <div class="chart-toolbar"><div><b>交互预览</b><small>前端 ECharts 实时渲染</small></div><span>{{ typeLabel }}</span></div>
        <div ref="chartRef" class="chart-canvas"></div>
        <div class="chart-caption">图 1　合成样本的处理组与对照组比较。误差线为演示用标准差，非真实实验统计结果。</div>
      </section>
    </div>
    <section class="sample-downloads">
      <div><span class="showcase-kicker">PRE-GENERATED SAMPLES</span><h2>出版级示例文件</h2><p>以下文件已在部署前使用 Matplotlib 预先生成，用于展示完整工作台的输出效果，不是本次操作实时生成。</p></div>
      <div class="download-list"><a href="/showcase/downloads/wenxu-chart-sample.svg" download>SVG 矢量示例 ↓</a><a href="/showcase/downloads/wenxu-chart-sample.png" download>PNG 示例 ↓</a><a href="/showcase/downloads/wenxu-chart-sample.pdf" download>PDF 示例 ↓</a></div>
    </section>
    <section class="backend-note"><b>仍需完整工作台</b><p>CSV/XLSX 上传、真实数据统计、Matplotlib 出版级 SVG/PDF/TIFF、字体与 300 DPI 参数控制需要后端支持。</p></section>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import * as echarts from "echarts";

const types = [{ id: "line", label: "折线" }, { id: "bar", label: "柱状" }, { id: "scatter", label: "散点" }];
const type = ref("line");
const theme = ref("blue");
const showError = ref(true);
const showPoints = ref(true);
const title = ref("处理组与对照组趋势（示例数据）");
const chartRef = ref<HTMLElement>();
let chart: echarts.ECharts | null = null;
const colors: Record<string, [string, string]> = { blue: ["#246bfd", "#91b7ff"], green: ["#0d9f85", "#8fd5c5"], purple: ["#6d5bd0", "#b8a9f2"] };
const data = [42, 48, 45, 56, 53, 62, 59, 68, 66, 74, 72, 81];
const control = [38, 41, 43, 42, 47, 46, 51, 50, 55, 54, 58, 57];
const errors = [3, 4, 3, 5, 4, 4, 5, 4, 5, 4, 5, 4];
const typeLabel = computed(() => types.find((item) => item.id === type.value)?.label || "折线");
const option = computed<echarts.EChartsOption>(() => {
  const [main, light] = colors[theme.value];
  const categories = data.map((_, index) => `S${index + 1}`);
  const base: any = {
    title: { text: title.value || "合成样本趋势（示例数据）", left: 18, top: 14, textStyle: { fontSize: 15, color: "#1d1d1f" } },
    tooltip: { trigger: "axis" },
    legend: { top: 48, data: ["处理组", "对照组"], textStyle: { color: "#62626b" } },
    grid: { left: 48, right: 24, top: 88, bottom: 52 },
    xAxis: { type: "category", data: categories, boundaryGap: type.value === "bar", axisLine: { lineStyle: { color: "#c9ced8" } }, axisLabel: { color: "#7c7c86" } },
    yAxis: { type: "value", name: "合成指标值", min: 20, max: 100, splitLine: { lineStyle: { color: "#edf0f4" } }, axisLabel: { color: "#7c7c86" } },
  };
  if (type.value === "bar") {
    base.series = [
      { name: "处理组", type: "bar", data, itemStyle: { color: main, borderRadius: [4, 4, 0, 0] }, barMaxWidth: 20 },
      { name: "对照组", type: "bar", data: control, itemStyle: { color: light, borderRadius: [4, 4, 0, 0] }, barMaxWidth: 20 },
    ];
  } else {
    base.series = [
      { name: "处理组", type: type.value, data, smooth: true, symbolSize: showPoints.value ? 7 : 0, lineStyle: { width: 3, color: main }, itemStyle: { color: main }, ...(showError.value ? { custom: { error: errors } } : {}) },
      { name: "对照组", type: type.value, data: control, smooth: true, symbolSize: showPoints.value ? 6 : 0, lineStyle: { width: 2, color: light, type: "dashed" }, itemStyle: { color: light } },
    ];
  }
  return base;
});

function render() { chart?.setOption(option.value, true); }
watch(option, render, { deep: true });
onMounted(async () => {
  await nextTick();
  if (!chartRef.value) return;
  chart = echarts.init(chartRef.value);
  render();
  window.addEventListener("resize", resize);
});
onBeforeUnmount(() => { window.removeEventListener("resize", resize); chart?.dispose(); });
function resize() { chart?.resize(); }
function downloadPng() {
  if (!chart) return;
  const url = chart.getDataURL({ type: "png", pixelRatio: 2, backgroundColor: "#fff" });
  const link = document.createElement("a");
  link.href = url;
  link.download = "wenxu-chart-interactive-demo.png";
  link.click();
}
</script>

<style scoped>
.demo-page { width: min(100% - 48px, 1280px); margin: auto; padding: 58px 0 0; }.demo-page-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 30px; margin-bottom: 26px; }.demo-page-head h1 { margin: 12px 0 10px; font-size: calc(42px * var(--site-type, 1)); letter-spacing: -.05em; }.demo-page-head p { max-width: 690px; margin: 0; color: var(--site-muted); font-size: 14px; line-height: 1.8; }.showcase-kicker { color: var(--site-accent); font-size: 11px; font-weight: 750; letter-spacing: .14em; }.boundary-badges { display: flex; gap: 8px; flex-shrink: 0; }.boundary-badges span { padding: 7px 10px; border: 1px solid var(--site-border); border-radius: 999px; color: var(--site-muted); background: var(--site-surface); font-size: 11px; }.boundary-badges .real { color: #137a52; border-color: #bde5d3; background: #edf9f3; }.data-banner { display: flex; align-items: center; gap: 12px; margin-bottom: 18px; padding: 13px 16px; border: 1px solid #f0d8ac; border-radius: 10px; color: #785018; background: #fff8eb; font-size: 12px; line-height: 1.6; }.data-banner b { flex-shrink: 0; }
.chart-workspace { display: grid; grid-template-columns: 300px 1fr; gap: 18px; }.control-panel, .chart-panel { border: 1px solid var(--site-border); border-radius: var(--site-radius); background: var(--site-surface); }.control-panel { padding: 22px; }.panel-title { display: flex; align-items: center; gap: 10px; margin-bottom: 24px; }.panel-title span { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 8px; color: var(--site-on-accent); background: var(--site-accent); font-size: 10px; }.panel-title b { font-size: 14px; }.field-label { display: block; margin: 18px 0 9px; color: var(--site-muted); font-size: 11px; font-weight: 650; }.segmented { display: grid; grid-template-columns: repeat(3, 1fr); padding: 3px; border-radius: 9px; background: var(--site-bg); }.segmented button { min-height: 34px; border: 0; border-radius: 7px; color: var(--site-muted); background: transparent; font-size: 12px; cursor: pointer; }.segmented button.active { color: var(--site-fg); background: var(--site-surface); box-shadow: 0 2px 8px #1d1d1f0d; }select, input:not([type="checkbox"]) { width: 100%; box-sizing: border-box; min-height: 39px; padding: 0 11px; border: 1px solid var(--site-border); border-radius: 8px; outline: none; color: var(--site-fg); background: var(--site-bg); font: 12px var(--site-font); }select:focus, input:focus { border-color: var(--site-accent); }.switch-row { display: flex; align-items: center; gap: 8px; margin-top: 16px; color: var(--site-muted); font-size: 12px; }.switch-row input { accent-color: var(--site-accent); }.showcase-button { display: inline-flex; align-items: center; justify-content: center; min-height: 44px; padding: 0 18px; border: 1px solid transparent; border-radius: 10px; font-size: 12px; font-weight: 650; text-decoration: none; cursor: pointer; }.showcase-button.primary { color: var(--site-on-accent); background: var(--site-accent); }.full { width: 100%; margin-top: 24px; }.privacy-note { margin: 10px 0 0; color: var(--site-muted); font-size: 10px; line-height: 1.6; }
.chart-panel { overflow: hidden; }.chart-toolbar { min-height: 64px; padding: 12px 18px; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--site-border); }.chart-toolbar b { display: block; font-size: 13px; }.chart-toolbar small { color: var(--site-muted); font-size: 10px; }.chart-toolbar > span { padding: 6px 9px; border-radius: 999px; color: var(--site-accent); background: color-mix(in srgb, var(--site-accent) 8%, transparent); font-size: 10px; }.chart-canvas { height: 480px; }.chart-caption { padding: 13px 20px; border-top: 1px solid var(--site-border); color: var(--site-muted); font-size: 11px; }.sample-downloads { margin-top: 28px; padding: 26px; display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 30px; border: 1px solid var(--site-border); border-radius: var(--site-radius); background: color-mix(in srgb, var(--site-surface) 75%, transparent); }.sample-downloads h2 { margin: 10px 0 8px; font-size: 24px; letter-spacing: -.035em; }.sample-downloads p { max-width: 650px; margin: 0; color: var(--site-muted); font-size: 12px; line-height: 1.8; }.download-list { display: flex; flex-wrap: wrap; gap: 8px; justify-content: flex-end; }.download-list a { padding: 10px 12px; border: 1px solid var(--site-border); border-radius: 8px; color: var(--site-fg); background: var(--site-surface); font-size: 11px; text-decoration: none; }.download-list a:hover { color: var(--site-accent); border-color: var(--site-accent); }.backend-note { margin-top: 18px; padding: 19px 22px; border-left: 3px solid #9aa6b5; border-radius: 0 10px 10px 0; background: color-mix(in srgb, var(--site-surface) 70%, transparent); }.backend-note b { font-size: 12px; }.backend-note p { margin: 5px 0 0; color: var(--site-muted); font-size: 12px; line-height: 1.7; }
@media (max-width: 900px) { .chart-workspace { grid-template-columns: 1fr; }.control-panel { order: 2; }.demo-page-head { align-items: flex-start; flex-direction: column; }.sample-downloads { grid-template-columns: 1fr; }.download-list { justify-content: flex-start; } }
@media (max-width: 620px) { .demo-page { width: min(100% - 32px, 1280px); padding-top: 38px; }.demo-page-head h1 { font-size: calc(34px * var(--site-type, 1)); }.chart-canvas { height: 380px; } }
</style>
