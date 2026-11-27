<template>
  <div class="cap-visual" aria-hidden="true">
    <div class="mock-topbar">
      <div class="mock-dots"><i></i><i></i><i></i></div>
      <span>{{ context }}</span>
      <b>界面示例</b>
    </div>

    <div v-if="variant === 'document'" class="document-mock mock-body">
      <aside class="rule-panel">
        <div class="mock-panel-title">模板规则 <span>12</span></div>
        <div class="rule-row is-checked"><i>✓</i><span>一级标题</span><small>小三 / 黑体</small></div>
        <div class="rule-row is-checked"><i>✓</i><span>正文段落</span><small>小四 / 1.5 倍</small></div>
        <div class="rule-row is-checked"><i>✓</i><span>图表题注</span><small>五号 / 居中</small></div>
        <div class="rule-row is-warning"><i>!</i><span>参考文献</span><small>悬挂缩进</small></div>
      </aside>
      <article class="document-preview">
        <div class="doc-running-head"><span>毕业论文 · 格式规范</span><b>第 12 页</b></div>
        <div class="doc-page">
          <span class="doc-chapter">第 2 章  实验方法</span>
          <h5>2.1 样品制备与表征</h5>
          <p>本章介绍复合材料的制备流程，并通过扫描电子显微镜观察其微观结构。</p>
          <p class="is-marked">实验温度设置为 800、1000、1200 和 1400 ℃，每组样品重复测试三次。</p>
          <div class="doc-callout"><span>建议</span> 温度单位与正文其他位置保持统一。</div>
          <div class="doc-reference">[12] Zhang L, et al. Materials Science, 2024.</div>
        </div>
      </article>
    </div>

    <div v-else-if="variant === 'chart'" class="chart-mock mock-body">
      <div class="chart-toolbar">
        <span class="file-pill">experiment.csv</span>
        <div class="chart-types"><span>柱状</span><span class="is-active">折线</span><span>散点</span><span>箱线</span><span>热力</span></div>
        <span class="zoom-pill">100%</span>
      </div>
      <div class="chart-canvas">
        <div class="chart-y-title">屈服强度 / MPa</div>
        <svg viewBox="0 0 420 205" fill="none">
          <path d="M45 22v155h350" stroke="var(--dl-border)" />
          <path d="M45 61h350M45 101h350M45 141h350" stroke="var(--dl-border-subtle)" stroke-dasharray="4 5" />
          <path d="M45 151 113 139 181 115 249 91 317 67 395 43" stroke="var(--dl-primary)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
          <path d="M45 158 113 148 181 136 249 119 317 104 395 86" stroke="var(--dl-teal)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
          <g fill="var(--dl-card)" stroke="var(--dl-primary)" stroke-width="2"><circle cx="45" cy="151" r="4" /><circle cx="113" cy="139" r="4" /><circle cx="181" cy="115" r="4" /><circle cx="249" cy="91" r="4" /><circle cx="317" cy="67" r="4" /><circle cx="395" cy="43" r="4" /></g>
          <g fill="var(--dl-text-tertiary)" font-size="9"><text x="45" y="195" text-anchor="middle">800</text><text x="113" y="195" text-anchor="middle">1000</text><text x="181" y="195" text-anchor="middle">1200</text><text x="249" y="195" text-anchor="middle">1400</text><text x="317" y="195" text-anchor="middle">1600</text><text x="395" y="195" text-anchor="middle">1800</text><text x="354" y="195">℃</text></g>
        </svg>
        <div class="chart-legend"><span><i></i>优化组</span><span><i></i>对照组</span><small>均值 ± SD</small></div>
      </div>
      <div class="chart-bottom"><span>主题：Publication Blue</span><span>SVG · PNG 300 DPI</span></div>
    </div>

    <div v-else-if="variant === 'diagram'" class="diagram-mock mock-body">
      <div class="diagram-toolbar"><span>研究方法流程</span><div><i>＋</i><i>↗</i><i>⌄</i></div></div>
      <div class="diagram-canvas">
        <svg class="connector-layer" viewBox="0 0 520 220" preserveAspectRatio="none" fill="none">
          <path d="M114 64h57q16 0 16 16v60q0 16 16 16h58M290 64h54q16 0 16 16v60q0 16 16 16h40M114 156h54M337 156h37" stroke="var(--dl-primary)" stroke-width="1.6" />
          <path d="m180 151 6 5-6 5M404 151l6 5-6 5M162 151l6 5-6 5" stroke="var(--dl-primary)" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
          <path d="M198 64h86M404 64h40" stroke="var(--dl-border)" stroke-width="1.5" stroke-dasharray="4 4" />
        </svg>
        <div class="flow-node node-a"><i>01</i><b>样品制备</b><small>混合 · 压制 · 烧结</small></div>
        <div class="flow-node node-b"><i>02</i><b>结构表征</b><small>SEM · XRD</small></div>
        <div class="flow-node node-c"><i>03</i><b>性能测试</b><small>拉伸 · 硬度</small></div>
        <div class="flow-node node-d"><i>04</i><b>统计分析</b><small>显著性检验</small></div>
        <div class="flow-node node-e is-accent"><i>05</i><b>结果导出</b><small>SVG / PNG</small></div>
        <span class="canvas-note">自动对齐 · 网格吸附</span>
      </div>
    </div>

    <div v-else-if="variant === 'figure'" class="figure-mock mock-body">
      <div class="prompt-strip"><span class="prompt-icon">✦</span><div><b>论文配图提示词</b><p>生成三联图，统一坐标轴与期刊配色，突出温度对晶粒尺寸的影响。</p></div><span class="prompt-action">生成</span></div>
      <div class="figure-paper">
        <div class="figure-title">Fig. 3 &nbsp; Microstructure evolution at different sintering temperatures</div>
        <div class="figure-grid">
          <div class="figure-panel"><b>(a)</b><svg viewBox="0 0 130 92" fill="none"><path d="M20 12v64h98" stroke="var(--dl-border)" /><path d="M29 65 50 52 72 42 104 25" stroke="var(--dl-primary)" stroke-width="2.2" /><g fill="var(--dl-primary)"><circle cx="29" cy="65" r="2.6" /><circle cx="50" cy="52" r="2.6" /><circle cx="72" cy="42" r="2.6" /><circle cx="104" cy="25" r="2.6" /></g></svg><small>晶粒尺寸</small></div>
          <div class="figure-panel"><b>(b)</b><svg viewBox="0 0 130 92" fill="none"><path d="M20 12v64h98" stroke="var(--dl-border)" /><g fill="color-mix(in srgb, var(--dl-primary) 72%, var(--dl-card))"><rect x="33" y="52" width="12" height="23" rx="2" /><rect x="57" y="41" width="12" height="34" rx="2" /><rect x="81" y="29" width="12" height="46" rx="2" /><rect x="105" y="19" width="12" height="56" rx="2" /></g></svg><small>相对致密度</small></div>
          <div class="figure-panel"><b>(c)</b><svg viewBox="0 0 130 92" fill="none"><path d="M20 12v64h98" stroke="var(--dl-border)" /><g fill="var(--dl-teal)"><circle cx="40" cy="38" r="4" /><circle cx="48" cy="54" r="4" /><circle cx="62" cy="47" r="4" /><circle cx="74" cy="33" r="4" /><circle cx="82" cy="61" r="4" /><circle cx="98" cy="42" r="4" /></g><path d="m35 58 90-26" stroke="var(--dl-primary)" stroke-width="1.3" stroke-dasharray="4 3" /></svg><small>硬度分布</small></div>
        </div>
        <div class="figure-caption">统一字号 8 pt · Arial · 矢量导出 · 色彩适配期刊</div>
      </div>
    </div>

    <div v-else-if="variant === 'data'" class="data-mock mock-body">
      <div class="data-summary">
        <div><small>样本数</small><b>36</b></div>
        <div><small>变量</small><b>5</b></div>
        <div><small>缺失值</small><b>0</b></div>
        <div class="data-spark"><svg viewBox="0 0 130 44" fill="none"><path d="M2 36 25 30 48 33 71 20 94 22 128 7" stroke="var(--dl-primary)" stroke-width="2" /><path d="M2 36 25 30 48 33 71 20 94 22 128 7v37H2Z" fill="color-mix(in srgb, var(--dl-primary) 8%, transparent)" /></svg></div>
      </div>
      <div class="data-table">
        <div class="data-row data-head"><span>样品</span><span>温度 ℃</span><span>强度 MPa</span><span>误差</span><span>状态</span></div>
        <div class="data-row"><span>S-01</span><span>800</span><span>186.4</span><span>± 2.8</span><b class="status-ok">有效</b></div>
        <div class="data-row"><span>S-02</span><span>1000</span><span>204.7</span><span>± 3.1</span><b class="status-ok">有效</b></div>
        <div class="data-row is-selected"><span>S-03</span><span>1200</span><span>228.9</span><span>± 2.4</span><b class="status-ok">有效</b></div>
        <div class="data-row"><span>S-04</span><span>1400</span><span>247.2</span><span>± 3.6</span><b class="status-ok">有效</b></div>
      </div>
    </div>

    <div v-else class="audit-mock mock-body">
      <div class="audit-overview">
        <div class="score-ring"><span>92<small>分</small></span></div>
        <div><b>论文质量检查</b><p>已检查 128 个规则 · 发现 4 项建议</p></div>
        <span class="audit-status"><i></i>检查完成</span>
      </div>
      <div class="audit-list">
        <div class="audit-item"><span class="audit-icon is-error">!</span><div><b>图表引用编号不连续</b><p>正文“Fig. 3”建议调整为“Fig. 2”</p></div><small>第 18 页</small></div>
        <div class="audit-item"><span class="audit-icon is-warning">!</span><div><b>参考文献格式不统一</b><p>3 条文献缺少 DOI 或卷号</p></div><small>参考文献</small></div>
        <div class="audit-item"><span class="audit-icon is-error">!</span><div><b>单位书写不一致</b><p>“℃”与“°C”混用</p></div><small>第 9 页</small></div>
        <div class="audit-item"><span class="audit-icon is-ok">✓</span><div><b>标题层级完整</b><p>章节编号连续，未发现跳级</p></div><small>全文</small></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
