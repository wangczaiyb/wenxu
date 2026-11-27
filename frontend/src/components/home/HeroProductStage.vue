<template>
  <figure class="product-stage" :style="{ '--hero-shift': `${parallax}px` }" aria-labelledby="hero-stage-caption">
    <div class="stage-ambient" aria-hidden="true"></div>
    <div class="stage-canvas" role="img" aria-label="文序工作空间界面示例：左侧为论文文档，右侧为科研图表，前方悬浮流程图与导出状态。">
      <div class="workspace-window" aria-hidden="true">
        <div class="window-bar">
          <div class="window-dots"><i></i><i></i><i></i></div>
          <span class="window-path">文序 / 材料性能研究</span>
          <span class="window-saved"><i></i>已保存</span>
        </div>
        <div class="workspace-body">
          <aside class="app-rail">
            <span class="rail-logo">文</span>
            <span class="rail-item is-active">
              <svg viewBox="0 0 18 18" fill="none"><path d="M4.5 2.5h6l3 3v10h-9v-13Z" stroke="currentColor" stroke-width="1.3" /><path d="M10.5 2.5v3h3M6.5 9h5M6.5 12h5" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" /></svg>
            </span>
            <span class="rail-item">
              <svg viewBox="0 0 18 18" fill="none"><path d="M3 14.5V10m4 4.5V6m4 8.5V3.5m4 11V8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" /></svg>
            </span>
            <span class="rail-item">
              <svg viewBox="0 0 18 18" fill="none"><rect x="3" y="3" width="4.5" height="4.5" rx="1" stroke="currentColor" stroke-width="1.2" /><rect x="10.5" y="10.5" width="4.5" height="4.5" rx="1" stroke="currentColor" stroke-width="1.2" /><path d="m7.5 5.2 5.5 5.4M10.8 5.2l-5.5 5.4" stroke="currentColor" stroke-width="1.2" /></svg>
            </span>
            <span class="rail-spacer"></span>
            <span class="rail-avatar">LY</span>
          </aside>

          <div class="document-pane">
            <div class="document-toolbar">
              <div><strong>论文正文</strong><span> / 第 3 节</span></div>
              <span class="toolbar-pill">标题 1</span>
              <span class="toolbar-pill">宋体 · 小四</span>
            </div>
            <div class="paper-sheet">
              <div class="paper-kicker">RESEARCH ARTICLE</div>
              <h3>Microstructure and mechanical<br />properties of graded composites</h3>
              <p class="paper-authors">Lin Yang · Chen Xu · Materials Science Lab</p>
              <div class="paper-rule"></div>
              <h4>3. Results and discussion</h4>
              <p>Figure 2 illustrates the evolution of the yield strength under different sintering temperatures. The results indicate a consistent upward trend across all sample groups.</p>
              <p class="paper-highlight">The optimized treatment increases strength while maintaining a refined grain structure, as shown in Fig. 2.</p>
              <div class="paper-columns">
                <div>
                  <p>Three replicate measurements were performed for each condition. Statistical significance was evaluated using a two-tailed test.</p>
                </div>
                <div>
                  <p>Error bars represent the standard deviation of the mean. All datasets were processed with the same normalization rule.</p>
                </div>
              </div>
              <div class="paper-caption"><b>Fig. 2</b><span>Temperature dependence of yield strength.</span></div>
            </div>
          </div>

          <aside class="chart-sidebar">
            <div class="sidebar-title"><span>图表样式</span><i></i></div>
            <div class="field-label">图表类型</div>
            <div class="chart-types"><span>柱状</span><span class="is-selected">折线</span><span>散点</span></div>
            <div class="field-label">配色主题</div>
            <div class="palette-row"><i></i><i></i><i></i><i></i><i></i></div>
            <div class="field-label">字体</div>
            <div class="select-like"><span>Arial</span><span>⌄</span></div>
            <div class="sidebar-export">
              <span>导出设置</span>
              <div><b>SVG</b><small>矢量</small></div>
              <div><b>PNG</b><small>300 DPI</small></div>
            </div>
          </aside>
        </div>
      </div>

      <div class="chart-float glass-card" aria-hidden="true">
        <div class="float-card-head"><span><i class="blue-dot"></i>Fig. 02</span><small>示例数据</small></div>
        <svg class="hero-chart" viewBox="0 0 260 150" fill="none">
          <path d="M34 18v108h208" stroke="var(--dl-border)" stroke-width="1" />
          <path d="M34 87h208M34 57h208M34 27h208" stroke="var(--dl-border-subtle)" stroke-width="1" stroke-dasharray="3 4" />
          <path d="M34 94 70 80 106 85 142 55 178 62 214 36 242 29" stroke="var(--dl-primary)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" />
          <path d="M34 105 70 99 106 103 142 84 178 87 214 69 242 61" stroke="var(--dl-teal)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" />
          <g fill="var(--dl-card)" stroke="var(--dl-primary)" stroke-width="1.8"><circle cx="70" cy="80" r="3.5" /><circle cx="106" cy="85" r="3.5" /><circle cx="142" cy="55" r="3.5" /><circle cx="178" cy="62" r="3.5" /><circle cx="214" cy="36" r="3.5" /><circle cx="242" cy="29" r="3.5" /></g>
          <text x="28" y="18" text-anchor="end" fill="var(--dl-text-tertiary)" font-size="8">MPa</text>
          <text x="34" y="140" text-anchor="middle" fill="var(--dl-text-tertiary)" font-size="8">800</text>
          <text x="106" y="140" text-anchor="middle" fill="var(--dl-text-tertiary)" font-size="8">1000</text>
          <text x="178" y="140" text-anchor="middle" fill="var(--dl-text-tertiary)" font-size="8">1200</text>
          <text x="242" y="140" text-anchor="middle" fill="var(--dl-text-tertiary)" font-size="8">1400 °C</text>
        </svg>
        <div class="chart-legend"><span><i></i>实验组</span><span><i></i>对照组</span><b>n = 6</b></div>
      </div>

      <div class="flow-float glass-card" aria-hidden="true">
        <div class="float-card-head"><span>实验流程</span><small>Diagram Studio</small></div>
        <div class="mini-flow">
          <div class="mini-node"><i>01</i><span>样品制备</span></div>
          <span class="mini-connector"></span>
          <div class="mini-node"><i>02</i><span>性能测试</span></div>
          <span class="mini-connector"></span>
          <div class="mini-node is-accent"><i>03</i><span>数据分析</span></div>
        </div>
      </div>

      <div class="document-chip glass-card" aria-hidden="true">
        <span class="file-icon">DOC</span>
        <span><b>manuscript_v3.docx</b><small>格式规则已应用</small></span>
        <span class="check-circle">✓</span>
      </div>

      <div class="export-chip glass-card" aria-hidden="true">
        <span class="export-icon">
          <svg viewBox="0 0 18 18" fill="none"><path d="M9 2.5v8m-3-3 3 3 3-3M3.5 12v3h11v-3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" /></svg>
        </span>
        <span><b>可发布图形已就绪</b><small>SVG · 300 DPI PNG</small></span>
      </div>
    </div>
    <figcaption id="hero-stage-caption"><span></span>文档、图表与流程图，在同一工作空间</figcaption>
  </figure>
