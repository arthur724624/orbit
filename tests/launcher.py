"""Start the actual .cmd with an isolated queue. Never kill or probe a pre-existing service."""
from pathlib import Path
import socket, subprocess, json, time, os

ROOT=Path(__file__).resolve().parents[1]
def run():
    if os.name!='nt':raise SystemExit('Windows required')
    folder=ROOT/'docs/evidence/rc6'/str(time.time_ns()//1000000)
    folder.mkdir(parents=True,exist_ok=True)
    for occupied in (False,True):
        with socket.socket() as s:
            if occupied:
                try:
                    s.bind(('127.0.0.1',11435))
                    s.listen()
                except OSError:pass
            res=subprocess.run(['cmd.exe','/d','/c',r'.\Start-Office.cmd','--no-browser','--port','0','--smoke-test','--require-ai'],
                               capture_output=True,cwd=ROOT,timeout=100)
            text=(res.stdout+res.stderr).decode('utf8','replace')
            (folder/('fallback.txt' if occupied else 'start.txt')).write_text(text,encoding='utf8')
            print(res.returncode,text,flush=True)
            assert res.returncode==0
            status=json.loads(next(line for line in text.splitlines() if line.startswith('{"port"')))
            assert status['connected'] and not status['cloud'] and len(status['models'])==2
            assert status['port']!=11434 and (not occupied or status['port']!=11435)
    print('PASS',folder)

if __name__=='__main__':run()