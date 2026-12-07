"""Trusted user-side terminal approval client; token acquired separately."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import httpx
from external_oauth import https_url
from ingest import parse
from vault import read_private

def main():
    p=argparse.ArgumentParser()
    p.add_argument("resource")
    p.add_argument("token_file",type=Path)
    p.add_argument("project")
    p.add_argument("manifest",type=Path)
    a=p.parse_args()
    if https_url(a.resource).path!="/approval/" or not sys.stdin.isatty():raise ValueError("trusted interactive HTTPS client required")
    raw=read_private(a.manifest,8192)
    digest=hashlib.sha256(raw).hexdigest()
    manifest=parse(raw,digest)
    # Escape control characters and Unicode; never render submitted data as markup.
    print(json.dumps(manifest,ensure_ascii=True,indent=2))
    print("Destination:",a.resource,"project:",json.dumps(a.project),"SHA-256:",digest)
    confirm=input("Review all fields; type APPROVE followed by the full SHA-256 to commit: ")
    if confirm!="APPROVE "+digest:raise ValueError("not approved")
    token=read_private(a.token_file,8192).decode("ascii").strip()
    with httpx.Client(verify=True,trust_env=False,follow_redirects=False,timeout=15) as client:
        response=client.post(a.resource,headers={"Authorization":"Bearer "+token},json=dict(project=a.project,manifest_json=raw.decode("utf-8"),sha256=digest,confirm=confirm))
    response.raise_for_status()
    d=response.json()
    if d.get("approved_sha256")!=digest or d.get("project")!=manifest["project_id"] or d.get("persisted") is not True or d.get("action_authorized") is not False:raise ValueError("receipt mismatch")
    print(json.dumps(d,ensure_ascii=True,sort_keys=True))
if __name__=="__main__":
    try:main()
    except Exception:
        print("Approval not confirmed; inspect project state before retrying.",file=sys.stderr)
        raise SystemExit(1)
