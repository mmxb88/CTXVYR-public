"""CTXVYR R192 fixed synthetic Windows router demonstration."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import sys

ROOT=Path(__file__).resolve().parent
ARCHIVE_HASH='4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6'
EXPECTED_FILES=frozenset((
    'LICENSE','README.md','windows-integrated-router-evidence.json','demo_windows.py',
    'windows_path_policy.py','windows_handle_probe.py','windows_acl_probe.py',
    'windows_acl_policy.py','windows_identity.py','windows_named_pipe.py',
    'windows_ipc_frame.py','windows_framed_pipe.py','windows_session_supervisor.py',
    'windows_job_object.py','test_real_router_r192.py','windows_router_launcher.py',
    'windows_router_worker.py','test_windows_router_worker.py',
))

def verify_files():
    if sys.platform!='win32' or sys.version_info[:2]!=(3,13) or sys.maxsize<=2**32 or platform.machine().upper() not in ('AMD64','X86_64'):
        raise ValueError('Windows x64 / CPython 3.13 required')
    manifest=ROOT/'SHA256SUMS.txt'
    if manifest.is_symlink() or manifest.stat().st_size>8192:
        raise ValueError('invalid manifest')
    if {p.name for p in ROOT.iterdir()} != EXPECTED_FILES|{'SHA256SUMS.txt','R192.zip'}:
        raise ValueError('unexpected or missing files')
    seen=set()
    for line in manifest.read_text(encoding='ascii').splitlines():
        digest,name=line.split('  ',1)
        if name not in EXPECTED_FILES or name in seen or len(digest)!=64:
            raise ValueError('invalid manifest entry')
        path=ROOT/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size>1024*1024:
            raise ValueError('invalid kit file')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError('kit file digest mismatch')
        seen.add(name)
    if seen!=EXPECTED_FILES:
        raise ValueError('incomplete manifest')
    archive=ROOT/'R192.zip'
    if archive.is_symlink() or not archive.is_file() or archive.stat().st_size!=372858 or hashlib.sha256(archive.read_bytes()).hexdigest()!=ARCHIVE_HASH:
        raise ValueError('original R192 archive digest mismatch')

def execute(mode):
    sys.path.insert(0,str(ROOT))
    import windows_router_launcher as launcher
    import windows_session_supervisor as session
    import windows_identity as identity
    import windows_framed_pipe as pipe
    import windows_router_worker as router
    row={'key':'region','status':'available','value':'Quebec'}
    if mode=='lookup':
        request={'op':'direct','keys':['region','budget','absent']}
        expected={'results':[row,{'key':'budget','status':'available','value':'synthetic-only'},
                            {'key':'absent','status':'missing','value':None}],
                  'action_authorized':False}
    else:
        correct=mode=='verify-correct'
        request={'op':'verify','keys':['region'],'candidate':{
            'results':[row if correct else dict(row,value='invented')],
            'action_authorized':False}}
        expected=request['candidate'] if correct else None
    owner=identity.current_user_sid()
    key=secrets.token_bytes(32)
    with pipe.server(owner,key,timeout=5) as (name,auth):
        with launcher.launch(name,os.getpid(),session.BOOT+key) as (worker,pid):
            ch=auth()
            session.peer_pid(ch,pid,True)
            limits=worker.read_limits()
            if limits!={'active_process_limit':1,'job_memory_bytes':268435456,'kill_on_close':True,'sandbox_verified':False}:
                raise ValueError('unexpected job limits')
            ch.send(router.compact(request))
            result=json.loads(ch.receive(),object_pairs_hook=router.unique,parse_constant=router.bad_constant)
            session.peer_pid(ch,pid,True)
            if result!={'status':'accepted' if expected is not None else 'rejected',
                        'response':expected,'action_authorized':False,'journal_unchanged':True}:
                raise ValueError('unexpected worker result')
            ch.send(b'close')
            if worker.wait(5)!=0:
                raise ValueError('worker exit failure')
            return {'demo':mode,'result':result,'job_limits':limits,
                    'synthetic_only':True,'full_windows_qualification':False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('lookup','verify-correct','verify-incorrect'))
    args=p.parse_args()
    try:
        if not sys.flags.isolated or not sys.dont_write_bytecode:
            raise ValueError('run with -I -B')
        verify_files()
        print(json.dumps(execute(args.mode),sort_keys=True,ensure_ascii=True))
        return 0
    except (ValueError,OSError,TimeoutError,RuntimeError,ImportError):
        print('Demo refused or failed. Verify exact kit, archive, Python and trusted directory.',file=sys.stderr)
        return 2

if __name__=='__main__':
    raise SystemExit(main())
