<template>
  <div class="showcase-home">
    <section class="showcase-hero">
      <div class="hero-orbit" aria-hidden="true"><i></i><i></i><i></i></div>
      <div class="hero-copy">
        <span class="showcase-kicker">WENXU INTERACTIVE SHOWCASE</span>
        <h1>先亲手试一试，<br />再决定如何创作。</h1>
        <p>无需注册，也无需登录 Qoder。用公开样例体验论文配图、流程图、科研绘图与文档规范化，所有修改都只发生在你的浏览器。</p>
        <div class="hero-actions">
          <a class="showcase-button primary" href="#demos">开始体验演示</a>
          <a class="showcase-button secondary" href="/showcase/figures">先看论文配图</a>
        </div>
        <div class="hero-meta"><span>本地真实交互</span><span>合成示例数据</span><span>无需账号</span></div>
      </div>
      <div class="hero-visual" aria-label="文序演示产品主视觉">
        <div class="visual-window">
          <div class="visual-bar"><i></i><i></i><i></i><span>Wenxu / Figure Composer</span></div>
          <div class="visual-body">
            <div class="visual-sidebar"><b></b><span></span><span></span><span></span><span></span></div>
            <div class="visual-canvas">
              <svg viewBox="0 0 520 300" role="img" aria-label="三面板科研配图示例">
                <rect x="16" y="18" width="154" height="118" rx="10" fill="#eef4ff" />
                <rect x="183" y="18" width="154" height="118" rx="10" fill="#eef8f5" />
                <rect x="350" y="18" width="154" height="118" rx="10" fill="#fff5e9" />
                <path d="M34 111 65 91 96 101 127 66 151 76" fill="none" stroke="#246bfd" stroke-width="3" />
                <path d="M201 111 232 81 263 91 294 57 318 68" fill="none" stroke="#0d9f85" stroke-width="3" />
                <circle cx="375" cy="96" r="24" fill="#f5b95f" /><circle cx="435" cy="73" r="33" fill="#ec8f5b" /><circle cx="478" cy="106" r="17" fill="#f5cf8d" />
                <rect x="16" y="153" width="488" height="129" rx="10" fill="#f7f8fb" />
                <path d="M45 249h430M45 249V178" stroke="#aeb7c8" />
                <rect x="76" y="215" width="34" height="34" rx="4" fill="#246bfd" /><rect x="137" y="195" width="34" height="54" rx="4" fill="#66a0ff" /><rect x="198" y="224" width="34" height="25" rx="4" fill="#9dc2ff" /><rect x="259" y="184" width="34" height="65" rx="4" fill="#0d9f85" /><rect x="320" y="204" width="34" height="45" rx="4" fill="#64c4ad" /><rect x="381" y="173" width="34" height="76" rx="4" fill="#f5b95f" />
              </svg>
            </div>
          </div>
        </div>
        <div class="floating-chip chip-one">SVG / PNG 本地导出</div>
        <div class="floating-chip chip-two">不保存到云端</div>
      </div>
    </section>

    <section id="demos" class="showcase-section">
      <div class="section-heading">
        <div><span class="showcase-kicker">CHOOSE A DEMO</span><h2>四个场景，直接操作。</h2></div>
        <p>每个场景都标明输入、可修改项和输出，不把静态案例冒充实时生成。</p>
      </div>
      <div class="demo-grid">
        <RouterLink class="demo-card" to="/showcase/figures">
          <div class="demo-art figure-art"><span>A</span><span>B</span><span>C</span><i></i></div>
          <div class="demo-card-body"><small>01 · FIGURE COMPOSER</small><h3>论文配图</h3><p>切换构图、配色和强调模块，复制提示词并导出 SVG / PNG。</p><b>实际本地交互 →</b></div>
        </RouterLink>
        <RouterLink class="demo-card" to="/showcase/diagrams">
          <div class="demo-art diagram-art"><span>输入</span><i></i><span>处理</span><i></i><span>输出</span></div>
          <div class="demo-card-body"><small>02 · DIAGRAM STUDIO</small><h3>流程图</h3><p>拖动节点、修改文字、增删节点与连线，并导出矢量图。</p><b>实际本地交互 →</b></div>
        </RouterLink>
        <RouterLink class="demo-card" to="/showcase/charts">
          <div class="demo-art chart-art"><svg viewBox="0 0 300 130"><path d="M20 108 66 84 112 92 158 52 204 65 278 22" fill="none" stroke="#246bfd" stroke-width="4" /><path d="M20 108 66 96 112 72 158 80 204 42 278 48" fill="none" stroke="#0d9f85" stroke-width="3" stroke-dasharray="6 5" /></svg></div>
          <div class="demo-card-body"><small>03 · SCIENTIFIC STUDIO</small><h3>科研绘图</h3><p>使用明确标注的合成数据切换图表和主题，下载交互预览。</p><b>实际本地交互 →</b></div>
        </RouterLink>
        <RouterLink class="demo-card" to="/showcase/documents">
          <div class="demo-art document-art"><div><i></i><i></i><i></i><i></i></div><span>→</span><div class="after"><i></i><i></i><i></i><i></i></div></div>
          <div class="demo-card-body"><small>04 · DOCUMENT ENGINEERING</small><h3>文档规范化</h3><p>切换案例步骤，查看格式差异，并下载无隐私示例结果。</p><b>案例演示 →</b></div>
        </RouterLink>
      </div>
    </section>

    <section class="showcase-section boundary-section">
      <div class="section-heading"><div><span class="showcase-kicker">CLEAR BOUNDARIES</span><h2>哪些是真实交互，哪些是案例？</h2></div></div>
      <div class="boundary-grid">
        <article><span class="status-dot real"></span><h3>可实际操作的本地功能</h3><p>配图参数与导出、Vue Flow 编辑与 SVG/PNG 导出、ECharts 图表切换与 PNG 下载、浏览器内状态保存。</p></article>
        <article><span class="status-dot replay"></span><h3>预先生成的示例结果</h3><p>出版级图表文件、AI 案例回放和文档规范化结果。它们是公开样例，不是刚刚由后台实时生成。</p></article>
        <article><span class="status-dot backend"></span><h3>仍需完整工作台</h3><p>账号与云端项目、私人文件上传、Matplotlib 出版级渲染、真实 AI 推理和云端保存。公开演示不提供这些服务。</p></article>
      </div>
    </section>

    <section class="showcase-section ai-replay">
      <div><span class="showcase-kicker">AI CASE REPLAY</span><h2>AI 助手案例回放</h2><p>下面展示一次预设的配图提示词优化过程。没有连接模型，也不会显示虚假的实时生成进度。</p></div>
      <div class="replay-card">
        <div class="replay-label">案例回放 · 非实时生成</div>
        <p><b>你</b>请把这三个实验面板整理成论文配图，统一字号和配色。</p>
        <p><b>文序 AI</b>建议采用 A/B/C 三面板横向构图，统一坐标轴、字号与图例位置，并突出关键趋势。可继续在论文配图演示中手动调整。</p>
      </div>
    </section>

    <section class="workspace-notice">
      <div><span class="showcase-kicker">FULL WORKSPACE</span><h2>完整工作台暂未开放</h2><p>当前公开站点专注于无需账号的交互演示。真实账号、项目、上传和云端保存能力仍需完整服务支持。</p></div>
      <a class="showcase-button primary" href="#demos">继续体验演示</a>
    </section>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped>
