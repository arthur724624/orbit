"""Orbit Office • local launcher. Python 3.10+, standard library only."""
from __future__ import annotations

import argparse
import json
import sys
import sqlite3
from runtime import Queue
import webbrowser
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

WEB = Path(__file__).resolve().parent / "web"
ASSETS = {
    "index.html": "text/html; charset=utf-8",
    "style.css": "text/css; charset=utf-8",
    "orbit.svg": "image/svg+xml",
    **{p: "text/javascript; charset=utf-8" for p in
       ["vendor/three.min.js", "app.js", "engine.js", "office.js", "workspace.js", "ai.js"]},
    "vendor/THREE-LICENSE.txt": "text/plain; charset=utf-8",
}
GENERATION = Lock()


from local_ai import SERVICE, PORT
from inference import ModelError, names as list_models, infer, status as model_status

def generate(data):
    for field,limit in (('system',1800),('prompt',18000),('model',180)):
        value=data.get(field)
        if not isinstance(value,str) or not value.strip() or len(value)>limit:
            raise ValueError('请求格式无效或超过长度限制')
    return infer(data)

def reconnect():
    with GENERATION:
        if not SERVICE.alive():
            SERVICE.close()
            SERVICE.start()
        return model_status()

class Office(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, status, data, mime="application/json; charset=utf-8", filename=None):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", mime)
            if filename:
                self.send_header("Content-Disposition",f'attachment; filename="{filename}"')
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def allowed(self, api=False):
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != host:
            return False
        if self.headers.get("Origin", "http://" + host) != "http://" + host:
            return False
        if api:
            return (self.headers.get("X-Orbit") == "1" and
                    self.headers.get("Sec-Fetch-Site", "same-origin") == "same-origin")
        return True

    def do_GET(self):
        path = urlsplit(self.path).path
        if not self.allowed(path.startswith("/api/")):
            return self.reply(403, {"error": "仅允许来自本机办公室的请求。"})
        if path == "/api/ai":
            return self.reply(200,model_status())
        if path == "/api/models":
            try:
                return self.reply(200, {"models": list_models()})
            except ModelError as err:
                return self.reply(503, {"error": str(err)})
        file = path.removeprefix("/") or "index.html"
        if file not in ASSETS or not (WEB / file).is_file():
            return self.reply(404, {"error": "文件不存在。"})
        raw = (WEB / file).read_bytes()
        if file == "index.html":
            raw = raw.replace(b"<head>", b'<head><meta name="orbit-local" content="1">', 1)
        return self.reply(200, raw, ASSETS[file])

    def do_POST(self):
        if not self.path.startswith("/api/") or not self.allowed(True):
            return self.reply(403, {"error": "仅允许来自本机办公室的请求。"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            limit=12_000_000 if self.path in ("/api/submit","/api/preview","/api/action") else 100_000
            if self.headers.get_content_type() != "application/json" or not 0 < n <= limit:
                raise ValueError
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict):
                raise ValueError
            if self.path=="/api/reconnect":
                if not getattr(self.server,'ai_enabled',False):
                    return self.reply(403,{"error":"本次启动仅提供工具。"})
                if data:raise ValueError("不允许指定外部服务")
                return self.reply(200,reconnect())
            if self.path=="/api/download":
                name,raw=self.server.queue.download(data["project"],data["id"],data["file"])
                return self.reply(200,raw,"application/octet-stream",name)
            if self.path != "/api/run":
                return self.reply(200,self.server.queue.api(self.path[5:],data))
            if not GENERATION.acquire(blocking=False):
                return self.reply(409, {"error": "本机上一个请求尚未结束，请稍后在任务板继续。"})
            try:
                answer = generate({k:data.get(k) for k in ("system","model","prompt")})
            finally:
                GENERATION.release()
            return self.reply(200, {"text": answer})
        except (TypeError, ValueError, KeyError, AttributeError) as err:
            return self.reply(400, {"error": str(err) if isinstance(err,ValueError) and str(err) else "请求格式无效或输入过长。"})
        except (OSError,sqlite3.Error):
            return self.reply(500, {"error":"存储失败，请检查目录权限和可用空间。"})
        except ModelError as err:
            return self.reply(503, {"error": str(err)})


def main():
    parser = argparse.ArgumentParser(description="Orbit AI Office")
    parser.add_argument("--no-ai", action="store_true",help="Only use tools, do not start the private engine")
    parser.add_argument("--port", type=int, default=8927)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--data-dir", type=Path, default=WEB.parent/".orbit")
    parser.add_argument("--test-clock",help="ISO local time for isolated tests only")
    parser.add_argument("--diagnose",action="store_true")
    parser.add_argument("--smoke-test",action="store_true",help="Start isolated HTTP service, check assets and queue, then exit")
    parser.add_argument("--require-ai",action="store_true",help="In smoke tests, also start and verify both private models")
    args = parser.parse_args()
    if args.require_ai and (not args.smoke_test or args.no_ai):parser.error("--require-ai needs --smoke-test, without --no-ai")
    if args.diagnose:
        import subprocess, socket, importlib.util, tempfile
        print("Orbit Office v1.0-rc6 | Python",sys.version.split()[0])
        missing=[m for m in ("docx","pptx","openpyxl","xlsxwriter","icalendar","pypdf","tzdata","defusedxml") if not importlib.util.find_spec(m)]
        print("Dependencies:",missing or "OK")
        if not args.no_ai:
            SERVICE.start()
            print("Private AI:",model_status())
            SERVICE.close()
        else: print("Private AI disabled for this run")
        try:
            with socket.socket() as sock:sock.bind(("127.0.0.1",args.port))
            print("Port",args.port,"available")
        except OSError:print("Port busy:",args.port)
        try:
            with tempfile.TemporaryFile(dir=WEB.parent): print("Project writable")
        except OSError: print("Project not writable")
        try:
            print(subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.total,memory.free","--format=csv"],timeout=5).decode())
        except (OSError,subprocess.SubprocessError):print("GPU unknown")
        return
    if args.smoke_test:
        import tempfile
        with tempfile.TemporaryDirectory(dir=WEB.parent) as tmp:
            args.data_dir=Path(tmp)
            if args.require_ai:
                with SERVICE:return serve(args)
            return serve(args)
    try:
        if not args.no_ai:
            SERVICE.start()
            print('Private Ollama:', SERVICE.port if SERVICE.alive() else SERVICE.error,flush=True)
        return serve(args)
    finally:
        SERVICE.close()


def serve(args):
    if args.test_clock and args.data_dir==WEB.parent/".orbit":
        raise ValueError("Use an isolated --data-dir with --test-clock")
    if not all((WEB / name).is_file() for name in ASSETS):
        sys.exit("Missing files. Extract the whole ZIP before launching.")
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Office)
    except OSError:
        sys.exit(f"Port {args.port} unavailable. Close the previous Office or use --port 8928.")
    def run_model(data):
        with GENERATION:
            return generate(data)
    server.ai_enabled=not args.no_ai and (not args.smoke_test or args.require_ai)
    with server, Queue(args.data_dir,run_model,args.test_clock) as server.queue:
        url = f"http://127.0.0.1:{server.server_port}/"
        print("Orbit Office v1.0-rc6 |", url, "| Ctrl+C to stop", flush=True)
        if args.smoke_test:
            from threading import Thread
            worker=Thread(target=server.serve_forever,daemon=True)
            worker.start()
            try:
                conn=HTTPConnection("127.0.0.1",server.server_port,timeout=10)
                for asset in ASSETS:
                    conn.request("GET","/"+asset)
                    response=conn.getresponse()
                    if response.status!=200 or not response.read():raise ValueError(asset)
                conn.request("POST","/api/state",b'{"project":"check"}',{"X-Orbit":"1","Content-Type":"application/json"})
                if json.loads(conn.getresponse().read())["jobs"]!=[]:raise ValueError("Expected an empty queue")
                if args.require_ai:
                    from local_ai import SMALL, BIG
                    conn.request("GET","/api/ai",headers={"X-Orbit":"1"})
                    state=json.loads(conn.getresponse().read())
                    print(json.dumps(state),flush=True)
                    if not state.get("connected") or set(state.get("models",[]))!={SMALL,BIG}:raise ValueError("Private models unavailable")
                print("PASS HTTP assets and isolated queue")
                conn.close()
            finally:
                server.shutdown()
                worker.join()
            return
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    try: main()
    except (sqlite3.Error,OSError,ValueError) as e:sys.exit("Cannot open local data. Check permissions and free space. "+str(e))
