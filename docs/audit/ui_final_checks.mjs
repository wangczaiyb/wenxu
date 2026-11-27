import {createRequire} from 'node:module';import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),out=root+'/docs/audit';
const {chromium}=createRequire(import.meta.url)('../../frontend/node_modules/playwright-core');
const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});const ctx=await b.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1});
await ctx.addCookies(Object.entries(JSON.parse(fs.readFileSync(out+'/runtime/auth.json'))).map(([name,value])=>({name,value,url:'http://127.0.0.1:5179'})));
const page=await ctx.newPage();page.setDefaultTimeout(8000);const result={};
async function state(){return page.evaluate(()=>{let v=document.querySelector('.vue-flow').__vueParentComponent;while(!String(v.type.__file).includes('DiagramsView'))v=v.parent;let s=v.setupState;return {theme:s.themeId,past:s.past.length,future:s.future.length,nodes:s.nodes.map(n=>({id:n.id,position:n.position,data:n.data,selected:n.selected})),edges:s.edges.map(e=>({id:e.id,source:e.source,target:e.target,type:e.type,data:e.data,label:e.label}))};});}
await page.goto('http://127.0.0.1:5179/diagrams',{waitUntil:'networkidle'});
const old=JSON.parse(fs.readFileSync(out+'/browser-results.json'));const id=old.fixtureId;
const detail=await (await ctx.request.get('http://127.0.0.1:5179/api/v1/diagrams/'+id)).json();
await ctx.request.put('http://127.0.0.1:5179/api/v1/diagrams/'+id,{data:{name:'AUDIT interactions',graph_data:detail.data.graph_data}});
await page.reload({waitUntil:'networkidle'});await page.locator('.dl-list-item').filter({hasText:'AUDIT interactions'}).click();await page.waitForTimeout(200);
await page.locator('.vue-flow__node[data-id="audit-a"]').click();
await page.locator('.color-item').filter({hasText:'填充'}).locator('.el-color-picker').click();await page.waitForTimeout(250);
result.visibleInputs=await page.locator('input:visible').evaluateAll(ins=>ins.map(i=>({placeholder:i.placeholder,value:i.value,parent:i.parentElement.parentElement.className})));
console.log(JSON.stringify(result.visibleInputs));
try{const input=page.locator('input:visible').last();await input.fill('#AA3333');await page.getByRole('button',{name:'确定',exact:true}).click();result.color={state:await state(),undo_disabled:await page.getByRole('button',{name:'↶',exact:true}).isDisabled()};}catch(e){result.color_error=String(e);}
await page.locator('.vue-flow__node[data-id="audit-a"]').click();await page.keyboard.down('Control');await page.locator('.vue-flow__node[data-id="audit-b"]').click();await page.keyboard.up('Control');
result.selected=await state();
const align=page.locator('.editor-toolbar.second').getByRole('button',{name:'左',exact:true});
if(!await align.isDisabled()){await align.click();result.alignment=await state();}else result.alignment='disabled with Control multi-select';
await page.screenshot({path:out+'/screenshots/final-color-alignment.png'});
// Isolate the software-system routing defect as a full-sized image.
await page.locator('.template-item').filter({hasText:'软件系统架构图'}).click();await page.locator('.el-message-box__btns button').filter({hasText:'确定'}).click();await page.getByRole('button',{name:'专注模式',exact:true}).click();await page.getByRole('button',{name:'适应画布',exact:true}).click();await page.waitForTimeout(200);await page.screenshot({path:out+'/screenshots/software-route-piercing.png'});
result.softwareGraph=await state();
// Capture escaped bounds of rendered SVG text, using the actual download DOM.
await page.goto('file:///'+out.replaceAll('\\','/')+'/diagrams/adversarial.svg');
result.svgBounds=await page.locator('svg').evaluate(svg=>({width:svg.viewBox.baseVal.width,height:svg.viewBox.baseVal.height,text:[...svg.querySelectorAll('text')].map(t=>({text:t.textContent,bbox:(()=>{const b=t.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height};})()}))}));
fs.writeFileSync(out+'/ui-final-results.json',JSON.stringify(result,null,2));await b.close();