</template>

<script setup lang="ts">
defineProps<{ parallax?: number }>();
</script>

<style scoped>
.product-stage {
  position: relative;
  width: 100%;
  min-width: 0;
  margin: 0;
  transform: translate3d(0, var(--hero-shift, 0px), 0);
  will-change: transform;
}

.stage-ambient {
  position: absolute;
  z-index: -1;
  inset: 3% -10% 0 -8%;
  background:
    radial-gradient(ellipse at 72% 24%, color-mix(in srgb, var(--dl-primary) 20%, transparent), transparent 48%),
    radial-gradient(ellipse at 22% 74%, color-mix(in srgb, var(--dl-teal) 15%, transparent), transparent 46%);
  filter: blur(8px);
}

.stage-canvas {
  position: relative;
  height: 544px;
  perspective: 1400px;
}

.workspace-window {
  position: absolute;
  top: 38px;
  left: 1%;
  width: 96%;
  height: 438px;
  overflow: hidden;
  border: 1px solid color-mix(in srgb, var(--dl-border) 85%, var(--dl-card));
  border-radius: 17px;
  background: var(--dl-card);
  box-shadow: 0 36px 85px color-mix(in srgb, var(--dl-primary) 16%, color-mix(in srgb, var(--dl-text) 9%, transparent)), 0 2px 8px color-mix(in srgb, var(--dl-text) 7%, transparent);
  transform: rotateY(-5deg) rotateX(1.4deg);
  transform-origin: 58% 50%;
}

