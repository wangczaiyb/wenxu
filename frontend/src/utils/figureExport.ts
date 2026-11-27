import { buildDiagramSvg } from "./diagramExport";
import { themeById } from "./diagramTheme";
import type { FigurePlan } from "@/types/figure";

/** The preview and PNG share exactly the same standalone, fixed-ratio SVG. */
export function buildFigureSvg(plan: FigurePlan, widthMm: number, aspect: number) {
  const built = buildDiagramSvg(plan.graph_data.nodes, plan.graph_data.edges, { theme: themeById("academic") });
  if (!built) throw new Error("没有可导出的图形");
  const width = 1400, height = width / aspect;
  const scale = Math.min(width / built.width, height / built.height);
  const inner = built.svg.slice(built.svg.indexOf(">") + 1, built.svg.lastIndexOf("</svg>"));
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${widthMm}mm" height="${widthMm/aspect}mm" viewBox="0 0 ${width} ${height}" font-family='Arial, SimHei, "Microsoft YaHei", sans-serif'>
    <rect width="${width}" height="${height}" fill="#FFFFFF"/>
    <g transform="translate(${(width-built.width*scale)/2},${(height-built.height*scale)/2}) scale(${scale})">${inner}</g></svg>`;
}

function crc32(bytes: Uint8Array) {
  let crc = 0xffffffff;
  for (const byte of bytes) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ (0xedb88320 & -(crc & 1));
  }
  return (crc ^ 0xffffffff) >>> 0;
}

/** Browser canvas defaults to 96 DPI; replace pHYs with the requested density. */
export function pngWithDpi(bytes: Uint8Array, dpi: number): Uint8Array {
  if (bytes.length < 33 || new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength).getUint32(0) !== 0x89504e47) throw new Error("无效 PNG");
  const chunk = new Uint8Array(21), view = new DataView(chunk.buffer);
  view.setUint32(0, 9); chunk.set([112, 72, 89, 115], 4);
  view.setUint32(8, Math.round(dpi / .0254)); view.setUint32(12, Math.round(dpi / .0254)); chunk[16] = 1;
  view.setUint32(17, crc32(chunk.slice(4, 17)));
  const chunks: Uint8Array[] = [bytes.slice(0, 8)];
  for (let offset = 8; offset + 12 <= bytes.length;) {
    const size = new DataView(bytes.buffer, bytes.byteOffset + offset, 4).getUint32(0);
    if (offset + size + 12 > bytes.length) throw new Error("PNG 数据不完整");
    const type = String.fromCharCode(...bytes.slice(offset + 4, offset + 8));
    if (type !== "pHYs") chunks.push(bytes.slice(offset, offset + size + 12));
    if (type === "IHDR") chunks.push(chunk);
    offset += size + 12;
  }
  const output = new Uint8Array(chunks.reduce((n, part) => n + part.length, 0));
  let offset = 0; for (const part of chunks) { output.set(part, offset); offset += part.length; }
  return output;
}

export async function figurePng(svg: string, widthMm: number, aspect: number, dpi: number) {
  const width = Math.round(widthMm / 25.4 * dpi), height = Math.round(width / aspect);
  if (width * height > 40_000_000) throw new Error("导出像素超过4000万，请降低宽度或 DPI");
  const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml;charset=utf-8" }));
  try {
    const image = new Image();
    await new Promise<void>((resolve, reject) => { image.onload=()=>resolve(); image.onerror=()=>reject(new Error("SVG 渲染失败")); image.src=url; });
    const canvas=document.createElement("canvas"); canvas.width=width; canvas.height=height;
    const context=canvas.getContext("2d"); if(!context)throw new Error("当前浏览器无法创建画布");
    context.drawImage(image,0,0,width,height);
    const blob=await new Promise<Blob>((resolve,reject)=>canvas.toBlob(value=>value?resolve(value):reject(new Error("PNG 编码失败")),"image/png"));
    const bytes=pngWithDpi(new Uint8Array(await blob.arrayBuffer()),dpi);
    return new Blob([bytes.buffer as ArrayBuffer],{type:"image/png"});
  } finally { URL.revokeObjectURL(url); }
}
