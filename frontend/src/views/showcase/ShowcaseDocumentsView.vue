<template>
  <div class="demo-page">
    <section class="demo-page-head">
      <div><span class="showcase-kicker">04 · DOCUMENT ENGINEERING</span><h1>文档规范化案例</h1><p>输入：无隐私的原创合成论文片段。通过案例步骤查看修改前后、格式差异与示例结果文件。</p></div>
      <div class="boundary-badges"><span class="replay">案例演示</span><span>预先生成</span></div>
    </section>
    <div class="case-stepper" role="tablist" aria-label="文档案例步骤">
      <button v-for="(item, index) in steps" :key="item.id" :class="{ active: step === index }" role="tab" :aria-selected="step === index" @click="step = index"><span>0{{ index + 1 }}</span>{{ item.label }}</button>
    </div>

    <section v-if="step === 0" class="case-panel">
      <div class="case-copy"><span class="showcase-kicker">SOURCE DOCUMENT</span><h2>修改前：格式不统一</h2><p>这是一段完全合成的论文样例。标题、正文、层级和图表说明存在常见格式问题，不包含任何真实研究或个人信息。</p><button class="showcase-button secondary" @click="step = 1">查看格式差异 →</button></div>
      <article class="paper before-paper"><span class="paper-tag">原始示例</span><h3>合成实验研究报告</h3><p class="meta">张三¹，李四²</p><p>1 合成大学 合成学院</p><h4>1 引言</h4><p>文档规范化能够提升科研成果的表达一致性。本段文字仅用于公开演示格式检查流程。</p><h4>1.1 研究问题</h4><p>如何统一样式、编号与图表说明？</p><div class="fake-table"><i>组别</i><i>数值</i><i>单位</i><i>A</i><i>42</i><i>a.u.</i></div><p>表1 合成数据</p></article>
    </section>

    <section v-else-if="step === 1" class="case-panel diff-panel">
      <div class="case-copy"><span class="showcase-kicker">FORMAT DIFF</span><h2>格式差异：6 项可修复</h2><p>案例演示展示规则命中的位置与建议。没有后台解析，也不会修改你的文件。</p><button class="showcase-button secondary" @click="step = 2">查看规范化结果 →</button></div>
      <div class="diff-list">
        <article v-for="(item, index) in diffs" :key="item.title"><span>{{ String(index + 1).padStart(2, "0") }}</span><div><b>{{ item.title }}</b><p>{{ item.detail }}</p></div><em>{{ item.level }}</em></article>
      </div>
    </section>

    <section v-else class="case-panel">
      <div class="case-copy"><span class="showcase-kicker">NORMALIZED RESULT</span><h2>修改后：结构清晰一致</h2><p>以下结果为部署前生成的合成样例，展示标题、正文、图表编号和引用统一后的效果。</p><a class="showcase-button primary" href="/showcase/downloads/wenxu-document-before.docx" download>下载修改前 DOCX</a><a class="showcase-button secondary" href="/showcase/downloads/wenxu-document-after.docx" download>下载规范化 DOCX</a><a class="showcase-button secondary" href="/showcase/downloads/wenxu-format-diff.csv" download>下载差异清单 CSV</a></div>
      <article class="paper after-paper"><span class="paper-tag">规范化示例</span><h3>合成实验研究报告</h3><p class="meta">张三¹，李四²</p><p class="affiliation">（1. 合成大学 合成学院，合成城市 000000）</p><h4>1 引言</h4><p>文档规范化能够提升科研成果的表达一致性。本段文字仅用于公开演示格式检查流程。</p><h4>1.1 研究问题</h4><p>如何统一样式、编号与图表说明？</p><div class="fake-table"><i>组别</i><i>数值 / a.u.</i><i>A</i><i>42.0 ± 3.0</i><i>B</i><i>48.0 ± 4.0</i></div><p class="table-caption">表 1　合成分组数据（示例数据）</p><p class="reference">参考文献：[1] 文序. 合成文档格式规范示例[Z]. 2026.</p></article>
    </section>

    <section class="backend-note"><b>仍需完整工作台</b><p>上传 DOCX、解析真实文档结构、提取自定义模板、批量应用规则、生成修订记录和云端保存需要 Python 后端支持。</p></section>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
const step = ref(0);
const steps = [{ id: "source", label: "修改前" }, { id: "diff", label: "格式差异" }, { id: "result", label: "规范化结果" }];
const diffs = [
  { title: "标题层级", detail: "将报告标题设为“标题 1”，章节标题统一使用标题样式。", level: "结构" },
  { title: "作者与单位", detail: "作者名与单位分栏显示，补充单位编号与邮编占位。", level: "段落" },
  { title: "章节编号", detail: "统一为“1”“1.1”多级编号，移除手工输入空格。", level: "编号" },
  { title: "正文样式", detail: "统一中文宋体、西文 Times New Roman 与 1.5 倍行距。", level: "字体" },
  { title: "三线表格式", detail: "移除全部竖线，保留顶线、栏目线和底线，统一数值小数位。", level: "表格" },
  { title: "图表与引用", detail: "表题位于表上方，补充“表 1”编号与示例数据标注。", level: "题注" },
];
</script>