.window-bar {
  height: 36px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 12px;
  border-bottom: 1px solid var(--dl-border-subtle);
  background: color-mix(in srgb, var(--dl-bg) 76%, var(--dl-card));
}

.window-dots {
  display: flex;
  gap: 5px;
}

.window-dots i {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--dl-border);
}

.window-dots i:first-child { background: color-mix(in srgb, var(--dl-danger) 55%, var(--dl-card)); }
.window-dots i:nth-child(2) { background: color-mix(in srgb, var(--dl-warning) 55%, var(--dl-card)); }
.window-dots i:nth-child(3) { background: color-mix(in srgb, var(--dl-success) 55%, var(--dl-card)); }

.window-path {
  color: var(--dl-text-secondary);
  font-size: 9px;
  font-weight: 560;
}

.window-saved {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--dl-text-tertiary);
  font-size: 8px;
}

.window-saved i {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--dl-success);
}

.workspace-body {
  height: calc(100% - 36px);
  display: flex;
}

.app-rail {
  width: 40px;
  flex: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 9px;
  padding: 10px 0;
  border-right: 1px solid var(--dl-border-subtle);
  background: color-mix(in srgb, var(--dl-bg) 48%, var(--dl-card));
}

.rail-logo {
  display: grid;
  width: 22px;
  height: 22px;
  place-items: center;
  margin-bottom: 5px;
  border-radius: 7px;
  color: var(--dl-card);
  background: var(--dl-primary);
  font-size: 10px;
  font-weight: 700;
}

.rail-item {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  border-radius: 7px;
  color: var(--dl-text-tertiary);
}

.rail-item svg { width: 17px; height: 17px; }
.rail-item.is-active { color: var(--dl-primary); background: var(--dl-state-hover); }
.rail-spacer { flex: 1; }
.rail-avatar {
  display: grid;
  width: 22px;
  height: 22px;
  place-items: center;
  border-radius: 50%;
  color: var(--dl-primary);
  background: color-mix(in srgb, var(--dl-primary) 10%, var(--dl-card));
  font-size: 7px;
  font-weight: 700;
}

.document-pane {
  min-width: 0;
  flex: 1;
  padding: 0 14px 16px;
  background: var(--dl-bg);
}

.document-toolbar {
  height: 39px;
  display: flex;
  align-items: center;
  gap: 7px;
  color: var(--dl-text-secondary);
  font-size: 8px;
}

.document-toolbar strong { color: var(--dl-text); font-weight: 600; }
.toolbar-pill {
  margin-left: auto;
  padding: 4px 7px;
  border: 1px solid var(--dl-border);
  border-radius: 5px;
  background: var(--dl-card);
  font-size: 7px;
}
.toolbar-pill + .toolbar-pill { margin-left: 0; }

