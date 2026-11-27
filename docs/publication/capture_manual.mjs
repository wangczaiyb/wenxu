import {createRequire} from 'node:module';
import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const images=path.join(root,'docs/manual/images'),examples=path.join(root,'docs/manual/examples');
fs.mkdirSync(images,{recursive:true});fs.mkdirSync(examples,{recursive:true});
const {chromium}=createRequire(import.meta.url)('../../frontend/node_modules/playwright-core');
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
const context=await browser.newContext({viewport:{width:1440,height:900},acceptDownloads:true});
const page=await context.newPage();page.setDefaultTimeout(18000);
const results={checks:[],errors:[],mode:'server',viewport:'1440x900'};
page.on('pageerror',error=>results.errors.push(String(error)));
async function api(method,url,data){const response=await context.request.fetch('http://127.0.0.1:5192/api/v1'+url,{method,data});if(!response.ok())throw Error(url+' '+response.status()+' '+await response.text());return (await response.json()).data;}
async function check(name,fn){try{const evidence=await fn();results.checks.push({name,passed:true,evidence});console.log('PASS',name);}catch(error){results.checks.push({name,passed:false,error:String(error)});console.log('FAIL',name,String(error));await page.screenshot({path:path.join(root,'docs/publication/runtime',name.replace(/[^a-z0-9]/ig,'-')+'.png')}).catch(()=>{});}fs.writeFileSync(path.join(root,'docs/publication/manual-results.json'),JSON.stringify(results,null,2));}
async function shot(name){await page.screenshot({path:path.join(images,name)});}
async function go(route){await page.goto('http://127.0.0.1:5192'+route,{waitUntil:'networkidle'});}
async function waitJob(job){for(let i=0;i<400;i++){const current=await api('GET','/jobs/'+job.id);if(['SUCCEEDED','FAILED','CANCELLED'].includes(current.status)){if(current.status!=='SUCCEEDED')throw Error(current.error_message);return current.result_data;}await new Promise(resolve=>setTimeout(resolve,200));}throw Error('worker timeout');}
async function upload(filename,buffer,projectId){const response=await context.request.post('http://127.0.0.1:5192/api/v1/files/upload',{multipart:{file:{name:filename,mimeType:'application/octet-stream',buffer},project_id:projectId}});if(!response.ok())throw Error(await response.text());return (await response.json()).data;}
async function exportFile(id,name){const response=await context.request.get('http://127.0.0.1:5192/api/v1/files/'+id+'/download');if(!response.ok())throw Error('download '+response.status());fs.writeFileSync(path.join(examples,name),await response.body());}
let project,source,document,multi,bar;
try{
await check('homepage-and-auth',async()=>{
 await go('/');await page.getByRole('heading',{name:/让文档有序/}).waitFor();await shot('01-home.png');
 await go('/register');await shot('02-register.png');
 const fields=page.locator('.auth-form input');await fields.nth(0).fill('manual.'+Date.now()+'@example.test');const password='ManualOnly!'+crypto.randomBytes(12).toString('hex');await fields.nth(1).fill(password);await fields.nth(2).fill(password);
 await page.getByRole('button',{name:'注册并开始使用',exact:true}).click();await page.waitForURL('**/dashboard');await shot('04-dashboard.png');return {registrationWithoutSmtp:true};
});
await check('create-example-data-and-real-chart-exports',async()=>{
 project=await api('POST','/projects',{name:'使用手册 · 实验与论文',project_type:'thesis',description:'仅用于文档截图的合成样例数据'});
 const csv='Time,Control,Treatment\n0,10,11\n1,12,16\n2,15,23\n3,18,29\n4,20,36\n5,23,44\n6,26,51\n7,29,59\n';fs.writeFileSync(path.join(examples,'growth.csv'),csv);
 source=await upload('growth.csv',Buffer.from(csv),project.id);
 document=await upload('thesis_messy.docx',fs.readFileSync(path.join(root,'samples/thesis_messy.docx')),project.id);
 await upload('experiment_data.xlsx',fs.readFileSync(path.join(root,'samples/experiment_data.xlsx')),project.id);
 const base={x_field:'Time',y_fields:['Control','Treatment'],theme_id:'nature',width_in:7.08,height_in:4.25,dpi:300,x_label:'Time (day)',y_label:'Response (a.u.)'};
 const panels=['bar','line','scatter','box'].map((chart_type,i)=>({chart_type,title:['Group comparison','Time course','Association','Distribution'][i],x_field:chart_type==='box'?null:'Time',y_fields:chart_type==='scatter'?['Treatment']:['Control','Treatment']}));
 const multiResult=await waitJob((await api('POST','/charts/generate',{source_file_id:source.id,spec:{...base,chart_type:'multi',chart_name:'02 · 多面板实验结果',title:'Illustrative experiment — synthetic data',width_in:7.08,height_in:5.4,panel_layout:'2x2',panels}})).job);
 const barResult=await waitJob((await api('POST','/charts/generate',{source_file_id:source.id,spec:{...base,chart_type:'bar',chart_name:'01 · 实验组对比',title:'Control and treatment — synthetic data',bar_labels:false}})).job);
 const charts=await api('GET','/charts');multi=charts.find(c=>c.id===multiResult.chart_id);bar=charts.find(c=>c.id===barResult.chart_id);
 for(const [item,prefix] of [[bar,'server-bar'],[multi,'server-multi']])for(const format of ['svg','png','pdf','tiff'])await exportFile(item[format+'_file_id'],prefix+'.'+format);
 return {charts:2,formats:4};
});
await check('projects',async()=>{await go('/projects');await page.getByText('使用手册 · 实验与论文',{exact:true}).waitFor();await shot('05-projects.png');});
await check('charts-and-multi-panel',async()=>{
 await go('/charts');await page.getByText('01 · 实验组对比',{exact:true}).click();await page.locator('.figure-stage img').waitFor();await shot('06-chart.png');
 await page.getByText('02 · 多面板实验结果',{exact:true}).click();await page.locator('.figure-stage img').waitFor();await shot('07-multi-panel.png');
 const sizeTab=page.getByRole('tab',{name:'尺寸导出',exact:true});if(await sizeTab.count()){await sizeTab.click();await shot('08-export-options.png');}
});
await check('document-structure-and-formatting',async()=>{
 await api('POST','/documents/'+document.id+'/analyze');await go('/documents');await page.locator('.dl-list-item').filter({hasText:'thesis_messy.docx'}).first().click();await page.getByRole('tab',{name:'结构识别',exact:true}).waitFor();await shot('09-document.png');
 await page.getByRole('button',{name:'配置格式规则',exact:true}).click();await page.getByRole('button',{name:'计算格式差异',exact:true}).click();await page.getByText(/差异|无需修改/).first().waitFor();await shot('10-document-rules.png');
});
await check('data-profile',async()=>{await go('/data-analysis');await page.locator('.dl-list-item').filter({hasText:'growth.csv'}).first().click();await page.locator('canvas').first().waitFor();await shot('11-data-analysis.png');});
await check('three-line-table',async()=>{await go('/tables');await page.locator('.dl-list-item').filter({hasText:'experiment_data.xlsx'}).first().click();await page.locator('.table-item').first().click();await shot('12-three-line-table.png');});
await check('figure-generation-and-node-editor',async()=>{
 await go('/figures');await page.getByRole('button',{name:'载入示例',exact:true}).click();await page.locator('.figure-canvas img').waitFor();await shot('13-figure-studio.png');
 await page.getByRole('tab',{name:'生成提示词',exact:true}).click();await shot('14-figure-prompt.png');
 await page.getByRole('button',{name:'进入节点编辑器 ↗',exact:true}).click();await page.waitForURL('**/diagrams?id=*');await page.locator('.vue-flow__node').first().waitFor();await shot('15-diagram.png');
});
await check('settings-and-templates',async()=>{await go('/settings');await page.getByRole('textbox',{name:'接口基础地址',exact:true}).waitFor();await shot('16-model-settings.png');await go('/templates');await page.locator('.dl-card').first().waitFor();await shot('17-templates.png');});
await check('logout-and-login-page',async()=>{await api('POST','/auth/logout');await go('/login');await shot('03-login.png');});
}finally{results.passed=results.checks.every(c=>c.passed)&&!results.errors.length;fs.writeFileSync(path.join(root,'docs/publication/manual-results.json'),JSON.stringify(results,null,2));await browser.close();}
if(!results.passed)process.exitCode=1;
