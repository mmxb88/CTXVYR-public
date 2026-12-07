"""Fixed synthetic R192 router worker; no user-controlled file paths or actions.

Uses two exact release wheels. Only direct/verify requests against a fresh
synthetic journal. Not a general engine service or security boundary.
"""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import windows_framed_pipe as pipe
import windows_identity as identity
import windows_session_supervisor as session
import test_real_router_r192 as fixture

MAX_REQUEST=2048
KEYS=frozenset(('region','budget','absent'))
REJECTED={'status':'rejected','response':None,'action_authorized':False}


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key]=value
    return result


def bad_constant(value):
    raise ValueError('nonfinite JSON')


def parse_request(raw):
    if type(raw) is not bytes or not 0<len(raw)<=MAX_REQUEST:
        raise ValueError('request size')
    obj=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=bad_constant)
    if type(obj) is not dict or type(obj.get('op')) is not str:
        raise ValueError('request schema')
    op=obj['op']
    if op not in ('direct','verify') or set(obj)!=({'op','keys'} if op=='direct' else {'op','keys','candidate'}):
        raise ValueError('unsupported request')
    keys=obj['keys']
    if type(keys) is not list or not 1<=len(keys)<=3 or any(type(k) is not str or k not in KEYS for k in keys) or len(set(keys))!=len(keys):
        raise ValueError('invalid keys')
    if op=='verify' and (type(obj['candidate']) is not dict or set(obj['candidate'])!={'results','action_authorized'}):
        raise ValueError('candidate schema')
    return obj


def compact(obj):
    return json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')


def dispatch(client,raw):
    try:
        request=parse_request(raw)
    except (ValueError,TypeError,RecursionError):
        return REJECTED.copy()
    keys=request['keys']
    if request['op']=='direct':
        result=client.direct(fixture.AS_OF,keys)
    else:
        handle,prepared=client.prepare(fixture.AS_OF,keys)
        if handle is None or prepared.get('status')!='prepared':
            return REJECTED.copy()
        result=client.verify(handle,compact(request['candidate']).decode('ascii'))
    if result.get('status')!='accepted' or result.get('action_authorized') is not False:
        return REJECTED.copy()
    response=result.get('response')
    if type(response) is not dict or response.get('action_authorized') is not False:
        return REJECTED.copy()
    return {'status':'accepted','response':response,'action_authorized':False}


def worker_main():
    if len(sys.argv)!=3:
        return 64
    name,parent=sys.argv[1:]
    try:
        parent=int(parent)
        key=session.read_bootstrap(sys.stdin.buffer)
        owner=identity.current_user_sid()
        with tempfile.TemporaryDirectory(prefix='r192-fixed-router-') as tmp:
            root=Path(tmp).resolve()
            # Fixed, operator-staged public archive; no paths from requests.
            fixture.stage(session.ROOT/'R192.zip',root)
            from aco.journal import Journal
            from ctxvyr_router import ReadOnlyClient
            journal_root=root/'journal'
            with Journal(journal_root,fixture.PROJECT) as journal:
                if journal.commit('fixture-1',[fixture.constraint('c1','region','Quebec'),
                      fixture.constraint('c2','budget','synthetic-only')])!=2:
                    raise ValueError('fixture admission')
            db=next(journal_root.glob('*.sqlite3'))
            before=hashlib.sha256(db.read_bytes()).digest()
            client=ReadOnlyClient(journal_root,fixture.PROJECT)
            with pipe.client(name,owner,key,timeout=5) as channel:
                session.peer_pid(channel,parent,False)
                raw=channel.receive()
                result=dispatch(client,raw)
                if hashlib.sha256(db.read_bytes()).digest()!=before:
                    raise ValueError('journal changed')
                result['journal_unchanged']=True
                encoded=compact(result)
                if len(encoded)>4096:
                    raise ValueError('response too large')
                channel.send(encoded)
                if channel.receive()!=b'close':
                    return 65
        return 0
    except (ValueError,OSError,TimeoutError,RuntimeError):
        return 66
