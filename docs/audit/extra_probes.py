import os, sys, json, io, itertools, time, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'docs/audit'
sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'backend'))
import httpx, numpy as np, pandas as pd
import matplotlib.pyplot as plt
from app.engines.visual import generator as g
from PIL import Image,ImageOps,ImageDraw
from pypdf import PdfReader
c=httpx.Client(base_url='http://127.0.0.1:8011',trust_env=False,timeout=60)
c.cookies.update(json.loads((OUT/'runtime/auth.json').read_text()))
res={}
def upload(name,raw):
    r=c.post('/api/v1/files/upload',files={'file':(name,raw.encode())});r.raise_for_status();return r.json()['data']['id']
def generate(fid,sp):
    r=c.post('/api/v1/charts/generate',json={'source_file_id':fid,'spec':sp})
    if r.status_code!=200:return {'http_status':r.status_code,'body':r.text}
    job=r.json()['data']['job']
    for _ in range(120):
        job=c.get('/api/v1/jobs/'+job['id']).json()['data']
        if job['status'] in ['SUCCEEDED','FAILED']:return job
        time.sleep(.2)
    return job
for name,csv in [('all_missing','x,y,z\nA,,1\nB,,2\n'),('constant_correlation','x,y,z\nA,1,2\nB,1,3\n')]:
    fid=upload(name+'.csv',csv);r=c.post('/api/v1/charts/data/profile',json={'file_id':fid});res[name]={'http_status':r.status_code,'body':r.text[:500]}
# Normal 2-class ROC with a missing score: documented 'dropped' but score=0 remains.
warnings=[]
df=pd.DataFrame({'truth':[0,1,0,1],'score':[.1,np.nan,.2,.8]})
spec=g.ChartSpecModel(chart_type='roc',x_field='truth',y_fields=['score'])
theme=g.resolve_theme('nature',{})
with plt.rc_context(g._rc(theme,warnings)):
    fig,axs=g._build_figure(df,spec,theme,warnings)
    res['roc_missing_artist']={'legend':axs[0].get_legend_handles_labels()[1],'expected_paired_drop_AUC':1.0,'warnings':warnings}
    plt.close(fig)
res['ci95_n2']={'actual':g._error_value(np.array([1.,3.]),'ci95'),'expected_t_interval_half_width':12.706204736432095}
warnings=[]
with plt.rc_context(g._rc(theme,warnings)):
    fig,axs=g._build_figure(pd.DataFrame({'t':[1.,2.,3.],'event':[1,0,1]}),g.ChartSpecModel(chart_type='survival',x_field='t',y_fields=['event']),theme,warnings)
    res['survival_initial']={'times':list(axs[0].lines[0].get_xdata()),'survival':list(axs[0].lines[0].get_ydata())}
    plt.close(fig)
    fig,axs=g._build_figure(pd.DataFrame({'x':['B','A','B','C'],'y':[1.,2.,3.,4.]}),g.ChartSpecModel(chart_type='line',x_field='x',y_fields=['y']),theme,[])
    fig.canvas.draw()
    res['line_duplicate_categories']={'ticks':axs[0].get_xticks().tolist(),'tick_labels':[t.get_text() for t in axs[0].get_xticklabels()],'data_numeric_x':axs[0].lines[0].get_xdata(orig=False).tolist()}
    plt.close(fig)
# One-class API acceptance, numeric result in exported real SVG.
fid=upload('roc-one-class.csv','truth,score\n1,0.2\n1,0.8\n')
job=generate(fid,dict(chart_type='roc',x_field='truth',y_fields=['score'],chart_name='PROBE single class'))
res['roc_one_class_job']={'status':job.get('status'),'error':job.get('error_message')}
if job.get('status')=='SUCCEEDED':
    svg=c.get('/api/v1/files/'+job['result_data']['svg_file_id']+'/download').text
    (OUT/'charts/roc-single-class.svg').write_text(svg,encoding='utf-8')
    res['roc_one_class_job']['AUC_1_in_svg']='AUC=1.000' in svg
# APR oracle: noninterpolated threshold-grouped sum. Keep no false-positive finding.
rng=np.random.default_rng(731)
for i in range(2000):
    y=rng.integers(0,2,12);sc=rng.integers(0,4,12)
    if not 0<y.sum()<len(y):continue
    prev=0;expected=0
    for threshold in sorted(set(sc),reverse=True):
        pred=sc>=threshold;tp=((y==1)&pred).sum();recall=tp/y.sum();precision=tp/pred.sum();expected+=(recall-prev)*precision;prev=recall
    actual=g._pr_points(y,sc)[2]
    if abs(actual-expected)>1e-10:
        res['pr_counterexample']={'truth':y.tolist(),'score':sc.tolist(),'actual':actual,'expected':expected};break
else:res['pr_oracle']='2000 random tied-score cases match threshold sum'
# Failed build figure lifecycle check (no large memory stress).
before=len(plt.get_fignums())
for _ in range(3):
    try:g.render_chart(pd.DataFrame({'x':[1],'y':[2]}),g.ChartSpecModel(chart_type='bar',y_fields=['MISSING']))
    except Exception:pass
res['failed_figure_leak']={'before':before,'after_three_failures':len(plt.get_fignums())}
plt.close('all')
(OUT/'extra-results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2,default=lambda v:v.item() if hasattr(v,'item') else str(v)),encoding='utf-8')
print(json.dumps(res,ensure_ascii=False,indent=2))
