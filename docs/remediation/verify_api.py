"""End-to-end checks through the production worker in an isolated application."""
import io, json, time, hashlib
from pathlib import Path
import httpx
from PIL import Image
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'docs/remediation'
c=httpx.Client(base_url='http://127.0.0.1:8022',trust_env=False,timeout=90)
results={'charts':[],'checks':[]}
def save(): (OUT/'api-verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
def api(method,url,**kw):
 r=c.request(method,url,**kw);r.raise_for_status();return r.json()['data']
def wait(job):
 for _ in range(400):
  item=api('GET','/api/v1/jobs/'+job['id'])
  if item['status'] in ('FAILED','SUCCEEDED','CANCELLED'):return item
  time.sleep(.2)
 raise RuntimeError('worker timeout')
def generate(fid,spec):return wait(api('POST','/api/v1/charts/generate',json={'source_file_id':fid,'spec':spec})['job'])
def upload(name,raw):return api('POST','/api/v1/files/upload',files={'file':(name,raw)})
def check(name,passed,**evidence):
 results['checks'].append(dict(name=name,passed=bool(passed),**evidence));save()
 if not passed:raise AssertionError(name)

if __name__=='__main__':
 username='repair_api_'+str(time.time_ns())
 api('POST','/api/v1/auth/register',json={'username':username,'email':username+'@example.test','password':'Repair-verification-only!'})
 api('POST','/api/v1/auth/login',json={'username':username,'password':'Repair-verification-only!'})
 (OUT/'runtime/api-auth.json').write_text(json.dumps(dict(c.cookies)),encoding='utf-8')
 raw=(ROOT/'samples/experiment_data.xlsx').read_bytes();f=upload('verification.xlsx',raw)
 definitions=json.loads((ROOT/'docs/audit/api-results.json').read_text(encoding='utf-8'))['charts']
 (OUT/'charts').mkdir(exist_ok=True)
 for definition in definitions:
  kind=definition['kind'];spec=dict(definition['spec'],chart_name='REPAIRED '+kind)
  job=generate(f['id'],spec);check('worker-'+kind,job['status']=='SUCCEEDED',status=job['status'],error=job.get('error_message'))
  info=dict(kind=kind,chart_id=job['result_data']['chart_id'],spec=spec,exports={})
  for fmt in ['svg','png','pdf','tiff']:
   exp=api('POST',f"/api/v1/charts/{info['chart_id']}/export",json={'format':fmt})
   content=c.get(exp['download_url']).content;(OUT/'charts'/f'{kind}.{fmt}').write_bytes(content)
   dims={}
   if fmt in ('png','tiff'):
    im=Image.open(io.BytesIO(content));dims={'pixels':list(im.size),'dpi':[float(v) for v in im.info['dpi']]}
    check(kind+'-'+fmt+'-size',im.size==(round(spec['width_in']*spec['dpi']),round(spec['height_in']*spec['dpi'])),**dims)
   elif fmt=='pdf':
    pdf=PdfReader(io.BytesIO(content));box=pdf.pages[0].mediabox;dims={'page_pt':[float(box.width),float(box.height)]}
    check(kind+'-pdf-size',abs(float(box.width)-spec['width_in']*72)<.1 and abs(float(box.height)-spec['height_in']*72)<.1,**dims)
   else:
    dims={'image_tags':content.count(b'<image')};check(kind+'-svg-vector',dims['image_tags']==0,**dims)
   info['exports'][fmt]={'bytes':len(content),**dims}
  results['charts'].append(info);save();print(kind,'PASS',flush=True)
 for name,raw in [('constant','x,y,z\nA,1,2\nB,1,3\n'),('all-missing','x,y,z\nA,,1\nB,,2\n')]:
  file=upload(name+'.csv',raw.encode());r=c.post('/api/v1/charts/data/profile',json={'file_id':file['id']});check(name+'-profile',r.status_code==200,status=r.status_code)
 # Same-column source A/B is a dangerous silent failure, so verify physical render too.
 a=upload('binding-a.csv',b'x,y\nA,10\nB,20\n');b=upload('binding-b.csv',b'x,y\nA,100\nB,200\n')
 sp={'chart_type':'bar','x_field':'x','y_fields':['y'],'dpi':150,'chart_name':'Rebound'}
 first=generate(a['id'],sp);cid=first['result_data']['chart_id'];old_png=c.get('/api/v1/files/'+first['result_data']['png_file_id']+'/download').content
 update=wait(api('PUT','/api/v1/charts/'+cid,json={'source_file_id':b['id'],'spec':sp})['job']);check('rebind-worker',update['status']=='SUCCEEDED')
 chart=api('GET','/api/v1/charts/'+cid);new_png=c.get('/api/v1/files/'+chart['png_file_id']+'/download').content
 check('rebind-source',chart['source_file_id']==b['id'] and chart['render_metadata']['source_sha256']==b['sha256'] and new_png!=old_png,source=chart['source_file_id'],metadata=chart['render_metadata'])
 single=upload('one-class.csv',b'truth,score\n1,0.2\n1,0.8\n');job=generate(single['id'],{'chart_type':'roc','x_field':'truth','y_fields':['score'],'dpi':72})
 check('single-class-rejected',job['status']=='FAILED',error=job.get('error_message'))
 results['health']=c.get('/health').json();save();print('ALL API CHECKS PASSED',flush=True)
