import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const out=path.join(root,'docs/audit');
const require=createRequire(import.meta.url);
const {chromium}=require('../../frontend/node_modules/playwright-core');
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
const context=await browser.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1,acceptDownloads:true});
const cookies=JSON.parse(fs.readFileSync(out+'/runtime/auth.json','utf8'));
await context.addCookies(Object.entries(cookies).map(([name,value])=>({name,value,url:'http://127.0.0.1:5179'})));
const page=await context.newPage();page.setDefaultTimeout(7000);
const result={viewport:{width:1440,height:900},tests:[],errors:[],requests:[]};
page.on('pageerror',e=>result.errors.push({type:'pageerror',text:String(e),url:page.url()}));
page.on('console',m=>{if(m.type()==='error')result.errors.push({type:'console',text:m.text(),url:page.url()})});
page.on('response',r=>{if(r.url().includes('/api/')&&r.status()>=400)result.requests.push({status:r.status(),url:r.url()})});
function write(){fs.writeFileSync(out+'/browser-results.json',JSON.stringify(result,null,2));}
async function test(name,fn){try{const evidence=await fn();result.tests.push({name,completed:true,evidence});console.log('DONE',name);}catch(e){result.tests.push({name,completed:false,error:String(e)});console.log('ERROR',name,String(e));await page.screenshot({path:out+'/screenshots/error-'+result.tests.length+'.png'}).catch(()=>{});}write();}
async function shot(name){await page.screenshot({path:out+'/screenshots/'+name+'.png'});return 'screenshots/'+name+'.png';}
async function go(p){await page.goto('http://127.0.0.1:5179'+p,{waitUntil:'networkidle'});}
async function api(method,p,body){const r=await context.request.fetch('http://127.0.0.1:5179/api/v1'+p,{method,data:body});if(!r.ok())throw new Error(r.status()+': '+await r.text());return (await r.json()).data;}
async function state(){return page.evaluate(()=>{let v=document.querySelector('.vue-flow')?.__vueParentComponent;while(v&&!String(v.type.__file||'').includes('DiagramsView'))v=v.parent;if(!v)return null;const s=v.setupState;return {nodes:s.nodes.map(n=>({id:n.id,type:n.type,position:n.position,data:n.data,selected:n.selected})),edges:s.edges.map(e=>({id:e.id,source:e.source,target:e.target,type:e.type,data:e.data,label:e.label,sourceHandle:e.sourceHandle,targetHandle:e.targetHandle})),theme:s.themeId,past:s.past.length,future:s.future.length};});}
async function pick(locator,label){await locator.click();await page.locator('.el-select-dropdown:visible .el-select-dropdown__item').filter({hasText:label}).first().click();}
async function template(name){await page.locator('.template-item').filter({hasText:name}).click();const confirm=page.locator('.el-message-box__btns button').filter({hasText:'确定'});if(await confirm.count())await confirm.click();await page.waitForTimeout(300);}
async function exportFile(fmt,key){await page.getByRole('button',{name:'导出',exact:false}).first().click();const [d]=await Promise.all([page.waitForEvent('download'),page.locator('.el-dropdown-menu__item:visible').filter({hasText:new RegExp('^'+fmt.toUpperCase())}).first().click()]);const target=out+'/diagrams/'+key+'.'+fmt;await d.saveAs(target);return {path:'diagrams/'+key+'.'+fmt,bytes:fs.statSync(target).size};}
for(const d of ['screenshots','diagrams'])fs.mkdirSync(out+'/'+d,{recursive:true});

