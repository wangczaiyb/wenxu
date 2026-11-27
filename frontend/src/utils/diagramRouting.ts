export interface RouteBox {
  x: number;
  y: number;
  w: number;
  h: number;
}

export type EdgeStyle = "straight" | "orthogonal" | "bezier";

export function anchorPoint(box: RouteBox, side: string) {
  switch (side) {
    case "top":
      return { x: box.x + box.w / 2, y: box.y };
    case "bottom":
      return { x: box.x + box.w / 2, y: box.y + box.h };
    case "right":
      return { x: box.x + box.w, y: box.y + box.h / 2 };
    default:
      return { x: box.x, y: box.y + box.h / 2 };
  }
}

export interface RouteResult {
  points: { x: number; y: number }[];
  kind: EdgeStyle;
  corridor: "right" | "left" | "top" | "bottom" | null;
  label: { x: number; y: number; anchor: "start" | "middle" | "end" };
}

function directRoute(
  source: RouteBox,
  target: RouteBox,
  style: EdgeStyle,
  sourceHandle: string,
  targetHandle: string,
): RouteResult {
  const sh = sourceHandle || "bottom";
  const th = targetHandle || "top";
  const s = anchorPoint(source, sh);
  const t = anchorPoint(target, th);
  const same = sh === th && ["right", "left", "top", "bottom"].includes(sh);

  if (same) {
    if (sh === "right" || sh === "left") {
      const corridor =
        sh === "right"
          ? Math.max(source.x + source.w, target.x + target.w) + 28
          : Math.min(source.x, target.x) - 28;
      const points = [s, { x: corridor, y: s.y }, { x: corridor, y: t.y }, t];
      const midY = (s.y + t.y) / 2;
      return {
        points,
        kind: "orthogonal",
        corridor: sh as "right" | "left",
        label:
          sh === "right"
            ? { x: corridor + 6, y: midY, anchor: "start" }
            : { x: corridor - 6, y: midY, anchor: "end" },
      };
    }
    const corridor =
      sh === "bottom"
        ? Math.max(source.y + source.h, target.y + target.h) + 28
        : Math.min(source.y, target.y) - 28;
    const points = [s, { x: s.x, y: corridor }, { x: t.x, y: corridor }, t];
    const midX = (s.x + t.x) / 2;
    return {
      points,
      kind: "orthogonal",
      corridor: sh as "top" | "bottom",
      label: { x: midX, y: corridor - 6, anchor: "middle" },
    };
  }

  if (style === "straight") {
    return {
      points: [s, t],
      kind: "straight",
      corridor: null,
      label: { x: (s.x + t.x) / 2, y: (s.y + t.y) / 2 - 6, anchor: "middle" },
    };
  }

  if (style === "orthogonal") {
    const horizontal = Math.abs(t.x - s.x) >= Math.abs(t.y - s.y);
    if (horizontal) {
      const mx = (s.x + t.x) / 2;
      const points = [s, { x: mx, y: s.y }, { x: mx, y: t.y }, t];
      return { points, kind: "orthogonal", corridor: null, label: { x: mx, y: (s.y + t.y) / 2 - 6, anchor: "middle" } };
    }
    const my = (s.y + t.y) / 2;
    const points = [s, { x: s.x, y: my }, { x: t.x, y: my }, t];
    return { points, kind: "orthogonal", corridor: null, label: { x: (s.x + t.x) / 2 + 8, y: my, anchor: "start" } };
  }

  const horizontal = Math.abs(t.x - s.x) >= Math.abs(t.y - s.y);
  if (horizontal) {
    const dx = Math.max(40, Math.abs(t.x - s.x) * 0.5);
    const points = [s, { x: s.x + dx, y: s.y }, { x: t.x - dx, y: t.y }, t];
    return { points, kind: "bezier", corridor: null, label: { x: (s.x + t.x) / 2, y: (s.y + t.y) / 2 - 6, anchor: "middle" } };
  }
  const dy = Math.max(30, Math.abs(t.y - s.y) * 0.5);
  const points = [s, { x: s.x, y: s.y + dy }, { x: t.x, y: t.y - dy }, t];
  return { points, kind: "bezier", corridor: null, label: { x: (s.x + t.x) / 2 + 8, y: (s.y + t.y) / 2, anchor: "start" } };
}

