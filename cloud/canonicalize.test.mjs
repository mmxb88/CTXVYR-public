import { test } from 'node:test';
import assert from 'node:assert/strict';
import { canonicalize } from './canonicalize.mjs';

const origin = 'https://gateway.invalid';
for (const path of ['/mcp', '/mcp/']) {
  for (const auth of [false, true]) {
    test('POST ' + path + ' preserves request, auth=' + auth, async () => {
      const body = JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/list' });
      const headers = { 'Content-Type': 'application/json', Origin: 'https://client.invalid' };
      if (auth) headers.Authorization = 'Bearer synthetic';
      const req = new Request(origin + path + '?v=1', { method: 'POST', headers, body });
      const out = canonicalize(req);
      assert.equal(out.url, origin + '/mcp/?v=1');
      assert.equal(out.method, 'POST');
      assert.deepEqual([...out.headers], [...req.headers]);
      assert.equal(await out.text(), body);
    });
  }
}
for (const [method,path] of [['GET','/mcp'],['DELETE','/mcp'],['POST','/mcp/logout'],['POST','/mcp//'],['POST','/MCP'],['POST','/mcp%2F'],['POST','/oauth/token']]) {
  test(method + ' ' + path + ' unchanged', () => {
    const req = new Request(origin + path, {method});
    assert.equal(canonicalize(req), req);
  });
}