await test('homepage',async()=>{await go('/');return {url:page.url(),title:await page.title(),screenshot:await shot('homepage')};});
await test('charts-open-and-seven-previews',async()=>{await go('/charts');let shots=[];for(const kind of ['bar','line','scatter','box','heatmap','roc','multi']){await page.locator('.dl-list-item').filter({hasText:'AUDIT '+kind}).click();await page.locator('.figure-stage img').waitFor();await page.waitForFunction(()=>{const x=document.querySelector('.figure-stage img');return x.complete&&x.naturalWidth>0;});shots.push(await shot('chart-'+kind));}return shots;});
await test('chart-ui-upload-generate',async()=>{
  await go('/charts');await page.getByRole('button',{name:'新建图表',exact:true}).click();
  await page.locator('input[type=file]').setInputFiles({name:'ui-source-a.csv',mimeType:'text/csv',buffer:Buffer.from('x,y\nA,10\nB,20\n')});
  await page.waitForTimeout(600);await page.locator('input[placeholder="图表名称"]').fill('AUDIT UI source binding');
  await page.getByRole('button',{name:'生成图表',exact:true}).click();await page.getByRole('button',{name:'更新图表',exact:true}).waitFor({timeout:40000});
  const charts=await api('GET','/charts');const ch=charts.find(c=>c.chart_name==='AUDIT UI source binding');
  result.uiChart=ch;return {id:ch.id,source:ch.source_file_id,screenshot:await shot('chart-ui-generated')};
});
await test('chart-change-source-while-editing',async()=>{
  await page.locator('input[type=file]').setInputFiles({name:'ui-source-b.csv',mimeType:'text/csv',buffer:Buffer.from('x,y\nA,100\nB,200\n')});await page.waitForTimeout(800);
  await page.getByRole('button',{name:'更新图表',exact:true}).click();await page.waitForTimeout(2000);
  const ch=await api('GET','/charts/'+result.uiChart.id);const files=await api('GET','/files');const b=files.find(f=>f.original_name==='ui-source-b.csv');
  return {selected_source:b.id,stored_source:ch.source_file_id,mismatch:b.id!==ch.source_file_id,screenshot:await shot('chart-source-mismatch')};
});
await test('chart-ui-download-four-formats',async()=>{let a=[];for(const fmt of ['svg','png','pdf','tiff'])a.push(await exportFile(fmt,'chart-ui'));return a;});
await test('diagram-open',async()=>{await go('/diagrams');return {state:await state(),screenshot:await shot('diagram-editor')};});
await test('diagram-three-styles-exports',async()=>{const all=[];for(const [name,key] of [['科研技术路线图','academic'],['AI 系统架构图','engineering'],['算法执行流程图','minimal']]){
 await template(name);await page.getByRole('button',{name:'专注模式',exact:true}).click();await page.getByRole('button',{name:'适应画布',exact:true}).click();await page.waitForTimeout(300);
 const item={key,state:await state(),screenshot:await shot('diagram-'+key),exports:[]};
 for(const fmt of ['svg','png','pdf'])item.exports.push(await exportFile(fmt,key));all.push(item);
 await page.getByRole('button',{name:'退出专注',exact:true}).click();
}return all;});
await test('four-layout-directions',async()=>{await template('科研技术路线图');const layouts=[];for(const [label,dir] of [['自上而下','TB'],['自左向右','LR'],['自下而上','BT'],['自右向左','RL']]){
 await pick(page.locator('.editor-toolbar').first().locator('.el-select').nth(1),label);await page.getByRole('button',{name:'自动布局',exact:true}).click();await page.waitForTimeout(250);layouts.push({dir,state:await state(),screenshot:await shot('layout-'+dir)});
}return layouts;});
await test('all-eleven-node-components',async()=>{await template('数据处理流程图');const types=[];for(let i=0;i<11;i++){const label=await page.locator('.palette-item').nth(i).innerText();await page.locator('.palette-item').nth(i).click();await page.waitForTimeout(80);const s=await state();types.push({label,node:s.nodes.at(-1)});}return {types,screenshot:await shot('eleven-nodes')};});

