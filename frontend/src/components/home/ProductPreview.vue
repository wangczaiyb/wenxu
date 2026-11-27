<template>
  <div class="preview-block">
    <div class="preview-heading">
      <div>
        <span class="section-kicker">PRODUCT PREVIEW</span>
        <h2>从数据到成图，细节都在这里</h2>
      </div>
      <p>四种真实工作视图，覆盖科研表达中最常用的创作路径。以下内容均为界面与数据示例。</p>
    </div>

    <div class="preview-tabs" role="tablist" aria-label="选择产品预览">
      <button
        v-for="(tab, index) in tabs"
        :id="`preview-tab-${tab.id}`"
        ref="tabRefs"
        :key="tab.id"
        type="button"
        role="tab"
        :aria-selected="activeIndex === index"
        :aria-controls="`preview-panel-${tab.id}`"
        :tabindex="activeIndex === index ? 0 : -1"
        :class="{ 'is-active': activeIndex === index }"
        @click="selectTab(index)"
        @keydown="handleTabKeydown($event, index)"
      >
        <span class="tab-index">0{{ index + 1 }}</span>
        <span>{{ tab.label }}</span>
        <svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M3.5 8h9m-3.5-3.5L12 8l-3 3.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" /></svg>
      </button>
    </div>

    <div
      v-for="(tab, index) in tabs"
      :id="`preview-panel-${tab.id}`"
      :key="tab.id"
      role="tabpanel"
      :aria-labelledby="`preview-tab-${tab.id}`"
      :hidden="activeIndex !== index"
      :tabindex="0"
      class="preview-panel"
    >
      <div class="panel-intro">
        <div><span>{{ tab.eyebrow }}</span><h3>{{ tab.title }}</h3></div>
        <p>{{ tab.description }}</p>
      </div>

      <div class="preview-window" aria-hidden="true">
        <div class="preview-window-bar">
          <div class="preview-dots"><i></i><i></i><i></i></div>
          <span class="preview-app-name"><b>文</b>{{ tab.workspace }}</span>
          <span class="example-badge">示例数据</span>
        </div>

        <div v-if="index === 0" class="workspace-layout chart-workspace">
          <aside class="preview-sidebar">
            <div class="side-heading">数据源 <span>＋</span></div>
            <div class="dataset-card"><b>strength_data.csv</b><small>36 行 · 5 列</small><i>✓</i></div>
            <div class="side-heading">图表类型</div>
            <div class="side-option is-active"><span class="option-symbol line-symbol"></span>折线图</div>
            <div class="side-option"><span class="option-symbol bar-symbol"></span>柱状图</div>
            <div class="side-option"><span class="option-symbol scatter-symbol"></span>散点图</div>
            <div class="side-heading">字段映射</div>
            <div class="mapping-row"><small>X 轴</small><span>温度 / ℃</span></div>
            <div class="mapping-row"><small>Y 轴</small><span>屈服强度</span></div>
          </aside>

          <div class="preview-canvas chart-preview-canvas">
            <div class="canvas-heading"><div><b>烧结温度与屈服强度</b><span>实验组与对照组的均值对比</span></div><span class="canvas-chip">Fig. 02</span></div>
            <svg class="large-chart" viewBox="0 0 600 320" fill="none">
              <path d="M68 32v242h500" stroke="var(--dl-border)" />
              <path d="M68 83h500M68 134h500M68 185h500M68 236h500" stroke="var(--dl-border-subtle)" stroke-dasharray="4 5" />
              <g fill="var(--dl-text-tertiary)" font-size="10"><text x="53" y="36" text-anchor="end">300</text><text x="53" y="87" text-anchor="end">225</text><text x="53" y="138" text-anchor="end">150</text><text x="53" y="189" text-anchor="end">75</text><text x="53" y="240" text-anchor="end">0</text><text x="68" y="294" text-anchor="middle">800</text><text x="168" y="294" text-anchor="middle">1000</text><text x="268" y="294" text-anchor="middle">1200</text><text x="368" y="294" text-anchor="middle">1400</text><text x="468" y="294" text-anchor="middle">1600</text><text x="568" y="294" text-anchor="middle">1800</text></g>
              <path d="M68 226 168 202 268 165 368 131 468 98 568 61" stroke="var(--dl-primary)" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" />
              <path d="M68 239 168 224 268 204 368 181 468 158 568 130" stroke="var(--dl-teal)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
              <g fill="var(--dl-card)" stroke="var(--dl-primary)" stroke-width="2.5"><circle cx="68" cy="226" r="5" /><circle cx="168" cy="202" r="5" /><circle cx="268" cy="165" r="5" /><circle cx="368" cy="131" r="5" /><circle cx="468" cy="98" r="5" /><circle cx="568" cy="61" r="5" /></g>
              <path d="M68 61v211M168 61v211M268 61v211M368 61v211M468 61v211" stroke="var(--dl-border-subtle)" stroke-dasharray="3 5" opacity=".65" />
            </svg>
            <div class="large-chart-legend"><span><i></i>优化组</span><span><i></i>对照组</span><small>n = 6 · 误差线：SD</small></div>
          </div>

          <aside class="preview-inspector">
            <div class="side-heading">样式设置</div>
            <label>主题</label><div class="inspector-select">Publication Blue <span>⌄</span></div>
            <label>配色</label><div class="inspector-palette"><i></i><i></i><i></i><i></i><i></i></div>
            <label>字体</label><div class="inspector-select">Arial <span>⌄</span></div>
            <label>坐标轴</label><div class="inspector-line"><span>显示网格</span><i class="toggle is-on"></i></div><div class="inspector-line"><span>显示误差线</span><i class="toggle is-on"></i></div>
            <div class="inspector-export"><b>导出图形</b><span>SVG 矢量文件</span><span>PNG · 300 DPI</span><div>导出设置</div></div>
          </aside>
        </div>

        <div v-else-if="index === 1" class="workspace-layout figure-workspace">
          <aside class="preview-sidebar prompt-sidebar">
            <div class="side-heading">论文配图提示词</div>
            <div class="prompt-box">生成一张三联科研配图，展示不同烧结温度下的晶粒尺寸、相对致密度与硬度分布。统一坐标轴、字号与 Publication Blue 配色。</div>
            <div class="prompt-tags"><span>三联图</span><span>期刊配色</span><span>矢量</span></div>
            <div class="side-heading">画布比例</div>
            <div class="ratio-options"><span class="is-active">3 : 1</span><span>2 : 1</span><span>1 : 1</span></div>
            <div class="side-heading">输出规格</div>
            <div class="mapping-row"><small>宽度</small><span>180 mm</span></div><div class="mapping-row"><small>分辨率</small><span>300 DPI</span></div>
            <span class="mock-primary-action">生成论文配图</span>
          </aside>

          <div class="preview-canvas figure-preview-canvas">
            <div class="canvas-heading"><div><b>Figure 3</b><span>Microstructure and mechanical properties</span></div><span class="canvas-chip">180 mm</span></div>
            <div class="publication-paper">
              <h4>Fig. 3 &nbsp; Microstructure evolution at different sintering temperatures</h4>
              <div class="publication-grid">
                <div class="publication-panel"><b>(a)</b><span class="panel-label">平均晶粒尺寸</span><svg viewBox="0 0 180 150" fill="none"><path d="M30 20v108h135" stroke="var(--dl-border)" /><path d="M38 111 70 88 102 65 154 34" stroke="var(--dl-primary)" stroke-width="2.6" /><g fill="var(--dl-card)" stroke="var(--dl-primary)" stroke-width="2"><circle cx="38" cy="111" r="4" /><circle cx="70" cy="88" r="4" /><circle cx="102" cy="65" r="4" /><circle cx="154" cy="34" r="4" /></g><g fill="var(--dl-text-tertiary)" font-size="8"><text x="38" y="143" text-anchor="middle">800</text><text x="102" y="143" text-anchor="middle">1200</text><text x="154" y="143" text-anchor="middle">1600</text></g></svg></div>
                <div class="publication-panel"><b>(b)</b><span class="panel-label">相对致密度</span><svg viewBox="0 0 180 150" fill="none"><path d="M30 20v108h135" stroke="var(--dl-border)" /><g fill="var(--dl-primary)"><rect x="45" y="87" width="20" height="40" rx="2" /><rect x="83" y="66" width="20" height="61" rx="2" /><rect x="121" y="43" width="20" height="84" rx="2" /><rect x="159" y="27" width="20" height="100" rx="2" /></g><path d="M45 22h145M45 55h145M45 88h145" stroke="var(--dl-border-subtle)" stroke-dasharray="3 4" /></svg></div>
                <div class="publication-panel"><b>(c)</b><span class="panel-label">硬度分布</span><svg viewBox="0 0 180 150" fill="none"><path d="M30 20v108h135" stroke="var(--dl-border)" /><g fill="var(--dl-teal)"><circle cx="48" cy="87" r="5" /><circle cx="61" cy="62" r="5" /><circle cx="78" cy="103" r="5" /><circle cx="93" cy="52" r="5" /><circle cx="108" cy="79" r="5" /><circle cx="126" cy="41" r="5" /><circle cx="145" cy="66" r="5" /><circle cx="159" cy="34" r="5" /></g><path d="m42 111 126-86" stroke="var(--dl-primary)" stroke-width="1.5" stroke-dasharray="5 4" /></svg></div>
              </div>
              <p>统一坐标轴与字号，实验组使用蓝色系，对照组使用青色系。所有面板共享图例与误差定义。</p>
            </div>
          </div>

          <aside class="preview-inspector">
            <div class="side-heading">出版设置</div>
            <label>画布尺寸</label><div class="inspector-select">单栏 · 180 mm <span>⌄</span></div>
            <label>字体族</label><div class="inspector-select">Arial <span>⌄</span></div>
            <label>基础字号</label><div class="inspector-select">8 pt <span>⌄</span></div>
            <label>导出格式</label><div class="format-grid"><span class="is-active">SVG</span><span>PDF</span><span>PNG</span></div>
            <div class="inspector-export"><b>期刊适配</b><span>矢量路径</span><span>CMYK 色彩空间</span><div>检查出版规范</div></div>
          </aside>
        </div>

        <div v-else-if="index === 2" class="workspace-layout diagram-workspace">
          <aside class="preview-sidebar">
            <div class="side-heading">节点库</div>
            <div class="node-library"><span class="library-shape is-rounded">过程</span><span class="library-shape is-diamond">判断</span><span class="library-shape is-round">开始 / 结束</span><span class="library-shape is-document">文档</span></div>
            <div class="side-heading">画布</div><div class="side-option is-active">研究方法流程</div><div class="side-option">数据分析流程</div>
            <div class="side-heading">对齐</div><div class="alignment-grid"><span>左对齐</span><span>水平居中</span><span>右对齐</span><span>垂直分布</span></div>
          </aside>

          <div class="preview-canvas diagram-preview-canvas">
            <div class="canvas-heading"><div><b>研究方法流程图</b><span>5 个节点 · 自动布局</span></div><span class="canvas-chip">100%</span></div>
            <div class="diagram-paper">
              <svg class="diagram-connectors" viewBox="0 0 620 320" preserveAspectRatio="none" fill="none">
                <path d="M129 74h64q14 0 14 14v62q0 14 14 14h63M333 74h59q14 0 14 14v62q0 14 14 14h49M129 164h63M354 164h59M502 164h43" stroke="var(--dl-primary)" stroke-width="2" />
                <path d="m199 155 7 9-7 9M462 155l7 9-7 9M186 155l7 9-7 9" stroke="var(--dl-primary)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
                <path d="M191 74h136M498 74h51" stroke="var(--dl-border)" stroke-width="1.5" stroke-dasharray="5 5" />
              </svg>
              <div class="diagram-node diagram-a"><span>01</span><b>样品制备</b><small>混合 / 压制 / 烧结</small></div>
              <div class="diagram-node diagram-b"><span>02</span><b>结构表征</b><small>SEM / XRD</small></div>
              <div class="diagram-node diagram-c"><span>03</span><b>性能测试</b><small>拉伸 / 硬度</small></div>
              <div class="diagram-node diagram-d"><span>04</span><b>统计分析</b><small>显著性检验</small></div>
              <div class="diagram-node diagram-e"><span>05</span><b>结果导出</b><small>SVG / PNG</small></div>
              <span class="diagram-hint">拖拽节点以调整布局</span>
            </div>
          </div>

          <aside class="preview-inspector">
            <div class="side-heading">节点样式</div>
            <label>填充</label><div class="inspector-color"><i></i><span>#EAF3FB</span></div>
            <label>边框</label><div class="inspector-color"><i></i><span>#0066CC</span></div>
            <label>圆角</label><div class="inspector-select">8 px <span>⌄</span></div>
            <label>连线</label><div class="inspector-select">直角连线 <span>⌄</span></div>
            <div class="inspector-line"><span>显示节点编号</span><i class="toggle is-on"></i></div>
            <div class="inspector-export"><b>导出</b><span>SVG 矢量图</span><span>PNG · 300 DPI</span><div>导出流程图</div></div>
          </aside>
        </div>

        <div v-else class="workspace-layout document-workspace">
          <aside class="preview-sidebar">
            <div class="side-heading">文档结构</div>
            <div class="outline-item">封面</div><div class="outline-item">摘要</div><div class="outline-item is-active">1 绪论</div><div class="outline-item">2 实验方法</div><div class="outline-subitem">2.1 样品制备</div><div class="outline-subitem">2.2 性能测试</div><div class="outline-item">3 结果与讨论</div><div class="outline-item">4 结论</div><div class="outline-item">参考文献</div>
            <div class="document-file"><b> manuscript.docx</b><small>128 段 · 12 张图</small></div>
          </aside>

          <div class="preview-canvas document-preview-canvas">
            <div class="canvas-heading"><div><b>2 实验方法</b><span>正文编辑 · 模板规则已启用</span></div><span class="canvas-chip">第 12 页</span></div>
            <div class="academic-paper">
              <span class="academic-kicker">CHAPTER 02</span><h4>实验方法</h4><h5>2.1 样品制备</h5>
              <p>将原料粉末按一定比例混合，在 30 MPa 压力下压制成型，并在不同温度下进行烧结处理。每组实验设置三个平行样品。</p>
              <p class="selected-sentence">烧结温度分别设置为 800、1000、1200、1400、1600 和 1800 ℃，保温时间均为 2 h。</p>
              <div class="inline-suggestion"><span>格式建议</span> 温度值之间使用顿号，单位前保留空格。</div>
              <h5>2.2 性能测试</h5><p>使用万能试验机测试样品的屈服强度。每组样品测试三次，结果以均值与标准差表示。</p>
              <div class="paper-figure"><svg viewBox="0 0 250 95" fill="none"><path d="M25 12v65h210" stroke="var(--dl-border)" /><path d="M28 63 67 55 106 45 145 35 184 25 227 16" stroke="var(--dl-primary)" stroke-width="2.2" /><g fill="var(--dl-primary)"><circle cx="28" cy="63" r="2.5" /><circle cx="67" cy="55" r="2.5" /><circle cx="106" cy="45" r="2.5" /><circle cx="145" cy="35" r="2.5" /><circle cx="184" cy="25" r="2.5" /><circle cx="227" cy="16" r="2.5" /></g></svg><span><b>图 2-1</b> 烧结温度与屈服强度的关系</span></div>
            </div>
          </div>

          <aside class="preview-inspector">
            <div class="side-heading">格式规则</div>
            <div class="document-rule is-ok"><i>✓</i><span>一级标题<small>小三 / 黑体</small></span></div><div class="document-rule is-ok"><i>✓</i><span>正文<small>小四 / 1.5 倍行距</small></span></div><div class="document-rule is-ok"><i>✓</i><span>图表题注<small>五号 / 居中</small></span></div><div class="document-rule is-warn"><i>!</i><span>参考文献<small>2 项待统一</small></span></div>
            <div class="side-heading">检查结果</div><div class="mini-audit"><b>2 项建议</b><span>单位空格</span><span>文献格式</span></div>
            <div class="inspector-export"><b>文档操作</b><span>应用模板规则</span><span>导出检查报告</span><div>导出 DOCX</div></div>
          </aside>
        </div>
      </div>

      <div class="panel-footnote"><span><i></i>示例数据</span><p>{{ tab.footnote }}</p></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, ref } from "vue";

