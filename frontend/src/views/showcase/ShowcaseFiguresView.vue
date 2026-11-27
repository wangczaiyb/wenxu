<template>
  <div class="demo-page">
    <section class="demo-page-head">
      <div><span class="showcase-kicker">01 · FIGURE COMPOSER</span><h1>论文配图演示</h1><p>输入：原创合成实验数据与配图目标。修改构图、配色和强调模块，输出可下载的 SVG / PNG。</p></div>
      <div class="boundary-badges"><span class="real">本地真实交互</span><span>无需后端</span></div>
    </section>

    <div class="figure-workspace">
      <aside class="control-panel">
        <div class="panel-title"><span>01</span><b>配置配图</b></div>
        <label class="field-label">构图</label>
        <div class="segmented">
          <button v-for="item in layouts" :key="item.id" :class="{ active: layout === item.id }" @click="layout = item.id">{{ item.label }}</button>
        </div>
        <label class="field-label">配色</label>
        <div class="palette-list">
          <button v-for="item in palettes" :key="item.id" :class="{ active: palette === item.id }" @click="palette = item.id">
            <span><i :style="{ background: item.colors[0] }"></i><i :style="{ background: item.colors[1] }"></i><i :style="{ background: item.colors[2] }"></i></span>{{ item.label }}
          </button>
        </div>
        <label class="field-label">强调模块</label>
        <div class="check-list">
          <label v-for="item in panels" :key="item.id"><input v-model="emphasis" type="checkbox" :value="item.id" />{{ item.label }}</label>
        </div>
        <label class="field-label" for="figure-prompt">配图提示词</label>
        <textarea id="figure-prompt" v-model="prompt" rows="7"></textarea>
        <button class="showcase-button secondary full" @click="copyPrompt">{{ copied ? "已复制提示词" : "复制提示词" }}</button>
        <p class="privacy-note">提示词与图形均在浏览器内处理，不会上传。</p>
      </aside>

      <section class="canvas-panel">
        <div class="canvas-toolbar"><div><b>输出预览</b><small>合成示例数据 · 非真实实验结论</small></div><div class="export-actions"><button @click="download('svg')">导出 SVG</button><button class="primary" @click="download('png')">导出 PNG</button></div></div>
        <div class="figure-canvas" v-html="figureSvg"></div>
        <div class="caption">图 1　合成实验趋势与分组结果示例。A：处理组趋势；B：对照组趋势；C：分组均值比较。</div>
      </section>
    </div>

    <section class="explain-grid">
      <article><span>输入</span><h3>明确的示例数据</h3><p>三组合成趋势与分组均值，仅用于展示构图和视觉编码。</p></article>
      <article><span>可修改</span><h3>构图与视觉参数</h3><p>切换三面板或主图构图、选择配色、控制强调模块，并编辑提示词。</p></article>
      <article><span>输出</span><h3>浏览器内矢量图</h3><p>SVG 由前端模板生成，PNG 在本地 Canvas 转换导出，不经过服务器。</p></article>
    </section>
    <section class="backend-note"><b>仍需完整工作台</b><p>真实数据导入、Matplotlib 出版级渲染、云端项目保存与 PDF/TIFF 导出不在公开演示范围内。</p></section>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";

type LayoutId = "triple" | "hero";
const layouts = [{ id: "triple" as LayoutId, label: "三面板" }, { id: "hero" as LayoutId, label: "主图 + 侧栏" }];
const palettes = [
  { id: "academic", label: "学术蓝", colors: ["#246bfd", "#0d9f85", "#f5b95f"] },
  { id: "journal", label: "期刊紫", colors: ["#6d5bd0", "#c4679b", "#e5a12b"] },
  { id: "mono", label: "灰度蓝", colors: ["#315a7d", "#7793a8", "#b7c4cf"] },
];
const panels = [{ id: "a", label: "A · 处理组趋势" }, { id: "b", label: "B · 对照组趋势" }, { id: "c", label: "C · 分组均值" }];
const layout = ref<LayoutId>("triple");
const palette = ref("academic");
const emphasis = ref(["a", "b", "c"]);
const copied = ref(false);
const prompt = ref("请将原创合成实验数据整理为论文配图：A 展示处理组趋势，B 展示对照组趋势，C 比较分组均值。统一坐标轴、字号、图例和期刊配色，突出关键趋势，输出清晰的矢量图。");