type Variant = "document" | "chart" | "diagram" | "figure" | "data" | "audit";

defineProps<{
  variant: Variant;
  context: string;
}>();
</script>

<style scoped>
.cap-visual {
  min-width: 0;
  overflow: hidden;
  border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-md);
  background: var(--dl-card);
  box-shadow: 0 14px 34px color-mix(in srgb, var(--dl-text) 7%, transparent);
  pointer-events: none;
}

.mock-topbar {
  height: 31px;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 0 11px;
  border-bottom: 1px solid var(--dl-border-subtle);
  background: color-mix(in srgb, var(--dl-bg) 72%, var(--dl-card));
  color: var(--dl-text-secondary);
  font-size: 9px;
}

.mock-topbar > span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mock-topbar > b { margin-left: auto; flex: none; padding: 3px 6px; border: 1px solid var(--dl-border); border-radius: 4px; color: var(--dl-text-tertiary); background: var(--dl-card); font-size: 7px; font-weight: 500; }
.mock-dots { display: flex; gap: 4px; flex: none; }
.mock-dots i { width: 5px; height: 5px; border-radius: 50%; background: var(--dl-border); }
.mock-dots i:first-child { background: color-mix(in srgb, var(--dl-danger) 48%, var(--dl-card)); }
.mock-dots i:nth-child(2) { background: color-mix(in srgb, var(--dl-warning) 48%, var(--dl-card)); }
.mock-dots i:nth-child(3) { background: color-mix(in srgb, var(--dl-success) 48%, var(--dl-card)); }
.mock-body { height: 238px; }