const tabs = [
  {
    id: "scientific-chart",
    label: "科研绘图",
    eyebrow: "SCIENTIFIC STUDIO",
    title: "把实验数据变成期刊级图形",
    description: "导入 CSV，选择图表类型，统一坐标轴、误差线、字体与配色，直接导出矢量文件。",
    workspace: "Scientific Studio / 实验数据图表",
    footnote: "折线、散点、误差线与主题配置均为静态界面示例，不会发起真实数据请求。",
  },
  {
    id: "paper-figure",
    label: "论文配图",
    eyebrow: "FIGURE COMPOSER",
    title: "用提示词组织完整的论文配图",
    description: "从研究结论出发生成配图结构，组合多面板图形，并统一出版尺寸与视觉规范。",
    workspace: "论文配图 / 多面板图形",
    footnote: "提示词、图形与出版参数均为示例内容，用于展示配图工作流。",
  },
  {
    id: "flow-diagram",
    label: "流程图",
    eyebrow: "DIAGRAM STUDIO",
    title: "把研究过程表达得清楚而有秩序",
    description: "用节点、连线与自动对齐构建技术流程图，保持语义层级与版式的一致性。",
    workspace: "Diagram Studio / 研究方法",
    footnote: "节点、连线与样式参数均为可读的静态示例，展示流程图编辑局部。",
  },
  {
    id: "document",
    label: "文档工作台",
    eyebrow: "DOCUMENT ENGINEERING",
    title: "让格式规范落实到每一段正文",
    description: "解析文档结构，提取模板规则，定位格式差异，并在保留内容的前提下规范化论文。",
    workspace: "文档工作台 / manuscript.docx",
    footnote: "文档内容、规则和检查结果均为示例数据，不会读取或修改本地文件。",
  },
] as const;