.paper-sheet {
  height: 342px;
  padding: 24px 27px;
  overflow: hidden;
  border: 1px solid var(--dl-border-subtle);
  background: var(--dl-card);
  box-shadow: var(--dl-shadow-sm);
}

.paper-kicker {
  color: var(--dl-primary);
  font-size: 6px;
  font-weight: 700;
  letter-spacing: 0.16em;
}

.paper-sheet h3 {
  margin: 8px 0 5px;
  color: var(--dl-text);
  font-family: Georgia, "Times New Roman", serif;
  font-size: 15px;
  font-weight: 600;
  line-height: 1.2;
  letter-spacing: -0.025em;
}

.paper-authors {
  margin: 0;
  color: var(--dl-text-tertiary);
  font-size: 6.5px;
}

.paper-rule {
  height: 1px;
  margin: 13px 0;
  background: var(--dl-border-subtle);
}

.paper-sheet h4 {
  margin: 0 0 7px;
  color: var(--dl-text);
  font-size: 9px;
}

.paper-sheet p {
  margin: 0 0 7px;
  color: var(--dl-text-secondary);
  font-family: Georgia, "Times New Roman", serif;
  font-size: 7.4px;
  line-height: 1.55;
}

.paper-sheet .paper-highlight {
  padding: 4px 5px;
  color: var(--dl-text);
  background: color-mix(in srgb, var(--dl-primary) 7%, transparent);
}

.paper-columns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.paper-caption {
  display: flex;
  gap: 6px;
  margin-top: 12px;
  padding-top: 7px;
  border-top: 1px solid var(--dl-border-subtle);
  color: var(--dl-text-secondary);
  font-size: 6.5px;
}

.paper-caption b { color: var(--dl-text); }

.chart-sidebar {
  width: 142px;
  flex: none;
  padding: 15px 12px;
  border-left: 1px solid var(--dl-border-subtle);
  background: var(--dl-card);
}

.sidebar-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
  color: var(--dl-text);
  font-size: 9px;
  font-weight: 650;
}

.sidebar-title i {
  width: 13px;
  height: 1px;
  background: var(--dl-border);
  box-shadow: 0 4px var(--dl-border);
}

.field-label {
  margin: 13px 0 6px;
  color: var(--dl-text-tertiary);
  font-size: 7px;
}

.chart-types {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 3px;
}

.chart-types span {
  padding: 6px 0;
  border: 1px solid var(--dl-border-subtle);
  border-radius: 4px;
  color: var(--dl-text-secondary);
  background: var(--dl-card);
  text-align: center;
  font-size: 6.5px;
}

.chart-types .is-selected {
  border-color: color-mix(in srgb, var(--dl-primary) 35%, var(--dl-border));
  color: var(--dl-primary);
  background: var(--dl-state-hover);
}

.palette-row { display: flex; gap: 5px; }
.palette-row i { width: 18px; height: 18px; border: 2px solid var(--dl-card); border-radius: 50%; box-shadow: 0 0 0 1px var(--dl-border-subtle); background: var(--dl-primary); }
.palette-row i:nth-child(2) { background: var(--dl-teal); }
.palette-row i:nth-child(3) { background: color-mix(in srgb, var(--dl-primary) 45%, var(--dl-card)); }
.palette-row i:nth-child(4) { background: color-mix(in srgb, var(--dl-warning) 68%, var(--dl-card)); }
.palette-row i:nth-child(5) { background: var(--dl-text-tertiary); }

.select-like {
  display: flex;
  justify-content: space-between;
  padding: 6px 7px;
  border: 1px solid var(--dl-border);
  border-radius: 4px;
  color: var(--dl-text-secondary);
  font-size: 7px;
}

.sidebar-export {
  margin-top: 18px;
  padding-top: 11px;
  border-top: 1px solid var(--dl-border-subtle);
}