.document-mock { display: grid; grid-template-columns: 37% 63%; background: var(--dl-bg); }
.rule-panel { padding: 13px 10px; border-right: 1px solid var(--dl-border-subtle); background: var(--dl-card); }
.mock-panel-title { display: flex; justify-content: space-between; margin-bottom: 11px; color: var(--dl-text); font-size: 9px; font-weight: 650; }
.mock-panel-title span { color: var(--dl-text-tertiary); font-size: 8px; font-weight: 500; }
.rule-row { position: relative; display: grid; grid-template-columns: 16px 1fr; column-gap: 5px; padding: 8px 5px; border-bottom: 1px solid var(--dl-border-subtle); }
.rule-row i { grid-row: 1 / 3; display: grid; width: 14px; height: 14px; place-items: center; border-radius: 50%; color: var(--dl-card); background: var(--dl-success); font-size: 8px; font-style: normal; }
.rule-row > span { color: var(--dl-text); font-size: 8px; font-weight: 550; }
.rule-row small { margin-top: 2px; color: var(--dl-text-tertiary); font-size: 7px; }
.rule-row.is-warning i { background: var(--dl-warning); }
.rule-row.is-warning { background: color-mix(in srgb, var(--dl-warning) 5%, transparent); }
.document-preview { min-width: 0; padding: 12px; }
.doc-running-head { display: flex; justify-content: space-between; margin-bottom: 8px; color: var(--dl-text-tertiary); font-size: 7px; }
.doc-running-head b { font-weight: 500; }
.doc-page { height: 195px; padding: 17px 20px; border: 1px solid var(--dl-border-subtle); background: var(--dl-card); box-shadow: var(--dl-shadow-sm); }
.doc-chapter { color: var(--dl-primary); font-size: 7px; font-weight: 650; }
.doc-page h5 { margin: 7px 0; color: var(--dl-text); font-size: 10px; }
.doc-page p { margin: 0 0 6px; color: var(--dl-text-secondary); font-family: Georgia, "Songti SC", serif; font-size: 7.5px; line-height: 1.65; }
.doc-page .is-marked { padding: 3px; background: color-mix(in srgb, var(--dl-primary) 8%, transparent); }
.doc-callout { margin: 7px 0; padding: 5px 7px; border-left: 2px solid var(--dl-primary); color: var(--dl-text-secondary); background: var(--dl-state-hover); font-size: 7px; }
.doc-callout span { margin-right: 5px; color: var(--dl-primary); font-weight: 650; }
.doc-reference { margin-top: 8px; color: var(--dl-text-tertiary); font-family: var(--dl-font-mono); font-size: 6.5px; }