const activeIndex = ref(0);
const tabRefs = ref<HTMLButtonElement[]>([]);

function selectTab(index: number) {
  activeIndex.value = index;
}

function focusTab(index: number) {
  activeIndex.value = index;
  void nextTick(() => tabRefs.value[index]?.focus());
}

function handleTabKeydown(event: KeyboardEvent, index: number) {
  if (event.key === "ArrowRight") {
    event.preventDefault();
    focusTab((index + 1) % tabs.length);
  } else if (event.key === "ArrowLeft") {
    event.preventDefault();
    focusTab((index - 1 + tabs.length) % tabs.length);
  } else if (event.key === "Home") {
    event.preventDefault();
    focusTab(0);
  } else if (event.key === "End") {
    event.preventDefault();
    focusTab(tabs.length - 1);
  }
}
</script>

<style scoped>
.preview-block { min-width: 0; }
.preview-heading { display: grid; grid-template-columns: 1.1fr 0.9fr; align-items: end; gap: 64px; margin-bottom: 38px; }
.section-kicker { display: inline-block; margin-bottom: 12px; color: var(--dl-primary); font-size: 11px; font-weight: 720; letter-spacing: 0.16em; }
.preview-heading h2 { max-width: 620px; margin: 0; color: var(--dl-text); font-size: clamp(32px, 3.5vw, 48px); font-weight: 650; line-height: 1.16; letter-spacing: -0.045em; }
.preview-heading > p { max-width: 470px; margin: 0 0 4px; color: var(--dl-text-secondary); font-size: var(--dl-text-base); line-height: 1.85; }
.preview-tabs { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; padding: 6px; border: 1px solid var(--dl-border); border-radius: 14px; background: color-mix(in srgb, var(--dl-card) 76%, transparent); }
.preview-tabs button { position: relative; display: flex; align-items: center; gap: 10px; min-height: 52px; padding: 0 15px; border: 1px solid transparent; border-radius: 9px; color: var(--dl-text-secondary); background: transparent; font-size: var(--dl-text-sm); font-weight: 570; text-align: left; cursor: pointer; transition: color var(--dl-motion-fast), background var(--dl-motion-fast), border-color var(--dl-motion-fast), box-shadow var(--dl-motion-fast); }
.preview-tabs button:hover { color: var(--dl-text); background: var(--dl-state-hover); }
.preview-tabs button.is-active { border-color: color-mix(in srgb, var(--dl-primary) 12%, var(--dl-border)); color: var(--dl-primary); background: var(--dl-card); box-shadow: var(--dl-shadow-sm); }
.tab-index { color: var(--dl-text-tertiary); font-family: var(--dl-font-mono); font-size: 10px; }
.preview-tabs .is-active .tab-index { color: var(--dl-primary); }
.preview-tabs svg { width: 14px; height: 14px; margin-left: auto; opacity: 0; transform: translateX(-4px); transition: opacity var(--dl-motion-fast), transform var(--dl-motion-fast); }
.preview-tabs .is-active svg { opacity: 1; transform: translateX(0); }
.preview-panel { padding-top: 42px; outline: none; }
.preview-panel:focus-visible { outline: 3px solid var(--dl-state-focus); outline-offset: 8px; border-radius: var(--dl-radius-md); }
.panel-intro { display: grid; grid-template-columns: 0.9fr 1.1fr; gap: 64px; align-items: end; margin-bottom: 22px; }
.panel-intro > div > span { color: var(--dl-primary); font-size: 10px; font-weight: 700; letter-spacing: 0.13em; }
.panel-intro h3 { margin: 7px 0 0; color: var(--dl-text); font-size: 25px; font-weight: 640; letter-spacing: -0.03em; }
.panel-intro > p { margin: 0; color: var(--dl-text-secondary); font-size: var(--dl-text-sm); line-height: 1.8; }
.preview-window { overflow: hidden; border: 1px solid var(--dl-border); border-radius: 17px; background: var(--dl-card); box-shadow: 0 28px 72px color-mix(in srgb, var(--dl-primary) 9%, color-mix(in srgb, var(--dl-text) 7%, transparent)); }
.preview-window-bar { height: 40px; display: flex; align-items: center; gap: 13px; padding: 0 16px; border-bottom: 1px solid var(--dl-border-subtle); background: color-mix(in srgb, var(--dl-bg) 72%, var(--dl-card)); }
.preview-dots { display: flex; gap: 5px; }
.preview-dots i { width: 7px; height: 7px; border-radius: 50%; background: var(--dl-border); }
.preview-dots i:first-child { background: color-mix(in srgb, var(--dl-danger) 52%, var(--dl-card)); }
.preview-dots i:nth-child(2) { background: color-mix(in srgb, var(--dl-warning) 52%, var(--dl-card)); }
.preview-dots i:nth-child(3) { background: color-mix(in srgb, var(--dl-success) 52%, var(--dl-card)); }
.preview-app-name { display: inline-flex; align-items: center; gap: 7px; color: var(--dl-text-secondary); font-size: 10px; }
.preview-app-name b { display: grid; width: 18px; height: 18px; place-items: center; border-radius: 5px; color: var(--dl-card); background: var(--dl-primary); font-size: 9px; }
.example-badge { margin-left: auto; padding: 4px 7px; border: 1px solid var(--dl-border); border-radius: 5px; color: var(--dl-text-tertiary); background: var(--dl-card); font-size: 8px; }
.workspace-layout { display: grid; grid-template-columns: 180px minmax(0, 1fr) 180px; height: 440px; }
.preview-sidebar, .preview-inspector { min-width: 0; padding: 17px 14px; border-right: 1px solid var(--dl-border-subtle); background: var(--dl-card); }
.preview-inspector { border-right: 0; border-left: 1px solid var(--dl-border-subtle); background: color-mix(in srgb, var(--dl-bg) 35%, var(--dl-card)); }
.side-heading { display: flex; align-items: center; justify-content: space-between; margin: 0 0 9px; color: var(--dl-text); font-size: 9px; font-weight: 650; }
.side-heading:not(:first-child) { margin-top: 19px; }
.side-heading span { color: var(--dl-text-tertiary); font-size: 12px; }
.dataset-card { position: relative; display: flex; flex-direction: column; gap: 4px; padding: 9px 8px; border: 1px solid color-mix(in srgb, var(--dl-primary) 20%, var(--dl-border)); border-radius: 7px; background: var(--dl-state-hover); }
.dataset-card b { color: var(--dl-text); font-size: 8px; font-weight: 580; }
.dataset-card small { color: var(--dl-text-tertiary); font-size: 7px; }
.dataset-card i { position: absolute; top: 9px; right: 8px; color: var(--dl-success); font-size: 9px; font-style: normal; }
.side-option { display: flex; align-items: center; gap: 7px; min-height: 27px; padding: 0 7px; border-radius: 5px; color: var(--dl-text-secondary); font-size: 8px; }
.side-option.is-active { color: var(--dl-primary); background: var(--dl-state-hover); }
.option-symbol { position: relative; width: 12px; height: 11px; flex: none; }
.line-symbol::before { content: ""; position: absolute; left: 1px; right: 1px; top: 6px; height: 1.5px; background: currentColor; transform: rotate(-22deg); }
.bar-symbol::before { content: ""; position: absolute; inset: 2px 1px; border-left: 3px solid currentColor; border-right: 3px solid currentColor; }
.scatter-symbol::before { content: "••"; position: absolute; inset: -2px 0 0; font-size: 13px; letter-spacing: 1px; }
.mapping-row { display: flex; align-items: center; justify-content: space-between; min-height: 28px; border-bottom: 1px solid var(--dl-border-subtle); font-size: 8px; }
.mapping-row small { color: var(--dl-text-tertiary); font-size: 7px; }
.mapping-row span { padding: 4px 6px; border: 1px solid var(--dl-border-subtle); border-radius: 4px; color: var(--dl-text-secondary); background: var(--dl-card); font-size: 7px; }
.preview-canvas { position: relative; min-width: 0; overflow: hidden; background: var(--dl-bg); }
.canvas-heading { height: 57px; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 0 21px; border-bottom: 1px solid var(--dl-border-subtle); background: color-mix(in srgb, var(--dl-card) 75%, transparent); }
.canvas-heading > div { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.canvas-heading b { color: var(--dl-text); font-size: 11px; font-weight: 640; }
.canvas-heading span { color: var(--dl-text-tertiary); font-size: 8px; }
.canvas-heading .canvas-chip { flex: none; padding: 4px 7px; border: 1px solid var(--dl-border); border-radius: 5px; background: var(--dl-card); }
.large-chart { display: block; width: 100%; height: 325px; padding: 9px 15px 0; }
.large-chart-legend { position: absolute; top: 73px; right: 27px; display: flex; align-items: center; gap: 12px; color: var(--dl-text-secondary); font-size: 8px; }
.large-chart-legend span { display: inline-flex; align-items: center; gap: 5px; }
.large-chart-legend i { width: 13px; height: 2px; background: var(--dl-primary); }
.large-chart-legend span:nth-child(2) i { background: var(--dl-teal); }
.large-chart-legend small { color: var(--dl-text-tertiary); font-size: 7px; }
.preview-inspector label { display: block; margin: 15px 0 6px; color: var(--dl-text-tertiary); font-size: 8px; }
.inspector-select { display: flex; align-items: center; justify-content: space-between; min-height: 29px; padding: 0 8px; border: 1px solid var(--dl-border); border-radius: 5px; color: var(--dl-text-secondary); background: var(--dl-card); font-size: 8px; }
.inspector-palette { display: flex; gap: 7px; }
.inspector-palette i { width: 22px; height: 22px; border: 2px solid var(--dl-card); border-radius: 50%; box-shadow: 0 0 0 1px var(--dl-border-subtle); background: var(--dl-primary); }
.inspector-palette i:nth-child(2) { background: var(--dl-teal); }
.inspector-palette i:nth-child(3) { background: color-mix(in srgb, var(--dl-primary) 50%, var(--dl-card)); }
.inspector-palette i:nth-child(4) { background: color-mix(in srgb, var(--dl-warning) 65%, var(--dl-card)); }
.inspector-palette i:nth-child(5) { background: var(--dl-text-tertiary); }
.inspector-line { display: flex; align-items: center; justify-content: space-between; min-height: 28px; color: var(--dl-text-secondary); font-size: 8px; }
.toggle { position: relative; width: 24px; height: 13px; border-radius: 10px; background: var(--dl-border); }
.toggle::after { content: ""; position: absolute; top: 2px; left: 2px; width: 9px; height: 9px; border-radius: 50%; background: var(--dl-card); }
.toggle.is-on { background: var(--dl-primary); }
.toggle.is-on::after { left: 13px; }
.inspector-export { margin-top: 20px; padding-top: 13px; border-top: 1px solid var(--dl-border-subtle); }
.inspector-export b { display: block; margin-bottom: 8px; color: var(--dl-text); font-size: 9px; }
.inspector-export > span { display: flex; align-items: center; min-height: 24px; color: var(--dl-text-secondary); font-size: 8px; }
.inspector-export > span::before { content: "✓"; margin-right: 6px; color: var(--dl-success); }
.inspector-export > div { display: grid; min-height: 31px; place-items: center; margin-top: 10px; border-radius: 6px; color: var(--dl-card); background: var(--dl-primary); font-size: 8px; font-weight: 600; }
.panel-footnote { display: flex; align-items: center; gap: 14px; margin-top: 15px; color: var(--dl-text-tertiary); font-size: var(--dl-text-xs); }
.panel-footnote > span { display: inline-flex; align-items: center; gap: 5px; flex: none; color: var(--dl-text-secondary); }
.panel-footnote i { width: 5px; height: 5px; border-radius: 50%; background: var(--dl-success); }
.panel-footnote p { margin: 0; line-height: 1.6; }

.prompt-box { padding: 10px; border: 1px solid var(--dl-border); border-radius: 7px; color: var(--dl-text-secondary); background: var(--dl-card); font-size: 8px; line-height: 1.7; }
.prompt-tags { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 8px; }
.prompt-tags span { padding: 4px 6px; border-radius: 4px; color: var(--dl-primary); background: var(--dl-state-hover); font-size: 7px; }
.ratio-options { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; }
.ratio-options span { display: grid; min-height: 26px; place-items: center; border: 1px solid var(--dl-border); border-radius: 4px; color: var(--dl-text-tertiary); font-size: 7px; }
.ratio-options .is-active { border-color: color-mix(in srgb, var(--dl-primary) 35%, var(--dl-border)); color: var(--dl-primary); background: var(--dl-state-hover); }
.mock-primary-action { display: grid; min-height: 31px; place-items: center; margin-top: 16px; border-radius: 6px; color: var(--dl-card); background: var(--dl-primary); font-size: 8px; font-weight: 600; }
.publication-paper { margin: 20px 25px; padding: 20px 22px; border: 1px solid var(--dl-border-subtle); background: var(--dl-card); box-shadow: var(--dl-shadow-sm); }
.publication-paper h4 { margin: 0 0 17px; color: var(--dl-text); font-family: Georgia, serif; font-size: 12px; font-weight: 600; text-align: center; }
.publication-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.publication-panel { position: relative; min-width: 0; padding: 8px 7px 5px; border: 1px solid var(--dl-border-subtle); }
.publication-panel > b { position: absolute; top: 7px; left: 8px; color: var(--dl-text); font-size: 9px; }
.publication-panel svg { display: block; width: 100%; height: 170px; }
.panel-label { display: block; color: var(--dl-text-tertiary); font-size: 7px; text-align: center; }
.publication-paper > p { margin: 13px 0 0; padding-top: 10px; border-top: 1px solid var(--dl-border-subtle); color: var(--dl-text-secondary); font-family: Georgia, "Songti SC", serif; font-size: 8px; line-height: 1.7; }
.format-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; }
.format-grid span { display: grid; min-height: 27px; place-items: center; border: 1px solid var(--dl-border); border-radius: 4px; color: var(--dl-text-tertiary); font-size: 7px; }
.format-grid .is-active { border-color: color-mix(in srgb, var(--dl-primary) 32%, var(--dl-border)); color: var(--dl-primary); background: var(--dl-state-hover); }

