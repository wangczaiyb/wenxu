"""Server-side vector PDF export for structured flowcharts (ReportLab + SimHei).

The browser sends the same graph JSON used by the editor and by the SVG/PNG
exporters; this module re-draws the shapes with real vector primitives and
embeds a CJK font so Chinese labels stay selectable and searchable.
"""
from __future__ import annotations

import io
import math
import heapq
import re
import os
from pathlib import Path

from reportlab.lib.colors import Color, HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdfcanvas

FONT_NAME = "DLCJK"
FONT_BOLD = "DLCJK-Bold"
FONT_PATH = next((p for p in [
    Path(os.environ["DOCULAB_CJK_FONT_PATH"]) if os.environ.get("DOCULAB_CJK_FONT_PATH") else Path("C:/Windows/Fonts/simhei.ttf"),
    Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
] if p.is_file()), Path("C:/Windows/Fonts/simhei.ttf"))
EN_FONT = "DLEnglish"
EN_BOLD = "DLEnglish-Bold"
EN_FONT_PATH = next((p for p in [Path('C:/Windows/Fonts/arial.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')] if p.exists()), None)
EN_BOLD_PATH = next((p for p in [Path('C:/Windows/Fonts/arialbd.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')] if p.exists()), None)
PAD = 36
SCALE = 0.75  # px -> pt

THEMES: dict[str, dict] = {
    "academic": {
        "background": "#FFFFFF",
        "edge": "#5B6B7C",
        "edge_label": "#4B5A68",
        "font_size": 12,
        "stroke_width": 1.2,
        "corner": 6,
        "nodes": {
            "start": ("#EEF3F8", "#2F4A6D", "#1F2D3D"),
            "end": ("#EEF3F8", "#2F4A6D", "#1F2D3D"),
            "process": ("#F8FAFC", "#4C6478", "#1F2D3D"),
            "decision": ("#FBF7EF", "#9A7B4F", "#3A2E1F"),
            "input": ("#F5F9F7", "#4F7A5E", "#1F2D3D"),
            "output": ("#F5F7FB", "#4F637A", "#1F2D3D"),
            "database": ("#F4F8FA", "#3F6B7A", "#1F2D3D"),
            "model": ("#F7F5FB", "#5E548A", "#1F2D3D"),
            "service": ("#F8FAFC", "#46617A", "#1F2D3D"),
            "group": ("#FFFFFF", "#9AA8B6", "#5B6B7C"),
            "note": ("#FBF9F3", "#B7A98A", "#4A4234"),
            "default": ("#F8FAFC", "#4C6478", "#1F2D3D"),
        },
        "accent": {"service": "#2F4A6D"},
    },
    "engineering": {
        "background": "#FBFCFE",
        "edge": "#4A5A6A",
        "edge_label": "#42505E",
        "font_size": 12,
        "stroke_width": 1.4,
        "corner": 4,
        "nodes": {
            "start": ("#E8F0FE", "#1A73E8", "#17324D"),
            "end": ("#E6F4EA", "#188038", "#17324D"),
            "process": ("#FFFFFF", "#5F6B7A", "#1F2A37"),
            "decision": ("#FFF7E6", "#C77700", "#4A3200"),
            "input": ("#EAF7F6", "#0F766E", "#123B38"),
            "output": ("#EEF2FF", "#4355B9", "#1D2450"),
            "database": ("#E8F4FD", "#0B6E99", "#0D2B3A"),
            "model": ("#F3EEFC", "#6D28D9", "#2C1A4A"),
            "service": ("#FFFFFF", "#245BDB", "#172B4D"),
            "group": ("#F4F7FB", "#98A6B5", "#5B6B7C"),
            "note": ("#FFFDF5", "#B9A66B", "#4A4234"),
            "default": ("#FFFFFF", "#5F6B7A", "#1F2A37"),
        },
        "accent": {"service": "#245BDB"},
    },
    "minimal": {
        "background": "#FFFFFF",
        "edge": "#333333",
        "edge_label": "#555555",
        "font_size": 12,
        "stroke_width": 1.1,
        "corner": 0,
        "nodes": {
            "start": ("#FFFFFF", "#111111", "#111111"),
            "end": ("#111111", "#111111", "#FFFFFF"),
            "process": ("#FFFFFF", "#333333", "#111111"),
            "decision": ("#FFFFFF", "#111111", "#111111"),
            "input": ("#FFFFFF", "#555555", "#111111"),
            "output": ("#FFFFFF", "#555555", "#111111"),
            "database": ("#FAFAFA", "#333333", "#111111"),
            "model": ("#FFFFFF", "#111111", "#111111"),
            "service": ("#FFFFFF", "#333333", "#111111"),
            "group": ("#FFFFFF", "#AAAAAA", "#555555"),
            "note": ("#FFFFFF", "#999999", "#333333"),
            "default": ("#FFFFFF", "#333333", "#111111"),
        },
        "accent": {"service": "#111111"},
    },
}

