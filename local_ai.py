"""Private Windows Ollama process. No discovery of, or fallback to, system servers."""
import ctypes
import os
import json
import re
import socket
import sqlite3
import subprocess
import time
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from ai_install import ROOT, BIN, MODELS, TAGS, VERSION

SMALL, BIG = ['qwen3.5:'+t for t in TAGS]
HOST = '127.0.0.1'
PORT = 11435
HIDDEN = getattr(subprocess,'CREATE_NO_WINDOW',0)

def free_port(wanted=PORT):
    with socket.socket() as sock:
        if os.name=='nt': sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        try:
            sock.bind((HOST,0 if wanted==11434 else wanted))
        except OSError:
            sock.bind((HOST,0))
        return sock.getsockname()[1]

def child_env(port):
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(
        ('OLLAMA_', 'LLAMA_', 'GGML_', 'HIP_', 'ROCR_', 'CUDA_', 'HSA_', 'HF_', 'VULKAN_', 'NVIDIA_'))
        and k.upper() not in ('HTTPS_PROXY','HTTP_PROXY','ALL_PROXY','GITHUB_TOKEN','OPENAI_API_KEY')}
    for key, directory in [('HOME','home'),('USERPROFILE','home'),('APPDATA','home/roaming'),
                           ('LOCALAPPDATA','home/local'),('TEMP','tmp'),('TMP','tmp'),
                           ('OLLAMA_KV_CACHE_DIR','kv'),('OLLAMA_MODELS','models')]:
        path=ROOT/directory
        path.mkdir(parents=True,exist_ok=True)
        env[key]=str(path)
    env.update(OLLAMA_HOST=f'{HOST}:{port}',OLLAMA_NO_CLOUD='1', OLLAMA_NOPRUNE='1',
               OLLAMA_NUM_PARALLEL='1',OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_KEEP_ALIVE='90s',
               OLLAMA_CONTEXT_LENGTH='4096',OLLAMA_FLASH_ATTENTION='1',
               OLLAMA_KV_CACHE_TYPE='q8_0',OLLAMA_MAX_QUEUE='2',OLLAMA_NOHISTORY='1')
    return env

def approved(item):
    model=item.get('name','')
    return (model in (SMALL,BIG) and not item.get('remote_host') and not item.get('remote_model')
            and item.get('digest','').removeprefix('sha256:')==TAGS[model.split(':')[1]])

def ram():
    if os.name!='nt':return None,None
    class Status(ctypes.Structure):
        _fields_=[('length',ctypes.c_uint32),('load',ctypes.c_uint32)]+[(f'v{i}',ctypes.c_uint64) for i in range(7)]
    mem=Status()
    mem.length=ctypes.sizeof(mem)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
        return mem.v0//1048576,mem.v1//1048576
    return None,None

def gpu():
    try:
        path=Path(os.environ.get('WINDIR','C:/Windows'))/'System32/nvidia-smi.exe'
        raw=subprocess.check_output([str(path),'--query-gpu=name,memory.total,memory.free,utilization.gpu',
                                     '--format=csv,noheader,nounits'],creationflags=HIDDEN,timeout=4)
        name,total,free,util=raw.decode().splitlines()[0].split(',')
        return dict(gpu=name.strip(),vram=int(total),free_vram=int(free),gpu_pct=int(util))
    except (ValueError,IndexError,OSError,subprocess.SubprocessError):
        return dict(gpu=None,vram=None,free_vram=None,gpu_pct=None)

def resources():
    cpu=os.getenv('PROCESSOR_IDENTIFIER','unknown')
    if os.name=='nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
                cpu=winreg.QueryValueEx(key,'ProcessorNameString')[0].strip()
        except OSError:pass
    total,free=ram()
    return dict(cpu=cpu,threads=os.cpu_count(),ram=total,free_ram=free,**gpu())

def choose(complex_task,available,free_ram,free_vram,warm):
    if not set(available).intersection((SMALL,BIG)):
        raise ValueError('未找到获准的本地模型，请先运行 Install-AI.cmd')
    # Loading 4B consumes several GiB including the CPU portion. Use a lower
    # threshold only when that allocation is already resident.
    threshold=1800 if warm==BIG else 4200
    low=(free_ram is not None and free_ram<threshold)
    if complex_task and BIG in available and not low:return BIG,'复杂任务'
    if warm==BIG and BIG in available and not low:return BIG,'复用已加载模型'
    if SMALL in available:return SMALL,'内存压力降级' if low else '轻量任务'
    return BIG,'仅 4B 已就绪'

