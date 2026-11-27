<template>
  <ol class="workflow-list">
    <li class="workflow-step">
      <span class="step-connector" aria-hidden="true"></span>
      <div class="step-number"><span>01</span><i></i></div>
      <div class="step-copy">
        <span class="step-label">IMPORT</span>
        <h3>导入内容</h3>
        <p>上传 DOCX、XLSX 或 CSV，解析文档结构、实验数据与既有图表，建立统一的工作空间。</p>
      </div>
      <div class="operation-fragment import-fragment" aria-hidden="true">
        <div class="fragment-top"><span>添加研究资料</span><b>界面示例</b></div>
        <div class="drop-zone">
          <span class="upload-glyph">
            <svg viewBox="0 0 24 24" fill="none"><path d="M12 16V4m-4 4 4-4 4 4M5 14v5h14v-5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" /></svg>
          </span>
          <div><b>拖拽文件到这里</b><small>或从本地选择文件</small></div>
        </div>
        <div class="import-file"><span class="file-type">DOCX</span><div><b>manuscript.docx</b><small>正在解析结构 · 128 段</small></div><i>✓</i></div>
        <div class="import-file"><span class="file-type is-data">CSV</span><div><b>experiment_data.csv</b><small>36 行 · 5 个字段</small></div><i>✓</i></div>
      </div>
    </li>

    <li class="workflow-step">
      <span class="step-connector" aria-hidden="true"></span>
      <div class="step-number"><span>02</span><i></i></div>
      <div class="step-copy">
        <span class="step-label">CREATE</span>
        <h3>编辑与生成</h3>
        <p>应用文档模板规则，生成科研图表、论文配图与技术流程图，让内容与视觉同步完善。</p>
      </div>
      <div class="operation-fragment edit-fragment" aria-hidden="true">
        <div class="fragment-top"><span>科研绘图编辑器</span><b>界面示例</b></div>
        <div class="editor-toolbar"><span class="is-active">折线图</span><span>主题</span><span>坐标轴</span><span>图例</span><i></i></div>
        <div class="editor-body">
          <div class="editor-prompt"><span>✦</span><p>突出实验组随温度上升的变化趋势，使用期刊蓝配色。</p></div>
          <svg class="editor-chart" viewBox="0 0 330 155" fill="none">
            <path d="M34 18v112h278" stroke="var(--dl-border)" />
            <path d="M34 60h278M34 94h278" stroke="var(--dl-border-subtle)" stroke-dasharray="4 5" />
            <path d="M34 109 89 96 144 76 199 58 254 40 312 24" stroke="var(--dl-primary)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" />
            <path d="M34 116 89 109 144 101 199 89 254 77 312 65" stroke="var(--dl-teal)" stroke-width="2.1" stroke-linecap="round" />
            <g fill="var(--dl-card)" stroke="var(--dl-primary)" stroke-width="1.8"><circle cx="34" cy="109" r="3.4" /><circle cx="89" cy="96" r="3.4" /><circle cx="144" cy="76" r="3.4" /><circle cx="199" cy="58" r="3.4" /><circle cx="254" cy="40" r="3.4" /><circle cx="312" cy="24" r="3.4" /></g>
          </svg>
        </div>
        <div class="editor-status"><span><i></i>主题已应用</span><span>SVG · PNG 300 DPI</span></div>
      </div>
    </li>

    <li class="workflow-step is-last">
      <div class="step-number"><span>03</span><i></i></div>
      <div class="step-copy">
        <span class="step-label">REVIEW & EXPORT</span>
        <h3>检查与导出</h3>
        <p>检查标点、编号、图表引用与格式规则，定位问题、确认修复，再导出文档、图形或检查报告。</p>
      </div>
      <div class="operation-fragment audit-fragment" aria-hidden="true">
        <div class="fragment-top"><span>论文质量检查</span><b>界面示例</b></div>
        <div class="audit-progress"><div><span>检查进度</span><b>100%</b></div><i><span></span></i><small>128 项规则 · 4 项建议</small></div>
        <div class="workflow-audit-list">
          <div><span class="issue-dot is-error"></span><p><b>图表引用编号</b><small>第 18 页 · 建议修改</small></p><em>定位</em></div>
          <div><span class="issue-dot is-warning"></span><p><b>参考文献格式</b><small>3 条记录待统一</small></p><em>定位</em></div>
          <div><span class="issue-dot is-ok">✓</span><p><b>标题层级</b><small>检查通过</small></p><em class="is-done">通过</em></div>
        </div>
        <div class="export-action"><span>导出检查报告</span><i>PDF</i></div>
      </div>
    </li>
  </ol>
</template>

<script setup lang="ts">
</script>

