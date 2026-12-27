// Extracted from the Cloudflare gateway. Downstream OAuth validation remains mandatory.
export function canonicalize(req) {
  // Claude sends authenticated POSTs to /mcp. Canonicalize before OAuth validation.
  const target = new URL(req.url);
  if (req.method === "POST" && target.pathname === "/mcp") {
    target.pathname = "/mcp/";
    req = new Request(target.href, req);
  }
  return req;
}