const fixture={version:2,theme:'engineering',direction:'TB',nodes:[
 {id:'audit-a',type:'dl-process',position:{x:80,y:60},data:{nodeType:'process',label:'Audit A',width:168,height:56}},
 {id:'audit-b',type:'dl-database',position:{x:360,y:260},data:{nodeType:'database',label:'Audit DB',subtitle:'SUBTITLE MUST EXPORT',width:150,height:74}}
],edges:[]};
await test('interaction-fixture-open',async()=>{const d=await api('POST','/diagrams',{name:'AUDIT interactions',graph_data:fixture});result.fixtureId=d.id;await go('/diagrams');return {state:await state()};});
await test('add-node',async()=>{const before=await state();await page.locator('.palette-item').filter({hasText:'处理步骤'}).click();await page.waitForTimeout(150);const after=await state();result.addedId=after.nodes.at(-1).id;return {before:before.nodes.length,after:after.nodes.length,id:result.addedId};});
await test('edit-text-and-subtitle',async()=>{const p=page.locator('.right-col');await p.locator('textarea').fill('Edited audit node');await p.locator('input[placeholder="技术组件说明（可选）"]').fill('Subtitle audit');await p.locator('textarea').press('Tab');return (await state()).nodes.find(n=>n.id===result.addedId);});
await test('edit-node-size',async()=>{const p=page.locator('.right-col .el-form-item').filter({hasText:'宽度（px）'});const input=p.locator('input');await input.fill('240');await input.press('Tab');return (await state()).nodes.find(n=>n.id===result.addedId);});
await test('edit-node-color',async()=>{await page.locator('.color-item').filter({hasText:'填充'}).locator('.el-color-picker').click();const pop=page.locator('.el-color-dropdown:visible');await pop.locator('input').fill('#AA3333');await pop.getByRole('button',{name:'确定',exact:true}).click();return (await state()).nodes.find(n=>n.id===result.addedId);});
await test('undo-size-color',async()=>{const before=await state();await page.getByRole('button',{name:'↶',exact:true}).click();const after=await state();return {before:before.nodes.find(n=>n.id===result.addedId),after:after.nodes.find(n=>n.id===result.addedId)};});
await test('redo',async()=>{await page.getByRole('button',{name:'↷',exact:true}).click();return (await state()).nodes.find(n=>n.id===result.addedId);});
await test('drag-node',async()=>{await page.getByRole('button',{name:'适应画布',exact:true}).click();await page.waitForTimeout(300);const n=page.locator('.vue-flow__node[data-id="'+result.addedId+'"]');const b=await n.boundingBox();const before=(await state()).nodes.find(n=>n.id===result.addedId);await page.mouse.move(b.x+b.width/2,b.y+b.height/2);await page.mouse.down();await page.mouse.move(b.x+b.width/2+55,b.y+b.height/2+45,{steps:12});await page.mouse.up();return {before,after:(await state()).nodes.find(n=>n.id===result.addedId)};});
await test('delete-node-undo-redo',async()=>{await page.locator('.vue-flow__node[data-id="'+result.addedId+'"]').click();const before=(await state()).nodes.length;await page.locator('.right-col').getByRole('button',{name:'删除',exact:true}).click();const deleted=(await state()).nodes.length;await page.getByRole('button',{name:'↶',exact:true}).click();const undone=(await state()).nodes.length;await page.getByRole('button',{name:'↷',exact:true}).click();return {before,deleted,undone,redone:(await state()).nodes.length};});
await test('add-connection',async()=>{await page.getByRole('button',{name:'适应画布',exact:true}).click();await page.waitForTimeout(300);const a=page.locator('.vue-flow__node[data-id="audit-a"]');await a.hover();const h=await a.locator('.vue-flow__handle-bottom').boundingBox();const b=page.locator('.vue-flow__node[data-id="audit-b"]');const th=await b.locator('.vue-flow__handle-top').boundingBox();await page.mouse.move(h.x+h.width/2,h.y+h.height/2);await page.mouse.down();await page.mouse.move(th.x+th.width/2,th.y+th.height/2,{steps:15});await page.mouse.up();await page.waitForTimeout(200);const s=await state();if(s.edges.length!==1)throw Error('actual edges='+s.edges.length);return s.edges;});
await test('edit-connection',async()=>{const p=page.locator('.vue-flow__edge .dl-edge path').first();const pt=await p.evaluate(e=>{const p=e.getPointAtLength(e.getTotalLength()/2);const q=new DOMPoint(p.x,p.y).matrixTransform(e.getScreenCTM());return {x:q.x,y:q.y};});await page.mouse.click(pt.x,pt.y);const text=page.locator('.right-col .el-form-item').filter({hasText:'连线文字'}).locator('input');if(await text.count())await text.fill('CUSTOM EDGE');return {state:await state(),right:await page.locator('.right-col').innerText()};});
await test('save-reopen-diagram',async()=>{await page.getByRole('button',{name:'保存',exact:true}).click();await page.waitForTimeout(400);const saved=await api('GET','/diagrams/'+result.fixtureId);await go('/diagrams');return {saved:saved.graph_data,restored:await state(),screenshot:await shot('diagram-restored')};});
await test('db-and-subtitle-exports',async()=>{const a=[];for(const fmt of ['svg','png','pdf'])a.push(await exportFile(fmt,'database-subtitle'));return a;});
await test('delete-connection',async()=>{const p=page.locator('.vue-flow__edge .dl-edge path').first();const pt=await p.evaluate(e=>{const p=e.getPointAtLength(e.getTotalLength()/2);const q=new DOMPoint(p.x,p.y).matrixTransform(e.getScreenCTM());return {x:q.x,y:q.y};});await page.mouse.click(pt.x,pt.y);await page.locator('.right-col').getByRole('button',{name:'删除连线',exact:true}).click();return {edges:(await state()).edges.length};});
await test('zoom-and-pan',async()=>{const viewport=page.locator('.vue-flow__transformationpane');const before=await viewport.getAttribute('style');await page.locator('.vue-flow__controls-zoomin').click();const zoomed=await viewport.getAttribute('style');const box=await page.locator('.dl-flow-wrap').boundingBox();await page.mouse.move(box.x+30,box.y+120);await page.mouse.down({button:'middle'});await page.mouse.move(box.x+95,box.y+160,{steps:10});await page.mouse.up({button:'middle'});return {before,zoomed,panned:await viewport.getAttribute('style')};});
result.completedAt=new Date().toISOString();write();await browser.close();
