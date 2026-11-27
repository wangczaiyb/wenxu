"""Independent numeric/export probes. Writes audit artifacts only."""
import io, json, sys, time, os, traceback, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/audit'
sys.path.insert(0, str(ROOT / 'backend'))
sys.dont_write_bytecode = True
os.environ['MPLCONFIGDIR'] = str(OUT / 'runtime/mpl')
import httpx, numpy as np, pandas as pd
from PIL import Image
from pypdf import PdfReader
from app.engines.visual import generator as g
import matplotlib.pyplot as plt

API = 'http://127.0.0.1:8011'
c = httpx.Client(base_url=API, timeout=90, trust_env=False)
results = {'charts': [], 'probes': {}, 'http': []}

def req(method, path, **kw):
    r = c.request(method, path, **kw)
    results['http'].append({'method': method, 'path': path, 'status': r.status_code})
    r.raise_for_status()
    return r.json()['data']

def job_until(j):
    for _ in range(180):
        r = req('GET', '/api/v1/jobs/' + j['id'])
        if r['status'] in ['SUCCEEDED', 'FAILED', 'CANCELLED']:
            return r
        time.sleep(.3)
    raise RuntimeError('job timed out')

def generate(fileid, spec):
    return job_until(req('POST', '/api/v1/charts/generate', json={'source_file_id': fileid, 'spec': spec})['job'])

def save_results():
    (OUT / 'api-results.json').write_text(json.dumps(results, ensure_ascii=False, indent=2, default=str), encoding='utf-8')

def fig_probe(name, df, kw, inspect):
    warns = []
    spec = g.ChartSpecModel(**kw)
    theme = g.resolve_theme('nature', {})
    with plt.rc_context(g._rc(theme, warns)):
        fig, axes = g._build_figure(df, spec, theme, warns)
        results['probes'][name] = inspect(fig, axes)
        plt.close(fig)