.node-library { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }
.library-shape { display: grid; min-height: 35px; place-items: center; border: 1px solid var(--dl-border); border-radius: 5px; color: var(--dl-text-secondary); background: var(--dl-card); font-size: 7px; }
.library-shape.is-diamond { clip-path: polygon(50% 0, 100% 50%, 50% 100%, 0 50%); border-radius: 0; }
.library-shape.is-round { border-radius: 20px; }
.library-shape.is-document { border-radius: 2px 8px 2px 2px; }
.alignment-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 5px; }
.alignment-grid span { display: grid; min-height: 27px; place-items: center; border: 1px solid var(--dl-border-subtle); border-radius: 4px; color: var(--dl-text-tertiary); font-size: 7px; }
.diagram-paper { position: relative; height: 350px; margin: 20px; overflow: hidden; border: 1px solid var(--dl-border-subtle); background-color: var(--dl-card); background-image: radial-gradient(var(--dl-border) 0.7px, transparent 0.7px); background-size: 15px 15px; }
.diagram-connectors { position: absolute; inset: 0; width: 100%; height: 100%; }
.diagram-node { position: absolute; display: flex; flex-direction: column; gap: 4px; width: 130px; padding: 13px 14px; border: 1px solid var(--dl-border); border-radius: 8px; background: var(--dl-card); box-shadow: var(--dl-shadow-sm); }
.diagram-node span { color: var(--dl-primary); font-size: 8px; font-weight: 700; }
.diagram-node b { color: var(--dl-text); font-size: 11px; }
.diagram-node small { color: var(--dl-text-tertiary); font-size: 8px; }
.diagram-a { top: 42px; left: 3%; }
.diagram-b { top: 42px; left: 35%; }
.diagram-c { top: 185px; left: 3%; }
.diagram-d { top: 185px; left: 38%; }
.diagram-e { top: 185px; left: 73%; border-color: color-mix(in srgb, var(--dl-primary) 30%, var(--dl-border)); background: var(--dl-state-hover); }
.diagram-hint { position: absolute; right: 10px; bottom: 9px; padding: 4px 6px; border-radius: 4px; color: var(--dl-text-tertiary); background: color-mix(in srgb, var(--dl-card) 88%, transparent); font-size: 7px; }
.inspector-color { display: flex; align-items: center; gap: 7px; min-height: 29px; padding: 0 7px; border: 1px solid var(--dl-border); border-radius: 5px; color: var(--dl-text-secondary); background: var(--dl-card); font-family: var(--dl-font-mono); font-size: 7px; }
.inspector-color i { width: 13px; height: 13px; border: 1px solid var(--dl-border); border-radius: 3px; background: var(--dl-state-hover); }
.inspector-color:nth-of-type(2) i { background: var(--dl-primary); }