.chart-toolbar { height: 36px; display: flex; align-items: center; gap: 9px; padding: 0 11px; border-bottom: 1px solid var(--dl-border-subtle); }
.file-pill { padding: 4px 6px; border: 1px solid var(--dl-border); border-radius: 4px; color: var(--dl-text-secondary); font-size: 7px; }
.chart-types { display: flex; gap: 2px; }
.chart-types span { padding: 4px 5px; border-radius: 4px; color: var(--dl-text-tertiary); font-size: 6.5px; }
.chart-types .is-active { color: var(--dl-primary); background: var(--dl-state-hover); }
.zoom-pill { margin-left: auto; color: var(--dl-text-tertiary); font-size: 7px; }
.chart-canvas { position: relative; height: 176px; padding: 8px 18px 4px 36px; }
.chart-canvas svg { width: 100%; height: 100%; }
.chart-y-title { position: absolute; top: 7px; left: 11px; color: var(--dl-text-tertiary); font-size: 6.5px; writing-mode: vertical-rl; }
.chart-legend { position: absolute; top: 12px; right: 20px; display: flex; align-items: center; gap: 9px; color: var(--dl-text-secondary); font-size: 7px; }
.chart-legend span { display: inline-flex; align-items: center; gap: 4px; }
.chart-legend i { width: 10px; height: 2px; background: var(--dl-primary); }
.chart-legend span:nth-child(2) i { background: var(--dl-teal); }
.chart-legend small { color: var(--dl-text-tertiary); font-size: 6px; }
.chart-bottom { height: 25px; display: flex; align-items: center; justify-content: space-between; padding: 0 12px; border-top: 1px solid var(--dl-border-subtle); color: var(--dl-text-tertiary); font-size: 7px; }

