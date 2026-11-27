"""Audit evidence indexes and original-file integrity verification."""
import hashlib,json,re
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'docs/audit'
baseline=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
changed=[];missing=[]
for item in baseline:
 p=ROOT/item['path']
 if not p.exists():missing.append(item['path'])
 elif hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:changed.append(item['path'])
skip={'node_modules','.venv','__pycache__','.pytest_cache','.git'}
known={x['path'] for x in baseline};unexpected=[]
for p in ROOT.rglob('*'):
 if not p.is_file() or p.is_relative_to(OUT) or any(x in skip for x in p.relative_to(ROOT).parts):continue
 if p.relative_to(ROOT).as_posix() not in known:unexpected.append(p.relative_to(ROOT).as_posix())
core_prefixes=('backend/app/','backend/migrations/','backend/tests/','frontend/src/','scripts/')
core_files={'backend/requirements.txt','backend/alembic.ini','frontend/package.json','frontend/package-lock.json','frontend/vite.config.ts','frontend/tsconfig.json','frontend/index.html','.env','.env.example','doculab.db'}
core_changes=[p for p in changed+missing+unexpected if p.startswith(core_prefixes) or p in core_files]
r={'baseline_files':len(baseline),'changed_original_files':changed,'missing_original_files':missing,'new_files_outside_audit_excluding_vendor_cache':unexpected,'audited_core_source_config_dependencies_and_database_unchanged':not core_changes,'audited_core_changes':core_changes,'business_database_unchanged':'doculab.db' not in changed+missing,'unattributed_changes_note':'This audit session did not run or edit start.bat/stop.bat or the original logs/PID/output files. Differences are observed, not restored or attributed to a specific external actor.','original_business_database_sha256':next(x['sha256'] for x in baseline if x['path']=='doculab.db'),'passed':not(changed or missing or unexpected)}
(OUT/'integrity-check.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['# 审计时项目文件完整索引','','范围：原项目非 vendor / cache 文件；不展开 node_modules、.venv、__pycache__、.pytest_cache 和 .git。全部条目来自审计前基线，不将本次 audit 产物混入原项目。','','文件数：'+str(len(baseline))+'。SHA-256见 baseline.json。业务原件、.env内容没有复制到报告。','','| 路径 | 字节 |','|---|---:|']
lines += [f"| `{x['path']}` | {x['size']} |" for x in sorted(baseline,key=lambda x:x['path'])]
(OUT/'PROJECT_INVENTORY.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
from PIL import Image
lines=['# 本次审计截图索引','','所有浏览器截图均为本次真实页面生成；尺寸逐一由图片读取。error截图保留了测试脚本选择器失败现场，不等同于产品缺陷。导出图和PDF渲染位于 diagrams/、charts/、rendered/，不算浏览器截图。','','| 截图 | 像素 |','|---|---|']
for p in sorted((OUT/'screenshots').glob('*.png')):
 im=Image.open(p)
 lines.append(f'| [{p.name}](screenshots/{p.name}) | {im.width}×{im.height} |')
(OUT/'SCREENSHOT_INDEX.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
report=(OUT/'DOCULAB_TECHNICAL_AUDIT.md').read_text(encoding='utf-8')
findings=re.findall(r'^### ([SDE]\d+) — (P\d) — (.+)$',report,re.M)
api=json.loads((OUT/'api-results.json').read_text(encoding='utf-8'))
browser=json.loads((OUT/'browser-results.json').read_text(encoding='utf-8'))
artifacts=json.loads((OUT/'artifact-inspection.json').read_text(encoding='utf-8'))
summary={'date':'2026-11-21','timezone':'Asia/Shanghai','scores':{'scientific':23,'scientific_max':40,'diagram':24,'diagram_max':40,'engineering':12,'engineering_max':20,'total':59},'findings':len(findings),'priority_counts':dict(Counter(x[1] for x in findings)),'required_chart_jobs':{x['kind']:x['status'] for x in api['charts']},'pytest':'90 passed, 135 warnings','typecheck':'exit 0','isolated_build':'passed','browser_main_checks':len(browser['tests']),'browser_first_pass_completed':sum(x['completed'] for x in browser['tests']),'known_harness_errors_resolved':'node color selector and Control multi-selection; see ui-final-results.json','pdfs_rendered':len(artifacts['pdf']),'all_poppler_success':all(x['poppler_returncode']==0 for x in artifacts['pdf']),'browser_screenshots':len(list((OUT/'screenshots').glob('*.png'))),'integrity':r}
(OUT/'verification-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