_registered = False


def _ensure_font() -> None:
    global _registered
    if _registered:
        return
    if FONT_PATH.exists():
        pdfmetrics.registerFont(TTFont(FONT_NAME, str(FONT_PATH)))
        pdfmetrics.registerFont(TTFont(FONT_BOLD, str(FONT_PATH)))
    else:  # pragma: no cover - environment fallback
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont

        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    if EN_FONT_PATH:
        pdfmetrics.registerFont(TTFont(EN_FONT, str(EN_FONT_PATH)))
        pdfmetrics.registerFont(TTFont(EN_BOLD, str(EN_BOLD_PATH or EN_FONT_PATH)))
    _registered = True


def _font(bold: bool) -> str:
    return FONT_BOLD if bold and FONT_PATH.exists() else (FONT_NAME if FONT_PATH.exists() else "STSong-Light")


def _text_runs(text: str, bold: bool):
    """Latin font plus CJK fallback, matching the browser's Arial/SimHei stack."""
    latin = (EN_BOLD if bold else EN_FONT) if EN_FONT_PATH else ('Helvetica-Bold' if bold else 'Helvetica')
    runs = []
    for ch in text:
        font = latin if ord(ch) < 0x2e80 else _font(bold)
        if runs and runs[-1][0] == font:
            runs[-1] = (font, runs[-1][1] + ch)
        else:
            runs.append((font, ch))
    return runs


def _text_width(text: str, size: float, bold=False) -> float:
    return sum(pdfmetrics.stringWidth(run, font, size) for font, run in _text_runs(str(text), bold))


def _draw_text(c, text: str, x: float, y: float, size: float, bold=False, anchor='start'):
    width = _text_width(text, size, bold)
    if anchor == 'middle': x -= width / 2
    elif anchor == 'end': x -= width
    for font, run in _text_runs(text, bold):
        c.setFont(font, size)
        c.drawString(x, y, run)
        x += pdfmetrics.stringWidth(run, font, size)


def _color(value: str, fallback: str = "#000000") -> Color:
    from matplotlib.colors import to_rgba
    try:
        r, g, b, alpha = to_rgba(value or fallback)
        return Color(r, g, b, alpha=alpha)
    except (ValueError, TypeError):
        r, g, b, alpha = to_rgba(fallback)
        return Color(r, g, b, alpha=alpha)


def _node_size(node: dict) -> tuple[float, float]:
    data = node.get("data") or {}
    node_type = data.get("nodeType") or "process"
    defaults = {
        "start": (140, 46), "end": (140, 46), "process": (168, 56), "decision": (156, 92),
        "input": (168, 56), "output": (168, 56), "database": (150, 74), "model": (156, 64),
        "service": (168, 64), "group": (300, 190), "note": (190, 96),
    }
    w, h = defaults.get(node_type, (168, 56))
    return float(data.get("width") or w), float(data.get("height") or h)


def _anchor(box, side: str):
    x, y, w, h = box
    if side == "top":
        return (x + w / 2, y)
    if side == "bottom":
        return (x + w / 2, y + h)
    if side == "right":
        return (x + w, y + h / 2)
    return (x, y + h / 2)