.diagram-toolbar { height: 34px; display: flex; align-items: center; justify-content: space-between; padding: 0 12px; border-bottom: 1px solid var(--dl-border-subtle); color: var(--dl-text); font-size: 8px; font-weight: 600; }
.diagram-toolbar div { display: flex; gap: 8px; color: var(--dl-text-tertiary); font-size: 11px; }
.diagram-toolbar i { font-style: normal; }
.diagram-canvas { position: relative; height: 203px; overflow: hidden; background-color: color-mix(in srgb, var(--dl-bg) 60%, var(--dl-card)); background-image: radial-gradient(var(--dl-border) 0.7px, transparent 0.7px); background-size: 12px 12px; }
.connector-layer { position: absolute; inset: 0; width: 100%; height: 100%; }
.flow-node { position: absolute; display: flex; flex-direction: column; gap: 3px; width: 106px; padding: 9px 10px; border: 1px solid var(--dl-border); border-radius: 7px; background: var(--dl-card); box-shadow: var(--dl-shadow-sm); }
.flow-node i { color: var(--dl-primary); font-size: 7px; font-style: normal; font-weight: 700; }
.flow-node b { color: var(--dl-text); font-size: 9px; }
.flow-node small { color: var(--dl-text-tertiary); font-size: 6.5px; }
.flow-node.is-accent { border-color: color-mix(in srgb, var(--dl-primary) 32%, var(--dl-border)); background: var(--dl-state-hover); }
.node-a { top: 29px; left: 4%; }
.node-b { top: 29px; left: 38%; }
.node-c { top: 121px; left: 4%; }
.node-d { top: 121px; left: 38%; }
.node-e { top: 121px; left: 73%; }
.canvas-note { position: absolute; right: 8px; bottom: 6px; padding: 3px 5px; border-radius: 4px; color: var(--dl-text-tertiary); background: color-mix(in srgb, var(--dl-card) 88%, transparent); font-size: 6px; }

.prompt-strip { display: flex; align-items: center; gap: 8px; margin: 10px; padding: 8px 9px; border: 1px solid color-mix(in srgb, var(--dl-primary) 18%, var(--dl-border)); border-radius: 7px; background: var(--dl-state-hover); }
.prompt-icon { display: grid; width: 22px; height: 22px; flex: none; place-items: center; border-radius: 6px; color: var(--dl-card); background: var(--dl-primary); font-size: 12px; }
.prompt-strip div { min-width: 0; }
.prompt-strip b { color: var(--dl-text); font-size: 7.5px; }
.prompt-strip p { margin: 2px 0 0; overflow: hidden; color: var(--dl-text-secondary); font-size: 6.5px; text-overflow: ellipsis; white-space: nowrap; }
.prompt-action { margin-left: auto; flex: none; padding: 5px 8px; border-radius: 5px; color: var(--dl-card); background: var(--dl-primary); font-size: 6.5px; }
.figure-paper { height: 157px; margin: 0 14px 10px; padding: 10px 12px 7px; border: 1px solid var(--dl-border-subtle); background: var(--dl-card); }
.figure-title { margin-bottom: 5px; color: var(--dl-text); font-family: Georgia, serif; font-size: 7.5px; font-weight: 600; }
.figure-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.figure-panel { position: relative; min-width: 0; padding: 4px; border: 1px solid var(--dl-border-subtle); }
.figure-panel b { position: absolute; top: 4px; left: 5px; color: var(--dl-text); font-size: 7px; }
.figure-panel svg { display: block; width: 100%; height: 89px; }
.figure-panel small { display: block; color: var(--dl-text-tertiary); font-size: 6px; text-align: center; }
.figure-caption { margin-top: 6px; padding-top: 5px; border-top: 1px solid var(--dl-border-subtle); color: var(--dl-text-tertiary); font-size: 6px; text-align: center; }

