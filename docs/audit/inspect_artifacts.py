import json, re, subprocess, shutil, os
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
import pymupdf
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'docs/audit'
RENDER=OUT/'rendered';RENDER.mkdir(exist_ok=True)
results={'pdf':[],'svg':[],'raster':[]}
for folder in ['charts','diagrams']:
 for path in sorted((OUT/folder).glob('*')):
  if path.suffix=='.pdf':
   doc=pymupdf.open(str(path));page=doc[0]
   fonts=[]
   for font in page.get_fonts(full=True):
    try: embedded=len(doc.extract_font(font[0])[3])>0
    except:embedded=False
    fonts.append({'basefont':font[3],'type':font[2],'embedded':embedded})
   text=page.get_text()
   info={'file':str(path.relative_to(OUT)),'pages':len(doc),'size_pt':list(page.rect),'fonts':fonts,'image_count':len(page.get_images()),'vector_drawings':len(page.get_drawings()),'text':text}
   info['text_outside_page']=[list(block[:4]) for block in page.get_text('blocks') if block[0]<0 or block[1]<0 or block[2]>page.rect.width or block[3]>page.rect.height]
   target=RENDER/(folder+'-'+path.stem)
   proc=subprocess.run([shutil.which('pdftoppm'),'-png','-singlefile','-scale-to','1300',str(path),str(target)],capture_output=True)
   info['poppler_returncode']=proc.returncode
   info['rendered']=str(target.with_suffix('.png').relative_to(OUT)) if target.with_suffix('.png').exists() else proc.stderr.decode(errors='replace')
   results['pdf'].append(info);doc.close()
  elif path.suffix=='.svg':
   text=path.read_text(encoding='utf-8');results['svg'].append({'file':str(path.relative_to(OUT)),'image_tags':text.count('<image'),'text_tags':text.count('<text'),'embedded_font':'@font-face' in text,'subtitle_present':('SUBTITLE' in text or 'Feature Store' in text),'editor_controls_present':any(x in text for x in ['vue-flow__controls','selection-box','dl-handle'])})
  elif path.suffix in ['.png','.tiff']:
   im=Image.open(path);results['raster'].append({'file':str(path.relative_to(OUT)),'pixels':im.size,'dpi':im.info.get('dpi')})
(OUT/'artifact-inspection.json').write_text(json.dumps(results,ensure_ascii=False,indent=2,default=float),encoding='utf-8')
# Review contact sheets, derived from downloaded artifacts and Poppler renders.
for name,paths in [('charts',list((OUT/'charts').glob('*.png'))),('diagrams',list((OUT/'diagrams').glob('*.png'))),('pdf',list(RENDER.glob('*.png')))]:
 columns=3;w,h=440,360;rows=(len(paths)+columns-1)//columns
 sheet=Image.new('RGB',(columns*w,rows*h),'#eeeeee');draw=ImageDraw.Draw(sheet)
 for i,p in enumerate(paths):
  im=Image.open(p).convert('RGB');im.thumbnail((w-12,h-30));x=i%columns*w+(w-im.width)//2;y=i//columns*h+26
  sheet.paste(im,(x,y));draw.text((i%columns*w+8,i//columns*h+5),p.name,fill='black')
 sheet.save(RENDER/('contact-'+name+'.png'))
print('PDF:',len(results['pdf']),'SVG:',len(results['svg']),'rasters:',len(results['raster']))
