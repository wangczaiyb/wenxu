import { downloadBlob } from "@/api/http";
import { nodeDefaults, nodeTokens, type DiagramTheme } from "./diagramTheme";
import { nodeShapeSvg, nodeTextLayout, textWidth, escapeXml } from "./diagramGeometry";
import { computeRoute, routePath, type EdgeStyle } from "./diagramRouting";

export interface GraphNodeLike {
  id: string;
  position: { x: number; y: number };
  data: any;
}

export interface GraphEdgeLike {
  id: string;
  source: string;
  target: string;
  type?: string;
  label?: string;
  sourceHandle?: string;
  targetHandle?: string;
  style?: Record<string, any>;
  data?: Record<string, any>;
}

interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
  node: GraphNodeLike;
}

const PAD = 36;

function sizeOf(node: GraphNodeLike) {
  const defaults = nodeDefaults(node.data?.nodeType || "process");
  return {
    w: Number(node.data?.width) || defaults.width,
    h: Number(node.data?.height) || defaults.height,
  };
}

function boxesOf(nodes: GraphNodeLike[]): Map<string, Box> {
  const map = new Map<string, Box>();
  for (const n of nodes) {
    const { w, h } = sizeOf(n);
    map.set(n.id, { x: n.position.x, y: n.position.y, w, h, node: n });
  }
  return map;
}

function edgeStyleOf(edge: GraphEdgeLike): EdgeStyle {
  const stored = edge.data?.edgeStyle as EdgeStyle | undefined;
  if (stored) return stored;
  if (edge.type === "straight") return "straight";
  if (edge.type === "bezier" || edge.type === "default") return "bezier";
  return "orthogonal";
}

function routeFor(source: Box, target: Box, edge: GraphEdgeLike, boxes: Map<string, Box>) {
  return computeRoute(source, target, edgeStyleOf(edge), edge.sourceHandle || "bottom", edge.targetHandle || "top",
    [...boxes.values()].filter(b => b.node.data?.nodeType !== "group"));
}

function markerSvg(id: string, color: string) {
  return `<marker id="${id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="${escapeXml(color)}"/></marker>`;
}

export function prepareDiagramForExport(nodes: GraphNodeLike[], edges: GraphEdgeLike[], theme: DiagramTheme): { nodes: GraphNodeLike[]; edges: GraphEdgeLike[] } {
  const boxes=boxesOf(nodes);
  return {
    nodes:nodes.map(n=>{const b=boxes.get(n.id)!;return {...n,data:{...n.data,_textLines:nodeTextLayout(n.data?.nodeType||'process',b.w,b.h,n.data||{},theme)}};}),
    edges:edges.map(e=>{const s=boxes.get(e.source),t=boxes.get(e.target);return {...e,data:{...e.data,...(s&&t?{_route:routeFor(s,t,e,boxes)}:{})}};})
  };
}

export interface ExportOptions {
  theme: DiagramTheme;
  title?: string;
  background?: boolean;
}