.data-summary { display: grid; grid-template-columns: repeat(3, 1fr) 1.4fr; gap: 7px; padding: 10px 12px; border-bottom: 1px solid var(--dl-border-subtle); background: color-mix(in srgb, var(--dl-bg) 55%, var(--dl-card)); }
.data-summary > div:not(.data-spark) { display: flex; flex-direction: column; gap: 3px; }
.data-summary small { color: var(--dl-text-tertiary); font-size: 6.5px; }
.data-summary b { color: var(--dl-text); font-size: 14px; letter-spacing: -0.03em; }
.data-spark svg { width: 100%; height: 37px; }
.data-table { padding: 0 12px; }
.data-row { display: grid; grid-template-columns: 1fr 1fr 1.2fr 0.8fr 0.7fr; align-items: center; min-height: 32px; border-bottom: 1px solid var(--dl-border-subtle); color: var(--dl-text-secondary); font-family: var(--dl-font-mono); font-size: 7px; }
.data-head { min-height: 28px; color: var(--dl-text-tertiary); font-family: var(--dl-font-sans); font-size: 6.5px; }
.data-row.is-selected { margin-inline: -6px; padding-inline: 6px; background: var(--dl-state-hover); }
.data-row b { font-family: var(--dl-font-sans); font-size: 6.5px; font-weight: 550; }
.status-ok { color: var(--dl-success); }

.audit-overview { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-bottom: 1px solid var(--dl-border-subtle); }
.score-ring { display: grid; width: 47px; height: 47px; flex: none; place-items: center; border: 4px solid color-mix(in srgb, var(--dl-success) 78%, var(--dl-card)); border-right-color: var(--dl-border-subtle); border-radius: 50%; color: var(--dl-success); transform: rotate(-30deg); }
.score-ring > span { font-size: 15px; font-weight: 700; transform: rotate(30deg); }
.score-ring small { font-size: 7px; font-weight: 500; }
.audit-overview b { color: var(--dl-text); font-size: 10px; }
.audit-overview p { margin: 3px 0 0; color: var(--dl-text-tertiary); font-size: 7px; }
.audit-status { display: inline-flex; align-items: center; gap: 4px; margin-left: auto; padding: 4px 6px; border-radius: 5px; color: var(--dl-success); background: color-mix(in srgb, var(--dl-success) 8%, var(--dl-card)); font-size: 6.5px; }
.audit-status i { width: 4px; height: 4px; border-radius: 50%; background: var(--dl-success); }
.audit-list { padding: 2px 13px; }
.audit-item { display: grid; grid-template-columns: 19px 1fr auto; align-items: center; gap: 7px; min-height: 37px; border-bottom: 1px solid var(--dl-border-subtle); }
.audit-item:last-child { border-bottom: 0; }
.audit-icon { display: grid; width: 17px; height: 17px; place-items: center; border-radius: 50%; font-size: 9px; font-weight: 700; }
.audit-icon.is-error { color: var(--dl-danger); background: color-mix(in srgb, var(--dl-danger) 9%, var(--dl-card)); }
.audit-icon.is-warning { color: var(--dl-warning); background: color-mix(in srgb, var(--dl-warning) 9%, var(--dl-card)); }
.audit-icon.is-ok { color: var(--dl-success); background: color-mix(in srgb, var(--dl-success) 9%, var(--dl-card)); }
.audit-item b { color: var(--dl-text); font-size: 7.5px; font-weight: 550; }
.audit-item p { margin: 2px 0 0; color: var(--dl-text-tertiary); font-size: 6.5px; }
.audit-item > small { color: var(--dl-text-tertiary); font-size: 6px; }

@media (max-width: 520px) {
  .mock-body { height: 220px; }
  .chart-types span { padding-inline: 3px; }
  .flow-node { width: 88px; padding: 7px; }
  .node-b, .node-d { left: 40%; }
  .node-e { left: 76%; }
  .prompt-strip p { max-width: 155px; }
  .figure-paper { margin-inline: 10px; }
  .figure-panel svg { height: 76px; }
  .audit-overview { gap: 8px; padding-inline: 10px; }
  .audit-status { display: none; }
}
</style>