.outline-item, .outline-subitem { display: flex; align-items: center; min-height: 29px; padding: 0 7px; border-radius: 4px; color: var(--dl-text-secondary); font-size: 8px; }
.outline-item.is-active { color: var(--dl-primary); background: var(--dl-state-hover); font-weight: 600; }
.outline-subitem { min-height: 25px; padding-left: 18px; color: var(--dl-text-tertiary); font-size: 7px; }
.document-file { margin-top: 18px; padding: 9px 7px; border: 1px solid var(--dl-border-subtle); border-radius: 6px; background: var(--dl-bg); }
.document-file b { display: block; overflow: hidden; color: var(--dl-text); font-family: var(--dl-font-mono); font-size: 7px; text-overflow: ellipsis; }
.document-file small { display: block; margin-top: 4px; color: var(--dl-text-tertiary); font-size: 7px; }
.academic-paper { width: min(100% - 44px, 530px); min-height: 348px; margin: 20px auto; padding: 28px 37px; border: 1px solid var(--dl-border-subtle); background: var(--dl-card); box-shadow: var(--dl-shadow-sm); }
.academic-kicker { color: var(--dl-primary); font-size: 7px; font-weight: 700; letter-spacing: 0.15em; }
.academic-paper h4 { margin: 8px 0 15px; color: var(--dl-text); font-family: "Songti SC", Georgia, serif; font-size: 21px; text-align: center; }
.academic-paper h5 { margin: 12px 0 7px; color: var(--dl-text); font-size: 11px; }
.academic-paper p { margin: 0 0 9px; color: var(--dl-text-secondary); font-family: "Songti SC", Georgia, serif; font-size: 9px; line-height: 1.85; text-align: justify; }
.academic-paper .selected-sentence { padding: 3px; background: color-mix(in srgb, var(--dl-primary) 9%, transparent); }
.inline-suggestion { margin: 0 0 12px; padding: 7px 8px; border-left: 2px solid var(--dl-primary); color: var(--dl-text-secondary); background: var(--dl-state-hover); font-size: 8px; }
.inline-suggestion span { margin-right: 6px; color: var(--dl-primary); font-weight: 650; }
.paper-figure { margin-top: 13px; padding-top: 9px; border-top: 1px solid var(--dl-border-subtle); text-align: center; }
.paper-figure svg { display: block; width: 70%; height: 88px; margin: 0 auto; }
.paper-figure span { color: var(--dl-text-tertiary); font-size: 7px; }
.paper-figure b { margin-right: 5px; color: var(--dl-text); }
.document-rule { display: flex; align-items: center; gap: 7px; min-height: 37px; border-bottom: 1px solid var(--dl-border-subtle); }
.document-rule i { display: grid; width: 15px; height: 15px; flex: none; place-items: center; border-radius: 50%; color: var(--dl-card); background: var(--dl-success); font-size: 8px; font-style: normal; }
.document-rule > span { display: flex; flex-direction: column; gap: 2px; color: var(--dl-text); font-size: 8px; }
.document-rule small { color: var(--dl-text-tertiary); font-size: 7px; }
.document-rule.is-warn i { background: var(--dl-warning); }
.mini-audit { display: flex; flex-wrap: wrap; gap: 5px; }
.mini-audit b { width: 100%; margin-bottom: 3px; color: var(--dl-warning); font-size: 8px; }
.mini-audit span { padding: 4px 6px; border-radius: 4px; color: var(--dl-text-secondary); background: var(--dl-bg); font-size: 7px; }

