import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),out=path.join(root,'docs/figure-studio');
const {chromium}=createRequire(import.meta.url)('../../frontend/node_modules/playwright-core');
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
const context=await browser.newContext({viewport:{width:1440,height:900},acceptDownloads:true});
const user='figure_verify_'+Date.now(),password='isolated-figure-verification';
const request=context.request;
async function api(method,url,data){const response=await request.fetch('http://127.0.0.1:5189/api/v1'+url,{method,data});if(!response.ok())throw Error(await response.text());return (await response.json()).data;}
await api('POST','/auth/register',{username:user,email:user+'@example.test',password});await api('POST','/auth/login',{username:user,password});
const page=await context.newPage();page.setDefaultTimeout(15000);
const results={viewport:{width:1440,height:900},tests:[],errors:[]};page.on('pageerror',error=>results.errors.push(String(error)));
function assert(value,message){if(!value)throw Error(message);}
async function check(name,fn){try{const evidence=await fn();results.tests.push({name,passed:true,evidence});console.log('PASS',name);}catch(error){results.tests.push({name,passed:false,error:String(error)});console.log('FAIL',name,String(error));await page.screenshot({path:out+'/failure-'+results.tests.length+'.png'}).catch(()=>{});}fs.writeFileSync(out+'/browser-results.json',JSON.stringify(results,null,2));}
async function ready(){await page.locator('.figure-canvas img').waitFor();await page.waitForFunction(()=>document.querySelector('.figure-canvas img')?.complete);}
async function download(label,filename){const waiting=page.waitForEvent('download');await page.getByRole('button',{name:label,exact:true}).click();const item=await waiting;await item.saveAs(path.join(out,filename));return fs.readFileSync(path.join(out,filename));}
await page.goto('http://127.0.0.1:5189/figures',{waitUntil:'networkidle'});
await check('sample-generates-preview',async()=>{await page.getByRole('button',{name:'载入示例',exact:true}).click();await ready();assert(await page.locator('.module-row:not(.module-head)').count()===5,'sample module count');await page.screenshot({path:out+'/studio-1440.png',fullPage:true});return {modules:5};});
await check('module-edit-and-stale-export-guard',async()=>{await page.getByRole('textbox',{name:'模块4名称',exact:true}).fill('创新对齐模块');assert(await page.getByRole('button',{name:'SVG',exact:true}).isDisabled(),'stale export must be disabled');await page.getByRole('button',{name:'应用模块与关系',exact:true}).click();await page.waitForFunction(()=>![...document.querySelectorAll('.draft-banner')].some(e=>e.textContent.includes('内容或构图')));await ready();const text=await page.evaluate(async()=>await(await fetch(document.querySelector('.figure-canvas img').src)).text());assert(text.includes('创新对齐模块'),'updated label missing');return {label:true};});
await check('palette-and-real-vector-svg',async()=>{await page.getByRole('button',{name:'色盲友好 · 蓝橙',exact:true}).click();await page.getByRole('button',{name:'更新配图',exact:true}).click();await page.waitForFunction(()=>![...document.querySelectorAll('.draft-banner')].some(e=>e.textContent.includes('内容或构图')));const svg=await download('SVG','sample.svg');assert(/#0072b2/i.test(svg.toString()),'selected palette missing');assert(!svg.includes(Buffer.from('<image')),'SVG should not contain raster');assert(svg.includes(Buffer.from('width="180mm"')),'physical width missing');return {bytes:svg.length,vector:true};});
await check('png-dimensions-and-actual-density',async()=>{const png=await download('PNG','sample.png');assert(png.readUInt32BE(16)===2126&&png.readUInt32BE(20)===1196,'wrong PNG pixels');let ppm;for(let i=8;i<png.length;){const n=png.readUInt32BE(i);if(png.toString('ascii',i+4,i+8)==='pHYs')ppm=png.readUInt32BE(i+8);i+=n+12;}assert(ppm===11811,'300 DPI metadata missing');return {width:2126,height:1196,pixelsPerMeter:ppm};});
await check('pdf-fixed-page',async()=>{const pdf=await download('PDF','sample.pdf');const match=pdf.toString('latin1').match(/\/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)/);assert(match&&Math.abs(Number(match[1])-510.23622)<.001,'wrong PDF page');return {bytes:pdf.length,mediaBox:match?.slice(1)};});
await check('prompt-is-editable-and-downloadable',async()=>{await page.getByRole('tab',{name:'生成提示词',exact:true}).click();const prompt=page.getByRole('textbox',{name:'配图提示词',exact:true});assert((await prompt.inputValue()).includes('CORE CONTRIBUTION'),'innovation missing');await prompt.fill((await prompt.inputValue())+'\nAuthor revision: preserve approved labels.');const bytes=await download('下载 TXT','sample-prompt.txt');assert(bytes.toString().includes('Author revision'),'prompt edit lost');return {bytes:bytes.length};});
await check('save-reopen-preserves-brief-prompt-and-dimensions',async()=>{await page.getByRole('button',{name:'保存配图',exact:true}).click();await page.getByText('配图方案已保存',{exact:true}).waitFor();await page.reload({waitUntil:'networkidle'});await page.getByRole('button',{name:'打开已存配图',exact:true}).click();await page.getByRole('button',{name:'打开配图方案',exact:true}).first().click();await ready();await page.getByRole('tab',{name:'生成提示词',exact:true}).click();assert((await page.getByRole('textbox',{name:'配图提示词',exact:true}).inputValue()).includes('Author revision'),'saved prompt missing');return {restored:true};});
await check('repeat-save-updates-existing-record',async()=>{const before=(await api('GET','/diagrams')).filter(item=>item.graph_data.figure_studio);await page.getByRole('button',{name:'保存配图',exact:true}).click();await page.getByText('配图方案已保存',{exact:true}).waitFor();const after=(await api('GET','/diagrams')).filter(item=>item.graph_data.figure_studio);assert(after.length===before.length&&after[0].id===before[0].id,'repeated save created duplicate');return {count:after.length,id:after[0].id};});
await check('diagram-editor-opens-requested-graph-and-preserves-plan',async()=>{await page.getByRole('button',{name:'进入节点编辑器 ↗',exact:true}).click();await page.waitForURL('**/diagrams?id=*');await page.locator('.vue-flow__node[data-id="m4"]').waitFor();assert((await page.locator('.vue-flow__node[data-id="m4"]').textContent()).includes('创新对齐模块'),'wrong graph opened');await page.getByRole('button',{name:'保存',exact:true}).click();await page.waitForTimeout(400);const id=new URL(page.url()).searchParams.get('id');const item=await api('GET','/diagrams/'+id);assert(item.graph_data.figure_studio,'node editor dropped figure plan');await page.screenshot({path:out+'/node-editor-1440.png'});return {id,metadataPreserved:true};});
await page.goto('http://127.0.0.1:5189/figures',{waitUntil:'networkidle'});
await check('actual-txt-import-and-rules-warning',async()=>{await page.locator('input[type=file]').setInputFiles({name:'robot-paper.txt',mimeType:'text/plain',buffer:Buffer.from('机器人闭环感知\n环境感知：传感器观测\n规划模型：生成行动计划\n动作执行：控制机器人\n环境反馈：返回观测')} );await page.getByRole('button',{name:'分析内容并生成配图',exact:true}).click();await ready();await page.getByRole('tab',{name:'质量自检与来源',exact:true}).click();assert((await page.locator('.detail-tabs').textContent()).includes('并不证明'),'missing causal review warning');return {imported:true};});
await check('dirty-navigation-can-be-cancelled',async()=>{await page.locator('a[href="/dashboard"]').click();await page.getByRole('button',{name:'继续编辑',exact:true}).click();assert(page.url().endsWith('/figures'),'navigation discarded draft');return {guard:true};});
await check('all-eleven-layouts-render-real-svg-and-route-without-node-collisions',async()=>{
  const catalog=await api('GET','/figures/catalog'),evidence=[];
  for(const kind of catalog.figure_types){
    const plan=await api('POST','/figures/plan',{title:kind.name,paper_text:'研究内容',figure_type:kind.id,modules:Array.from({length:8},(_,i)=>({label:'Module '+(i+1),subtitle:'Author-approved component',role:i===0?'input':i===7?'output':'model',emphasis:i===3}))});
    const rendered=await page.evaluate(async plan=>{
      const {buildFigureSvg,figurePng}=await import('/src/utils/figureExport.ts');const {prepareDiagramForExport}=await import('/src/utils/diagramExport.ts');const {themeById}=await import('/src/utils/diagramTheme.ts');const {segmentIntersectsBox}=await import('/src/utils/diagramRouting.ts');
      const svg=buildFigureSvg(plan,180,16/9),png=await figurePng(svg,180,16/9,150);
      const scene=prepareDiagramForExport(plan.graph_data.nodes,plan.graph_data.edges,themeById('academic'));let crossings=0;
      for(const e of scene.edges){const points=e.data?._route?.points||[];for(const n of scene.nodes){if(n.id===e.source||n.id===e.target||n.data.nodeType==='group')continue;const box={...n.position,w:n.data.width,h:n.data.height};for(let j=1;j<points.length;j++)if(segmentIntersectsBox(points[j-1],points[j],box))crossings++;}}
      return {svg,png:Array.from(new Uint8Array(await png.arrayBuffer())),crossings};
    },plan);
    fs.writeFileSync(out+'/layout-'+kind.id+'.svg',rendered.svg);fs.writeFileSync(out+'/layout-'+kind.id+'.png',Buffer.from(rendered.png));
    evidence.push({kind:kind.id,nodeCrossings:rendered.crossings,svgBytes:rendered.svg.length});assert(rendered.crossings===0,'routing crosses nodes for '+kind.id);
  }return evidence;
});
results.passed=results.tests.every(test=>test.passed)&&results.errors.length===0;fs.writeFileSync(out+'/browser-results.json',JSON.stringify(results,null,2));await browser.close();if(!results.passed)process.exitCode=1;


