"""Build a portable x64 Windows bundle with vendored dependencies, never a copied venv."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON_VERSION = "3.13.12"
PYTHON_URL = f"https://www.python.org/ftp/python/{PYTHON_VERSION}/python-{PYTHON_VERSION}-embed-amd64.zip"
PYTHON_SHA256 = "76f238f606250c87c6beac75dccd35ee99070a13490555936abb6cb64ecce3d0"


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def copy_tree(source, destination):
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".env", ".env.*", "*.db", "*.log", "*.pid"))


def build(version, output, runtime_zip):
    if sys.platform != "win32" or platform.architecture()[0] != "64bit" or sys.version_info[:2] != (3, 13):
        raise RuntimeError("Build on Windows x64 using Python 3.13.")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Version must look like 1.0.0")
    if (ROOT / "VERSION").read_text().strip() != version:
        raise ValueError("Release version must match VERSION")
    if not (ROOT / "frontend/dist/index.html").is_file():
        raise RuntimeError("Run npm ci and npm run build in frontend first.")
    output.mkdir(parents=True, exist_ok=True)
    filename = f"Wenxu-{version}-windows-x64.zip"
    archive = output / filename
    if archive.exists():
        raise FileExistsError(f"Refusing to overwrite {archive}; choose a fresh output directory.")
    if runtime_zip is None:
        cache = output / "_downloads"
        cache.mkdir(exist_ok=True)
        runtime_zip = cache / f"python-{PYTHON_VERSION}-embed-amd64.zip"
        if not runtime_zip.exists():
            urllib.request.urlretrieve(PYTHON_URL, runtime_zip)
    if digest(runtime_zip) != PYTHON_SHA256:
        raise RuntimeError("Official embedded Python archive SHA-256 does not match.")
    with tempfile.TemporaryDirectory(prefix=".wenxu-build-", dir=output) as temporary:
        staging = Path(temporary).resolve()
        staging.relative_to(output.resolve())  # Cleanup is confined to our new staging directory.
        package = staging / f"Wenxu-{version}"
        package.mkdir()
        python_dir = package / "python"
        python_dir.mkdir()
        with zipfile.ZipFile(runtime_zip) as source:
            for name in source.namelist():
                (python_dir / name).resolve().relative_to(python_dir.resolve())
            source.extractall(python_dir)
        (python_dir / "python313._pth").write_text("python313.zip\n.\nLib/site-packages\nimport site\n", encoding="ascii")
        site_packages = python_dir / "Lib/site-packages"
        site_packages.mkdir(parents=True)
        subprocess.run([
            sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-compile", "--only-binary=:all:",
            "--target", str(site_packages), "-r", str(ROOT / "backend/requirements.txt"), "-c", str(ROOT / "backend/constraints.txt"),
        ], check=True)
        for directory in sorted(site_packages.rglob("*"), key=lambda item: len(item.parts), reverse=True):
            if directory.name in {"tests", "test"} and directory.is_dir() and not directory.is_symlink():
                directory.resolve().relative_to(site_packages.resolve())
                shutil.rmtree(directory)
        backend = package / "backend"
        backend.mkdir()
        copy_tree(ROOT / "backend/app", backend / "app")
        copy_tree(ROOT / "backend/migrations", backend / "migrations")
        for name in ("alembic.ini", "requirements.txt", "constraints.txt"):
            shutil.copy2(ROOT / "backend" / name, backend / name)
        copy_tree(ROOT / "frontend/dist", package / "frontend/dist")
        scripts = package / "scripts"
        scripts.mkdir()
        shutil.copy2(ROOT / "scripts/init_db.py", scripts / "init_db.py")
        shutil.copy2(ROOT / "packaging/windows/local_app.py", scripts / "local_app.py")
        for name in ("install.bat", "start.bat", "stop.bat", "README.md"):
            source = ROOT / "packaging/windows" / name
            if name.endswith(".bat"):
                (package / name).write_bytes(source.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            else:
                shutil.copy2(source, package / name)
        shutil.copy2(ROOT / "VERSION", package / "VERSION")
        docs = package / "docs"
        docs.mkdir()
        for name in ("USER_MANUAL.md", "THIRD_PARTY_NOTICES.md"):
            shutil.copy2(ROOT / "docs" / name, docs / name)
        copy_tree(ROOT / "docs/manual", docs / "manual")
        copy_tree(ROOT / "samples", package / "samples")
        shutil.copy2(ROOT / "frontend/public/vendor/SheetJS-LICENSE.txt", docs / "SheetJS-LICENSE.txt")
        notices = docs / "THIRD_PARTY_NOTICES.md"
        notices.write_text(notices.read_text(encoding="utf-8").replace("../frontend/public/vendor/SheetJS-LICENSE.txt", "SheetJS-LICENSE.txt"), encoding="utf-8")
        provenance = {"version": version, "platform": "windows-x64", "python": PYTHON_VERSION,
                      "python_source": PYTHON_URL, "python_sha256": PYTHON_SHA256,
                      "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()}
        (package / "BUILD_INFO.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
        forbidden = []
        files = []
        for path in package.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(package)
            if "__pycache__" in relative.parts or path.suffix == ".pyc":
                continue
            if path.name == ".env" or path.suffix in {".db", ".sqlite", ".sqlite3"} or "node_modules" in relative.parts:
                forbidden.append(str(relative))
            files.append(path)
        if forbidden:
            raise RuntimeError("Private runtime paths in release: " + ", ".join(forbidden))
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
            for path in files:
                bundle.write(path, path.relative_to(staging).as_posix())
    checksum = digest(archive)
    (output / (filename + ".sha256")).write_text(f"{checksum}  {filename}\n", encoding="ascii")
    print(json.dumps({"archive": str(archive), "sha256": checksum, "size_mib": round(archive.stat().st_size / 1048576, 2)}))
    return archive


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default=(ROOT / "VERSION").read_text().strip())
    parser.add_argument("--output", type=Path, default=ROOT / "release")
    parser.add_argument("--runtime-zip", type=Path)
    args = parser.parse_args()
    build(args.version, args.output.resolve(), args.runtime_zip)


if __name__ == "__main__":
    main()
