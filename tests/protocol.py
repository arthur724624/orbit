"""Freeze inputs and runner versions. A stale batch cannot be resumed."""
import hashlib,json,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def batch(path,model,kind,extra):
    files=sorted(ROOT.glob('*.py'))+[Path(__file__)]+[ROOT/'tests'/x for x in extra]
    try:
        git=subprocess.check_output(['git','-c','safe.directory='+ROOT.as_posix(),'rev-parse','HEAD'],cwd=ROOT,stderr=subprocess.DEVNULL,text=True).strip()
    except (OSError,subprocess.CalledProcessError):git=None
    fingerprint={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    manifest=dict(commit=git,fingerprint=fingerprint,python=sys.version,model=model,protocol=kind)
    meta=path.with_suffix('.manifest.json')
    if meta.exists():
        if json.loads(meta.read_text(encoding='utf8'))!=manifest:raise ValueError('Code, parameters or grading changed. Use a new batch.')
    elif path.exists():raise ValueError('Unversioned log cannot be resumed')
    else:
        with meta.open('x',encoding='utf8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
    rows=[json.loads(l) for l in path.read_text(encoding='utf8').splitlines()] if path.exists() else []
    ids=[r['index'] for r in rows]
    if len(ids)!=len(set(ids)) or set(ids)-set(range(1,81)):raise ValueError('Duplicate or invalid task ID')
    return rows