.sidebar-export > span { color: var(--dl-text-tertiary); font-size: 7px; }
.sidebar-export div { display: flex; align-items: center; justify-content: space-between; margin-top: 7px; }
.sidebar-export b { color: var(--dl-text); font-size: 7px; }
.sidebar-export small { color: var(--dl-text-tertiary); font-size: 6px; }

.glass-card {
  border: 1px solid color-mix(in srgb, var(--dl-card) 70%, var(--dl-border));
  background: color-mix(in srgb, var(--dl-card) 91%, transparent);
  box-shadow: var(--dl-shadow-md);
  -webkit-backdrop-filter: blur(16px);
  backdrop-filter: blur(16px);
}

.chart-float {
  position: absolute;
  z-index: 3;
  left: -4%;
  bottom: 12px;
  width: 270px;
  padding: 13px 15px 11px;
  border-radius: 14px;
  transform: rotate(-1.8deg) translateZ(30px);
}

.float-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 7px;
  color: var(--dl-text);
  font-size: 9px;
  font-weight: 650;
}

.float-card-head > span { display: inline-flex; align-items: center; gap: 5px; }
.float-card-head small { color: var(--dl-text-tertiary); font-size: 7px; font-weight: 450; }
.blue-dot { width: 6px; height: 6px; border-radius: 2px; background: var(--dl-primary); }
.hero-chart { display: block; width: 100%; height: auto; }
.chart-legend { display: flex; align-items: center; gap: 12px; margin-top: 2px; color: var(--dl-text-secondary); font-size: 7px; }
.chart-legend span { display: inline-flex; align-items: center; gap: 4px; }
.chart-legend i { width: 10px; height: 2px; border-radius: 2px; background: var(--dl-primary); }
.chart-legend span:nth-child(2) i { background: var(--dl-teal); }
.chart-legend b { margin-left: auto; color: var(--dl-text-tertiary); font-weight: 500; }

.flow-float {
  position: absolute;
  z-index: 4;
  top: 0;
  right: -3%;
  width: 238px;
  padding: 12px 14px 14px;
  border-radius: 13px;
  transform: rotate(2.4deg) translateZ(45px);
}

