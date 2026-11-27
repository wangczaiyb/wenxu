<template>
  <div class="figure-studio">
    <header class="studio-header">
      <div><div class="eyebrow">RESEARCH FIGURE STUDIO</div><h1>让研究逻辑，成为清晰的图。</h1><p>从论文内容到可编辑矢量配图，先确认内容，再选择表达方式。</p></div>
      <el-button @click="loadSaved">打开已存配图</el-button>
    </header>
    <div v-if="loadError" class="load-error"><el-alert :title="loadError" type="error" :closable="false"/><el-button @click="initialize">重试连接</el-button></div>
    <div class="studio-grid" v-loading="!catalog && !loadError">
      <aside class="brief-panel">
        <div class="section-title"><span class="step">01</span><h2>研究内容</h2><el-button text size="small" @click="loadExample">载入示例</el-button></div>
        <label class="field-label">配图名称</label><el-input v-model="brief.title" maxlength="100" placeholder="配图名称"/>
        <div class="source-label"><label class="field-label">摘要 / 方法 / 按行列出的模块</label><label class="import-link">导入 TXT / DOCX<input type="file" accept=".txt,.docx" @change="importPaper" :disabled="busy"/></label></div>
        <el-input v-model="brief.paper_text" type="textarea" :rows="9" maxlength="24000" show-word-limit placeholder="粘贴论文摘要与方法。规则模式建议每行写一个模块，使用「模块名：说明」。"/>
        <div class="input-note">PDF 可提取文字后粘贴。规则分析仅提取原文；需要理解全文时，可启用已配置的文本模型。</div>
        <div class="form-pair"><div><label class="field-label">研究类型</label><el-select v-model="brief.research_type"><el-option label="自动推荐" value="auto"/><el-option v-for="item in catalog?.research_types" :key="item.id" :label="item.name" :value="item.id"/></el-select></div><div><label class="field-label">提示词标签语言</label><el-select v-model="brief.language"><el-option label="中文 + 英文术语" value="zh"/><el-option label="English" value="en"/></el-select></div></div>
        <el-checkbox v-model="brief.use_llm" :disabled="!catalog?.llm_configured">使用 AI 分析论文（需服务端配置）</el-checkbox>
        <el-button type="primary" class="generate-button" :loading="busy" :disabled="!catalog" @click="generateFromPaper">分析内容并生成配图</el-button>
        <div class="section-title separated"><span class="step">02</span><h2>构图与视觉</h2></div>
        <label class="field-label">图示结构</label><el-select v-model="brief.figure_type"><el-option label="按研究类型推荐" value="auto"/><el-option v-for="item in catalog?.figure_types" :key="item.id" :label="item.name" :value="item.id"/></el-select>
        <p class="input-note">{{ catalog?.figure_types.find(item=>item.id===brief.figure_type)?.description || '7 类研究类型，11 种表达结构；随时切换构图。' }}</p>
        <label class="field-label">功能配色</label>
        <div class="palette-list"><button v-for="palette in catalog?.palettes" :key="palette.id" :class="{selected:brief.palette===palette.id}" @click="brief.palette=palette.id"><span><i v-for="color in palette.colors" :key="color" :style="{background:color}"/></span>{{ palette.name }}</button></div>
        <div class="form-pair"><div><label class="field-label">画布比例</label><el-select v-model="aspect"><el-option label="16:9 横向" :value="16/9"/><el-option label="4:3 标准" :value="4/3"/><el-option label="1:1 方形" :value="1"/><el-option label="3:4 纵向" :value="3/4"/></el-select></div><div><label class="field-label">印刷宽度 / mm</label><el-input-number v-model="widthMm" :min="40" :max="300" :step="5" controls-position="right"/></div></div>
        <div class="form-pair"><div><label class="field-label">位图 DPI</label><el-select v-model="dpi"><el-option v-for="n in [150,300,600]" :key="n" :label="`${n} DPI`" :value="n"/></el-select></div><div class="pixel-info">{{ pixelWidth }} × {{ Math.round(pixelWidth/aspect) }} px<br/>{{ widthMm }} × {{ (widthMm/aspect).toFixed(1) }} mm</div></div>
      </aside>
      <section class="workspace">
        <div class="canvas-toolbar"><div><span class="status-dot"/> {{ plan ? researchName : '等待研究内容' }}<span class="toolbar-dim">{{ plan ? figureName : '矢量生成 · 本地运行' }}</span></div><div class="toolbar-actions"><el-button :disabled="!plan || busy" @click="updateFigure">更新配图</el-button><el-button type="primary" :disabled="!plan || stale" :loading="saving" @click="saveFigure(false)">保存配图</el-button></div></div>
        <div v-if="plan && stale" class="draft-banner">内容或构图已修改。请点击「更新配图」后导出或保存。</div>
        <div v-if="plan && minimumFontPt < 7" class="draft-banner">当前印刷尺寸下最小文字约 {{ minimumFontPt.toFixed(1) }} pt。建议增加印刷宽度、选择更合适的比例或减少单图模块。</div>
        <div class="figure-canvas" :style="{'--canvas-aspect':aspect}">
          <img v-if="previewUrl" :src="previewUrl" alt="论文配图矢量预览"/>
          <div v-else class="empty-canvas"><div class="empty-illustration"><span/><span/><span/></div><h2>从你的研究开始</h2><p>粘贴方法描述或载入示例，生成第一份矢量草稿。</p><el-button @click="loadExample">体验示例</el-button></div>
        </div>
        <div class="export-toolbar"><span>真实矢量 · 白色背景 · 可继续编辑</span><div><el-button :disabled="!plan || stale" @click="exportFile('svg')">SVG</el-button><el-button :disabled="!plan || stale" :loading="exporting==='png'" @click="exportFile('png')">PNG</el-button><el-button :disabled="!plan || stale" :loading="exporting==='pdf'" @click="exportFile('pdf')">PDF</el-button><el-button :disabled="!plan || stale" @click="saveFigure(true)">进入节点编辑器 ↗</el-button></div></div>
        <template v-if="plan">
          <div class="detail-tabs"><el-tabs v-model="tab">
            <el-tab-pane label="模块与关系" name="modules">
              <div class="module-help">核对原文后编辑模块；强调色用于核心创新。连线编号从 1 开始，空白表示没有连线。</div>
              <div class="module-row module-head"><span>#</span><span>模块 / 标签</span><span>说明</span><span>形态</span><span>强调</span><span/></div>
              <div v-for="(module,index) in brief.modules" :key="index" class="module-row"><span class="module-number">{{ index+1 }}</span><el-input v-model="module.label" maxlength="60" :aria-label="`模块${index+1}名称`"/><el-input v-model="module.subtitle" maxlength="100" :aria-label="`模块${index+1}说明`"/><el-select v-model="module.role"><el-option v-for="role in roles" :key="role.id" :label="role.label" :value="role.id"/></el-select><el-checkbox v-model="module.emphasis" :aria-label="`强调模块${index+1}`"/><el-button text type="danger" :disabled="brief.modules.length<=2" @click="removeModule(index)">×</el-button></div>
              <el-button text :disabled="brief.modules.length>=12" @click="addModule">＋ 添加模块</el-button>
              <label class="field-label">有向关系（例如 1→2, 2→3；可为空）</label><el-input v-model="connectionsText" placeholder="1→2, 2→3"/>
              <div class="module-footer"><el-button type="primary" :loading="busy" @click="updateFigure">应用模块与关系</el-button><span>编辑单个节点位置、尺寸和分组，请进入节点编辑器。</span></div>
            </el-tab-pane>
            <el-tab-pane label="生成提示词" name="prompt"><div class="prompt-bar"><span>可编辑后复制到图片生成服务；本地矢量不会执行提示词内容。</span><el-button @click="copyPrompt">复制提示词</el-button><el-button @click="downloadPrompt">下载 TXT</el-button></div><el-input v-model="prompt" type="textarea" :rows="16" maxlength="20000" aria-label="配图提示词"/><div class="input-note">{{ catalog?.image_provider.notice }}</div></el-tab-pane>
            <el-tab-pane label="质量自检与来源" name="review"><div v-for="check in plan.checklist" :key="check.id" class="quality-row"><el-tag :type="check.status==='pass'?'success':'warning'" size="small">{{ check.status==='pass'?'结构已检查':'需作者确认' }}</el-tag>{{ check.label }}</div><el-alert v-for="message in plan.warnings" :key="message" :title="message" type="warning" :closable="false" class="warning-item"/><p class="input-note">分析模式：{{ plan.analysis.mode==='llm'?'文本模型':'本地规则' }} · {{ plan.analysis.reason }}<br/>关键词：{{ plan.analysis.matched_keywords.join('、') || '未命中特定关键词' }}<br/>原文 SHA-256：{{ plan.analysis.source_sha256 }}</p></el-tab-pane>
          </el-tabs></div>
        </template>
        <div v-else class="workflow-note"><b>内容优先，视觉其次。</b>先选对结构，再核对连线、突出创新，最后检查投稿尺寸下的可读性。实验数值图请使用「科研绘图」。</div>
      </section>
    </div>
    <el-dialog v-model="savedOpen" title="已保存的论文配图" width="660px"><div v-if="!saved.length" class="input-note">尚未保存论文配图。</div><div v-for="item in saved" :key="item.id" class="saved-row"><div><b>{{ item.name }}</b><p>{{ item.graph_data.nodes.length }} 个节点 · {{ formatTime(item.updated_at) }}</p></div><el-button @click="restoreFigure(item)">打开配图方案</el-button><el-button @click="router.push({path:'/diagrams',query:{id:item.id}})">节点编辑</el-button></div><p class="input-note">配图方案保存内容、构图和提示词。进入节点编辑器后的手工几何修改保存在流程图中；重新生成方案会按原方案重新布局。</p></el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import { onBeforeRouteLeave, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { figureApi } from "@/api/figures";
import { diagramApi } from "@/api";
import { downloadBlob, fetchBlob, formatTime } from "@/api/http";
import { buildFigureSvg, figurePng } from "@/utils/figureExport";
import { buildDiagramSvg, prepareDiagramForExport } from "@/utils/diagramExport";
import { themeById } from "@/utils/diagramTheme";
import type { DiagramInfo } from "@/types";
import type { FigureBrief, FigureCatalog, FigureModule, FigurePlan } from "@/types/figure";

const router=useRouter(), catalog=ref<FigureCatalog>(), plan=ref<FigurePlan>(), loadError=ref("");
const brief=reactive<FigureBrief>({title:"论文方法概览",paper_text:"",research_type:"auto",figure_type:"auto",palette:"research",language:"zh",modules:[],connections:null,use_llm:false});
const busy=ref(false), saving=ref(false), exporting=ref(""), tab=ref("modules"), prompt=ref(""), connectionsText=ref("");
const widthMm=ref(180), aspect=ref(16/9), dpi=ref(300), previewUrl=ref(""), savedOpen=ref(false), saved=ref<DiagramInfo[]>([]);
const currentId=ref<string>();
const renderedFingerprint=ref(""), savedFingerprint=ref(""), bypassGuard=ref(false);
const roles=[{id:"input",label:"输入"},{id:"process",label:"处理"},{id:"model",label:"模型"},{id:"output",label:"输出"},{id:"database",label:"数据集"},{id:"decision",label:"判断"}];
const contentFingerprint=()=>JSON.stringify([brief,connectionsText.value]);
const documentFingerprint=()=>JSON.stringify([brief,connectionsText.value,prompt.value,widthMm.value,aspect.value,dpi.value]);
const stale=computed(()=>!!plan.value&&renderedFingerprint.value!==contentFingerprint());
const dirty=computed(()=>!!(brief.paper_text||brief.modules.length)&&savedFingerprint.value!==documentFingerprint());
const pixelWidth=computed(()=>Math.round(widthMm.value/25.4*dpi.value));
const minimumFontPt=computed(()=>{if(!plan.value)return 12;const theme=themeById("academic"),scene=prepareDiagramForExport(plan.value.graph_data.nodes,plan.value.graph_data.edges,theme),built=buildDiagramSvg(scene.nodes,scene.edges,{theme});if(!built)return 12;const sizes=scene.nodes.flatMap(n=>(n.data._textLines||[]).map((line:any)=>line.size as number));return Math.min(...sizes)*Math.min(widthMm.value/25.4*72/built.width,widthMm.value/aspect.value/25.4*72/built.height);});
const researchName=computed(()=>catalog.value?.research_types.find(item=>item.id===plan.value?.brief.research_type)?.name||"");
const figureName=computed(()=>catalog.value?.figure_types.find(item=>item.id===plan.value?.brief.figure_type)?.name||"");
const svg=computed(()=>plan.value?buildFigureSvg(plan.value,widthMm.value,aspect.value):"");
watch(svg,value=>{if(previewUrl.value)URL.revokeObjectURL(previewUrl.value);previewUrl.value=value?URL.createObjectURL(new Blob([value],{type:"image/svg+xml"})):"";});
async function initialize(){loadError.value="";try{catalog.value=await figureApi.catalog();}catch{loadError.value="无法加载配图服务，请确认后端已启动。";}}
async function confirmDiscard(){if(!dirty.value)return true;try{await ElMessageBox.confirm("当前配图方案有未保存的修改，是否离开？","未保存配图",{confirmButtonText:"放弃修改",cancelButtonText:"继续编辑",type:"warning"});return true;}catch{return false;}}
async function loadExample(){if(busy.value||!await confirmDiscard())return;currentId.value=undefined;Object.assign(brief,{title:"多模态检索方法概览",paper_text:"输入数据：图像与文本配对样本\n图像编码器：提取视觉表示\n文本编码器：提取语言表示\n跨模态对齐：在共享空间建立对应关系\n检索输出：按相似度返回候选结果",modules:[],connections:null,research_type:"method",figure_type:"architecture",palette:"pastel",use_llm:false});busy.value=true;try{const modules:FigureModule[]=[{label:"图像与文本",subtitle:"配对输入样本",role:"input",emphasis:false},{label:"图像编码器",subtitle:"提取视觉表示",role:"model",emphasis:false},{label:"文本编码器",subtitle:"提取语言表示",role:"model",emphasis:false},{label:"跨模态对齐",subtitle:"建立共享表示空间",role:"model",emphasis:true},{label:"检索输出",subtitle:"返回候选结果",role:"output",emphasis:false}];applyPlan(await figureApi.plan({...JSON.parse(JSON.stringify(brief)),modules,connections:[[1,2],[1,3],[2,4],[3,4],[4,5]]}));}finally{busy.value=false;}}
async function importPaper(event:Event){const input=event.target as HTMLInputElement,file=input.files?.[0];if(!file)return;try{if(!await confirmDiscard())return;busy.value=true;const result=await figureApi.extract(file);brief.paper_text=result.text;brief.modules=[];brief.connections=null;connectionsText.value="";if(result.truncated)ElMessage.warning("已截取前24000字，请优先保留摘要与方法。");}finally{input.value="";busy.value=false;}}
function applyPlan(result:FigurePlan){plan.value=result;Object.assign(brief,JSON.parse(JSON.stringify(result.brief)));connectionsText.value=(result.brief.connections||[]).map(([a,b])=>`${a}→${b}`).join(", ");prompt.value=result.prompt;renderedFingerprint.value=contentFingerprint();}
async function generateFromPaper(){if(busy.value)return;busy.value=true;try{const result=await figureApi.plan({...JSON.parse(JSON.stringify(brief)),modules:[],connections:null});applyPlan(result);}finally{busy.value=false;}}
function parseConnections(){if(!connectionsText.value.trim())return [];return connectionsText.value.split(/[,，;；\n]+/).filter(value=>value.trim()).map(value=>{const match=value.trim().match(/^(\d+)\s*(?:→|->|>)\s*(\d+)$/);if(!match)throw new Error(`无法识别关系：${value}，请使用 1→2`);return [Number(match[1]),Number(match[2])];});}
async function updateFigure(){if(busy.value)return;busy.value=true;try{const connections=parseConnections();const result=await figureApi.plan({...JSON.parse(JSON.stringify(brief)),connections,use_llm:false});applyPlan(result);}catch(error){if(error instanceof Error && error.message.startsWith("无法识别"))ElMessage.error(error.message);}finally{busy.value=false;}}
function addModule(){brief.modules.push({label:"新模块",subtitle:"",role:"process",emphasis:false});}
function removeModule(index:number){const previous=parseConnections();brief.modules.splice(index,1);connectionsText.value=previous.filter(([a,b])=>a!==index+1&&b!==index+1).map(([a,b])=>`${a>index+1?a-1:a}→${b>index+1?b-1:b}`).join(", ");}
async function saveFigure(edit:boolean){if(!plan.value||stale.value||saving.value)return;saving.value=true;try{const item=await figureApi.save({...plan.value.brief},prompt.value,{width_mm:widthMm.value,aspect:aspect.value,dpi:dpi.value},currentId.value,plan.value.graph_data);currentId.value=item.id;savedFingerprint.value=documentFingerprint();ElMessage.success("配图方案已保存");if(edit){bypassGuard.value=true;await router.push({path:"/diagrams",query:{id:item.id}});}}finally{saving.value=false;}}
async function loadSaved(){saved.value=(await diagramApi.list()).filter(item=>item.graph_data.figure_studio);savedOpen.value=true;}
async function restoreFigure(item:DiagramInfo){if(!await confirmDiscard())return;currentId.value=item.id;const metadata=item.graph_data.figure_studio as FigurePlan;if(metadata.output){widthMm.value=metadata.output.width_mm;aspect.value=metadata.output.aspect;dpi.value=metadata.output.dpi;}applyPlan({...metadata,graph_data:item.graph_data as FigurePlan["graph_data"]});savedFingerprint.value=documentFingerprint();savedOpen.value=false;}
async function exportFile(format:string){if(!plan.value||stale.value)return;exporting.value=format;const name=brief.title.replace(/[\\/:*?"<>|]/g,"_");try{let blob:Blob;if(format==="svg")blob=new Blob([svg.value],{type:"image/svg+xml;charset=utf-8"});else if(format==="png")blob=await figurePng(svg.value,widthMm.value,aspect.value,dpi.value);else{const scene=prepareDiagramForExport(plan.value.graph_data.nodes,plan.value.graph_data.edges,themeById("academic"));blob=await fetchBlob("/diagrams/export",{name,theme:"academic",...scene,page_width_mm:widthMm.value,page_aspect:aspect.value});}downloadBlob(blob,`${name}.${format}`);}catch(error){ElMessage.error(error instanceof Error?error.message:"导出失败");}finally{exporting.value="";}}
async function copyPrompt(){try{await navigator.clipboard.writeText(prompt.value);ElMessage.success("提示词已复制");}catch{ElMessage.warning("浏览器未授予剪贴板权限，可下载TXT或手动复制。");}}
function downloadPrompt(){downloadBlob(new Blob([prompt.value],{type:"text/plain;charset=utf-8"}),"figure-prompt.txt");}
function beforeUnload(event:BeforeUnloadEvent){if(dirty.value){event.preventDefault();event.returnValue="";}}
onBeforeRouteLeave(async()=>bypassGuard.value||await confirmDiscard());
onMounted(()=>{initialize();window.addEventListener("beforeunload",beforeUnload);});
onBeforeUnmount(()=>{if(previewUrl.value)URL.revokeObjectURL(previewUrl.value);window.removeEventListener("beforeunload",beforeUnload);});
</script>

<style scoped>
.figure-studio{max-width:1680px;margin:0 auto;color:#25354a}.studio-header{display:flex;justify-content:space-between;align-items:center;margin:4px 0 26px}.eyebrow{font-size:10px;letter-spacing:2.1px;font-weight:700;color:#51716a}.studio-header h1{font-size:25px;font-weight:650;letter-spacing:.1px;margin:9px 0}.studio-header p{font-size:12px;color:#778397;margin:0}.studio-grid{display:grid;grid-template-columns:310px minmax(0,1fr);gap:20px;align-items:start}.brief-panel{padding:21px;background:#fff;border:1px solid #e2e7ed;border-radius:12px}.section-title{display:flex;align-items:center;gap:9px;margin-bottom:18px}.section-title h2{font-size:14px;font-weight:650;margin:0;flex:1}.step{font-size:10px;background:#f1f5f3;color:#537568;border-radius:5px;padding:5px;font-weight:700}.separated{border-top:1px solid #edf0f4;margin-top:21px;padding-top:20px}.field-label{display:block;font-size:11px;color:#526175;margin:15px 0 7px}.source-label{display:flex;justify-content:space-between;align-items:baseline}.import-link{color:#447e72;font-size:10px;cursor:pointer;white-space:nowrap}.import-link input{display:none}.input-note{color:#8490a0;font-size:10px;line-height:1.8;margin-top:9px;overflow-wrap:anywhere}.form-pair{display:grid;grid-template-columns:1fr 1fr;gap:10px}.form-pair>div{min-width:0}.form-pair :deep(.el-input-number),.brief-panel :deep(.el-select){width:100%}.generate-button{width:100%;margin-top:13px}.palette-list{display:flex;flex-direction:column;gap:5px}.palette-list button{display:flex;gap:10px;align-items:center;text-align:left;border:1px solid #e8ecf0;padding:8px 11px;border-radius:6px;background:#fff;color:#647185;font-size:11px;cursor:pointer}.palette-list button.selected{border-color:#638e83;background:#f3f8f6;color:#345e54}.palette-list span{display:flex;gap:3px}.palette-list i{display:block;width:13px;height:13px;border-radius:50%}.pixel-info{align-self:end;padding-bottom:3px;font-size:10px;line-height:1.8;color:#8490a0}.workspace{min-width:0}.canvas-toolbar{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:14px 16px;background:#fff;border:1px solid #e2e7ed;border-bottom:0;border-radius:12px 12px 0 0;font-size:12px}.toolbar-dim{color:#94a0ae;margin-left:12px;font-size:11px}.status-dot{display:inline-block;width:6px;height:6px;background:#709b8c;border-radius:50%;margin-right:8px}.toolbar-actions{white-space:nowrap}.figure-canvas{padding:28px;background:#edf1f4;background-image:radial-gradient(#ced7df .6px,transparent .6px);background-size:14px 14px;border:1px solid #e2e7ed;min-height:310px;display:flex;align-items:center;justify-content:center}.figure-canvas img{display:block;width:100%;aspect-ratio:var(--canvas-aspect);object-fit:contain;background:#fff;box-shadow:0 4px 20px #243a5010}.empty-canvas{background:white;width:100%;aspect-ratio:16/9;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#6c7c8c}.empty-canvas h2{font-size:17px;margin:20px 0 8px;font-weight:500}.empty-canvas p{font-size:11px;margin:0 0 18px}.empty-illustration{display:flex;gap:14px;align-items:center}.empty-illustration span{width:52px;height:34px;background:#eef4f5;border:1px solid #c1d6d4;border-radius:5px}.empty-illustration span:nth-child(2){height:46px;background:#faf0e7;border-color:#dec4ac}.export-toolbar{display:flex;justify-content:space-between;gap:9px;align-items:center;background:#fff;padding:12px 15px;border:1px solid #e2e7ed;border-top:0;border-radius:0 0 12px 12px}.export-toolbar>span{font-size:10px;color:#94a0ae}.export-toolbar :deep(.el-button){font-size:11px;padding:8px 10px;min-height:29px}.draft-banner{padding:9px 16px;background:#fff7e7;color:#8c6d31;font-size:11px}.detail-tabs{background:#fff;border:1px solid #e2e7ed;border-radius:12px;padding:6px 18px 18px;margin-top:17px}.module-help,.module-footer,.prompt-bar{font-size:10px;color:#8490a0;line-height:1.8;margin:5px 0 15px}.module-row{display:grid;grid-template-columns:20px 1fr 1.05fr 88px 30px 22px;gap:7px;align-items:center;margin-bottom:8px}.module-head{font-size:10px;color:#99a3b1}.module-number{font-size:11px;color:#9aa8b3}.module-row :deep(.el-input__inner){font-size:11px}.module-footer{display:flex;align-items:center;gap:13px;margin-top:16px}.prompt-bar{display:flex;align-items:center;gap:8px}.prompt-bar span{flex:1}.quality-row{display:flex;align-items:center;gap:12px;margin:12px 0;font-size:11px}.warning-item{margin:10px 0}.warning-item :deep(.el-alert__title){font-size:11px}.workflow-note{margin-top:20px;padding:18px;color:#8b98a8;line-height:1.9;font-size:11px;border:1px dashed #d7dfe6;border-radius:9px}.workflow-note b{color:#596b7e;margin-right:8px}.saved-row{display:flex;align-items:center;padding:14px 0;border-bottom:1px solid #edf0f4;gap:10px}.saved-row>div{flex:1}.saved-row p{font-size:11px;color:#8794a5}.load-error{margin-bottom:18px;display:flex;gap:12px}@media(max-width:1200px){.studio-grid{grid-template-columns:280px minmax(0,1fr);gap:12px}.toolbar-dim,.export-toolbar>span{display:none}.module-row{grid-template-columns:18px 1fr 1fr 75px 25px 20px;gap:4px}}@media(max-width:850px){.studio-grid{grid-template-columns:1fr}.brief-panel{max-width:none}.studio-header h1{font-size:20px}.canvas-toolbar{flex-wrap:wrap}.export-toolbar{flex-wrap:wrap}}
</style>