type Point = { x: number; y: number };

/** True only for the rectangle interior; touching the boundary is safe. */
export function segmentIntersectsBox(a: Point, b: Point, box: RouteBox): boolean {
  const eps = 0.001;
  if (a.x === b.x) return a.x > box.x + eps && a.x < box.x + box.w - eps &&
    Math.max(a.y, b.y) > box.y + eps && Math.min(a.y, b.y) < box.y + box.h - eps;
  if (a.y === b.y) return a.y > box.y + eps && a.y < box.y + box.h - eps &&
    Math.max(a.x, b.x) > box.x + eps && Math.min(a.x, b.x) < box.x + box.w - eps;
  // Slab intersection for diagonal line and sampled curve segments.
  let lo = 0, hi = 1;
  for (const [start, delta, min, max] of [
    [a.x, b.x - a.x, box.x + eps, box.x + box.w - eps],
    [a.y, b.y - a.y, box.y + eps, box.y + box.h - eps],
  ]) {
    if (Math.abs(delta) < eps) { if (start <= min || start >= max) return false; }
    else { const t1 = (min - start) / delta, t2 = (max - start) / delta; lo = Math.max(lo, Math.min(t1, t2)); hi = Math.min(hi, Math.max(t1, t2)); }
  }
  return lo < hi && hi > 0 && lo < 1;
}

function simplified(points: Point[]): Point[] {
  const out: Point[] = [];
  for (const p of points) {
    if (out.length && p.x === out[out.length - 1].x && p.y === out[out.length - 1].y) continue;
    if (out.length > 1) {
      const a = out[out.length - 2], b = out[out.length - 1];
      if ((a.x === b.x && b.x === p.x) || (a.y === b.y && b.y === p.y)) out.pop();
    }
    out.push(p);
  }
  return out;
}

function outward(p: Point, side: string, distance = 20): Point {
  return { x: p.x + (side === 'right' ? distance : side === 'left' ? -distance : 0),
    y: p.y + (side === 'bottom' ? distance : side === 'top' ? -distance : 0) };
}

function routeLabel(points: Point[]): RouteResult['label'] {
  let best = 0, length = -1;
  for (let i = 1; i < points.length; i++) {
    const len = Math.abs(points[i].x - points[i - 1].x) + Math.abs(points[i].y - points[i - 1].y);
    if (len > length) { length = len; best = i; }
  }
  const a = points[Math.max(0, best - 1)], b = points[best];
  return a.x === b.x ? { x: a.x + 7, y: (a.y + b.y) / 2, anchor: 'start' }
    : { x: (a.x + b.x) / 2, y: a.y - 7, anchor: 'middle' };
}

/** Rectilinear visibility-grid A*: whole-graph obstacles, deterministic tie order. */
function obstacleRoute(start: Point, goal: Point, boxes: RouteBox[]): Point[] | null {
  const xs = [...new Set([start.x, goal.x, ...boxes.flatMap(b => [b.x, b.x + b.w])])].sort((a,b) => a-b);
  const ys = [...new Set([start.y, goal.y, ...boxes.flatMap(b => [b.y, b.y + b.h])])].sort((a,b) => a-b);
  const nx = xs.length, from = ys.indexOf(start.y) * nx + xs.indexOf(start.x), to = ys.indexOf(goal.y) * nx + xs.indexOf(goal.x);
  const dist = new Map<number,number>([[from,0]]), previous = new Map<number,number>();
  const heap: { id: number; cost: number }[] = [];
  function push(v: {id:number;cost:number}) { heap.push(v); let i=heap.length-1; while(i>0){const p=(i-1)>>1;if(heap[p].cost<=v.cost)break;heap[i]=heap[p];i=p;}heap[i]=v; }
  function pop() {const first=heap[0],last=heap.pop()!;if(heap.length){let i=0;while(i*2+1<heap.length){let j=i*2+1;if(j+1<heap.length&&heap[j+1].cost<heap[j].cost)j++;if(heap[j].cost>=last.cost)break;heap[i]=heap[j];i=j;}heap[i]=last;}return first;}
  const point=(id:number):Point=>({x:xs[id%nx],y:ys[Math.floor(id/nx)]});
  const estimate=(p:Point)=>Math.abs(p.x-goal.x)+Math.abs(p.y-goal.y);
  push({id:from,cost:estimate(start)});const visited=new Set<number>();
  while(heap.length){
    const current=pop().id;if(visited.has(current))continue;
    if(current===to){const points=[goal];let id=to;while(id!==from){id=previous.get(id)!;points.push(point(id));}return simplified(points.reverse());}
    visited.add(current);const p=point(current),ix=current%nx,iy=Math.floor(current/nx);
    const next=[...(ix>0?[current-1]:[]),...(ix<nx-1?[current+1]:[]),...(iy>0?[current-nx]:[]),...(iy<ys.length-1?[current+nx]:[])];
    for(const id of next){if(visited.has(id))continue;const q=point(id);if(boxes.some(b=>segmentIntersectsBox(p,q,b)))continue;
      const cost=dist.get(current)!+Math.abs(p.x-q.x)+Math.abs(p.y-q.y);
      if(cost<(dist.get(id)??Infinity)){dist.set(id,cost);previous.set(id,current);push({id,cost:cost+estimate(q)});}
    }
  }
  return null;
}

