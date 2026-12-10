"""Probe the installed local wheel with the genuine SDK, not a mocked transport."""
import asyncio
import importlib.metadata as md
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import anyio
from jsonschema import Draft202012Validator
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
try:
    from mcp.shared.exceptions import MCPError as McpError
except ImportError:
    from mcp.shared.exceptions import McpError
LEGACY='1.30.0'
MODERN='2.3.0'
EXPECTED={'describe','lookup','audit','inspect'}
def test_shape(tools):
    assert {t.name for t in tools}==EXPECTED

    for tool in tools:
        t=tool.model_dump(mode='json',by_alias=True)
        assert t['description']
        a=t['annotations']
        assert a['readOnlyHint'] is True and a['destructiveHint'] is False and a['idempotentHint'] is True and a['openWorldHint'] is False
        Draft202012Validator.check_schema(t['inputSchema'])
        Draft202012Validator.check_schema(t['outputSchema'])
        for p in t['inputSchema']['properties'].values():
            assert p['description'].strip()
        assert t['inputSchema']['additionalProperties'] is False
async def calls(client, tools):
    for t in tools:
        result=await client.call_tool(t.name, {'keys':['example']} if t.name=='lookup' else {})
        wire=result.model_dump(mode='json',by_alias=True)
        assert wire.get('isError', False) is False
        value=wire['structuredContent']
        assert value==json.loads(wire['content'][0]['text'])
        Draft202012Validator(t.model_dump(mode='json',by_alias=True)['outputSchema']).validate(value)
        assert value['project']=='ctxvyr-synthetic-quickstart'
        assert value['action_authorized'] is False
        if t.name=='lookup': assert value['entries'][0]['value'].startswith('Fictional quickstart data only')
    # Benign contract checks: unexpected parameters and missing required keys.
    for name,args in [('lookup',{}), ('describe',{'unexpected':True})]:
        try:
            result=await client.call_tool(name,args)
        except McpError as e:
            assert e.error.code==-32602
        else:
            wire=result.model_dump(mode='json',by_alias=True)
            assert wire['isError'] is True and wire.get('structuredContent') is None
async def main(cli):
    v=md.version('mcp')
    assert v in (LEGACY,MODERN)
    assert md.version('ctxvyr')=='0.1.0a6.post4'
    with TemporaryDirectory() as td:
        root=Path(td)
        for x in ('home','tmp','cwd'): (root/x).mkdir()
        marker=root/'cwd'/'marker'
        marker.write_text('fixture marker unrelated to CTXVYR')
        env={'PATH':'/usr/bin:/bin','HOME':str(root/'home'),'TMPDIR':str(root/'tmp'),'LANG':'C.UTF-8'}
        p=StdioServerParameters(command=cli,args=['mcp'],env=env,cwd=root/'cwd')
        with anyio.fail_after(25):
            if v==LEGACY:
                async with stdio_client(p) as streams:
                    async with ClientSession(*streams) as c:
                        handshake=await c.initialize()
                        assert handshake.protocolVersion=='2025-11-25'
                        assert handshake.serverInfo.name=='ctxvyr'
                        assert 'fictional sample' in handshake.instructions
                        tools=(await c.list_tools()).tools
                        test_shape(tools)
                        await calls(c,tools)
            else:
                from mcp.client import Client
                async with Client(stdio_client(p), mode='auto') as c:
                    assert c.protocol_version=='2026-07-28'
                    assert c.server_info.name=='ctxvyr'
                    print('DISCOVERY_MODE=auto; SERVER=ctxvyr')
                    listing=await c.list_tools()
                    tools=listing.tools if hasattr(listing,'tools') else listing
                    test_shape(tools)
                    await calls(c,tools)
        assert marker.read_text()=='fixture marker unrelated to CTXVYR'
        assert not list((root/'home').iterdir()) and not list((root/'tmp').iterdir())
    print('SDK='+v+' PASS: 4/4 tools, input and output schemas, structured result matches text, 2/2 invalid arguments refused, synthetic cleanup')
asyncio.run(main(sys.argv[1]))
