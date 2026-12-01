"""Build the standalone Windows installer ZIP. Never includes local credentials."""
from pathlib import Path
import hashlib
import zipfile

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'apps/london_web_publisher'
FILES=['app.py','vault.py','browser_ai.py','publishing.py','requirements.txt',
       'INSTALL.bat','RUN.bat','setup.ps1','run.ps1','README_KO.md','site_choices.json',
       'static/index.html','static/style.css','static/app.js','native_host.py','extension_id.txt']


def main():
    output=ROOT/'artifacts/London-Chrome-Publisher-0.3.0.zip'
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as archive:
        for name in FILES:
            data=(SOURCE/name).read_bytes()
            if name.endswith('.ps1'):
                # Windows PowerShell 5.1 requires a BOM for Korean Unicode source.
                data=b'\xef\xbb\xbf'+data.removeprefix(b'\xef\xbb\xbf')
            if name.endswith(('.bat','.ps1')):
                data=data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
            info=zipfile.ZipInfo('London-Web-Publisher/'+name,date_time=(2026,12,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,data)
        for file in sorted((ROOT/'extensions/london-local-launcher').iterdir()):
            if file.is_file():
                archive.writestr('London-Chrome-Extension/'+file.name,file.read_bytes())
    print(output)
    print('SHA256 '+hashlib.sha256(output.read_bytes()).hexdigest())


if __name__=='__main__':
    main()