def _direct_route(source, target, style: str, sh: str, th: str):
    s = _anchor(source, sh)
    t = _anchor(target, th)
    same = sh == th and sh in ("right", "left", "top", "bottom")
    if same:
        if sh in ("right", "left"):
            corridor = (
                max(source[0] + source[2], target[0] + target[2]) + 28
                if sh == "right"
                else min(source[0], target[0]) - 28
            )
            points = [s, (corridor, s[1]), (corridor, t[1]), t]
            mid = (corridor + (6 if sh == "right" else -6), (s[1] + t[1]) / 2)
            align = "start" if sh == "right" else "end"
            return points, "orth", mid, align
        corridor = (
            max(source[1] + source[3], target[1] + target[3]) + 28
            if sh == "bottom"
            else min(source[1], target[1]) - 28
        )
        points = [s, (s[0], corridor), (t[0], corridor), t]
        return points, "orth", ((s[0] + t[0]) / 2, corridor - 6), "middle"
    if style == "straight":
        return [s, t], "line", ((s[0] + t[0]) / 2, (s[1] + t[1]) / 2 - 6), "middle"
    if style in ("orthogonal", "orth", "smoothstep", "step"):
        horizontal = abs(t[0] - s[0]) >= abs(t[1] - s[1])
        if horizontal:
            mx = (s[0] + t[0]) / 2
            return [s, (mx, s[1]), (mx, t[1]), t], "orth", (mx, (s[1] + t[1]) / 2 - 6), "middle"
        my = (s[1] + t[1]) / 2
        return [s, (s[0], my), (t[0], my), t], "orth", ((s[0] + t[0]) / 2 + 8, my), "start"
    horizontal = abs(t[0] - s[0]) >= abs(t[1] - s[1])
    if horizontal:
        dx = max(40, abs(t[0] - s[0]) * 0.5)
        return [s, (s[0] + dx, s[1]), (t[0] - dx, t[1]), t], "bezier", ((s[0] + t[0]) / 2, (s[1] + t[1]) / 2 - 6), "middle"
    dy = max(30, abs(t[1] - s[1]) * 0.5)
    return [s, (s[0], s[1] + dy), (t[0], t[1] - dy), t], "bezier", ((s[0] + t[0]) / 2 + 8, (s[1] + t[1]) / 2), "start"


def _segment_hits(a, b, box):
    x, y, w, h = box
    eps = .001
    if a[0] == b[0]:
        return x + eps < a[0] < x + w - eps and max(a[1], b[1]) > y + eps and min(a[1], b[1]) < y + h - eps
    if a[1] == b[1]:
        return y + eps < a[1] < y + h - eps and max(a[0], b[0]) > x + eps and min(a[0], b[0]) < x + w - eps
    lo, hi = 0., 1.
    for start, delta, low, high in ((a[0], b[0]-a[0], x+eps, x+w-eps), (a[1], b[1]-a[1], y+eps, y+h-eps)):
        if abs(delta) < eps:
            if start <= low or start >= high: return False
        else:
            t1, t2 = (low-start)/delta, (high-start)/delta
            lo, hi = max(lo,min(t1,t2)), min(hi,max(t1,t2))
    return lo < hi and hi > 0 and lo < 1


def _simplify(points):
    out = []
    for p in points:
        if out and p == out[-1]: continue
        if len(out)>1 and ((out[-2][0] == out[-1][0] == p[0]) or (out[-2][1] == out[-1][1] == p[1])): out.pop()
        out.append(p)
    return out