def complex_request(text,who,steps,sources):
    return (steps>1 or len(text)>240 or bool(sources) or
            bool(re.search(r'综合|方案|协作|审核|复核|依赖|代码|编写|讲稿|设计|推理|debug|review|python|plan|presentation',text,re.I)))

def job_handle(proc):
    """Kill only descendants of this private process if the launcher disappears."""
    if os.name!='nt':return
    from ctypes import wintypes as w
    dll=ctypes.WinDLL('kernel32',use_last_error=True)
    dll.CreateJobObjectW.restype=w.HANDLE
    handle=dll.CreateJobObjectW(None,None)
    if not handle:raise ctypes.WinError(ctypes.get_last_error())
    handle=w.HANDLE(handle)
    limits=ctypes.create_string_buffer(144 if ctypes.sizeof(ctypes.c_void_p)==8 else 112)
    ctypes.c_uint32.from_buffer(limits,16).value=0x2000
    if not dll.SetInformationJobObject(handle,9,ctypes.byref(limits),ctypes.sizeof(limits)) or not dll.AssignProcessToJobObject(handle,w.HANDLE(int(proc._handle))):
        err=ctypes.get_last_error()
        dll.CloseHandle(handle)
        raise ctypes.WinError(err)
    return handle

class Service:
    def __init__(self):
        self.proc=self.handle=self.owner=None
        self.port=None
        self.error='独立 Ollama 未启动'
        self.hw={}
        self.last_hw=0
        self.last_model=None
        self.last_time=0

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def hardware(self,refresh=False):
        if refresh or time.monotonic()-self.last_hw>12:
            self.hw=resources()
            self.last_hw=time.monotonic()
        return self.hw

    def start(self):
        if self.alive():return
        self.last_model=None
        self.last_time=self.last_hw=0
        exe=BIN/'ollama.exe'
        if not exe.is_file():
            self.error='请运行 Install-AI.cmd 安装本项目的独立模型'
            return
        try:
            self.owner=sqlite3.connect(ROOT/'instance.lock',timeout=0,check_same_thread=False)
            self.owner.execute('BEGIN EXCLUSIVE')
            self.port=free_port()
            with (ROOT/'server.log').open('ab') as log:
                self.proc=subprocess.Popen([str(exe),'serve'],cwd=BIN,env=child_env(self.port),
                                           stdin=subprocess.DEVNULL,stdout=log,stderr=log,creationflags=HIDDEN)
            self.handle=job_handle(self.proc)
            deadline=time.monotonic()+35
            while self.alive() and time.monotonic()<deadline:
                conn=HTTPConnection(HOST,self.port,timeout=1)
                try:
                    conn.request('GET','/api/version')
                    if json.loads(conn.getresponse().read(4096)).get('version')==VERSION and self.alive():
                        if os.name=='nt':
                            table=subprocess.check_output(['netstat.exe','-ano','-p','tcp'],creationflags=HIDDEN,timeout=6)
                            if not any(len(r)>=5 and r[1]==f'{HOST}:{self.port}' and r[-1]==str(self.proc.pid)
                                       for r in (line.split() for line in table.decode(errors='replace').splitlines())):
                                raise RuntimeError('无法验证独立 Ollama 端口归属')
                        self.error=''
                        return
                except (OSError,HTTPException,ValueError):pass
                finally:conn.close()
                time.sleep(.25)
            raise RuntimeError('独立 Ollama 启动失败，请看 .orbit-ai/server.log')
        except Exception as e:
            self.error='独立环境已在使用' if isinstance(e,sqlite3.OperationalError) else str(e)
            self.close()

    def close(self):
        if self.handle:
            ctypes.windll.kernel32.CloseHandle(self.handle)
            self.handle=None
        if self.alive():
            self.proc.terminate()
            self.proc.wait(10)
        if self.owner:
            self.owner.close()
            self.owner=None
    def __enter__(self):
        self.start()
        if not self.alive():raise RuntimeError(self.error)
        return self
    def __exit__(self,*_):self.close()

SERVICE=Service()