const activePalette = computed(() => palettes.find((item) => item.id === palette.value) || palettes[0]);
const figureSvg = computed(() => {
  const [blue, green, amber] = activePalette.value.colors;
  const opacity = (id: string) => emphasis.value.includes(id) ? 1 : 0.22;
  const chartA = `<g opacity="${opacity("a")}"><rect x="24" y="24" width="294" height="220" rx="14" fill="#f7f9ff" stroke="${blue}" stroke-opacity=".22"/><text x="46" y="54" font-size="15" font-weight="700" fill="#1d2a44">A · 处理组趋势</text><path d="M52 204H294M52 204V82" stroke="#aeb9cc"/><path d="M58 190 104 164 150 174 196 122 242 134 288 88" fill="none" stroke="${blue}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><g fill="${blue}"><circle cx="58" cy="190" r="4"/><circle cx="104" cy="164" r="4"/><circle cx="150" cy="174" r="4"/><circle cx="196" cy="122" r="4"/><circle cx="242" cy="134" r="4"/><circle cx="288" cy="88" r="4"/></g></g>`;
  const chartB = `<g opacity="${opacity("b")}"><rect x="336" y="24" width="294" height="220" rx="14" fill="#f5fbf9" stroke="${green}" stroke-opacity=".22"/><text x="358" y="54" font-size="15" font-weight="700" fill="#193b34">B · 对照组趋势</text><path d="M364 204H606M364 204V82" stroke="#aeb9cc"/><path d="M370 178 416 171 462 158 508 151 554 139 600 126" fill="none" stroke="${green}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><g fill="${green}"><circle cx="370" cy="178" r="4"/><circle cx="416" cy="171" r="4"/><circle cx="462" cy="158" r="4"/><circle cx="508" cy="151" r="4"/><circle cx="554" cy="139" r="4"/><circle cx="600" cy="126" r="4"/></g></g>`;
  const chartC = `<g opacity="${opacity("c")}"><rect x="24" y="262" width="606" height="220" rx="14" fill="#fffaf2" stroke="${amber}" stroke-opacity=".25"/><text x="46" y="292" font-size="15" font-weight="700" fill="#49351d">C · 分组均值比较</text><path d="M58 442H596M58 442V320" stroke="#b9b0a2"/><g><rect x="112" y="388" width="58" height="54" rx="5" fill="${blue}"/><rect x="244" y="364" width="58" height="78" rx="5" fill="${green}"/><rect x="376" y="340" width="58" height="102" rx="5" fill="${amber}"/><rect x="508" y="378" width="58" height="64" rx="5" fill="#91a4bd"/></g><g font-size="12" fill="#6c6255" text-anchor="middle"><text x="141" y="462">组 1</text><text x="273" y="462">组 2</text><text x="405" y="462">组 3</text><text x="537" y="462">组 4</text></g></g>`;
  const hero = `<g opacity="${opacity("a")}"><rect x="24" y="24" width="606" height="280" rx="14" fill="#f7f9ff" stroke="${blue}" stroke-opacity=".22"/><text x="48" y="56" font-size="16" font-weight="700" fill="#1d2a44">合成实验趋势 · 强调视图</text><path d="M58 266H594M58 266V88" stroke="#aeb9cc"/><path d="M66 244 142 218 218 226 294 170 370 184 446 128 522 142 586 86" fill="none" stroke="${blue}" stroke-width="5" stroke-linecap="round"/><path d="M66 252 142 244 218 232 294 218 370 204 446 186 522 174 586 156" fill="none" stroke="${green}" stroke-width="3" stroke-dasharray="7 6"/></g><g opacity="${opacity("c")}"><rect x="24" y="322" width="294" height="160" rx="14" fill="#fffaf2"/><text x="46" y="350" font-size="14" font-weight="700" fill="#49351d">C · 分组均值</text><rect x="66" y="402" width="42" height="52" rx="4" fill="${blue}"/><rect x="138" y="382" width="42" height="72" rx="4" fill="${green}"/><rect x="210" y="368" width="42" height="86" rx="4" fill="${amber}"/></g><g opacity="${opacity("b")}"><rect x="336" y="322" width="294" height="160" rx="14" fill="#f5fbf9"/><text x="358" y="350" font-size="14" font-weight="700" fill="#193b34">B · 对照趋势</text><path d="M366 436 414 420 462 408 510 394 594 374" fill="none" stroke="${green}" stroke-width="4"/></g>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 654 506" font-family="Arial, 'Microsoft YaHei', sans-serif"><rect width="654" height="506" fill="#ffffff"/>${layout.value === "triple" ? chartA + chartB + chartC : hero}</svg>`;
});

