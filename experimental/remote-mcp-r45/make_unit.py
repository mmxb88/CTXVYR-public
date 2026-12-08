"""Generate a local-only systemd unit for the existing R36 supervisor. No installation."""
import argparse
import os
from pathlib import Path
import pwd
import re
import sys

def path(value):
    p=Path(value)
    if not re.fullmatch(r"/[A-Za-z0-9_./-]+",str(p)) or not p.is_absolute() or p==Path("/") or ".." in p.parts:
        raise ValueError("safe absolute path required")
    if p.resolve(strict=True)!=p:
        raise ValueError("canonical existing path required")
    return str(p)

def render(user,python,kit,source,config,approval,browser,billing,runtime,tls,cas,ports):
    if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}",user) or user=="nobody" or pwd.getpwnam(user).pw_uid in (0,65534):
        raise ValueError("dedicated non-root account required")
    python,kit,source,config,approval,browser,billing,runtime=map(path,(python,kit,source,config,approval,browser,billing,runtime))
    # venv executables can be symlinks; use --copies when preparing a venv.
    if not Path(python).is_file() or not os.access(python,os.X_OK):
        raise ValueError("executable interpreter required")
    if not all(Path(p).is_dir() for p in (kit,source,runtime)):
        raise ValueError("directories required")
    if not all(Path(p).is_file() for p in (config,approval,browser,billing)):
        raise ValueError("configuration files required")
    gate=path(Path(__file__).resolve().with_name("runtime_gate.py"))
    pre=path(Path(kit)/"preflight.py")
    sup=path(Path(kit)/"supervisor.py")
    if not Path(pre).is_file() or not Path(sup).is_file():
        raise ValueError("existing R36 kit required")
    if len(tls)!=6 or len(cas)!=3 or len(ports)!=3 or len(set(ports))!=3 or any(type(x) is not int or not 1024<=x<=65535 for x in ports):
        raise ValueError("three TLS pairs, trust bundles and distinct ports required")
    tls=list(map(path,tls));cas=list(map(path,cas))
    if not all(Path(x).is_file() for x in tls+cas):
        raise ValueError("TLS files required")
    common=" ".join([source,config,approval,browser,billing,"--mcp-tls",*tls[:2],"--approval-tls",*tls[2:4],"--billing-tls",*tls[4:],"--ports",*map(str,ports)])
    return "\n".join([
        "[Unit]","Description=CTXVYR private pilot supervisor",
        "After=network-online.target","Wants=network-online.target",
        "RequiresMountsFor="+runtime,"AssertPathIsMountPoint="+runtime,
        "StartLimitIntervalSec=300","StartLimitBurst=3","",
        "[Service]","Type=simple","User="+user,"WorkingDirectory="+source,
        "UMask=0077","NoNewPrivileges=true","LimitCORE=0",
        "ExecStartPre="+python+" -I -B "+gate+" "+config+" "+runtime,
        "ExecStartPre="+python+" -B "+pre+" "+common,
        "ExecStart="+python+" -B "+sup+" "+common+" --ca "+" ".join(cas),
        "Restart=on-failure","RestartSec=10","KillMode=control-group",
        "TimeoutStartSec=90","TimeoutStopSec=45","",
        "[Install]","WantedBy=multi-user.target",""])

def main():
    p=argparse.ArgumentParser()
    for name in ("user","python","kit","source","config","approval","browser","billing","runtime"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--tls",nargs=6,required=True)
    p.add_argument("--ca",nargs=3,required=True)
    p.add_argument("--ports",nargs=3,type=int,default=[8765,8766,8767])
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    try:
        out=render(a.user,a.python,a.kit,a.source,a.config,a.approval,a.browser,a.billing,a.runtime,a.tls,a.ca,a.ports)
        os.umask(0o077)
        with a.output.open("x",encoding="ascii") as f:f.write(out)
    except (OSError,ValueError,KeyError):
        print("Unit generation refused; inspect local inputs.",file=sys.stderr)
        return 2
    print("Private unit draft generated; not installed, enabled or started.")
    return 0

if __name__=="__main__":raise SystemExit(main())
