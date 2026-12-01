"""Chrome native messaging host. No credentials or jobs enter the extension."""
import json,struct,subprocess,sys
from pathlib import Path

def main():
    header=sys.stdin.buffer.read(4)
    if len(header)!=4:return
    size=struct.unpack('<I',header)[0]
    if size>4096:return
    try:
        message=json.loads(sys.stdin.buffer.read(size))
        if message!={'action':'open'}:raise ValueError('Unsupported action')
        script=Path(__file__).resolve().with_name('run.ps1')
        result=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-WindowStyle','Hidden','-File',str(script),'-InstallRoot',str(script.parent)],capture_output=True,timeout=100,creationflags=0x08000000)
        reply={'ok':result.returncode==0}
        if not reply['ok']:reply['error']='Local launcher failed; run INSTALL.bat.'
    except Exception:
        reply={'ok':False,'error':'Local launcher failed; run INSTALL.bat.'}
    data=json.dumps(reply).encode('utf-8')
    sys.stdout.buffer.write(struct.pack('<I',len(data))+data);sys.stdout.buffer.flush()
if __name__=='__main__':main()
