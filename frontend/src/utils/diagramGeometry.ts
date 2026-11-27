import { nodeTokens, type DiagramTheme } from './diagramTheme';

export function escapeXml(value: unknown): string {
  return String(value ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&apos;');
}

let measureContext: CanvasRenderingContext2D | null | undefined;
export function textWidth(text: string, size: number, family: string, bold = false): number {
  if (measureContext === undefined) measureContext = typeof document === 'undefined' ? null : document.createElement('canvas').getContext('2d');
  if (measureContext) { measureContext.font = `${bold ? 700 : 400} ${size}px ${family}`; return measureContext.measureText(text).width; }
  return [...text].reduce((width,ch)=>width+(/[\u2e80-\uffef]/.test(ch)?size:size*.56),0);
}

export function wrapText(text: string, maxWidth: number, size: number, family: string, bold = false): string[] {
  const lines: string[]=[];
  for(const raw of String(text??'').split('\n')){
    let current='';
    for(const token of raw.match(/\s+|[A-Za-z0-9]+(?:[-_'][A-Za-z0-9]+)*|[^\s]/gu)||[]){
      if(!token.trim()){if(current)current+=' ';continue;}
      if(current && textWidth(current+token,size,family,bold)>maxWidth){lines.push(current.trimEnd());current='';}
      if(textWidth(token,size,family,bold)>maxWidth){
        for(const ch of token){if(current&&textWidth(current+ch,size,family,bold)>maxWidth){lines.push(current);current='';}current+=ch;}
      }else current+=token;
    }
    lines.push(current.trimEnd());
  }
  return lines.length?lines:[''];
}

export interface TextLine { text: string; x: number; y: number; size: number; bold: boolean; subtitle: boolean; anchor: 'start'|'middle'; }

/** Shape-local line boxes shared by the editor and SVG/PNG export. */
export function nodeTextLayout(type: string, w: number, h: number, data: any, theme: DiagramTheme): TextLine[] {
  const family=data.fontFamily||theme.fontFamily;
  const requested=Number(data.fontSize)||theme.fontSize;
  const bold=!!data.bold||type==='start'||type==='end'||type==='group';
  if(type==='group')return [{text:String(data.label||''),x:14,y:data.publicationPanel?25:20,size:data.publicationPanel?16:12,bold:true,subtitle:false,anchor:'start'}];
  const top=type==='service'?24:type==='database'?22:6;
  const bottom=type==='database'?16:6;
  const width=w*(type==='decision'?.56:type==='model'?.76:.90)-8;
  let size=requested, main:string[]=[],sub:string[]=[];
  for(let i=0;i<24;i++){
    main=wrapText(data.label||'未命名',width,size,family,bold);
    sub=data.subtitle?wrapText(String(data.subtitle),width,size*.82,family):[];
    const total=main.length*size*1.32+(sub.length?2+sub.length*size*.82*1.32:0);
    if(total<=h-top-bottom||size<=4)break;
    size=Math.max(4,size*.9);
  }
  const total=main.length*size*1.32+(sub.length?2+sub.length*size*.82*1.32:0);
  let y=top+Math.max(0,(h-top-bottom-total)/2)+size;
  const out:TextLine[]=[];
  for(const text of main){out.push({text,x:w/2,y,size,bold,subtitle:false,anchor:'middle'});y+=size*1.32;}
  if(sub.length)y+=2-size*.18;
  for(const text of sub){out.push({text,x:w/2,y,size:size*.82,bold:false,subtitle:true,anchor:'middle'});y+=size*.82*1.32;}
  return out;
}

/** All nodes use local coordinates. Translation is the caller's responsibility. */
export function nodeShapeSvg(type:string,w:number,h:number,data:any,theme:DiagramTheme):string {
  const tk=nodeTokens(theme,type),fill=escapeXml(data.fill||tk.fill),stroke=escapeXml(data.stroke||tk.stroke);
  const sw=Number(data.strokeWidth)||theme.strokeWidth,r=theme.cornerRadius??4;
  const common=`fill="${fill}" stroke="${stroke}" stroke-width="${sw}"`;
  switch(type){
    case 'start':case 'end':return `<rect width="${w}" height="${h}" rx="${h/2}" ${common}/>`;
    case 'decision':return `<polygon points="${w/2},0 ${w},${h/2} ${w/2},${h} 0,${h/2}" ${common} stroke-linejoin="round"/>`;
    case 'input':case 'output':return `<polygon points="16,0 ${w},0 ${w-16},${h} 0,${h}" ${common}/>`;
    case 'database':return `<path d="M0,12 L0,${h-12} C0,${h-4} ${w/2},${h} ${w/2},${h} C${w/2},${h} ${w},${h-4} ${w},${h-12} L${w},12 Z" ${common}/><ellipse cx="${w/2}" cy="12" rx="${w/2}" ry="10.5" ${common}/>`;
    case 'model':return `<polygon points="18,0 ${w-18},0 ${w},${h/2} ${w-18},${h} 18,${h} 0,${h/2}" ${common}/>`;
    case 'service':return `<rect width="${w}" height="${h}" rx="${r}" ${common}/><path d="M0,20 L${w},20" stroke="${escapeXml(tk.accent||data.stroke||tk.stroke)}" stroke-width="3"/><circle cx="${w-14}" cy="10.5" r="3" fill="${escapeXml(tk.accent||data.stroke||tk.stroke)}"/>`;
    case 'group':return data.publicationPanel
      ? `<rect width="${w}" height="${h}" rx="9" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"/><path d="M0,38 H${w}" stroke="${stroke}" stroke-width="0.6"/>`
      : `<rect width="${w}" height="${h}" rx="9" fill="none" stroke="${stroke}" stroke-width="${sw}" stroke-dasharray="7 5"/>`;
    case 'note':return `<path d="M0,0 L${w-16},0 L${w},16 L${w},${h} L0,${h} Z" ${common}/><path d="M${w-16},0 L${w-16},16 L${w},16" fill="none" stroke="${stroke}" stroke-width="${sw}"/>`;
    default:return `<rect width="${w}" height="${h}" rx="${r}" ${common}/>`;
  }
}
