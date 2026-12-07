"""Static review of the exact R192 distribution; no imports from wheels or installation."""
import ast
import hashlib
import io
import json
import pathlib
import zipfile
from collections import Counter
from email.parser import BytesParser

PIN = '4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6'
POSIX_MODULES = {'fcntl','pwd','grp','termios','resource','pty','posix','syslog','spwd','nis','crypt'}
POSIX_NAMES = {'os.getuid','os.geteuid','os.getgid','os.getegid','os.getgroups','os.setuid','os.setgid','os.setgroups','os.chown','os.fchown','os.lchown','os.fork','os.forkpty','os.setsid','os.killpg','os.getpgid','os.getpgrp','os.setpgid','os.O_NOFOLLOW','os.O_DIRECTORY','os.O_NONBLOCK','os.openpty','socket.AF_UNIX','socket.SO_PEERCRED','socket.SCM_RIGHTS','signal.SIGKILL','signal.SIGSTOP','signal.SIGUSR1','signal.SIGUSR2','asyncio.start_unix_server','asyncio.open_unix_connection'}
REVIEW_NAMES = {'os.chmod','os.fchmod','os.stat','os.lstat','os.open','os.replace','os.link','os.symlink','os.readlink','os.fsync','os.kill','subprocess.Popen','subprocess.run','signal.SIGTERM','socket.socket','socket.socketpair','pathlib.PosixPath'}
LINUX_STRINGS = ('/proc/','/etc/','/run/','/var/run/','/dev/','/usr/bin/','/bin/sh','/bin/bash','systemctl','unshare','seccomp','SO_PEERCRED')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def inspect_source(filename, data):
    tree = ast.parse(data, filename=filename)
    aliases = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                aliases[a.asname or a.name.split('.')[0]] = a.name if a.asname else a.name.split('.')[0]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            for a in node.names:
                aliases[a.asname or a.name] = node.module + '.' + a.name
    def dotted(n):
        if isinstance(n, ast.Name):
            return aliases.get(n.id,n.id)
        if isinstance(n, ast.Attribute):
            p = dotted(n.value)
            return p + '.' + n.attr if p else ''
        return ''
    findings = set()
    for node in ast.walk(tree):
        line = getattr(node,'lineno',0)
        if isinstance(node, (ast.Import,ast.ImportFrom)):
            modules = [a.name for a in node.names] if isinstance(node,ast.Import) else [node.module or '']
            for m in modules:
                if m.split('.')[0] in POSIX_MODULES:
                    findings.add(('posix_import',m,line))
        elif isinstance(node,(ast.Attribute,ast.Name)):
            name=dotted(node)
            if name in POSIX_NAMES: findings.add(('platform_api',name,line))
            elif name in REVIEW_NAMES: findings.add(('semantics_review',name,line))
        elif isinstance(node,ast.Constant) and isinstance(node.value,str):
            for marker in LINUX_STRINGS:
                if marker in node.value:
                    findings.add(('linux_literal',marker,line))
    return [{'kind':k,'symbol':s,'line':l} for k,s,l in sorted(findings,key=lambda x:(x[2],x[0],x[1]))]

def scan_zip(z, name):
    report=[]
    files=[n for n in z.namelist() if n.endswith('.py') and not n.endswith('/')]
    for n in sorted(files):
        findings=inspect_source(n,z.read(n))
        if findings: report.append({'file':n,'findings':findings})
    counts=Counter(f['kind'] for r in report for f in r['findings'])
    return {'name':name,'python_files':len(files),'counts':dict(counts),'files_with_findings':report}

def main():
    archive=pathlib.Path('R192.zip').read_bytes()
    assert len(archive)==372858 and sha(archive)==PIN
    expected=json.loads(pathlib.Path('expected.json').read_text())
    reports=[]
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        names=z.namelist()
        assert len(names)==len(set(names))
        for entry in expected:
            name=entry['filename']
            matches=[n for n in names if n.endswith('/wheels/'+name)]
            assert len(matches)==1,name
            raw=z.read(matches[0])
            assert sha(raw)==entry['sha256'],name
            with zipfile.ZipFile(io.BytesIO(raw)) as wheel:
                assert len(wheel.namelist())==len(set(wheel.namelist()))
                meta=[n for n in wheel.namelist() if n.endswith('.dist-info/METADATA')]
                assert len(meta)==1
                msg=BytesParser().parsebytes(wheel.read(meta[0]))
                r=scan_zip(wheel,name)
                r.update(sha256=entry['sha256'],distribution=msg['Name'],version=msg['Version'],requires_dist=msg.get_all('Requires-Dist',[]))
                reports.append(r)
        app=[n for n in names if '/kit/app/' in ('/'+n) and n.endswith('.py')]
        extra=[n for n in names if ('/'+n).endswith('/kit/install.py') or ('/'+n).endswith('/kit/watchdog-r178.py')]
        assert app and len(extra)==2
        external=[]
        for n in sorted(app+extra):
            f=inspect_source(n,z.read(n))
            if f: external.append({'file':n,'findings':f})
    result={'archive_sha256':PIN,'wheels':reports,'external_python_files':len(app+extra),'external_findings':external,'installed':False,'executed_product':False,'scope':'AST heuristic; matches may be conditional, dead code or tests; absence is not portability certification'}
    print('AUDIT_SUMMARY '+json.dumps({'wheels':[{k:v for k,v in r.items() if k!='files_with_findings'} for r in reports],'external_python_files':len(app+extra),'external_counts':dict(Counter(f['kind'] for r in external for f in r['findings']))},sort_keys=True),flush=True)
    # Per-file records on separate lines to keep log lines bounded.
    for r in reports:
        for f in r['files_with_findings']:
            print('AUDIT_FILE '+json.dumps({'component':r['name'],**f},sort_keys=True),flush=True)
    for f in external:
        print('AUDIT_FILE '+json.dumps({'component':'external-app-and-installer',**f},sort_keys=True),flush=True)
    print('AUDIT_PASS 12 wheel hashes checked; static AST only',flush=True)

if __name__=='__main__':
    main()
