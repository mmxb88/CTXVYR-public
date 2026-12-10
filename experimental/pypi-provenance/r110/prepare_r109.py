"""Patch only the public R108 stdio adapter; authenticate the complete source wheel."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from email.parser import BytesParser
import sys
WHEEL_SHA='6ce644dacc5795524057473fe1a64cf5d2d8f6e6b4c4f6eb9c19ca3154a06696'
VERSION='0.1.0a6.post4'
base,dest=map(Path,sys.argv[1:])
assert sha256(base.read_bytes()).hexdigest()==WHEEL_SHA
with ZipFile(base) as z:
    sources={n:z.read(n) for n in z.namelist() if n.startswith('aco/') and n.endswith('.py')}
    assert len(sources)==46 and all(len(Path(n).parts)==2 for n in sources)
    license_data,=[z.read(n) for n in z.namelist() if n.endswith('/LICENSE')]
    meta,=[BytesParser().parsebytes(z.read(n)) for n in z.namelist() if n.endswith('/METADATA')]
    assert meta['Name']=='ctxvyr' and meta['Version']=='0.1.0a6.post3'
src=sources['aco/mcp_stdio.py'].decode()
def patch(a,b):
    global src
    assert src.count(a)==1,a
    src=src.replace(a,b)
patch("VERSION = '2025-06-18'",'''HANDSHAKE = ('2025-11-25', '2025-06-18')
MODERN = '2026-07-28'
PROTOCOL = 'io.modelcontextprotocol/protocolVersion'
CAPABILITIES = 'io.modelcontextprotocol/clientCapabilities'
CLIENT = 'io.modelcontextprotocol/clientInfo'
SERVER = 'io.modelcontextprotocol/serverInfo'
IDENTITY = {'name': 'ctxvyr', 'version': '0.1.0a6.post4'}
INSTRUCTIONS = (
    'Read-only advisory context. Start with describe, then call lookup with '
    '{"keys":["example"]} for the built-in fictional sample. Use audit or inspect '
    'where available for diagnostics, never as proof of truth or authority.'
)
_COMMON = dict(
    schema={'type': 'string'}, project={'type': 'string'},
    checkpoint={'type': 'string'}, cursor={'type': 'integer', 'minimum': 0},
    as_of={'type': 'string'}, action_authorized={'const': False},
)
_OUTPUT_FIELDS = {
    'describe': {'schema': {'const':'aco-sdk-session-v1'}, 'resume_token': {'type':'string'},
                 'truth_verified': {'const':False}},
    'lookup': {'schema': {'const':'aco-retrieval-v1'}, 'entries': {'type':'array', 'items':{'type':'object'}},
               'statuses': {'type':'array','items':{'type':'object'}}},
    'audit': {'schema': {'enum':['aco-logic-audit-v2','aco-logic-audit-v3']}, 'status': {'type':'string'}},
    'inspect': {'schema': {'const':'aco-sdk-inspection-v1'}, 'status': {'type':'string'},
                'resume_token': {'type':'string'}, 'logic': {'type':'object'}, 'stability': {'type':'object'}},
}
def _output_schema(name):
    props = {**_COMMON, **_OUTPUT_FIELDS[name]}
    return {'type':'object','properties':props, 'required':list(props)}

def _version_error(ident):
    return dict(jsonrpc='2.0', id=ident, error=dict(
        code=-32022, message='Unsupported protocol version', data={'supported':[MODERN,*HANDSHAKE]}))

def _modern_reply(reply):
    # Stamp response identity without echoing untrusted metadata.
    body = reply.get('result', reply.get('error'))
    if body is not None:
        if 'result' in reply:
            body['_meta'] = {SERVER: dict(IDENTITY)}
            body['resultType'] = 'complete'
        else:
            extra = body.setdefault('data', {})
            extra['_meta'] = {SERVER: dict(IDENTITY)}
    return reply
''')
patch("    return dict(content=[dict(type='text', text=canonical(value))], isError=failed)", """    result = dict(content=[dict(type='text', text=canonical(value))], isError=failed)
    if not failed:
        result['structuredContent'] = value
    return result""")
patch('    Only a subset of MCP 2025-06-18; no concurrency, remote transport or auth.', '    Local stdio only; no concurrency, remote transport or OAuth.')
patch("        self.phase = 'new'","        self.phase = 'new'")
patch('            annotations=dict(readOnlyHint=True, destructiveHint=False, openWorldHint=False))','            outputSchema=deepcopy(_output_schema(name)),\n            annotations=dict(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))')
patch("maxItems=retrieval.keys)}),","maxItems=retrieval.keys, description='Exact nonblank journal keys, for example example in the synthetic session.')}),")
start=src.index("        if type(params) is not dict or type(params.get('_meta', {})) is not dict:")
end=src.index("        if method == 'tools/list':",start)
src=src[:start]+'''        if type(params) is not dict or type(params.get('_meta', {})) is not dict:
            return _error(ident, -32602, 'Invalid params')
        meta = params.get('_meta', {})
        wire_version = meta.get(PROTOCOL)
        if method == 'initialize':
            if self.phase == 'modern':
                return _modern_reply(_version_error(ident))
            if self.phase != 'new':
                return _error(ident, -32600, 'Already initialized')
            info = params.get('clientInfo')
            offer = params.get('protocolVersion')
            if (set(params) - {'protocolVersion','clientInfo','capabilities','_meta'}
                or type(offer) is not str or not offer.strip()
                or type(params.get('capabilities')) is not dict or type(info) is not dict
                or any(type(info.get(k)) is not str or not info[k].strip() for k in ('name','version'))):
                return _error(ident, -32602, 'Invalid initialize params')
            self.phase = 'initializing'
            return _result(ident, dict(protocolVersion=offer if offer in HANDSHAKE else HANDSHAKE[0],
                capabilities={'tools': {}}, serverInfo=dict(IDENTITY), instructions=INSTRUCTIONS))
        if method == 'server/discover' or self.phase == 'modern' or PROTOCOL in meta:
            if self.phase not in ('new','modern') or wire_version != MODERN:
                return _modern_reply(_version_error(ident))
            if ((CAPABILITIES in meta and type(meta[CAPABILITIES]) is not dict)
                or (CLIENT in meta and (type(meta[CLIENT]) is not dict
                     or any(type(meta[CLIENT].get(k)) is not str or not meta[CLIENT][k].strip()
                            for k in ('name','version'))))):
                return _modern_reply(_error(ident,-32602,'Invalid request metadata'))
            if method == 'server/discover':
                if set(params) - {'_meta'}:
                    return _modern_reply(_error(ident,-32602,'Invalid discover params'))
                # A discovery probe does not commit the stream; only a normal modern request does.
                return _modern_reply(_result(ident, dict(supportedVersions=[MODERN],
                    capabilities={'tools': {}}, instructions=INSTRUCTIONS,
                    cacheScope='private', ttlMs=0)))
            # Claim this stream only after receiving a valid modern envelope.
            self.phase = 'modern'
            reply = self._read_request(ident, method, params)
            if method == 'tools/list' and 'result' in reply:
                reply['result'].update(cacheScope='private', ttlMs=0)
            return _modern_reply(reply)
        if method == 'ping':
            if set(params) - {'_meta'}:
                return _error(ident, -32602, 'Invalid ping params')
            return _result(ident, {})
        if self.phase != 'ready':
            return _error(ident, -32002, 'Not initialized')
        return self._read_request(ident, method, params)

    def _read_request(self, ident, method, params):
        if method == 'ping':
            return (_error(ident,-32602,'Invalid ping params') if set(params)-{'_meta'}
                    else _result(ident, {}))
'''+src[end:]
# Existing clients and output budgets still apply. Halving or stripping result fields is not used.
sources['aco/mcp_stdio.py']=src.encode()
for n,data in sources.items():
    p=dest/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
(dest/'LICENSE').write_bytes(license_data)
(dest/'README.md').write_text('''# CTXVYR

Public local experimental read-only MCP over stdio. Start with `ctxvyr mcp` and call
`describe`, then `lookup` with `{"keys":["example"]}` on the built-in fictional sample.
Use explicit session configuration to open a real local journal. Invalid configuration is rejected.
No remote endpoint, billing or network service is included.

mcp-name: io.github.mmxb88/ctxvyr
''')
(dest/'pyproject.toml').write_text('''[build-system]
requires = ["setuptools==84.2.1"]
build-backend = "setuptools.build_meta"

[project]
name = "ctxvyr"
version = "0.1.0a6.post4"
description = "Experimental local cognitive journal and advisory context tools"
requires-python = ">=3.10"
dependencies = []
authors = [{name = "Maher Daoud Brikci"}]
license = "MIT"
license-files = ["LICENSE"]
readme = "README.md"

[project.urls]
Repository = "https://github.com/mmxb88/CTXVYR-public"

[project.scripts]
ctxvyr = "aco.cli:main"

[tool.setuptools.packages.find]
include = ["aco"]
namespaces = false
''')
