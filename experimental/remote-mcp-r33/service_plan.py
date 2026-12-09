"""R63: generate review-only systemd units; never install, enable or start them."""
import argparse
from pathlib import Path
import os

MOUNT="run-ctxvyr.mount"
SERVICES=("ctxvyr-mcp.service","ctxvyr-approval.service")
RUNTIME="/run/ctxvyr"
BASE="/opt/ctxvyr/candidate"
CONFIG="/etc/ctxvyr"
STATE="/var/lib/ctxvyr"

def units(uid,gid):
    if any(type(n) is not int or not 1<=n<2**31 or n==65534 for n in (uid,gid)):
        raise ValueError("dedicated non-root UID and GID required")
    mount=f"""[Unit]
Description=CTXVYR non-swappable volatile workspace
Before=ctxvyr-mcp.service ctxvyr-approval.service

[Mount]
What=tmpfs
Where={RUNTIME}
Type=tmpfs
Options=noswap,nodev,nosuid,noexec,mode=0700,uid={uid},gid={gid},size=64m
"""
    def service(approval):
        role="approval" if approval else "mcp"
        options=(f"serve-approval {CONFIG}/approval.json --browser-config {CONFIG}/browser.json --enable-self-service --port 8766"
                 if approval else "serve --port 8765")
        return f"""[Unit]
Description=CTXVYR {role} isolated candidate (loopback only)
Wants=network-online.target
After=network-online.target {MOUNT}
BindsTo={MOUNT}
StartLimitIntervalSec=60
StartLimitBurst=3

[Service]
Type=simple
User={uid}
Group={gid}
UMask=0077
WorkingDirectory={BASE}/app
ExecStart={BASE}/venv/bin/python {BASE}/app/staging.py {CONFIG}/mcp.json {options} --tls-cert {CONFIG}/{role}-cert.pem --tls-key {CONFIG}/{role}-key.pem
Restart=on-failure
RestartSec=5
TimeoutStopSec=20
NoNewPrivileges=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
CapabilityBoundingSet=
ReadWritePaths={STATE}/vault {STATE}/anchor {RUNTIME}
LimitCORE=0
TasksMax=64

[Install]
WantedBy=multi-user.target
"""
    return {MOUNT:mount,SERVICES[0]:service(False),SERVICES[1]:service(True)}

def generate(out,uid,gid):
    result=units(uid,gid)
    # Explicit new output directory; no replacement or system-wide changes.
    if not out.is_absolute() or out.parent.resolve()!=out.parent:
        raise ValueError("canonical absolute output directory required")
    out.mkdir(mode=0o700)
    for name,body in result.items():
        with (out/name).open("x",encoding="utf-8") as stream:
            stream.write(body)
    return sorted(result)

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    p.add_argument("--uid",required=True,type=int)
    p.add_argument("--gid",required=True,type=int)
    args=p.parse_args()
    for name in generate(args.output,args.uid,args.gid):print(name)
    print("REVIEW_ONLY: no systemd state changed; no billing/public deployment authorized")

if __name__=="__main__":
    main()
