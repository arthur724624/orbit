"""Explicit, repeatable installation. Only the two approved Ollama manifests and upstream ZIP."""
from pathlib import Path
import hashlib, json, shutil, subprocess, zipfile, tempfile, os

ROOT = Path(__file__).resolve().parent / '.orbit-ai'
CACHE = ROOT / 'downloads'
VERSION = '0.40.26'
BIN = ROOT / ('ollama-' + VERSION)
MODELS = ROOT / 'models'
BASE = 'https://registry.ollama.ai/v2/library/qwen3.5/'
ZIP_SHA = '29af00634c3e9122d0c48bc4973b96b5a1fd62ce359b0a25043c36c522bfc891'
TAGS = {
    '2b-q4_K_M': '1e2d21a4f03ab9e4a9c1976a4b7e88f21de61d65f2c5485d8fde8942be73f1e7',
    '4b-q4_K_M': 'd8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04',
}

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while part := f.read(1024*1024):
            h.update(part)
    return h.hexdigest()

def fetch(url, path, sha, size=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp = path.with_suffix(path.suffix+'.partial')
    if not path.exists():
        print('Fetching',path.name,size or '',flush=True)
        if not tmp.exists() or not size or tmp.stat().st_size!=size:
            subprocess.run(['curl.exe','-q','--fail','--location','--proto','=https','--retry','4',
                            '--speed-limit','1024','--speed-time','90','--connect-timeout','20',
                            '--silent','--show-error','--continue-at','-','--output',str(tmp),url],check=True)
    source = path if path.exists() else tmp
    if (size and source.stat().st_size!=size) or digest(source)!=sha:
        raise ValueError('Unexpected size or SHA256: '+str(source))
    if source==tmp: tmp.rename(path)
    print('Verified',path.name,flush=True)

def install():
    CACHE.mkdir(parents=True,exist_ok=True)
    print('Available GiB',round(shutil.disk_usage(ROOT).free/2**30,1),flush=True)
    archive=CACHE/f'ollama-windows-amd64-{VERSION}.zip'
    fetch(f'https://github.com/ollama/ollama/releases/download/v{VERSION}/ollama-windows-amd64.zip',
          archive,ZIP_SHA,1812044673)
    if not BIN.exists():
        with tempfile.TemporaryDirectory(dir=ROOT) as temp, zipfile.ZipFile(archive) as z:
            folder=Path(temp)/'bin'
            z.extractall(folder)
            if not (folder/'ollama.exe').is_file():raise ValueError('Missing Ollama')
            folder.rename(BIN)
    verified=set()
    for tag, sha in TAGS.items():
        manifest=CACHE/(tag+'.manifest')
        fetch(BASE+'manifests/'+tag,manifest,sha)
        info=json.loads(manifest.read_bytes())
        for layer in [info['config'],*info['layers']]:
            key=layer['digest']
            if key not in verified:
                fetch(BASE+'blobs/'+key, MODELS/'blobs'/key.replace(':','-'),key.split(':')[1],layer['size'])
                verified.add(key)
        target=MODELS/'manifests/registry.ollama.ai/library/qwen3.5'/tag
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            with target.open('xb') as f:f.write(manifest.read_bytes())
        if digest(target)!=sha:raise ValueError('Unexpected existing manifest '+str(target))
        print('READY qwen3.5:'+tag,flush=True)

if __name__=='__main__':install()
