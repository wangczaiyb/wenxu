import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const out=path.join(root,'docs/remediation');
const {chromium}=createRequire(import.meta.url)('../../frontend/node_modules/playwright-core');
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
try {
 const page=await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});
 await page.goto('http://127.0.0.1:5189/login',{waitUntil:'domcontentloaded'});
 const fixture=JSON.parse(fs.readFileSync(path.join(out,'diagram-scene.json'),'utf8'));
 const scene=await page.evaluate(async(fixture)=>{
  const {buildDiagramSvg,prepareDiagramForExport}=await import('/src/utils/diagramExport.ts');
  const {themeById}=await import('/src/utils/diagramTheme.ts');
  for(const n of fixture.nodes)delete n.data._textLines;
  for(const e of fixture.edges)delete e.data._route;
  await document.fonts.ready;
  const theme=themeById('engineering');
  return {built:buildDiagramSvg(fixture.nodes,fixture.edges,{theme}),prepared:prepareDiagramForExport(fixture.nodes,fixture.edges,theme),font:theme.fontFamily};
 },fixture);
 fs.writeFileSync(path.join(out,'diagram-latest-font.svg'),scene.built.svg);
 fs.writeFileSync(path.join(out,'diagram-latest-scene.json'),JSON.stringify(scene.prepared,null,2));
 await page.goto('about:blank');
 await page.setContent('<html><body style="margin:0">'+scene.built.svg+'</body></html>');
 await page.locator('svg').screenshot({path:path.join(out,'diagram-latest-font.png'),timeout:15000});
 console.log(JSON.stringify({width:scene.built.width,height:scene.built.height,font:scene.font},null,2));
} finally {await browser.close();}
