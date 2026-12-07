"""Read-only inspection of the exact public R192 core and router wheels."""
import ast
import hashlib
import io
import json
import pathlib
import sys
import zipfile

EXPECTED={'ctxvyr-0.1.0a7-py3-none-any.whl':'0d42f0da3315a4cd34f684c08dfa1df6f36baabdf6ae7817c34c931d75296419',
'ctxvyr_router-0.1.0a1-py3-none-any.whl':'3a1bbf6bbab5855e2daee955677362fc1ddc9f2e31b10ec7a12e878fda97c149'}
data=pathlib.Path(sys.argv[1]).read_bytes()
assert len(data)==372858 and hashlib.sha256(data).hexdigest()=='4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6'
with zipfile.ZipFile(io.BytesIO(data)) as outer:
    for filename,digest in EXPECTED.items():
        candidates=[n for n in outer.namelist() if n.rsplit('/',1)[-1]==filename]
        assert len(candidates)==1
        wheel=outer.read(candidates[0])
        assert hashlib.sha256(wheel).hexdigest()==digest
        print('WHEEL',filename,digest,flush=True)
        with zipfile.ZipFile(io.BytesIO(wheel)) as inner:
            for name in sorted(inner.namelist()):
                if not name.endswith('.py'): continue
                src=inner.read(name).decode('utf-8')
                tree=ast.parse(src)
                symbols=[{'name':n.name,'kind':type(n).__name__,'line':n.lineno} for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))]
                imports=[ast.unparse(n) for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))]
                print('MODULE',json.dumps({'file':name,'sha256':hashlib.sha256(src.encode()).hexdigest(),'imports':imports,'symbols':symbols},separators=(',',':')),flush=True)
                if filename.startswith('ctxvyr_router') and len(src)<=30000:
                    print('SOURCE-BEGIN '+name,flush=True)
                    print(src,flush=True)
                    print('SOURCE-END '+name,flush=True)
print('STATIC_ONLY no product import, execution, installation or extraction',flush=True)
