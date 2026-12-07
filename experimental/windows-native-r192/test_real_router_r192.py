"""Exercise original R192 core and router wheels on a fresh synthetic journal.

No installer, patched package, trust guard override, user data or model call.
"""
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ARCHIVE_HASH='4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6'
WHEELS={
    'ctxvyr-0.1.0a7-py3-none-any.whl':'0d42f0da3315a4cd34f684c08dfa1df6f36baabdf6ae7817c34c931d75296419',
    'ctxvyr_router-0.1.0a1-py3-none-any.whl':'3a1bbf6bbab5855e2daee955677362fc1ddc9f2e31b10ec7a12e878fda97c149',
}
AT='2026-01-01T00:00:00.000000Z'
AS_OF='2026-01-03T00:00:00.000000Z'
PROJECT='r192-windows-synthetic'


def stage(archive,root):
    data=archive.read_bytes()
    if len(data)!=372858 or hashlib.sha256(data).hexdigest()!=ARCHIVE_HASH:
        raise ValueError('archive mismatch')
    with zipfile.ZipFile(io.BytesIO(data)) as outer:
        for filename,digest in WHEELS.items():
            matches=[n for n in outer.namelist() if n.rsplit('/',1)[-1]==filename]
            if len(matches)!=1:
                raise ValueError('wheel not unique')
            wheel=outer.read(matches[0])
            if hashlib.sha256(wheel).hexdigest()!=digest:
                raise ValueError('wheel mismatch')
            target=root/filename
            with target.open('xb') as f:
                f.write(wheel)
            sys.path.insert(0,str(target))
            print('WHEEL',filename,digest,flush=True)


def constraint(ident,key,value):
    return dict(id=ident,key=key,kind='constraint',version=1,at=AT,
                source='synthetic-fixture',value=value,supersedes=None,
                expires=None,evidence=[])


class Router(unittest.TestCase):
    def setUp(self):
        from aco.journal import Journal
        from ctxvyr_router import ReadOnlyClient
        tmp=tempfile.TemporaryDirectory(prefix='r192synthetic-')
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()/'journal'
        with Journal(self.root,PROJECT) as journal:
            self.assertEqual(journal.commit('fixture-1',[
                constraint('c1','region','Quebec'),
                constraint('c2','budget','synthetic-only')]),2)
        self.client=ReadOnlyClient(self.root,PROJECT)
        self.db=next(self.root.glob('*.sqlite3'))
        self.before=hashlib.sha256(self.db.read_bytes()).hexdigest()
        self.addCleanup(self.check_database)

    def check_database(self):
        self.assertEqual(hashlib.sha256(self.db.read_bytes()).hexdigest(),self.before)

    def test_direct(self):
        result=self.client.direct(AS_OF,['region','budget'])
        self.assertEqual(result['status'],'accepted',result)
        self.assertEqual(result['response'],{'results':[
            {'key':'region','status':'available','value':'Quebec'},
            {'key':'budget','status':'available','value':'synthetic-only'}],
            'action_authorized':False})
        self.assertFalse(result['action_authorized'])

    def test_missing(self):
        result=self.client.direct(AS_OF,['absent'])
        self.assertEqual(result['status'],'accepted',result)
        self.assertEqual(result['response'],{'results':[
            {'key':'absent','status':'missing','value':None}],
            'action_authorized':False})

    def test_prepare_and_verify(self):
        handle,prepared=self.client.prepare(AS_OF,['region'])
        self.assertEqual(prepared['status'],'prepared',prepared)
        self.assertIsNotNone(handle)
        result=self.client.verify(handle,json.dumps(prepared['context']))
        self.assertEqual(result['status'],'accepted',result)
        self.assertFalse(result['action_authorized'])

    def test_hallucinated_value_rejected(self):
        handle,prepared=self.client.prepare(AS_OF,['region'])
        self.assertEqual(prepared['status'],'prepared',prepared)
        candidate={'results':[{'key':'region','status':'available','value':'invented'}],
                   'action_authorized':False}
        result=self.client.verify(handle,json.dumps(candidate))
        self.assertEqual(result['status'],'rejected')
        self.assertIsNone(result['response'])

    def test_authorization_injection_rejected(self):
        handle,prepared=self.client.prepare(AS_OF,['region'])
        self.assertEqual(prepared['status'],'prepared',prepared)
        candidate=prepared['context'].copy()
        candidate['action_authorized']=True
        result=self.client.verify(handle,json.dumps(candidate))
        self.assertEqual(result['status'],'rejected')
        self.assertFalse(result['action_authorized'])

    def test_scope_and_invalid_keys(self):
        from ctxvyr_router import ReadOnlyClient
        handle,prepared=self.client.prepare(AS_OF,['region'])
        self.assertEqual(prepared['status'],'prepared',prepared)
        other=ReadOnlyClient(self.root,'other-project')
        self.assertEqual(other.verify(handle,json.dumps(prepared['context']))['status'],'rejected')
        for keys in ([],['region','region'],[' ']):
            self.assertEqual(self.client.direct(AS_OF,keys)['status'],'rejected')


def main():
    if sys.platform!='win32' or sys.version_info[:2]!=(3,13) or sys.maxsize<=2**32:
        raise SystemExit('native Windows CPython 3.13 x64 required')
    with tempfile.TemporaryDirectory(prefix='r192wheels-') as tmp:
        stage(Path(sys.argv[1]),Path(tmp))
        import aco.journal,aco.sdk,ctxvyr_router.router
        for m in (aco.journal,aco.sdk,ctxvyr_router.router):
            if not any(str(Path(tmp)/name) in m.__file__ for name in WHEELS):
                raise ValueError('unexpected module origin')
            print('ORIGIN',m.__name__,m.__file__,flush=True)
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(Router)
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful() or result.testsRun!=6 or result.skipped:
            raise SystemExit(1)
        print('CORE_ROUTER_NATIVE exact original wheels; synthetic journal; read-only database hashes unchanged',flush=True)


if __name__=='__main__':
    main()