.mini-flow {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.mini-node {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  min-width: 52px;
  padding: 7px 5px;
  border: 1px solid var(--dl-border);
  border-radius: 6px;
  background: var(--dl-card);
}

.mini-node i { color: var(--dl-text-tertiary); font-size: 6px; font-style: normal; }
.mini-node span { color: var(--dl-text); font-size: 7px; font-weight: 550; }
.mini-node.is-accent { border-color: color-mix(in srgb, var(--dl-primary) 28%, var(--dl-border)); background: var(--dl-state-hover); }
.mini-node.is-accent i { color: var(--dl-primary); }
.mini-connector { position: relative; width: 13px; height: 1px; background: var(--dl-border); }
.mini-connector::after { content: ""; position: absolute; top: -2px; right: 0; width: 4px; height: 4px; border-top: 1px solid var(--dl-border); border-right: 1px solid var(--dl-border); transform: rotate(45deg); }

.document-chip,
.export-chip {
  position: absolute;
  z-index: 5;
  display: flex;
  align-items: center;
  gap: 9px;
  border-radius: 11px;
}

.document-chip {
  top: 116px;
  left: -8%;
  padding: 9px 11px;
  transform: rotate(-3deg) translateZ(60px);
}

.file-icon {
  display: grid;
  width: 29px;
  height: 34px;
  place-items: center;
  border-radius: 5px;
  color: var(--dl-primary);
  background: var(--dl-state-hover);
  font-size: 7px;
  font-weight: 750;
}

.document-chip > span:nth-child(2),
.export-chip > span:nth-child(2) { display: flex; flex-direction: column; gap: 2px; }
.document-chip b,
.export-chip b { color: var(--dl-text); font-size: 8px; font-weight: 650; }
.document-chip small,
.export-chip small { color: var(--dl-text-tertiary); font-size: 6.5px; }
.check-circle { display: grid; width: 16px; height: 16px; place-items: center; border-radius: 50%; color: var(--dl-card); background: var(--dl-success); font-size: 9px; }

.export-chip {
  right: -3%;
  bottom: 54px;
  padding: 10px 13px;
  transform: rotate(1.5deg) translateZ(65px);
}

.export-icon { display: grid; width: 29px; height: 29px; place-items: center; border-radius: 8px; color: var(--dl-teal); background: color-mix(in srgb, var(--dl-teal) 9%, var(--dl-card)); }
.export-icon svg { width: 17px; height: 17px; }

figcaption {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 14px;
  color: var(--dl-text-tertiary);
  font-size: var(--dl-text-xs);
  letter-spacing: 0.01em;
}

figcaption span { width: 5px; height: 5px; border-radius: 50%; background: var(--dl-success); }

@media (max-width: 1200px) {
  .stage-canvas { height: 505px; }
  .workspace-window { height: 414px; }
  .chart-sidebar { width: 124px; padding-inline: 9px; }
  .paper-sheet { padding-inline: 20px; }
  .document-chip { left: -3%; }
  .chart-float { left: -2%; width: 245px; }
  .flow-float { right: -1%; width: 220px; }
}

@media (max-width: 1024px) {
  .product-stage { max-width: 760px; margin-inline: auto; }
  .stage-canvas { height: 540px; }
  .workspace-window { height: 445px; }
  .chart-sidebar { width: 142px; }
  .paper-sheet { padding-inline: 27px; }
  .document-chip { left: -1%; }
  .chart-float { left: 0; width: 260px; }
  .flow-float { right: 0; width: 238px; }
}

@media (max-width: 680px) {
  .product-stage { transform: none; will-change: auto; }
  .stage-canvas { height: 416px; perspective: none; }
  .workspace-window { top: 48px; left: 0; width: 100%; height: 326px; border-radius: 12px; transform: none; box-shadow: var(--dl-shadow-md); }
  .window-bar { height: 30px; }
  .workspace-body { height: calc(100% - 30px); }
  .app-rail { width: 32px; gap: 7px; padding-top: 8px; }
  .rail-item { width: 24px; height: 24px; }
  .rail-item svg { width: 14px; height: 14px; }
  .rail-logo { width: 19px; height: 19px; }
  .document-pane { padding: 0 8px 10px; }
  .document-toolbar { height: 31px; }
  .toolbar-pill:last-child { display: none; }
  .paper-sheet { height: 260px; padding: 17px 17px; }
  .paper-sheet h3 { font-size: 11px; }
  .paper-sheet h4 { font-size: 8px; }
  .paper-sheet p { font-size: 6.4px; line-height: 1.45; }
  .paper-columns { gap: 8px; }
  .chart-sidebar { display: none; }
  .chart-float { left: -1%; bottom: 0; width: 205px; padding: 10px 12px 8px; border-radius: 11px; transform: rotate(-1deg); }
  .flow-float { top: 4px; right: -1%; width: 180px; padding: 9px 10px 10px; border-radius: 10px; transform: rotate(1deg); }
  .mini-node { min-width: 43px; padding: 5px 3px; }
  .mini-node span { font-size: 6px; }
  .mini-connector { width: 9px; }
  .float-card-head { font-size: 7px; }
  .float-card-head small { font-size: 6px; }
  .chart-legend { font-size: 6px; }
  .document-chip { display: none; }
  .export-chip { right: 0; bottom: 46px; padding: 8px 10px; transform: rotate(1deg); }
  .export-icon { width: 25px; height: 25px; }
  .document-chip b, .export-chip b { font-size: 7px; }
  .document-chip small, .export-chip small { font-size: 6px; }
  figcaption { margin-top: 8px; font-size: 10px; }
}

@media (prefers-reduced-motion: reduce) {
  .product-stage { transform: none; will-change: auto; }
}
</style>