<style scoped>
.demo-page { width: min(100% - 48px, 1280px); margin: auto; padding: 58px 0 0; }.demo-page-head { margin-bottom: 28px; }.demo-page-head h1 { margin: 12px 0 10px; font-size: calc(42px * var(--site-type, 1)); letter-spacing: -.05em; }.demo-page-head p { max-width: 760px; margin: 0; color: var(--site-muted); font-size: 14px; line-height: 1.8; }.showcase-kicker { color: var(--site-accent); font-size: 11px; font-weight: 750; letter-spacing: .14em; }.boundary-badges { display: flex; gap: 8px; margin-top: 18px; }.boundary-badges span { padding: 7px 10px; border: 1px solid var(--site-border); border-radius: 999px; color: var(--site-muted); background: var(--site-surface); font-size: 11px; }.boundary-badges .replay { color: #a76508; border-color: #f0d8ac; background: #fff8eb; }
.case-stepper { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 18px; }.case-stepper button { min-height: 56px; padding: 0 16px; display: flex; align-items: center; gap: 11px; border: 1px solid var(--site-border); border-radius: 10px; color: var(--site-muted); background: var(--site-surface); font-size: 12px; cursor: pointer; }.case-stepper button span { color: var(--site-accent); font-size: 10px; font-weight: 750; }.case-stepper button.active { color: var(--site-fg); border-color: var(--site-accent); box-shadow: inset 0 -2px var(--site-accent); }
.case-panel { min-height: 560px; padding: 34px; display: grid; grid-template-columns: .72fr 1.28fr; gap: 42px; align-items: start; border: 1px solid var(--site-border); border-radius: var(--site-radius); background: color-mix(in srgb, var(--site-surface) 72%, transparent); }.case-copy { position: sticky; top: 110px; }.case-copy h2 { margin: 12px 0 14px; font-size: calc(29px * var(--site-type, 1)); line-height: 1.2; letter-spacing: -.04em; }.case-copy p { margin: 0 0 22px; color: var(--site-muted); font-size: 13px; line-height: 1.85; }.showcase-button { display: inline-flex; align-items: center; justify-content: center; min-height: 42px; margin: 0 8px 8px 0; padding: 0 16px; border: 1px solid transparent; border-radius: 9px; font-size: 12px; font-weight: 650; text-decoration: none; cursor: pointer; }.showcase-button.primary { color: var(--site-on-accent); background: var(--site-accent); }.showcase-button.secondary { color: var(--site-fg); border-color: var(--site-border); background: var(--site-surface); }
.paper { position: relative; min-height: 540px; padding: 48px 52px; border: 1px solid #dfe3e9; border-radius: 4px; background: white; box-shadow: 0 16px 45px #1d1d1f0c; color: #222; font-family: "Times New Roman", "SimSun", serif; }.paper-tag { position: absolute; right: 16px; top: 14px; padding: 4px 7px; border-radius: 4px; color: #7c7c86; background: #f1f2f5; font: 9px var(--site-font); }.paper h3 { margin: 0 0 12px; text-align: center; font-size: 22px; }.paper .meta { text-align: center; font-size: 12px; }.paper p { font-size: 12px; line-height: 1.9; text-indent: 2em; }.paper h4 { margin: 20px 0 8px; font-size: 14px; }.before-paper h3 { font-weight: 400; }.before-paper .meta { text-align: left; text-indent: 0; }.before-paper p { line-height: 1.55; }.before-paper h4 { color: #555; font-weight: 400; }.after-paper h3 { font-weight: 700; }.after-paper .affiliation { text-align: center; text-indent: 0; font-size: 10px; }.fake-table { display: grid; grid-template-columns: 1fr 1fr 1fr; margin: 14px 0 6px; border-top: 2px solid #222; border-bottom: 2px solid #222; font-size: 11px; }.fake-table i { padding: 7px; border-bottom: 1px solid #222; font-style: normal; text-align: center; }.after-paper .fake-table { grid-template-columns: 1fr 1.6fr; }.after-paper .fake-table i:nth-last-child(-n+2) { border-bottom: 0; }.table-caption { text-indent: 0 !important; text-align: center; font-size: 10px !important; }.reference { margin-top: 24px; text-indent: 0 !important; font-size: 10px !important; }
.diff-list { display: grid; gap: 9px; }.diff-list article { display: grid; grid-template-columns: 32px 1fr auto; gap: 12px; align-items: start; padding: 16px; border: 1px solid var(--site-border); border-radius: 10px; background: var(--site-surface); }.diff-list article > span { color: var(--site-accent); font-size: 10px; font-weight: 750; }.diff-list b { font-size: 13px; }.diff-list p { margin: 5px 0 0; color: var(--site-muted); font-size: 11px; line-height: 1.7; }.diff-list em { padding: 4px 7px; border-radius: 999px; color: #a76508; background: #fff4e1; font-size: 9px; font-style: normal; }.backend-note { margin-top: 18px; padding: 19px 22px; border-left: 3px solid #9aa6b5; border-radius: 0 10px 10px 0; background: color-mix(in srgb, var(--site-surface) 70%, transparent); }.backend-note b { font-size: 12px; }.backend-note p { margin: 5px 0 0; color: var(--site-muted); font-size: 12px; line-height: 1.7; }
@media (max-width: 900px) { .case-panel { grid-template-columns: 1fr; padding: 24px; }.case-copy { position: static; } }
@media (max-width: 620px) { .demo-page { width: min(100% - 32px, 1280px); padding-top: 38px; }.demo-page-head h1 { font-size: calc(34px * var(--site-type, 1)); }.case-stepper button { padding: 0 9px; gap: 6px; font-size: 11px; }.case-panel { padding: 18px; }.paper { padding: 38px 22px; }.diff-list article { grid-template-columns: 25px 1fr; }.diff-list em { display: none; } }
</style>
