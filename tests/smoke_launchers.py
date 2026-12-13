import os
import sys
import tempfile
import subprocess
import json
import datetime
from pathlib import Path
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='gh-e2e-') as td:
 d=Path(td)
 exe=d/'bin'; exe.mkdir()
 shim='''#!PYTHON
import sys,os,json
from pathlib import Path
name=Path(sys.argv[0]).name
a=sys.argv[1:]
if a==['--version']: print('gh version 2.103.3' if name=='gh' else 'git version 2.46.0'); sys.exit(0)
if name=='gh':
 if a[:3]==['auth','login','--help']: print('--expiring'); sys.exit(0)
 if a[:2]==['auth','status']: print(os.environ['FAKE_STATUS']); sys.exit(0)
 if a[:2]==['config','get']:
  if a[2] in ['api_host','http_unix_socket']: sys.exit(1)
  print('enabled' if a[2]=='expiring_credentials' else 'https'); sys.exit(0)
 if a[0]=='api': print(json.dumps({'private':True,'pull':True,'full_name':'pilot/private'})); sys.exit(0)
if name=='git':
 if '--get-all' in a: sys.stdout.write('\\0!'+str(Path(sys.argv[0]).parent/'gh')+' auth git-credential\\0'); sys.exit(0)
 if '--get-regexp' in a: sys.exit(1)
 if 'ls-remote' in a: print('PRIVATE_REF_SENTINEL'); sys.exit(0)
print('UNEXPECTED',a); sys.exit(99)
'''.replace('PYTHON',sys.executable)
 for name in ('gh','git'):
  (exe/name).write_text(shim); (exe/name).chmod(0o755)
 env={k:v for k,v in os.environ.items() if not k.startswith(('GH_','GITHUB_','GIT_'))}
 env['PATH']=str(exe)+os.pathsep+env['PATH']
 env['FAKE_STATUS']=json.dumps({'hosts':{'github.com':[{'state':'success','active':True,'login':'pilot','refreshable':True,'tokenSource':'keyring','token':'AUTH_SENTINEL','tokenExpiresAt':(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=2)).isoformat()}]}})
 p=subprocess.run(['bash',str(root/'verify-gh-auth.sh'),'--repo','pilot/private','--user','pilot','--log-dir',str(d/'logs')],env=env,text=True,capture_output=True)
 assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
 logs=''.join(f.read_text() for f in (d/'logs').rglob('*') if f.is_file())
 assert 'AUTH_SENTINEL' not in logs and 'PRIVATE_REF_SENTINEL' not in logs
 print('PASS: full shell-to-engine verification with mock executables; private output excluded')
 env['GH_TOKEN']='TOKEN_OVERRIDE_SENTINEL'
 p=subprocess.run(['bash',str(root/'verify-gh-auth.sh'),'--log-dir',str(d/'logs2')],env=env,text=True,capture_output=True)
 assert p.returncode==11,(p.returncode,p.stdout,p.stderr)
 assert 'TOKEN_OVERRIDE_SENTINEL' not in p.stdout+p.stderr
 print('PASS: environment token rejected, exit 11 propagated, value not emitted')
