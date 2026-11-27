import {createRequire} from 'node:module';import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),out=root+'/docs/audit';const {chromium}=createRequire(import.meta.url)('../../frontend/node_modules/playwright-core');
const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});const ctx=await b.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1});
await ctx.addCookies(Object.entries(JSON.parse(fs.readFileSync(out+'/runtime/auth.json'))).map(([name,value])=>({name,value,url:'http://127.0.0.1:5179'})));const page=await ctx.newPage();const r={};
await page.goto('http://127.0.0.1:5179/charts',{waitUntil:'networkidle'});
await page.waitForTimeout(1200);
for(const kind of ['bar','line','scatter','box','heatmap','roc','multi']){
 await page.locator('.dl-list-item').filter({hasText:'AUDIT '+kind}).click();await page.waitForLoadState('networkidle');await page.waitForFunction(()=>{let i=document.querySelector('.figure-stage img');return i&&i.complete&&i.naturalWidth;});await page.waitForTimeout(700);
 await page.evaluate(()=>{window.scrollTo(0,0);document.querySelector('.content').scrollTop=0;});await page.screenshot({path:out+'/screenshots/chart-'+kind+'-top.png'});
 r[kind]={box:await page.locator('.right-col').boundingBox(),state:await page.evaluate(()=>{let v=document.querySelector('.chart-workbench').__vueParentComponent;while(!String(v.type.__file).includes('ChartWorkbenchView'))v=v.parent;let s=v.setupState;return{editingId:s.editingId,file:s.selectedFile,sheet:s.activeSheet,profileSheet:s.profile?.active_sheet,chartType:s.spec.chart_type,source_sheet:s.spec.source_sheet};})};
}
await page.goto('http://127.0.0.1:5179/diagrams',{waitUntil:'networkidle'});await page.locator('.dl-list-item').filter({hasText:'AUDIT interactions'}).click();await page.waitForTimeout(250);
const p=page.locator('.vue-flow__edge .dl-edge path').first();let pt=await p.evaluate(e=>{const p=e.getPointAtLength(e.getTotalLength()/2);const q=new DOMPoint(p.x,p.y).matrixTransform(e.getScreenCTM());return{x:q.x,y:q.y};});await page.mouse.click(pt.x,pt.y);
r.arrows=[];
for(const label of ['双向','无','单向']){const sel=page.locator('.right-col .el-form-item').filter({hasText:'箭头'}).locator('.el-select');await sel.click();await page.locator('.el-select-dropdown:visible .el-select-dropdown__item').filter({hasText:new RegExp('^'+label+'$')}).click();r.arrows.push({label,edges:await page.locator('.vue-flow__edge path').evaluateAll(a=>a.map(e=>({start:e.getAttribute('marker-start'),end:e.getAttribute('marker-end')})))});}
await page.evaluate(()=>{window.scrollTo(0,0);document.querySelector('.content').scrollTop=0;});await page.screenshot({path:out+'/screenshots/arrow-edit.png'});
r.favicon=(await ctx.request.get('http://127.0.0.1:5179/favicon.ico')).status();
fs.writeFileSync(out+'/final-screenshots.json',JSON.stringify(r,null,2));await b.close();