function downloadBlob(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function copyPrompt() {
  try {
    await navigator.clipboard.writeText(prompt.value);
  } catch {
    const area = document.createElement("textarea");
    area.value = prompt.value;
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }
  copied.value = true;
  setTimeout(() => copied.value = false, 1800);
}

async function download(format: "svg" | "png") {
  if (format === "svg") {
    downloadBlob(new Blob([figureSvg.value], { type: "image/svg+xml;charset=utf-8" }), "wenxu-figure-demo.svg");
    return;
  }
  const url = URL.createObjectURL(new Blob([figureSvg.value], { type: "image/svg+xml;charset=utf-8" }));
  try {
    const image = new Image();
    await new Promise<void>((resolve, reject) => { image.onload = () => resolve(); image.onerror = () => reject(new Error("图形渲染失败")); image.src = url; });
    const canvas = document.createElement("canvas");
    canvas.width = 1308;
    canvas.height = 1012;
    const context = canvas.getContext("2d");
    if (!context) return;
    context.fillStyle = "#fff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/png"));
    if (blob) downloadBlob(blob, "wenxu-figure-demo.png");
  } finally {
    URL.revokeObjectURL(url);
  }
}
</script>

<style scoped>
.demo-page { width: min(100% - 48px, 1280px); margin: auto; padding: 58px 0 0; }
.demo-page-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 30px; margin-bottom: 30px; }.demo-page-head h1 { margin: 12px 0 10px; font-size: calc(42px * var(--site-type, 1)); letter-spacing: -.05em; }.demo-page-head p { max-width: 690px; margin: 0; color: var(--site-muted); font-size: 14px; line-height: 1.8; }.boundary-badges { display: flex; gap: 8px; flex-shrink: 0; }.boundary-badges span { padding: 7px 10px; border: 1px solid var(--site-border); border-radius: 999px; color: var(--site-muted); background: var(--site-surface); font-size: 11px; }.boundary-badges .real { color: #137a52; border-color: #bde5d3; background: #edf9f3; }
.figure-workspace { display: grid; grid-template-columns: 310px 1fr; gap: 18px; }.control-panel, .canvas-panel { border: 1px solid var(--site-border); border-radius: var(--site-radius); background: var(--site-surface); }.control-panel { padding: 22px; }.panel-title { display: flex; align-items: center; gap: 10px; margin-bottom: 24px; }.panel-title span { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 8px; color: var(--site-on-accent); background: var(--site-accent); font-size: 10px; }.panel-title b { font-size: 14px; }.field-label { display: block; margin: 18px 0 9px; color: var(--site-muted); font-size: 11px; font-weight: 650; }.segmented { display: grid; grid-template-columns: 1fr 1fr; padding: 3px; border-radius: 9px; background: var(--site-bg); }.segmented button { min-height: 34px; border: 0; border-radius: 7px; color: var(--site-muted); background: transparent; font-size: 12px; cursor: pointer; }.segmented button.active { color: var(--site-fg); background: var(--site-surface); box-shadow: 0 2px 8px #1d1d1f0d; }.palette-list { display: grid; gap: 7px; }.palette-list button { display: flex; align-items: center; gap: 10px; min-height: 38px; padding: 0 10px; border: 1px solid var(--site-border); border-radius: 8px; color: var(--site-muted); background: transparent; font-size: 12px; cursor: pointer; }.palette-list button.active { border-color: var(--site-accent); color: var(--site-fg); }.palette-list button > span { display: flex; }.palette-list i { width: 13px; height: 13px; border-radius: 50%; border: 2px solid white; }.palette-list i + i { margin-left: -4px; }.check-list { display: grid; gap: 8px; }.check-list label { display: flex; align-items: center; gap: 8px; color: var(--site-muted); font-size: 12px; }.check-list input { accent-color: var(--site-accent); }textarea { width: 100%; resize: vertical; box-sizing: border-box; padding: 11px; border: 1px solid var(--site-border); border-radius: 9px; outline: none; color: var(--site-fg); background: var(--site-bg); font: 12px/1.7 var(--site-font); }textarea:focus { border-color: var(--site-accent); }.full { width: 100%; margin-top: 10px; min-height: 39px; }.privacy-note { margin: 10px 0 0; color: var(--site-muted); font-size: 10px; line-height: 1.6; }
.canvas-panel { overflow: hidden; }.canvas-toolbar { min-height: 66px; padding: 12px 18px; display: flex; align-items: center; justify-content: space-between; gap: 16px; border-bottom: 1px solid var(--site-border); }.canvas-toolbar b { display: block; font-size: 13px; }.canvas-toolbar small { color: var(--site-muted); font-size: 10px; }.export-actions { display: flex; gap: 8px; }.export-actions button { min-height: 34px; padding: 0 12px; border: 1px solid var(--site-border); border-radius: 8px; color: var(--site-fg); background: var(--site-surface); font-size: 11px; cursor: pointer; }.export-actions .primary { color: var(--site-on-accent); border-color: var(--site-accent); background: var(--site-accent); }.figure-canvas { padding: 28px; background: #eef1f5; }.figure-canvas :deep(svg) { display: block; width: 100%; height: auto; border-radius: 8px; background: white; box-shadow: 0 12px 35px #1d1d1f12; }.caption { padding: 13px 20px; color: var(--site-muted); font-size: 11px; }
.explain-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-top: 22px; }.explain-grid article { padding: 21px; border: 1px solid var(--site-border); border-radius: var(--site-radius); }.explain-grid span { color: var(--site-accent); font-size: 10px; font-weight: 750; }.explain-grid h3 { margin: 9px 0 7px; font-size: 15px; }.explain-grid p { margin: 0; color: var(--site-muted); font-size: 12px; line-height: 1.75; }.backend-note { margin-top: 18px; padding: 19px 22px; border-left: 3px solid #9aa6b5; border-radius: 0 10px 10px 0; background: color-mix(in srgb, var(--site-surface) 70%, transparent); }.backend-note b { font-size: 12px; }.backend-note p { margin: 5px 0 0; color: var(--site-muted); font-size: 12px; line-height: 1.7; }
@media (max-width: 900px) { .figure-workspace { grid-template-columns: 1fr; }.control-panel { order: 2; }.demo-page-head { align-items: flex-start; flex-direction: column; }.explain-grid { grid-template-columns: 1fr; } }
@media (max-width: 620px) { .demo-page { width: min(100% - 32px, 1280px); padding-top: 38px; }.demo-page-head h1 { font-size: calc(34px * var(--site-type, 1)); }.figure-canvas { padding: 12px; }.canvas-toolbar { align-items: flex-start; flex-direction: column; } }
</style>