.showcase-home { overflow: hidden; }
.showcase-hero { position: relative; width: min(100% - 48px, 1280px); min-height: 610px; margin: auto; padding: 96px 0 70px; display: grid; grid-template-columns: .92fr 1.08fr; align-items: center; gap: 54px; }
.showcase-kicker { color: var(--site-accent); font-size: 11px; font-weight: 750; letter-spacing: .14em; }
.hero-copy h1 { margin: 18px 0 22px; font-size: calc(52px * var(--site-type, 1)); line-height: 1.08; letter-spacing: -.055em; }
.hero-copy > p { max-width: 560px; margin: 0; color: var(--site-muted); font-size: 16px; line-height: 1.85; }
.hero-actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 30px; }
.showcase-button { display: inline-flex; align-items: center; justify-content: center; min-height: 46px; padding: 0 21px; border: 1px solid transparent; border-radius: 11px; font-size: 13px; font-weight: 650; text-decoration: none; transition: transform var(--site-motion), box-shadow var(--site-motion), background var(--site-motion); }
.showcase-button.primary { color: var(--site-on-accent); background: var(--site-accent); box-shadow: 0 12px 28px color-mix(in srgb, var(--site-accent) 20%, transparent); }
.showcase-button.secondary { color: var(--site-fg); border-color: var(--site-border); background: var(--site-surface); }
.showcase-button:hover { transform: translateY(-2px); }
.hero-meta { display: flex; flex-wrap: wrap; gap: 18px; margin-top: 24px; color: var(--site-muted); font-size: 12px; }
.hero-meta span::before { content: ""; display: inline-block; width: 5px; height: 5px; margin-right: 7px; border-radius: 50%; background: var(--site-accent); vertical-align: 2px; }
.hero-visual { position: relative; perspective: 1200px; }
.visual-window { overflow: hidden; border: 1px solid var(--site-border); border-radius: calc(var(--site-radius) + 6px); background: var(--site-surface); box-shadow: 0 40px 90px color-mix(in srgb, var(--site-fg) 15%, transparent); transform: rotateY(-5deg) rotateX(2deg); }
.visual-bar { height: 42px; padding: 0 15px; display: flex; align-items: center; gap: 6px; border-bottom: 1px solid var(--site-border); color: var(--site-muted); font-size: 10px; }
.visual-bar i { width: 7px; height: 7px; border-radius: 50%; background: #d7dbe3; }
.visual-bar span { margin-left: 10px; }
.visual-body { display: grid; grid-template-columns: 110px 1fr; min-height: 330px; }
.visual-sidebar { padding: 22px 14px; border-right: 1px solid var(--site-border); background: color-mix(in srgb, var(--site-bg) 70%, var(--site-surface)); }
.visual-sidebar b { display: block; width: 54px; height: 8px; margin-bottom: 26px; border-radius: 4px; background: var(--site-accent); }
.visual-sidebar span { display: block; height: 7px; margin: 15px 0; border-radius: 4px; background: #dce1e9; }
.visual-canvas { padding: 22px; display: grid; place-items: center; }
.visual-canvas svg { width: 100%; height: auto; }
.floating-chip { position: absolute; padding: 10px 13px; border: 1px solid var(--site-border); border-radius: 10px; background: color-mix(in srgb, var(--site-surface) 92%, transparent); box-shadow: 0 12px 35px color-mix(in srgb, var(--site-fg) 10%, transparent); font-size: 11px; font-weight: 600; backdrop-filter: blur(12px); }
.chip-one { right: -12px; bottom: 48px; }.chip-two { left: -20px; top: 64px; }
.hero-orbit i { position: absolute; border: 1px solid color-mix(in srgb, var(--site-accent) 12%, transparent); border-radius: 50%; }
.hero-orbit i:nth-child(1) { width: 520px; height: 520px; right: -260px; top: -200px; }.hero-orbit i:nth-child(2) { width: 340px; height: 340px; right: -170px; top: -110px; }.hero-orbit i:nth-child(3) { width: 720px; height: 720px; left: -480px; bottom: -390px; }
.showcase-section { width: min(100% - 48px, 1280px); margin: 0 auto; padding: 76px 0 0; }
.section-heading { display: flex; align-items: flex-end; justify-content: space-between; gap: 40px; margin-bottom: 30px; }
.section-heading h2, .ai-replay h2, .workspace-notice h2 { margin: 12px 0 0; font-size: calc(34px * var(--site-type, 1)); line-height: 1.15; letter-spacing: -.045em; }
.section-heading > p { max-width: 420px; margin: 0; color: var(--site-muted); font-size: 13px; line-height: 1.8; }
.demo-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px; }
.demo-card { overflow: hidden; border: 1px solid var(--site-border); border-radius: var(--site-radius); background: var(--site-surface); color: inherit; text-decoration: none; transition: transform var(--site-motion), box-shadow var(--site-motion); }
.demo-card:hover { transform: translateY(-4px); box-shadow: 0 22px 50px color-mix(in srgb, var(--site-fg) 9%, transparent); }
.demo-art { height: 190px; display: flex; align-items: center; justify-content: center; gap: 13px; border-bottom: 1px solid var(--site-border); background: #f7f9fc; }
.figure-art span { width: 88px; height: 104px; display: grid; place-items: center; border-radius: 9px; background: #e7efff; color: #246bfd; font-weight: 750; box-shadow: inset 0 0 0 1px #d2e0ff; }
.figure-art span:nth-child(2) { background: #e5f6f1; color: #0d9f85; box-shadow: inset 0 0 0 1px #c9ebe2; }.figure-art span:nth-child(3) { background: #fff1df; color: #b76b20; box-shadow: inset 0 0 0 1px #f5dec2; }
.diagram-art span { padding: 13px 18px; border: 1px solid #cbd8ee; border-radius: 8px; background: white; color: #24538e; font-size: 12px; font-weight: 650; }.diagram-art i { width: 28px; height: 1px; background: #8ca7cd; position: relative; }.diagram-art i::after { content: ""; position: absolute; right: -1px; top: -3px; border-left: 5px solid #8ca7cd; border-top: 3px solid transparent; border-bottom: 3px solid transparent; }
.chart-art { padding: 20px 38px; }.chart-art svg { width: 100%; }
.document-art > div { width: 120px; padding: 15px; border: 1px solid #d9dee7; border-radius: 7px; background: white; }.document-art i { display: block; height: 5px; margin: 9px 0; border-radius: 3px; background: #d9dee7; }.document-art i:nth-child(2) { width: 75%; }.document-art .after { border-color: #9fc8f7; box-shadow: 0 8px 25px #246bfd12; }.document-art .after i { background: #9fc8f7; }.document-art > span { color: #246bfd; font-size: 24px; }
.demo-card-body { padding: 24px; }.demo-card-body small { color: var(--site-accent); font-size: 10px; font-weight: 750; letter-spacing: .1em; }.demo-card-body h3 { margin: 9px 0 8px; font-size: 22px; letter-spacing: -.03em; }.demo-card-body p { min-height: 44px; margin: 0 0 18px; color: var(--site-muted); font-size: 13px; line-height: 1.7; }.demo-card-body b { color: var(--site-accent); font-size: 12px; }
.boundary-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }.boundary-grid article { padding: 24px; border: 1px solid var(--site-border); border-radius: var(--site-radius); background: color-mix(in srgb, var(--site-surface) 75%, transparent); }.boundary-grid h3 { margin: 14px 0 9px; font-size: 16px; }.boundary-grid p { margin: 0; color: var(--site-muted); font-size: 12px; line-height: 1.8; }.status-dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; }.status-dot.real { background: #16a06a; }.status-dot.replay { background: #e5a12b; }.status-dot.backend { background: #7a8494; }
.ai-replay { display: grid; grid-template-columns: .8fr 1.2fr; gap: 50px; align-items: center; }.ai-replay p { color: var(--site-muted); font-size: 13px; line-height: 1.8; }.replay-card { padding: 25px; border: 1px solid var(--site-border); border-radius: var(--site-radius); background: var(--site-surface); box-shadow: var(--site-shadow, 0 14px 40px #1d1d1f08); }.replay-label { margin-bottom: 18px; color: #a76508; font-size: 10px; font-weight: 750; letter-spacing: .08em; }.replay-card p { padding: 13px 15px; border-radius: 10px; background: var(--site-bg); }.replay-card p + p { background: color-mix(in srgb, var(--site-accent) 7%, var(--site-surface)); }.replay-card b { display: block; margin-bottom: 4px; color: var(--site-fg); font-size: 11px; }
.workspace-notice { width: min(100% - 48px, 1280px); margin: 76px auto 0; padding: 34px; display: flex; align-items: center; justify-content: space-between; gap: 30px; border-radius: calc(var(--site-radius) + 4px); color: #eef5ff; background: #102a43; }.workspace-notice .showcase-kicker { color: #8dc2ff; }.workspace-notice p { max-width: 650px; margin: 10px 0 0; color: #b9cadd; font-size: 13px; line-height: 1.8; }.workspace-notice .primary { background: white; color: #102a43; flex-shrink: 0; }
@media (max-width: 900px) { .showcase-hero { grid-template-columns: 1fr; padding-top: 64px; gap: 45px; }.hero-visual { max-width: 650px; }.section-heading { align-items: flex-start; flex-direction: column; gap: 14px; }.boundary-grid, .ai-replay { grid-template-columns: 1fr; }.workspace-notice { align-items: flex-start; flex-direction: column; } }
@media (max-width: 620px) { .showcase-hero, .showcase-section, .workspace-notice { width: min(100% - 32px, 1280px); }.showcase-hero { min-height: auto; padding: 48px 0; }.hero-copy h1 { font-size: calc(39px * var(--site-type, 1)); }.hero-copy > p { font-size: 14px; }.demo-grid { grid-template-columns: 1fr; }.demo-art { height: 160px; }.floating-chip { display: none; }.visual-window { transform: none; }.visual-body { grid-template-columns: 65px 1fr; min-height: 240px; }.visual-sidebar { padding: 15px 8px; }.visual-canvas { padding: 10px; }.section-heading h2, .ai-replay h2, .workspace-notice h2 { font-size: calc(28px * var(--site-type, 1)); }.workspace-notice { padding: 25px; } }
</style>
