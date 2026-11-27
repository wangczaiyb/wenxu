import {createRequire} from 'node:module';import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),out=path.join(root,'docs/model-settings');
const {chromium}=createRequire(import.meta.url)('../../frontend/node_modules/playwright-core');
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
const context=await browser.newContext({viewport:{width:1440,height:900}}),request=context.request,user='llm_ui_'+Date.now();
async function api(method,url,data){const response=await request.fetch('http://127.0.0.1:5190/api/v1'+url,{method,data});if(!response.ok())throw Error(await response.text());return (await response.json()).data;}
await api('POST','/auth/register',{username:user,email:user+'@example.test',password:'isolated-ui-password'});await api('POST','/auth/login',{username:user,password:'isolated-ui-password'});
await api('PUT','/settings/llm',{provider:'openai_compatible',enabled:false,base_url:'',model:'',api_key:'',clear_api_key:true});
const page=await context.newPage();page.setDefaultTimeout(12000);const results={tests:[],errors:[],provider:'local mock only; no paid requests'};page.on('pageerror',error=>results.errors.push(String(error)));
const fakeKey='ui-test-only-not-a-real-key';
function assert(value,message){if(!value)throw Error(message);}
function write(){fs.writeFileSync(out+'/browser-results.json',JSON.stringify(results,null,2));}
async function check(name,fn){try{results.tests.push({name,passed:true,evidence:await fn()});console.log('PASS',name);}catch(error){results.tests.push({name,passed:false,error:String(error)});console.log('FAIL',name,String(error));await page.screenshot({path:out+'/failure-'+results.tests.length+'.png'}).catch(()=>{});}write();}
await page.goto('http://127.0.0.1:5190/settings',{waitUntil:'networkidle'});
await check('load-edit-test-without-saving',async()=>{
  await page.locator('.model-form .el-switch').click();await page.getByRole('textbox',{name:'接口基础地址',exact:true}).fill('http://127.0.0.1:8024/v1');await page.getByRole('textbox',{name:'模型名称',exact:true}).fill('test-model');await page.getByRole('textbox',{name:'API Key',exact:true}).fill(fakeKey);
  assert(await page.getByRole('textbox',{name:'API Key',exact:true}).getAttribute('type')==='password','key must be masked');
  await page.getByRole('button',{name:'测试连接',exact:true}).click();await page.getByText(/连接成功，模型已返回有效文本/).waitFor();
  const config=await api('GET','/settings/llm');assert(!config.configured,'test persisted config');return {notPersisted:true};
});
await check('save-immediate-status-and-key-redaction',async()=>{
  await page.getByRole('button',{name:'保存配置',exact:true}).click();await page.getByText('模型配置已保存并立即生效',{exact:true}).waitFor();
  const config=await api('GET','/settings/llm');assert(config.configured&&config.has_api_key,'save not active');assert(!JSON.stringify(config).includes(fakeKey),'configuration leaked key');
  assert(await page.getByRole('textbox',{name:'API Key',exact:true}).inputValue()==='','input should clear after saving');await page.locator('.llm-badge').filter({hasText:'AI 模型已配置'}).waitFor();
  const storage=await page.evaluate(()=>({local:{...localStorage},session:{...sessionStorage}}));assert(!JSON.stringify(storage).includes(fakeKey),'key stored in browser');
  await page.screenshot({path:out+'/settings-1440.png',fullPage:true});return {configured:true,keyReturned:false};
});
await check('reload-retains-settings-and-empty-key-preserves-secret',async()=>{
  await page.reload({waitUntil:'networkidle'});assert(await page.getByRole('textbox',{name:'模型名称',exact:true}).inputValue()==='test-model','model missing on reload');
  await page.getByRole('textbox',{name:'模型名称',exact:true}).fill('test-model-2');await page.getByRole('button',{name:'保存配置',exact:true}).click();await page.getByText('模型配置已保存并立即生效',{exact:true}).waitFor();
  assert((await api('GET','/settings/llm')).has_api_key,'blank key erased saved secret');return {restored:true};
});
await check('provider-failure-and-unsaved-navigation',async()=>{
  await page.getByRole('textbox',{name:'模型名称',exact:true}).fill('bad-model');await page.getByRole('button',{name:'测试连接',exact:true}).click();await page.getByText(/连接测试失败：密钥无效或已过期/).first().waitFor();
  assert((await api('GET','/settings/llm')).model==='test-model-2','failed test overwrote model');await page.locator('a[href="/figures"]').click();await page.getByRole('button',{name:'继续编辑',exact:true}).click();assert(page.url().endsWith('/settings'),'dirty config lost');
  await page.getByRole('button',{name:'重新读取',exact:true}).click();await page.getByRole('button',{name:'放弃修改',exact:true}).click();await page.getByRole('textbox',{name:'模型名称',exact:true}).waitFor();return {failedTestNonDestructive:true};
});
await check('figure-analysis-uses-saved-local-provider',async()=>{
  await page.locator('a[href="/figures"]').click();const useAi=page.getByRole('checkbox',{name:'使用 AI 分析论文（需服务端配置）',exact:true});await useAi.waitFor({state:'attached'});await page.waitForFunction(()=>{const label=[...document.querySelectorAll('label')].find(e=>e.textContent.includes('使用 AI 分析论文'));return label?.querySelector('input')&&!label.querySelector('input').disabled;});assert(await useAi.isEnabled(),'figure model status stale');await page.getByText('使用 AI 分析论文（需服务端配置）',{exact:true}).click();
  await page.locator('textarea').first().fill('Input samples\nModel inference\nOutput predictions');await page.getByRole('button',{name:'分析内容并生成配图',exact:true}).click();await page.locator('.figure-canvas img').waitFor();await page.getByRole('tab',{name:'质量自检与来源',exact:true}).click();assert((await page.locator('.detail-tabs').textContent()).includes('文本模型'),'did not use model');
  await page.locator('a[href="/settings"]').click();await page.getByRole('button',{name:'放弃修改',exact:true}).click();return {integration:'mock provider → adapter → figure planner'};
});
await check('disable-and-explicitly-clear-saved-key',async()=>{
  await page.locator('.model-form .el-switch').click();await page.getByText('清除已保存密钥（需先停用 AI）',{exact:true}).click();await page.getByRole('button',{name:'保存配置',exact:true}).click();await page.getByText('模型配置已保存并立即生效',{exact:true}).waitFor();
  const config=await api('GET','/settings/llm');assert(!config.configured&&!config.has_api_key,'clear did not persist');return {disabled:true,keyCleared:true};
});
results.passed=results.tests.every(test=>test.passed)&&!results.errors.length;write();await browser.close();if(!results.passed)process.exitCode=1;