def _route(source, target, style, sh, th, obstacles=()):
    direct = _direct_route(source,target,style,sh,th)
    other = [b for b in obstacles if b != source and b != target]
    if style not in ('orthogonal','orth','smoothstep','step'):
        samples = direct[0]
        if direct[1] == 'bezier':
            a,b,c,d = samples
            samples = [tuple((1-u)**3*a[k]+3*(1-u)**2*u*b[k]+3*(1-u)*u*u*c[k]+u**3*d[k] for k in (0,1)) for u in [i/24 for i in range(25)]]
        if not any(_segment_hits(a,b,box) for a,b in zip(samples,samples[1:]) for box in other): return direct
    s,t = _anchor(source,sh),_anchor(target,th)
    def outward(p,side): return (p[0]+(20 if side=='right' else -20 if side=='left' else 0),p[1]+(20 if side=='bottom' else -20 if side=='top' else 0))
    ss,tt = outward(s,sh),outward(t,th)
    rects = [(x-8,y-8,w+16,h+16) for x,y,w,h in [source,target,*other]]
    candidates = [[ss,(ss[0],tt[1]),tt],[ss,(tt[0],ss[1]),tt],[ss,((ss[0]+tt[0])/2,ss[1]),((ss[0]+tt[0])/2,tt[1]),tt]]
    core = next((ps for ps in candidates if not any(_segment_hits(a,b,box) for a,b in zip(ps,ps[1:]) for box in rects)),None)
    if core is None:
        xs = sorted({ss[0],tt[0],*(v for x,y,w,h in rects for v in (x,x+w))})
        ys = sorted({ss[1],tt[1],*(v for x,y,w,h in rects for v in (y,y+h))})
        nx = len(xs); start = ys.index(ss[1])*nx+xs.index(ss[0]); goal = ys.index(tt[1])*nx+xs.index(tt[0])
        def point(i): return xs[i%nx],ys[i//nx]
        def estimate(p): return abs(p[0]-tt[0])+abs(p[1]-tt[1])
        heap=[(estimate(ss),start)];dist={start:0};prev={};seen=set()
        while heap:
            _,current=heapq.heappop(heap)
            if current in seen:continue
            if current==goal:
                core=[tt];i=goal
                while i!=start:i=prev[i];core.append(point(i))
                core.reverse();break
            seen.add(current);x,y=point(current);ix,iy=current%nx,current//nx
            neighbors=([current-1] if ix else [])+([current+1] if ix<nx-1 else [])+([current-nx] if iy else [])+([current+nx] if iy<len(ys)-1 else [])
            for i in neighbors:
                if i in seen:continue
                q=point(i)
                if any(_segment_hits((x,y),q,b) for b in rects):continue
                cost=dist[current]+abs(x-q[0])+abs(y-q[1])
                if cost<dist.get(i,math.inf):dist[i]=cost;prev[i]=current;heapq.heappush(heap,(cost+estimate(q),i))
    if core is None:return direct
    points=_simplify([s,*core,t]);segments=list(zip(points,points[1:]))
    a,b=max(segments,key=lambda ab:abs(ab[0][0]-ab[1][0])+abs(ab[0][1]-ab[1][1]))
    label,align=((a[0]+7,(a[1]+b[1])/2),'start') if a[0]==b[0] else (((a[0]+b[0])/2,a[1]-7),'middle')
    return points,'orth',label,align


def _node_text_layout(node_type,w,h,data,theme):
    supplied = data.get('_textLines')
    if supplied and isinstance(supplied,list) and len(supplied)<=1000:
        try:
            lines=[dict(text=str(v['text']),x=float(v['x']),y=float(v['y']),size=float(v['size']),bold=bool(v.get('bold')),subtitle=bool(v.get('subtitle')),anchor=v.get('anchor','middle')) for v in supplied]
            if all(all(math.isfinite(v[k]) for k in ('x','y','size')) and 0<v['size']<=100 for v in lines):return lines
        except (KeyError,ValueError,TypeError):pass
    bold=bool(data.get('bold')) or node_type in ('start','end','group')
    if node_type=='group':return [dict(text=str(data.get('label') or ''),x=14,y=25 if data.get('publicationPanel') else 20,size=16 if data.get('publicationPanel') else 12,bold=True,subtitle=False,anchor='start')]
    top=24 if node_type=='service' else 22 if node_type=='database' else 6
    bottom=16 if node_type=='database' else 6
    width=w*(.56 if node_type=='decision' else .76 if node_type=='model' else .90)-8
    size=float(data.get('fontSize') or theme['font_size'])
    for _ in range(24):
        main=_wrap(str(data.get('label') or '未命名'),_font(bold),size,width)
        sub=_wrap(str(data['subtitle']),_font(False),size*.82,width) if data.get('subtitle') else []
        total=len(main)*size*1.32+(2+len(sub)*size*.82*1.32 if sub else 0)
        if total<=h-top-bottom or size<=4:break
        size=max(4,size*.9)
    y=top+max(0,(h-top-bottom-total)/2)+size;lines=[]
    for text in main:lines.append(dict(text=text,x=w/2,y=y,size=size,bold=bold,subtitle=False,anchor='middle'));y+=size*1.32
    if sub:y+=2-size*.18
    for text in sub:lines.append(dict(text=text,x=w/2,y=y,size=size*.82,bold=False,subtitle=True,anchor='middle'));y+=size*.82*1.32
    return lines


def _wrap(text: str, font: str, size: float, max_width: float) -> list[str]:
    lines: list[str] = []
    for raw in str(text or "").split("\n"):
        current = ""
        for token in re.findall(r"\s+|[A-Za-z0-9]+(?:[-_'][A-Za-z0-9]+)*|[^\s]", raw):
            if not token.strip():
                if current: current += " "
                continue
            if current and _text_width(current + token, size, font == FONT_BOLD) > max_width:
                lines.append(current.rstrip())
                current = ""
            if _text_width(token, size, font == FONT_BOLD) > max_width:
                for ch in token:
                    if current and _text_width(current + ch, size, font == FONT_BOLD) > max_width:
                        lines.append(current)
                        current = ""
                    current += ch
            else:
                current += token
        lines.append(current.rstrip())
    return lines or [""]


def render_diagram_pdf(theme_id: str, nodes: list[dict], edges: list[dict], *, page_size_mm: tuple[float, float] | None = None) -> bytes:
    _ensure_font()
    theme = THEMES.get(theme_id, THEMES["academic"])
    boxes: dict[str, tuple[float, float, float, float]] = {}
    node_map: dict[str, dict] = {}
    for node in nodes:
        data = node.get("data") or {}
        node_type = data.get("nodeType") or "process"
        w, h = _node_size(node)
        pos = node.get("position") or {}
        boxes[node["id"]] = (float(pos.get("x") or 0), float(pos.get("y") or 0), w, h)
        node_map[node["id"]] = {**node, "nodeType": node_type}

    if not boxes:
        raise ValueError("流程图没有节点")
    routes = {}
    text_layouts = {}
    bounds = []
    def include(x,y,w=0,h=0): bounds.append((x,y,x+w,y+h))
    for node_id,box in boxes.items():
        x,y,w,h=box;node=node_map[node_id];data=node.get('data') or {}
        include(x-4,y-4,w+8,h+8)
        lines=_node_text_layout(node['nodeType'],w,h,data,theme);text_layouts[node_id]=lines
        for line in lines:
            tw=_text_width(line['text'],line['size'],line['bold'])
            include(x+line['x']-(tw/2 if line['anchor']=='middle' else 0),y+line['y']-line['size'],tw,line['size']*1.35)
    obstacles=[b for key,b in boxes.items() if node_map[key]['nodeType']!='group']
    for edge in edges:
        source,target=boxes.get(edge.get('source')),boxes.get(edge.get('target'))
        if not source or not target:continue
        data=edge.get('data') or {};stored=data.get('_route')
        route=None
        if isinstance(stored,dict):
            try:
                points=[(float(p['x']),float(p['y'])) for p in stored['points']]
                kind={'orthogonal':'orth','straight':'line','bezier':'bezier'}[stored['kind']]
                lp=stored['label'];label=(float(lp['x']),float(lp['y']))
                if 2<=len(points)<=2000 and all(math.isfinite(v) for p in points+[label] for v in p):route=(points,kind,label,lp.get('anchor','middle'))
            except (TypeError,ValueError,KeyError):pass
        if route is None:
            style=data.get('edgeStyle') or edge.get('type') or 'orthogonal'
            if style=='dl':style='orthogonal'
            route=_route(source,target,style,edge.get('sourceHandle') or 'bottom',edge.get('targetHandle') or 'top',obstacles)
        routes[edge['id']]=route
        points,kind,label,align=route
        # Cubic control hull safely bounds the entire curve.
        for x,y in points:include(x-12,y-12,24,24)
        if edge.get('label'):
            tw=_text_width(str(edge['label']),11)
            include(label[0]-(tw/2 if align=='middle' else tw if align=='end' else 0)-2,label[1]-12,tw+4,16)
    min_x,min_y=min(b[0] for b in bounds),min(b[1] for b in bounds)
    max_x,max_y=max(b[2] for b in bounds),max(b[3] for b in bounds)
    width_px=max(320,math.ceil(max_x-min_x+PAD*2));height_px=max(200,math.ceil(max_y-min_y+PAD*2))
    page_w,page_h=width_px*SCALE,height_px*SCALE
    target_w,target_h = (tuple(v / 25.4 * 72 for v in page_size_mm) if page_size_mm else (page_w,page_h))
    buffer=io.BytesIO();c=pdfcanvas.Canvas(buffer,pagesize=(target_w,target_h));c.setTitle('文序 diagram')
    c.setFillColor(_color(theme['background']));c.rect(0,0,target_w,target_h,stroke=0,fill=1)
    if page_size_mm:
        factor = min(target_w/page_w,target_h/page_h)
        c.translate((target_w-page_w*factor)/2,(target_h-page_h*factor)/2)
        c.scale(factor,factor)
    ox,oy=PAD-min_x,PAD-min_y

    def X(x: float) -> float:
        return (x + ox) * SCALE

    def Y(y: float) -> float:
        return page_h - (y + oy) * SCALE

    def draw_edge(edge: dict) -> None:
        s = boxes.get(edge.get("source"))
        t = boxes.get(edge.get("target"))
        if not s or not t:
            return
        data = edge.get("data") or {}
        route=routes.get(edge.get('id'))
        if not route:return
        points,kind,label_pos,align=route
        stroke = _color(data.get("color") or (edge.get("style") or {}).get("stroke") or theme["edge"])
        c.setStrokeColor(stroke)
        c.setFillColor(stroke)
        c.setLineWidth((float(data.get("width") or (edge.get("style") or {}).get("strokeWidth") or 1.4)) * SCALE)
        if data.get("dashed"):
            c.setDash([6 * SCALE, 4 * SCALE], 0)
        else:
            c.setDash([], 0)
        c.setLineJoin(1)
        if kind == "bezier":
            s0, c1, c2, t0 = points
            c.bezier(X(s0[0]), Y(s0[1]), X(c1[0]), Y(c1[1]), X(c2[0]), Y(c2[1]), X(t0[0]), Y(t0[1]))
            samples = points
        else:
            path = c.beginPath()
            path.moveTo(X(points[0][0]), Y(points[0][1]))
            for p in points[1:]:
                path.lineTo(X(p[0]), Y(p[1]))
            c.drawPath(path, stroke=1, fill=0)
            samples = points
        arrow = data.get("arrow") or "end"

        def arrow_head(p_from, p_to) -> None:
            ang = math.atan2(Y(p_to[1]) - Y(p_from[1]), X(p_to[0]) - X(p_from[0]))
            length = 7
            spread = 0.42
            p1 = (X(p_to[0]) - length * math.cos(ang - spread), Y(p_to[1]) - length * math.sin(ang - spread))
            p2 = (X(p_to[0]) - length * math.cos(ang + spread), Y(p_to[1]) - length * math.sin(ang + spread))
            tri = c.beginPath()
            tri.moveTo(X(p_to[0]), Y(p_to[1]))
            tri.lineTo(p1[0], p1[1])
            tri.lineTo(p2[0], p2[1])
            tri.close()
            c.drawPath(tri, stroke=0, fill=1)

        if arrow != "none":
            arrow_head(samples[-2], samples[-1])
        if arrow == "both":
            arrow_head(samples[1], samples[0])

        label = edge.get("label")
        if label:
            c.setFillColor(_color(theme["edge_label"]))
            c.setFont(_font(False), 11 * SCALE)
            tx, ty = X(label_pos[0]), Y(label_pos[1])
            text = str(label)
            _draw_text(c,text,tx,ty,11*SCALE,anchor=align)

    def draw_node(node: dict) -> None:
        node_id = node.get("id")
        box = boxes.get(node_id)
        if not box:
            return
        x, y, w, h = box
        data = node.get("data") or {}
        node_type = node.get("nodeType") or "process"
        fill_hex, stroke_hex, text_hex = theme["nodes"].get(node_type, theme["nodes"]["default"])
        fill = _color(data.get("fill") or fill_hex)
        stroke = _color(data.get("stroke") or stroke_hex)
        text_color = _color(data.get("textColor") or text_hex)
        stroke_w = float(data.get("strokeWidth") or theme["stroke_width"]) * SCALE
        c.setStrokeColor(stroke)
        c.setFillColor(fill)
        c.setLineWidth(stroke_w)
        c.setDash([], 0)
        r = theme.get("corner", 4) * SCALE
        x1, y1 = X(x), Y(y)
        ww, hh = w * SCALE, h * SCALE

        if node_type in ("start", "end"):
            c.roundRect(x1, y1 - hh, ww, hh, hh / 2, stroke=1, fill=1)
        elif node_type == "decision":
            path = c.beginPath()
            path.moveTo(X(x + w / 2), Y(y))
            path.lineTo(X(x + w), Y(y + h / 2))
            path.lineTo(X(x + w / 2), Y(y + h))
            path.lineTo(X(x), Y(y + h / 2))
            path.close()
            c.drawPath(path, stroke=1, fill=1)
        elif node_type in ("input", "output"):
            path = c.beginPath()
            path.moveTo(X(x + 16), Y(y))
            path.lineTo(X(x + w), Y(y))
            path.lineTo(X(x + w - 16), Y(y + h))
            path.lineTo(X(x), Y(y + h))
            path.close()
            c.drawPath(path, stroke=1, fill=1)
        elif node_type == "database":
            body=c.beginPath();body.moveTo(X(x),Y(y+12));body.lineTo(X(x),Y(y+h-12))
            body.curveTo(X(x),Y(y+h-4),X(x+w/2),Y(y+h),X(x+w/2),Y(y+h))
            body.curveTo(X(x+w/2),Y(y+h),X(x+w),Y(y+h-4),X(x+w),Y(y+h-12))
            body.lineTo(X(x+w),Y(y+12));body.close();c.drawPath(body,stroke=1,fill=1)
            c.ellipse(X(x),Y(y+22.5),X(x+w),Y(y+1.5),stroke=1,fill=1)
        elif node_type == "model":
            path = c.beginPath()
            path.moveTo(X(x + 18), Y(y))
            path.lineTo(X(x + w - 18), Y(y))
            path.lineTo(X(x + w), Y(y + h / 2))
            path.lineTo(X(x + w - 18), Y(y + h))
            path.lineTo(X(x + 18), Y(y + h))
            path.lineTo(X(x), Y(y + h / 2))
            path.close()
            c.drawPath(path, stroke=1, fill=1)
        elif node_type == "service":
            c.roundRect(x1, y1 - hh, ww, hh, r, stroke=1, fill=1)
            accent = _color((theme.get("accent") or {}).get("service") or stroke_hex)
            c.setStrokeColor(accent)
            c.setLineWidth(3 * SCALE)
            c.line(x1, Y(y + 20), x1 + ww, Y(y + 20))
            c.setFillColor(accent)
            c.circle(x1 + ww - 14 * SCALE, Y(y + 10.5), 3 * SCALE, stroke=0, fill=1)
        elif node_type == "group":
            publication_panel = bool(data.get('publicationPanel'))
            if not publication_panel:
                c.setDash([7 * SCALE, 5 * SCALE], 0)
            c.roundRect(x1, y1 - hh, ww, hh, 9 * SCALE, stroke=1, fill=int(publication_panel))
            c.setDash([], 0)
            if publication_panel:
                c.setLineWidth(.6 * SCALE)
                c.line(x1,Y(y+38),x1+ww,Y(y+38))
        elif node_type == "note":
            cut = 16 * SCALE
            path = c.beginPath()
            path.moveTo(x1, y1)
            path.lineTo(x1 + ww - cut, y1)
            path.lineTo(x1 + ww, y1 - cut)
            path.lineTo(x1 + ww, y1 - hh)
            path.lineTo(x1, y1 - hh)
            path.close()
            c.drawPath(path, stroke=1, fill=1)
            c.line(x1 + ww - cut, y1, x1 + ww - cut, y1 - cut)
            c.line(x1 + ww - cut, y1 - cut, x1 + ww, y1 - cut)
        else:
            c.roundRect(x1, y1 - hh, ww, hh, r, stroke=1, fill=1)

        for line in text_layouts[node_id]:
            c.setFont(_font(line['bold']),line['size']*SCALE)
            c.setFillColor(text_color)
            if line['subtitle']:
                c.saveState();c.setFillAlpha(.78)
            _draw_text(c,line['text'],X(x+line['x']),Y(y+line['y']),line['size']*SCALE,line['bold'],line['anchor'])
            if line['subtitle']:c.restoreState()

    for node in nodes:
        if node_map[node['id']]['nodeType']=='group':draw_node(node_map[node['id']])
    for edge in edges:draw_edge(edge)
    for node in nodes:
        if node_map[node['id']]['nodeType']!='group':draw_node(node_map[node['id']])

    c.showPage()
    c.save()
    return buffer.getvalue()