<style scoped>
.workflow-list { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 22px; margin: 0; padding: 0; list-style: none; }
.workflow-step { position: relative; min-width: 0; padding: 25px 25px 24px; border: 1px solid var(--dl-border); border-radius: var(--dl-radius-lg); background: color-mix(in srgb, var(--dl-card) 90%, transparent); box-shadow: var(--dl-shadow-sm); }
.step-number { display: flex; align-items: center; gap: 12px; margin-bottom: 20px; }
.step-number span { display: grid; width: 38px; height: 38px; place-items: center; border: 1px solid color-mix(in srgb, var(--dl-primary) 18%, var(--dl-border)); border-radius: 50%; color: var(--dl-primary); background: var(--dl-state-hover); font-family: var(--dl-font-mono); font-size: 11px; font-weight: 650; }
.step-number i { height: 1px; flex: 1; background: linear-gradient(90deg, color-mix(in srgb, var(--dl-primary) 30%, var(--dl-border)), transparent); }
.step-connector { position: absolute; z-index: 2; top: 43px; right: -23px; width: 24px; height: 1px; background: var(--dl-border); }
.step-connector::after { content: ""; position: absolute; top: -3px; right: 1px; width: 6px; height: 6px; border-top: 1px solid var(--dl-text-tertiary); border-right: 1px solid var(--dl-text-tertiary); transform: rotate(45deg); }
.step-label { color: var(--dl-primary); font-size: 9px; font-weight: 720; letter-spacing: 0.15em; }
.step-copy h3 { margin: 8px 0 10px; color: var(--dl-text); font-size: 23px; font-weight: 640; letter-spacing: -0.035em; }
.step-copy p { min-height: 78px; margin: 0; color: var(--dl-text-secondary); font-size: var(--dl-text-sm); line-height: 1.8; }
.operation-fragment { margin-top: 24px; overflow: hidden; border: 1px solid var(--dl-border); border-radius: 10px; background: var(--dl-card); box-shadow: 0 12px 26px color-mix(in srgb, var(--dl-text) 6%, transparent); pointer-events: none; }
.fragment-top { height: 31px; display: flex; align-items: center; justify-content: space-between; padding: 0 11px; border-bottom: 1px solid var(--dl-border-subtle); color: var(--dl-text-secondary); background: color-mix(in srgb, var(--dl-bg) 70%, var(--dl-card)); font-size: 8px; }
.fragment-top b { color: var(--dl-text-tertiary); font-size: 7px; font-weight: 500; }
.import-fragment { padding-bottom: 9px; }
.drop-zone { display: flex; align-items: center; gap: 10px; margin: 11px; padding: 13px 12px; border: 1px dashed color-mix(in srgb, var(--dl-primary) 38%, var(--dl-border)); border-radius: 7px; background: var(--dl-state-hover); }
.upload-glyph { display: grid; width: 29px; height: 29px; flex: none; place-items: center; border-radius: 7px; color: var(--dl-primary); background: var(--dl-card); }
.upload-glyph svg { width: 18px; height: 18px; }
.drop-zone > div { display: flex; flex-direction: column; gap: 3px; }
.drop-zone b { color: var(--dl-text); font-size: 9px; }
.drop-zone small { color: var(--dl-text-tertiary); font-size: 7px; }
.import-file { display: flex; align-items: center; gap: 8px; margin: 7px 11px 0; }
.file-type { display: grid; width: 30px; height: 33px; flex: none; place-items: center; border-radius: 4px; color: var(--dl-primary); background: var(--dl-state-hover); font-size: 6px; font-weight: 700; }
.file-type.is-data { color: var(--dl-teal); background: color-mix(in srgb, var(--dl-teal) 8%, var(--dl-card)); }
.import-file > div { display: flex; flex-direction: column; gap: 3px; min-width: 0; }
.import-file b { overflow: hidden; color: var(--dl-text); font-size: 8px; font-weight: 550; text-overflow: ellipsis; white-space: nowrap; }
.import-file small { color: var(--dl-text-tertiary); font-size: 7px; }
.import-file > i { margin-left: auto; color: var(--dl-success); font-size: 10px; font-style: normal; }
.editor-toolbar { display: flex; align-items: center; gap: 5px; height: 31px; padding: 0 10px; border-bottom: 1px solid var(--dl-border-subtle); }
.editor-toolbar span { padding: 4px 6px; border-radius: 4px; color: var(--dl-text-tertiary); font-size: 7px; }
.editor-toolbar .is-active { color: var(--dl-primary); background: var(--dl-state-hover); }
.editor-toolbar i { width: 15px; height: 15px; margin-left: auto; border-radius: 4px; background: var(--dl-border-subtle); }
.editor-body { padding: 10px 12px 0; }
.editor-prompt { display: flex; align-items: flex-start; gap: 7px; padding: 7px 8px; border: 1px solid var(--dl-border-subtle); border-radius: 6px; background: var(--dl-bg); }
.editor-prompt > span { color: var(--dl-primary); font-size: 11px; }
.editor-prompt p { margin: 0; color: var(--dl-text-secondary); font-size: 7px; line-height: 1.6; }
.editor-chart { display: block; width: 100%; height: 128px; }
.editor-status { display: flex; align-items: center; justify-content: space-between; height: 27px; padding: 0 11px; border-top: 1px solid var(--dl-border-subtle); color: var(--dl-text-tertiary); font-size: 6.5px; }
.editor-status span:first-child { display: inline-flex; align-items: center; gap: 4px; color: var(--dl-success); }
.editor-status i { width: 4px; height: 4px; border-radius: 50%; background: var(--dl-success); }
.audit-progress { padding: 11px 12px 9px; border-bottom: 1px solid var(--dl-border-subtle); }
.audit-progress > div { display: flex; align-items: center; justify-content: space-between; color: var(--dl-text-secondary); font-size: 8px; }
.audit-progress b { color: var(--dl-success); font-size: 8px; }
.audit-progress > i { display: block; height: 4px; margin: 7px 0 5px; overflow: hidden; border-radius: 4px; background: var(--dl-border-subtle); }
.audit-progress > i > span { display: block; width: 100%; height: 100%; border-radius: inherit; background: var(--dl-success); }
.audit-progress small { color: var(--dl-text-tertiary); font-size: 6.5px; }
.workflow-audit-list { padding: 0 12px; }
.workflow-audit-list > div { display: flex; align-items: center; gap: 8px; min-height: 42px; border-bottom: 1px solid var(--dl-border-subtle); }
.workflow-audit-list > div:last-child { border-bottom: 0; }
.issue-dot { display: grid; width: 15px; height: 15px; flex: none; place-items: center; border-radius: 50%; font-size: 8px; }
.issue-dot.is-error { background: color-mix(in srgb, var(--dl-danger) 12%, var(--dl-card)); box-shadow: inset 0 0 0 4px color-mix(in srgb, var(--dl-danger) 35%, var(--dl-card)); }
.issue-dot.is-warning { background: color-mix(in srgb, var(--dl-warning) 12%, var(--dl-card)); box-shadow: inset 0 0 0 4px color-mix(in srgb, var(--dl-warning) 35%, var(--dl-card)); }
.issue-dot.is-ok { color: var(--dl-card); background: var(--dl-success); }
.workflow-audit-list p { display: flex; flex-direction: column; gap: 2px; margin: 0; }
.workflow-audit-list b { color: var(--dl-text); font-size: 8px; font-weight: 550; }
.workflow-audit-list small { color: var(--dl-text-tertiary); font-size: 6.5px; }
.workflow-audit-list em { margin-left: auto; color: var(--dl-primary); font-size: 7px; font-style: normal; }
.workflow-audit-list em.is-done { color: var(--dl-success); }
.export-action { display: flex; align-items: center; justify-content: space-between; min-height: 31px; margin: 7px 12px 10px; padding: 0 10px; border-radius: 5px; color: var(--dl-card); background: var(--dl-primary); font-size: 8px; }
.export-action i { padding: 2px 4px; border-radius: 3px; background: color-mix(in srgb, var(--dl-card) 18%, transparent); font-size: 6px; font-style: normal; }

