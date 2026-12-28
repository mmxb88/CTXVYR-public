"""Official MCP Python SDK stdio client against the candidate wheel."""
import asyncio
import importlib.metadata
import os
from pathlib import Path
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def check(wheel):
    params=StdioServerParameters(command=sys.executable,args=['-m','aco.cli','mcp'],env=dict(os.environ,PYTHONPATH=str(wheel.resolve())))
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as session:
            init=await session.initialize()
            assert init.serverInfo.version=='0.1.0a6.post5'
            tools=await session.list_tools()
            assert {t.name for t in tools.tools}=={'describe','lookup','audit','inspect'}
            for t in tools.tools:
                assert t.inputSchema['examples'] and t.outputSchema
            for name,args in [('describe',{}),('lookup',{'keys':['example','unknown']}),('audit',{}),('inspect',{})]:
                result=await session.call_tool(name,args)
                assert not result.isError and result.structuredContent['action_authorized'] is False
            print(f"MCP SDK {importlib.metadata.version('mcp')}: negotiation {init.protocolVersion}; 4/4 actual calls; 4/4 tool schemas")

if __name__=='__main__':
    asyncio.run(check(Path(sys.argv[1])))
