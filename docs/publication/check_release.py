"""Inspect the publish set without printing secret values. Run after git add."""
import json
import re
import subprocess
import urllib.parse
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
files=[ROOT/value for value in subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode().split("\0") if value]
private=[]
for env_file in [ROOT/".env",ROOT/"backend/.env"]:
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            if "=" not in line or line.lstrip().startswith("#"):continue
            key,value=line.split("=",1)
            if re.search(r"SECRET|PASSWORD|API_KEY|TOKEN",key,re.I):
                value=value.strip().strip('"\'')
                if len(value)>=8:private.append(value.encode())
local_settings=ROOT/"storage/settings/llm.json"
if local_settings.exists():
    value=json.loads(local_settings.read_text(encoding="utf-8")).get("api_key","")
    if len(value)>=8:private.append(value.encode())
problems=[]
for file in files:
    rel=file.relative_to(ROOT).as_posix()
    if file.stat().st_size>95*1024*1024:problems.append({"path":rel,"kind":"large-file"})
    data=file.read_bytes()
    if data.startswith(b"SQLite format 3\0"):problems.append({"path":rel,"kind":"sqlite-database"})
    if any(secret in data for secret in private):problems.append({"path":rel,"kind":"matches-local-sensitive-config"})
    if re.search(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",data):problems.append({"path":rel,"kind":"private-key"})
    if re.search(rb"\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b",data):problems.append({"path":rel,"kind":"github-credential-pattern"})
    if (file.name==".env" or "/.venv/" in rel or "/node_modules/" in rel or rel.startswith("storage/") or "/runtime/" in rel or rel.endswith(".qoder.site")):
        problems.append({"path":rel,"kind":"excluded-runtime-path"})
for relative in ["README.md","docs/USER_MANUAL.md","docs/RELEASE_VERIFICATION.md","docs/THIRD_PARTY_NOTICES.md","docs/RENDER_DEPLOYMENT.md"]:
    path=ROOT/relative
    for target in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)",path.read_text(encoding="utf-8")):
        if target.startswith(("http://","https://","#","mailto:")):continue
        target=urllib.parse.unquote(target.split("#",1)[0].strip("<>"))
        resolved=(path.parent/target).resolve()
        if not resolved.exists():problems.append({"path":relative,"kind":"missing-document-link","target":target})
result={"passed":not problems,"tracked_files":len(files),"size_mib":round(sum(p.stat().st_size for p in files)/1048576,2),"manual_screenshots":len(list((ROOT/"docs/manual/images").rglob("*.png"))),"problems":problems}
print(json.dumps(result,ensure_ascii=False,indent=2))
raise SystemExit(0 if result["passed"] else 1)