@media (max-width: 1024px) {
  .workflow-list { gap: 14px; }
  .workflow-step { padding: 21px 18px; }
  .step-connector { right: -15px; width: 16px; }
  .step-copy h3 { font-size: 21px; }
  .step-copy p { min-height: 102px; font-size: 12px; }
}

@media (max-width: 820px) {
  .workflow-list { grid-template-columns: 1fr; gap: 28px; max-width: 680px; margin-inline: auto; }
  .workflow-step { display: grid; grid-template-columns: 52px minmax(0, 1fr); column-gap: 14px; padding: 24px; }
  .step-number { grid-row: 1 / 3; flex-direction: column; align-items: center; gap: 12px; margin: 0; }
  .step-number i { width: 1px; height: auto; flex: none; background: linear-gradient(180deg, color-mix(in srgb, var(--dl-primary) 30%, var(--dl-border)), transparent); }
  .step-copy p { min-height: 0; }
  .operation-fragment { grid-column: 1 / -1; margin-top: 20px; }
  .step-connector { top: auto; right: auto; bottom: -29px; left: 42px; width: 1px; height: 30px; }
  .step-connector::after { top: auto; right: -3px; bottom: 1px; transform: rotate(135deg); }
}

@media (max-width: 480px) {
  .workflow-step { grid-template-columns: 38px minmax(0, 1fr); column-gap: 11px; padding: 19px 16px; }
  .step-number span { width: 34px; height: 34px; }
  .step-connector { left: 32px; }
  .step-copy h3 { font-size: 21px; }
  .step-copy p { font-size: 12px; }
}
</style>
