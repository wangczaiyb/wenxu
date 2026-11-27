"""Geometry and visibility regression tests for audited export defects."""
import re

import pytest

from app.engines.visual import diagram_pdf as renderer


def graph():
    return [
        {'id':'child','position':{'x':20,'y':30},'data':{'nodeType':'process','label':'Visible child','width':168,'height':56}},
        {'id':'group','position':{'x':0,'y':0},'data':{'nodeType':'group','label':'Group','width':300,'height':190}},
        {'id':'db','position':{'x':400,'y':200},'data':{'nodeType':'database','label':'Database','subtitle':'IMPORTANT SUBTITLE','width':150,'height':74}},
    ]


def test_containers_are_unfilled_backgrounds_independent_of_storage_order(monkeypatch):
    calls=[]
    real=renderer.pdfcanvas.Canvas
    def canvas(*args,**kwargs):
        c=real(*args,**kwargs)
        original=c.roundRect
        def rounded(*a,**kw):
            calls.append((a,kw));return original(*a,**kw)
        c.roundRect=rounded
        return c
    monkeypatch.setattr(renderer.pdfcanvas,'Canvas',canvas)
    pdf=renderer.render_diagram_pdf('engineering',graph(),[])
    assert pdf.startswith(b'%PDF')
    # First node drawn is the group, with no opaque fill. Child remains foreground.
    assert calls[0][0][2:4] == (300*.75,190*.75)
    assert calls[0][1]['fill']==0
    assert calls[1][0][2:4] == (168*.75,56*.75)


@pytest.mark.parametrize('source,target,sh,th,block',[
    ((0,0,100,60),(0,300,100,60),'bottom','top',(0,120,100,60)),
    ((0,300,100,60),(0,0,100,60),'top','bottom',(0,120,100,60)),
    ((0,0,100,60),(400,0,100,60),'right','left',(180,0,100,60)),
    ((400,0,100,60),(0,0,100,60),'left','right',(180,0,100,60)),
])
def test_routes_avoid_other_nodes_in_all_four_directions(source,target,sh,th,block):
    points,kind,_,_=renderer._route(source,target,'orthogonal',sh,th,[source,target,block])
    assert kind=='orth'
    assert points[0]==renderer._anchor(source,sh)
    assert points[-1]==renderer._anchor(target,th)
    assert not any(renderer._segment_hits(a,b,block) for a,b in zip(points,points[1:]))


def test_export_bounds_include_long_label_in_both_directions():
    nodes=graph()
    edge={'id':'e','source':'child','target':'db','sourceHandle':'top','targetHandle':'top',
          'label':'LONG LABEL '*50,'data':{'edgeStyle':'orthogonal'}}
    pdf=renderer.render_diagram_pdf('minimal',nodes,[edge])
    box=re.search(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)',pdf)
    assert box
    width=float(box[1])
    assert width>2000*.75  # label is measured, not arbitrarily cropped to node bounds


def test_shared_text_lines_and_subtitle_are_preserved():
    renderer._ensure_font()
    theme=renderer.THEMES['engineering']
    lines=renderer._node_text_layout('database',150,74,graph()[2]['data'],theme)
    assert 'IMPORTANT SUBTITLE' == ''.join(x['text'] for x in lines if x['subtitle'])
    assert all(0<x['y']<74 for x in lines)
    supplied=[dict(text='Shared exact line',x=75,y=40,size=12,bold=False,subtitle=False,anchor='middle')]
    assert renderer._node_text_layout('database',150,74,{'_textLines':supplied},theme)==supplied


def test_minimal_zero_corner_radius_is_preserved(monkeypatch):
    calls=[];real=renderer.pdfcanvas.Canvas
    def canvas(*a,**k):
        c=real(*a,**k);original=c.roundRect
        def draw(*args,**kw):calls.append(args[4]);return original(*args,**kw)
        c.roundRect=draw;return c
    monkeypatch.setattr(renderer.pdfcanvas,'Canvas',canvas)
    renderer.render_diagram_pdf('minimal',[graph()[0]],[])
    assert calls == [0]


def test_pdf_color_preserves_transparency_and_latin_cjk_fonts():
    renderer._ensure_font()
    color=renderer._color('#ff000080')
    assert color.red == 1 and color.green == 0
    assert color.alpha == pytest.approx(128/255)
    assert renderer._color('none').alpha == 0
    runs=renderer._text_runs('API接口',False)
    assert runs[0][1]=='API' and runs[1][1]=='接口'
    assert renderer._text_width('API接口',12)==pytest.approx(sum(renderer.pdfmetrics.stringWidth(text,font,12) for font,text in runs))
