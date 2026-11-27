"""Audit-only baseline inventory and isolated application bootstrap."""
import hashlib, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs' / 'audit'
RUNTIME = OUT / 'runtime'
RUNTIME.mkdir(parents=True, exist_ok=True)
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['DATABASE_URL'] = 'sqlite:///' + (RUNTIME / 'audit.db').as_posix()
os.environ['STORAGE_ROOT'] = str(RUNTIME / 'storage')
os.environ['SECRET_KEY'] = 'isolated-audit-only-secret'
os.environ['WORKER_IN_PROCESS'] = 'true'
os.environ['CORS_ORIGINS'] = 'http://127.0.0.1:5179,http://localhost:5179'
for key in ['LLM_API_KEY', 'LLM_MODEL', 'LLM_BASE_URL']:
    os.environ[key] = ''
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'backend'))

if '--baseline' in sys.argv:
    skip = {'node_modules', '.venv', '__pycache__', '.pytest_cache', '.git'}
    items = []
    for p in ROOT.rglob('*'):
        if not p.is_file() or any(x in skip for x in p.relative_to(ROOT).parts):
            continue
        if p.is_relative_to(OUT):
            continue
        items.append({'path': p.relative_to(ROOT).as_posix(), 'size': p.stat().st_size,
                      'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
    (OUT / 'baseline.json').write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
    import importlib.metadata
    deps = {d.metadata['Name']: d.version for d in importlib.metadata.distributions()}
    (OUT / 'python-dependencies.json').write_text(json.dumps(deps, indent=2), encoding='utf-8')
    print('baseline:', len(items), 'files; dependencies:', len(deps))
else:
    from app.infrastructure.database.session import Base, engine
    from app import models
    Base.metadata.create_all(engine)
    import uvicorn
    uvicorn.run('app.main:app', host='127.0.0.1', port=8011, log_level='warning')