export function computeRoute(source: RouteBox, target: RouteBox, style: EdgeStyle, sourceHandle: string,
  targetHandle: string, obstacles: RouteBox[] = []): RouteResult {
  const sh=sourceHandle||'bottom',th=targetHandle||'top';
  const base=directRoute(source,target,style,sh,th);
  const sameBox=(a:RouteBox,b:RouteBox)=>a.x===b.x&&a.y===b.y&&a.w===b.w&&a.h===b.h;
  const other=obstacles.filter(b=>!sameBox(b,source)&&!sameBox(b,target));
  if(style!=='orthogonal'){
    const samples=base.kind==='bezier'?bezierSamples(base.points):base.points;
    if(!samples.slice(1).some((p,i)=>other.some(b=>segmentIntersectsBox(samples[i],p,b))))return base;
  }
  const s=anchorPoint(source,sh),t=anchorPoint(target,th),ss=outward(s,sh),tt=outward(t,th);
  const rects=[source,target,...other].map(b=>({x:b.x-8,y:b.y-8,w:b.w+16,h:b.h+16}));
  const candidates=[
    [ss,{x:ss.x,y:tt.y},tt], [ss,{x:tt.x,y:ss.y},tt],
    [ss,{x:(ss.x+tt.x)/2,y:ss.y},{x:(ss.x+tt.x)/2,y:tt.y},tt],
  ];
  let core=candidates.find(ps=>!ps.slice(1).some((p,i)=>rects.some(b=>segmentIntersectsBox(ps[i],p,b))));
  if(!core)core=obstacleRoute(ss,tt,rects)??undefined;
  if(!core)return base; // overlapping nodes may leave no feasible port corridor
  const points=simplified([s,...core,t]);
  return {points,kind:'orthogonal',corridor:null,label:routeLabel(points)};
}

export function routePath(points: { x: number; y: number }[], kind: EdgeStyle) {
  if (kind === "bezier") {
    const [s, c1, c2, t] = points;
    return `M ${s.x} ${s.y} C ${c1.x} ${c1.y}, ${c2.x} ${c2.y}, ${t.x} ${t.y}`;
  }
  return points.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x} ${p.y}`).join(" ");
}

export function bezierSamples(points: { x: number; y: number }[], steps = 24) {
  const [s, c1, c2, t] = points;
  const out: { x: number; y: number }[] = [];
  for (let i = 0; i <= steps; i += 1) {
    const u = i / steps;
    const mu = 1 - u;
    out.push({
      x: mu * mu * mu * s.x + 3 * mu * mu * u * c1.x + 3 * mu * u * u * c2.x + u * u * u * t.x,
      y: mu * mu * mu * s.y + 3 * mu * mu * u * c1.y + 3 * mu * u * u * c2.y + u * u * u * t.y,
    });
  }
  return out;
}
