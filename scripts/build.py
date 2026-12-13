"""Build standalone release assets. No installation or GitHub writes."""
import hashlib
import html
import json
import re
import shutil
import zipfile
from pathlib import Path

import markdown2

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
if not re.fullmatch(r'\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?', VERSION):
    raise SystemExit('Invalid VERSION')
BUILD, DIST = ROOT / 'build', ROOT / 'dist'
for directory in (BUILD, DIST):
    if directory.is_symlink():
        raise SystemExit('Refusing generated-directory symlink: ' + str(directory))
    if directory.exists():
        shutil.rmtree(directory)
    directory.mkdir()
CSS = (ROOT / 'packaging/style.css').read_text(encoding='utf-8')

def read(path):
    return path.read_text(encoding='utf-8')


def write(path, text):
    # UTF-8 with LF line endings on every OS, so a Windows build matches a Linux build.
    path.write_bytes(text.encode('utf-8'))


def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

def archive(path, files):
    # Fixed ZIP timestamp and deterministic ordering for reproducible builds.
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(files):
            name = f.relative_to(BUILD).as_posix()
            info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o100755 if f.suffix == '.sh' else 0o100644) << 16
            z.writestr(info, f.read_bytes())

all_files = []
for osname in ('Linux', 'Mac', 'Windows'):
    dest = BUILD / osname
    (dest / 'lib').mkdir(parents=True)
    copy(ROOT / 'src/shared/setup.py', dest / 'lib/setup.py')
    for f in (ROOT / 'src' / osname).iterdir():
        target = dest / ('lib/' + f.name if f.name == 'Launch-GhSetup.ps1' else f.name)
        copy(f, target)
    if osname != 'Windows':
        for f in (ROOT / 'src/posix').iterdir():
            copy(f, dest / ('lib/' + f.name if f.name == 'launch.sh' else f.name))
    for f in (ROOT / 'docs/shared').iterdir():
        copy(f, dest / 'docs' / f.name)
    for f in (ROOT / 'docs' / osname).iterdir():
        target = dest / f.name if f.name == 'QUICK_START.md' else dest / 'docs' / f.name
        content = read(f).replace('../shared/', '')
        if f.name == 'QUICK_START.md':
            # Source links are relative to docs/<OS>; package links target docs/.
            content = re.sub(r'\]\(([^:)]+\.md)\)', r'](docs/\1)', content)
        target.parent.mkdir(parents=True, exist_ok=True)
        write(target, content)
    copy(ROOT / 'packaging/templates' / osname / 'README.md', dest / 'README.md')
    copy(ROOT / 'CHANGELOG.md', dest / 'CHANGELOG.md')
    copy(ROOT / 'tests/test_setup.py', dest / 'tests/test_setup.py')
    if osname != 'Windows':
        copy(ROOT / 'tests/smoke_launchers.py', dest / 'tests/smoke_launchers.py')
    write(dest / 'VERSION', VERSION + '\n')
    for md in dest.rglob('*.md'):
        text = read(md).replace('{{VERSION}}', 'v' + VERSION)
        write(md, text)
        body = markdown2.markdown(text, extras=['tables', 'fenced-code-blocks'])
        # Offline HTML navigation uses the paired rendered documents.
        body = re.sub(r'href="([^":]+)\.md"', r'href="\1.html"', body)
        title = text.splitlines()[0].lstrip('# ')
        quick = '../QUICK_START.html' if md.parent.name == 'docs' else 'QUICK_START.html'
        write(md.with_suffix('.html'), '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + html.escape(title) + '</title><style>' + CSS + '</style></head><body><main><nav><a href="' + quick + '">Quick start</a> · ' + osname + ' · ' + VERSION + '</nav>' + body + '</main></body></html>')
    files = sorted(f for f in dest.rglob('*') if f.is_file())
    manifest = dest / 'SHA256SUMS.txt'
    write(manifest, ''.join(hashlib.sha256(f.read_bytes()).hexdigest() + '  ' + f.relative_to(dest).as_posix() + '\n' for f in files))
    files.append(manifest)
    all_files.extend(files)
    archive(DIST / ('GH_CLI_' + osname + '.zip'), files)
archive(DIST / 'GH_CLI_Workstation_Setup.zip', all_files)
assets = sorted(DIST.glob('*.zip'))
metadata = {'version': VERSION, 'tag': 'v' + VERSION, 'channel': 'prerelease' if '-' in VERSION else 'stable',
            'assets': [{'file': p.name, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in assets]}
write(DIST / 'release-metadata.json', json.dumps(metadata, indent=2) + '\n')
checksummed = assets + [DIST / 'release-metadata.json']
write(DIST / 'SHA256SUMS.txt', ''.join(hashlib.sha256(f.read_bytes()).hexdigest() + '  ' + f.name + '\n' for f in checksummed))
print('Built ' + VERSION + ': ' + ', '.join(p.name for p in assets))