def main():
    results['health'] = c.get('/health').json()
    req('POST', '/api/v1/auth/register', json={'username':'independent_audit','email':'audit@example.test','password':'Audit-only-2026!'})
    req('POST', '/api/v1/auth/login', json={'username':'independent_audit','password':'Audit-only-2026!'})
    (OUT/'runtime/auth.json').write_text(json.dumps(dict(c.cookies)),encoding='utf-8')
    raw = (ROOT/'samples/experiment_data.xlsx').read_bytes()
    f = req('POST','/api/v1/files/upload',files={'file':('audit_experiment.xlsx',raw)})
    results['file_id'] = f['id']
    defs = [
      ('bar','月度能耗',dict(x_field='月份',y_fields=['教学楼','宿舍区'],theme_id='nature',error_bars=True)),
      ('line','时序对比',dict(x_field='日期',y_fields=['实测能耗','预测能耗'],theme_id='biomedical',legend_loc='below',legend_ncol=2)),
      ('scatter','温度散点',dict(x_field='温度',y_fields=['能耗'],group_field='建筑类型',theme_id='cs')),
      ('box','分组实验',dict(y_fields=['测量值'],group_field='组别',theme_id='engineering')),
      ('heatmap','指标矩阵',dict(x_field='样本',y_fields=['指标A','指标B','指标C','指标D','指标E','指标F'],theme_id='nature')),
      ('roc','分类评估',dict(x_field='真值',y_fields=['预测概率'],group_field='模型',theme_id='colorblind',legend_loc='lower right')),
      ('multi','月度能耗',dict(width_in=7.2,height_in=5.2,panel_layout='2x2',theme_id='cs',legend_loc='below',panels=[
        dict(chart_type='bar',x_field='月份',y_fields=['教学楼'],title='Monthly'),
        dict(chart_type='box',y_fields=['教学楼','宿舍区','实验楼'],title='Distribution'),
        dict(chart_type='line',x_field='月份',y_fields=['宿舍区','实验楼'],title='Trend'),
        dict(chart_type='correlation',y_fields=['教学楼','宿舍区','实验楼'],title='Correlation')]))]
    (OUT/'charts').mkdir(exist_ok=True)
    for kind,sheet,extra in defs:
        spec = dict(chart_name='AUDIT '+kind,chart_type=kind,source_sheet=sheet,width_in=3.5,height_in=2.7,dpi=300,title='Audit '+kind,**{})
        spec.update(extra)
        profile = req('POST','/api/v1/charts/data/profile',json={'file_id':f['id'],'sheet':sheet})
        job = generate(f['id'],spec)
        item = {'kind':kind,'spec':spec,'profile_rows':profile['row_count'],'status':job['status'],'error':job.get('error_message')}
        if job['status']=='SUCCEEDED':
            item.update(job['result_data'])
            item['exports']={}
            for fmt in ['svg','png','pdf','tiff']:
                export=req('POST',f"/api/v1/charts/{item['chart_id']}/export",json={'format':fmt})
                r=c.get(export['download_url']);r.raise_for_status()
                path=OUT/'charts'/f'{kind}.{fmt}';path.write_bytes(r.content)
                info={'bytes':len(r.content),'path':str(path.relative_to(OUT))}
                if fmt in ['png','tiff']:
                    im=Image.open(io.BytesIO(r.content));info.update(pixels=im.size,dpi=im.info.get('dpi'))
                elif fmt=='pdf':
                    pdf=PdfReader(io.BytesIO(r.content));info.update(pages=len(pdf.pages),mediabox=list(pdf.pages[0].mediabox))
                else:
                    info.update(image_tags=r.text.count('<image'),text_tags=r.text.count('<text'),dimensions=re.search(r'<svg[^>]+',r.text).group(0))
                item['exports'][fmt]=info
        results['charts'].append(item);save_results();print(kind,job['status'],flush=True)
    results['themes']=req('GET','/api/v1/charts/themes')
    # Deterministic numeric checks, accessing the actual engine's matplotlib artists.
    df=pd.DataFrame({'x':['A','B'],'y':[2.,8.]})
    fig_probe('title_size_30',df,dict(chart_type='bar',x_field='x',y_fields=['y'],title='Title',title_size=30),lambda f,a:{'actual_pt':a[0].title.get_fontsize(),'requested_pt':30})
    fig_probe('bar_y_range',df,dict(chart_type='bar',x_field='x',y_fields=['y'],y_range=[0,100]),lambda f,a:{'actual_ylim':a[0].get_ylim(),'requested':[0,100]})
    missing=pd.DataFrame({'x':['A','B'],'y':[np.nan,8.]})
    fig_probe('missing_bar_is_zero',missing,dict(chart_type='bar',x_field='x',y_fields=['y']),lambda f,a:{'heights':[p.get_height() for p in a[0].patches]})
    labels=np.array([0,1,0,1]);scores=np.array([.9,.8,.8,.7])
    r,p,ap=g._pr_points(labels,scores)
    expected=(((scores>=.8)&(labels==1)).sum()/(scores>=.8).sum())*.5+(((scores>=.7)&(labels==1)).sum()/(scores>=.7).sum())*.5
    results['probes']['pr_ties']={'labels':labels.tolist(),'scores':scores.tolist(),'actual_AP':ap,'expected_AP':expected,'recall':r.tolist(),'precision':p.tolist()}
    results['probes']['roc_one_class']={'actual_AUC':g._roc_points(np.array([1,1]),np.array([.2,.8]))[2],'expected':'reject undefined ROC'}
    results['probes']['binary_missing']={'actual':g._binary_labels(pd.Series(['no','yes',None])).tolist(),'expected':'reject/drop paired missing row'}
    # API success with numeric source/series missing cases.
    for name,csv,spec in [
      ('roc_missing','truth,score\n0,0.1\n1,\n0,0.2\n1,0.8\n',dict(chart_type='roc',x_field='truth',y_fields=['score'])),
      ('invalid_x_line','x,y\n1,10\n2,20\n',dict(chart_type='line',x_field='not_a_column',y_fields=['y'])),
      ('layout_overflow','x,y\nA,2\nB,8\n',dict(chart_type='multi',panel_layout='1x2',panels=[dict(chart_type='bar',x_field='x',y_fields=['y'])]*4)),
    ]:
        file=req('POST','/api/v1/files/upload',files={'file':(name+'.csv',csv.encode())})
        j=generate(file['id'],dict(chart_name='PROBE '+name,**spec))
        results['probes'][name]={'status':j['status'],'error':j.get('error_message'),'result':j.get('result_data')}
    # Regeneration and persistence via real asynchronous worker.
    bar=results['charts'][0]
    original=req('GET','/api/v1/charts/'+bar['chart_id'])
    spec=dict(original['chart_config'],theme_id='mono',dpi=600)
    update=job_until(req('PUT','/api/v1/charts/'+bar['chart_id'],json={'spec':spec})['job'])
    restored=req('GET','/api/v1/charts/'+bar['chart_id'])
    png=c.get('/api/v1/files/'+restored['png_file_id']+'/download').content
    im=Image.open(io.BytesIO(png))
    results['probes']['regeneration']={'status':update['status'],'theme_restored':restored['theme_id'],'source_restored':restored['source_file_id']==f['id'],'pixels_600':im.size,'dpi_600':im.info.get('dpi')}
    save_results()

try:
    main()
except Exception:
    results['fatal']=traceback.format_exc();save_results();raise
