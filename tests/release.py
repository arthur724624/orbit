"""Build a source-only candidate in an empty staging directory; smoke-test elsewhere."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import os,subprocess,sys,tempfile,shutil
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
CHECK=ROOT/'.check'
CHECK.mkdir(exist_ok=True)
DIST=ROOT/'dist'
DIST.mkdir(exist_ok=True)
NAME='Orbit-Office-v1.0-rc2'
FILES="""office.py workers.py roles.py runtime.py artifacts.py calendar_tool.py flow.py lookup.py sources.py
Start-Office.cmd Install-Office.cmd Diagnose-Office.cmd README.md INTEGRATION.md START-HERE.md
requirements.txt requirements-dev.txt web/index.html web/app.js web/engine.js web/office.js web/workspace.js
web/style.css web/orbit.svg web/vendor/THREE-LICENSE.txt web/vendor/three.min.js
acceptance/brief.md acceptance/budget.csv acceptance/weekly.csv acceptance/review-draft.md
docs/PROGRESS.md docs/ACCEPTANCE.md docs/KNOWN-ISSUES.md docs/QUICKSTART.md
tests/test_office.py tests/engine.cjs tests/test_runtime.py tests/test_roles.py tests/test_artifacts.py
tests/test_modes.py tests/test_boundaries.py tests/test_flow.py tests/accept_ui.py tests/profile_ui.py tests/migration_ui.py tests/browser.py
tests/models.py tests/release.py Install-AI.cmd ai_install.py local_ai.py inference.py assist.py structured.py
web/ai.js tests/test_local_ai.py tests/test_dates.py tests/test_assist.py tests/test_ai_routing.py
tests/test_switch.py tests/probe_ai.py tests/ai_cases.py tests/live_suite.py tests/ai_browser.py tests/report_live.py tests/test_crosscheck.py tests/tune_gpu.py tests/launcher.py tests/auto_models.py""".split()

def build():
    with tempfile.TemporaryDirectory(dir=CHECK) as stage:
        folder=Path(stage)/NAME
        for name in FILES:
            target=folder/name
            target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(ROOT/name,target)
        archive=Path(stage)/(NAME+'.zip')
        with ZipFile(archive,'w',ZIP_DEFLATED) as package:
            for name in FILES:package.write(folder/name,NAME+'/'+name)
        with ZipFile(archive) as package:
            assert package.testzip() is None
            assert len(package.namelist())==len(FILES)
        target=DIST/archive.name
        if target.exists():
            with ZipFile(target) as prev:
                if set(prev.namelist())!={NAME+'/'+name for name in FILES}:raise FileExistsError(target)
        archive.replace(target)
        print('Staged and verified',len(FILES),'files',target.name,flush=True)
        return target

def check(archive):
    if os.name!='nt':raise SystemExit('Use Windows for the launcher check')
    with tempfile.TemporaryDirectory(dir=CHECK,prefix='新 路径 ') as clean:
        with ZipFile(archive) as z:z.extractall(clean)
        folder=Path(clean)/NAME
        env=os.environ.copy()
        if (CHECK/'wheels').is_dir():
            env.update(PIP_NO_INDEX='1',PIP_FIND_LINKS=(CHECK/'wheels').as_uri())
        def run(cmd,timeout=120):
            result=subprocess.run(cmd,cwd=folder,env=env,capture_output=True,timeout=timeout)
            print(cmd[0],result.returncode,flush=True)
            if result.returncode:
                print(result.stdout[-1000:],result.stderr[-1000:])
                raise RuntimeError(cmd)
            return result.stdout.decode('utf8','replace')
        run(['cmd.exe','/d','/c',r'.\Install-Office.cmd','test'])
        print(run(['cmd.exe','/d','/c',r'.\Start-Office.cmd','--diagnose']))
        print(run(['cmd.exe','/d','/c',r'.\Start-Office.cmd','--no-browser','--port','0','--smoke-test']))
        run([str(folder/'.venv/Scripts/python.exe'),'-X','utf8','-B','-m','unittest','discover','-s','tests'])
        run(['node','tests/engine.cjs'])
        print('PASS clean path including Chinese and spaces, installation, HTTP & offline regression',flush=True)

if __name__=='__main__':
    result=build()
    if '--check' in sys.argv:check(result)