export function buildDiagramSvg(nodes: GraphNodeLike[], edges: GraphEdgeLike[], options: ExportOptions) {
  if (!nodes.length) return null;
  const theme=options.theme, prepared=prepareDiagramForExport(nodes,edges,theme);
  const boxes=boxesOf(prepared.nodes);
  let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity;
  const include=(x:number,y:number,w=0,h=0)=>{minX=Math.min(minX,x);minY=Math.min(minY,y);maxX=Math.max(maxX,x+w);maxY=Math.max(maxY,y+h);};
  for(const b of boxes.values()){
    include(b.x-4,b.y-4,b.w+8,b.h+8);
    for(const line of b.node.data._textLines){
      const width=textWidth(line.text,line.size,b.node.data.fontFamily||theme.fontFamily,line.bold);
      include(b.x+line.x-(line.anchor==='middle'?width/2:0),b.y+line.y-line.size,width,line.size*1.35);
    }
  }
  for(const e of prepared.edges){
    const route=e.data?._route;if(!route)continue;
    for(const p of route.points)include(p.x-12,p.y-12,24,24);
    if(e.label){const p=route.label,w=textWidth(e.label,11,theme.fontFamily);include(p.x-(p.anchor==='middle'?w/2:p.anchor==='end'?w:0)-2,p.y-12,w+4,16);}
  }
  const offsetX=PAD-minX,offsetY=PAD-minY;
  const width=Math.max(320,Math.ceil(maxX-minX+PAD*2)),height=Math.max(200,Math.ceil(maxY-minY+PAD*2));
  const colors=[...new Set(prepared.edges.map(e=>e.data?.color||e.style?.stroke||theme.edge))];
  const parts=[`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" font-family="${escapeXml(theme.fontFamily)}">`,
    `<defs>${colors.map((color,i)=>markerSvg('arrow-'+i,String(color))).join('')}</defs>`];
  if(options.background!==false)parts.push(`<rect width="${width}" height="${height}" fill="${escapeXml(theme.background)}"/>`);
  parts.push(`<g transform="translate(${offsetX},${offsetY})">`);
  function drawNode(b:Box){
    const data=b.node.data||{},type=data.nodeType||'process',tk=nodeTokens(theme,type);
    parts.push(`<g transform="translate(${b.x},${b.y})">${nodeShapeSvg(type,b.w,b.h,data,theme)}`);
    for(const line of data._textLines){parts.push(`<text x="${line.x}" y="${line.y}" font-family="${escapeXml(data.fontFamily||theme.fontFamily)}" font-size="${line.size}" font-weight="${line.bold?700:400}" fill="${escapeXml(data.textColor||tk.text)}" opacity="${line.subtitle ? 0.78 : 1}" text-anchor="${line.anchor}">${escapeXml(line.text)}</text>`);}
    parts.push('</g>');
  }
  // Containers are backgrounds, regardless of the order in stored graph JSON.
  for(const b of boxes.values())if(b.node.data?.nodeType==='group')drawNode(b);
  for(const e of prepared.edges){
    const route=e.data?._route;if(!route)continue;
    const stroke=e.data?.color||e.style?.stroke||theme.edge,sw=Number(e.data?.width)||Number(e.style?.strokeWidth)||1.4;
    const dash=e.data?.dashed||e.style?.strokeDasharray?' stroke-dasharray="6 4"':'';
    const arrow=e.data?.arrow||'end',marker='arrow-'+colors.indexOf(stroke);
    const start=arrow==='both'?` marker-start="url(#${marker})"`:'',end=arrow==='none'?'':` marker-end="url(#${marker})"`;
    parts.push(`<path d="${routePath(route.points,route.kind)}" fill="none" stroke="${escapeXml(stroke)}" stroke-width="${sw}"${dash}${start}${end} stroke-linejoin="round"/>`);
    if(e.label){const p=route.label;parts.push(`<text x="${p.x}" y="${p.y}" font-size="11" fill="${escapeXml(theme.edgeLabel)}" text-anchor="${p.anchor}">${escapeXml(e.label)}</text>`);}
  }
  for(const b of boxes.values())if(b.node.data?.nodeType!=='group')drawNode(b);
  parts.push('</g></svg>');
  return {svg:parts.join('\n'),width,height};
}

function safeName(name: string) {
  return (name || "diagram").replace(/[\\/:*?"<>|]/g, "_");
}

export async function exportSvg(name: string, nodes: GraphNodeLike[], edges: GraphEdgeLike[], options: ExportOptions) {
  const built = buildDiagramSvg(nodes, edges, options);
  if (!built) return false;
  downloadBlob(new Blob([built.svg], { type: "image/svg+xml" }), `${safeName(name)}.svg`);
  return true;
}

export async function exportPng(name: string, nodes: GraphNodeLike[], edges: GraphEdgeLike[], options: ExportOptions, scale = 2) {
  const built = buildDiagramSvg(nodes, edges, options);
  if (!built) return false;
  const blob = new Blob([built.svg], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  try {
    const img = new Image();
    await new Promise<void>((resolve, reject) => {
      img.onload = () => resolve();
      img.onerror = () => reject(new Error("SVG 渲染失败"));
      img.src = url;
    });
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(built.width * scale);
    canvas.height = Math.round(built.height * scale);
    const ctx = canvas.getContext("2d");
    if (!ctx) return false;
    ctx.fillStyle = options.theme.background;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    await new Promise<void>((resolve) =>
      canvas.toBlob((b) => {
        if (b) downloadBlob(b, `${safeName(name)}.png`);
        resolve();
      }, "image/png"),
    );
    return true;
  } finally {
    URL.revokeObjectURL(url);
  }
}
