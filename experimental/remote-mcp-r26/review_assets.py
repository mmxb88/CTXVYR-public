"""Serve only fixed first-party review assets, never user files."""
from pathlib import Path
from starlette.responses import Response
ASSETS={"/review/":("review.html","text/html"),"/review/style.css":("review.css","text/css"),"/review/client.js":("review.js","text/javascript"),"/review/core.js":("review-core.mjs","text/javascript")}
CSP="default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'"
def load_assets():
    root=Path(__file__).resolve().parent
    data={}
    for route,(filename,media) in ASSETS.items():
        raw=(root/filename).read_bytes()
        if not 1<=len(raw)<=32768:raise ValueError("invalid review asset")
        data[route]=(raw,media)
    return data
def serve(assets,route):
    raw,media=assets[route]
    return Response(raw,media_type=media,headers={"Content-Security-Policy":CSP,"X-Frame-Options":"DENY","Permissions-Policy":"camera=(), microphone=(), geolocation=()","Cross-Origin-Opener-Policy":"same-origin","Cross-Origin-Resource-Policy":"same-origin"})