@media (max-width: 1100px) {
  .workspace-layout { grid-template-columns: 165px minmax(0, 1fr); }
  .preview-inspector { display: none; }
  .publication-grid { gap: 7px; }
  .publication-panel svg { height: 145px; }
}

@media (max-width: 860px) {
  .preview-heading, .panel-intro { grid-template-columns: 1fr; gap: 16px; }
  .preview-heading > p, .panel-intro > p { max-width: 640px; }
  .preview-tabs { grid-template-columns: 1fr 1fr; }
  .preview-panel { padding-top: 32px; }
  .workspace-layout { height: 420px; }
  .large-chart { height: 305px; }
  .publication-paper { margin: 16px; padding: 17px; }
  .academic-paper { padding: 25px 28px; }
}

@media (max-width: 620px) {
  .preview-heading { margin-bottom: 25px; }
  .preview-heading h2 { font-size: 32px; }
  .preview-tabs { gap: 5px; padding: 5px; }
  .preview-tabs button { min-height: 48px; gap: 7px; padding: 0 10px; font-size: 12px; }
  .preview-tabs svg { display: none; }
  .tab-index { font-size: 8px; }
  .panel-intro h3 { font-size: 21px; }
  .preview-window { border-radius: 12px; }
  .preview-window-bar { height: 36px; gap: 9px; padding-inline: 10px; }
  .preview-app-name { max-width: calc(100% - 96px); overflow: hidden; font-size: 8px; text-overflow: ellipsis; white-space: nowrap; }
  .example-badge { font-size: 7px; }
  .workspace-layout { grid-template-columns: minmax(0, 1fr); height: 400px; }
  .preview-sidebar { display: none; }
  .canvas-heading { height: 53px; padding-inline: 14px; }
  .canvas-heading b { font-size: 10px; }
  .large-chart { height: 300px; padding-inline: 4px; }
  .large-chart-legend { top: 65px; right: 14px; gap: 8px; font-size: 7px; }
  .large-chart-legend small { display: none; }
  .publication-paper { margin: 12px; padding: 13px 10px; }
  .publication-paper h4 { font-size: 9px; line-height: 1.5; }
  .publication-grid { grid-template-columns: 1fr; gap: 8px; }
  .publication-panel { display: grid; grid-template-columns: 20px 1fr 62px; align-items: center; gap: 4px; padding: 4px 7px; }
  .publication-panel > b { position: static; }
  .publication-panel svg { height: 105px; }
  .publication-paper > p { font-size: 7px; }
  .diagram-paper { height: 320px; margin: 12px 7px; }
  .diagram-node { width: 91px; padding: 9px 7px; }
  .diagram-node b { font-size: 8px; }
  .diagram-node small { font-size: 6px; }
  .diagram-a, .diagram-c { left: 2%; }
  .diagram-b { left: 36%; }
  .diagram-d { left: 38%; }
  .diagram-e { left: auto; right: 1%; }
  .academic-paper { width: calc(100% - 24px); min-height: 330px; margin: 12px auto; padding: 21px 21px; }
  .academic-paper h4 { font-size: 18px; }
  .academic-paper p { font-size: 8px; }
  .paper-figure svg { height: 70px; }
  .panel-footnote { align-items: flex-start; gap: 8px; }
}
</style>
