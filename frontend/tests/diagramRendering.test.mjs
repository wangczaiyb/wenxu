import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const require=createRequire(import.meta.url);
const esbuild=require('esbuild');
const built=await esbuild.build({
  stdin:{contents:`export * from './src/utils/diagramExport'; export * from './src/utils/diagramRouting'; export * from './src/utils/diagramTheme'; export * from './src/utils/diagramGeometry';`,resolveDir:root,loader:'ts'},
  bundle:true,platform:'node',format:'cjs',write:false,
  plugins:[{name:'download-stub',setup(build){build.onResolve({filter:/^@\/api\/http$/},()=>({path:'download',namespace:'test'}));build.onLoad({filter:/.*/,namespace:'test'},()=>({contents:'export function downloadBlob() {}'}));}}],
});
const module={exports:{}};new Function('module','exports','require',built.outputFiles[0].text)(module,module.exports,require);
const {buildDiagramSvg,themeById,computeRoute,segmentIntersectsBox,nodeShapeSvg,nodeTextLayout}=module.exports;
const theme=themeById('engineering');
const nodes=[
  {id:'child',position:{x:20,y:30},data:{nodeType:'process',label:'Visible child',width:168,height:56}},
  {id:'group',position:{x:0,y:0},data:{nodeType:'group',label:'Container',width:300,height:190}},
  {id:'db',position:{x:400,y:260},data:{nodeType:'database',label:'Database',subtitle:'IMPORTANT SUBTITLE',width:150,height:74}},
];

test('SVG keeps database geometry local and preserves subtitles',()=>{
  const built=buildDiagramSvg(nodes,[],{theme});
  assert.ok(built.svg.includes('translate(400,260)'));
  assert.ok(built.svg.includes('M0,12 L0,62'));
  assert.ok(built.svg.includes('IMPORTANT SUBTITLE'));
  assert.ok(built.svg.indexOf('Container')<built.svg.indexOf('Visible child'));
});

test('edge color is used by its marker and full label expands exported bounds',()=>{
  const edge={id:'e',source:'child',target:'db',sourceHandle:'top',targetHandle:'top',label:'LONG LABEL '.repeat(60),data:{edgeStyle:'orthogonal',color:'#CC0000'}};
  const built=buildDiagramSvg(nodes,[edge],{theme});
  assert.ok(built.width>2000);
  assert.match(built.svg,/<marker[^>]+>.*fill="#CC0000"/);
  assert.ok(!built.svg.includes('vue-flow__controls'));
});

for(const [source,target,sh,th,block] of [
 [{x:0,y:0,w:100,h:60},{x:0,y:300,w:100,h:60},'bottom','top',{x:0,y:120,w:100,h:60}],
 [{x:0,y:300,w:100,h:60},{x:0,y:0,w:100,h:60},'top','bottom',{x:0,y:120,w:100,h:60}],
 [{x:0,y:0,w:100,h:60},{x:400,y:0,w:100,h:60},'right','left',{x:180,y:0,w:100,h:60}],
 [{x:400,y:0,w:100,h:60},{x:0,y:0,w:100,h:60},'left','right',{x:180,y:0,w:100,h:60}],
])test(`orthogonal route ${sh} → ${th} avoids whole-graph obstacle`,()=>{
  const route=computeRoute(source,target,'orthogonal',sh,th,[source,target,block]);
  assert.equal(route.kind,'orthogonal');
  assert.ok(!route.points.slice(1).some((p,i)=>segmentIntersectsBox(route.points[i],p,block)));
});

test('Minimal zero radius stays zero, text layout stays inside database',()=>{
  assert.match(nodeShapeSvg('process',168,56,{},themeById('minimal')),/rx="0"/);
  const lines=nodeTextLayout('database',150,74,nodes[2].data,theme);
  assert.equal(lines.filter(x=>x.subtitle).map(x=>x.text).join(''),'IMPORTANT SUBTITLE');
  assert.ok(lines.every(x=>x.y>0&&x.y<74));
});
