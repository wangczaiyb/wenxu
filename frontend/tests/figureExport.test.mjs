import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import path from 'node:path';

const require=createRequire(import.meta.url),root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const built=await require('esbuild').build({entryPoints:[path.join(root,'src/utils/figureExport.ts')],bundle:true,platform:'node',format:'cjs',write:false,
  plugins:[{name:'stub-download',setup(build){build.onResolve({filter:/^@\/api\/http$/},()=>({path:'download',namespace:'test'}));build.onLoad({filter:/.*/,namespace:'test'},()=>({contents:'export function downloadBlob(){}'}));}}]});
const module={exports:{}};new Function('module','exports','require',built.outputFiles[0].text)(module,module.exports,require);
const {buildFigureSvg,pngWithDpi}=module.exports;

test('fixed-size SVG remains vector and safely escapes paper labels',()=>{
  const plan={graph_data:{nodes:[{id:'a',position:{x:0,y:0},data:{nodeType:'model',label:'A <script>alert(1)</script>',width:230,height:100}}],edges:[]}};
  const svg=buildFigureSvg(plan,180,16/9);
  assert.match(svg,/width="180mm"/);assert.match(svg,/height="101.25mm"/);
  assert.ok(!svg.includes('<script>'));assert.ok(svg.includes('&lt;script&gt;'));assert.ok(!svg.includes('<image'));
});

test('PNG embeds requested density and replaces an existing pHYs chunk',()=>{
  const png=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=','base64');
  const changed=pngWithDpi(pngWithDpi(png,150),600);
  let count=0;for(let offset=8;offset<changed.length;){const view=new DataView(changed.buffer,changed.byteOffset+offset);const n=view.getUint32(0);const type=String.fromCharCode(...changed.slice(offset+4,offset+8));if(type==='pHYs'){count++;assert.equal(view.getUint32(8),23622);assert.equal(view.getUint32(12),23622);assert.equal(changed[offset+16],1);}offset+=n+12;}
  assert.equal(count,1);
});

test('academic English subtitles wrap on whole words instead of splitting component',async()=>{
  const source=await require('esbuild').build({stdin:{contents:"export {wrapText} from './src/utils/diagramGeometry'",resolveDir:root,loader:'ts'},bundle:true,platform:'node',format:'cjs',write:false});
  const output={exports:{}};new Function('module','exports','require',source.outputFiles[0].text)(output,output.exports,require);
  const lines=output.exports.wrapText('Author-approved component',166,14.76,'Arial');
  assert.deepEqual(lines,['Author-approved','component']);
});
