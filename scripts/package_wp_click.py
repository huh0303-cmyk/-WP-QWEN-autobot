"""Produce a reproducible staff installation ZIP without credentials or source maps."""
from pathlib import Path
import hashlib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FILES = ['manifest.json', 'background.js', 'panel.html', 'panel.css', 'panel.js', 'INSTALL_KO.md']


def main():
    source = ROOT / 'extensions/london-wp-click'
    output = ROOT / 'artifacts/london-wp-click-0.1.0.zip'
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in FILES:
            info = zipfile.ZipInfo('london-wp-click/' + name, date_time=(2026, 12, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, (source / name).read_bytes())
    print(str(output))
    print('SHA256: ' + hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
