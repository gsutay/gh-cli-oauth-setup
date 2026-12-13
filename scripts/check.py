"""Validate local documentation, standalone layouts and release checksums."""
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()

def links(path):
    text = path.read_text(encoding='utf-8')
    refs = re.findall(r'(?:href|src)="([^"]+)"', text) if path.suffix == '.html' else re.findall(r'\]\(([^)]+)\)', text)
    for ref in refs:
        if ':' in ref or ref.startswith('#'):
            continue
        target = (path.parent / ref.split('#')[0]).resolve()
        assert target.is_relative_to(ROOT), (path, 'link escapes repo', ref)
        assert target.exists(), (path, 'missing link', ref)

for p in list(ROOT.glob('*.md')) + list((ROOT / 'docs').rglob('*.md')):
    links(p)
for osname in ('Linux', 'Mac', 'Windows'):
    package = ROOT / 'build' / osname
    assert (package / 'lib/setup.py').read_bytes() == (ROOT / 'src/shared/setup.py').read_bytes()
    assert (package / 'VERSION').read_text(encoding='utf-8').strip() == VERSION
    assert (package / 'QUICK_START.html').is_file()
    for p in package.rglob('*'):
        if p.suffix in ('.md', '.html'):
            links(p)
        if p.suffix == '.sh':
            subprocess.run(['bash', '-n', str(p)], check=True)
    for line in (package / 'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        checksum, name = line.split('  ', 1)
        assert hashlib.sha256((package / name).read_bytes()).hexdigest() == checksum, name
    with zipfile.ZipFile(ROOT / 'dist' / ('GH_CLI_' + osname + '.zip')) as z:
        assert z.testzip() is None
        assert {name.split('/')[0] for name in z.namelist()} == {osname}
        for name in z.namelist():
            assert z.read(name) == (ROOT / 'build' / name).read_bytes()
for line in (ROOT / 'dist/SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
    checksum, name = line.split('  ', 1)
    assert hashlib.sha256((ROOT / 'dist' / name).read_bytes()).hexdigest() == checksum
assert json.loads((ROOT / 'dist/release-metadata.json').read_text(encoding='utf-8'))['version'] == VERSION
with zipfile.ZipFile(ROOT / 'dist/GH_CLI_Workstation_Setup.zip') as z:
    assert z.testzip() is None
    assert {n.split('/')[0] for n in z.namelist()} == {'Linux', 'Mac', 'Windows'}
print('PASS: source/package links, shell syntax, runtime copies, versions, archives and checksums')
