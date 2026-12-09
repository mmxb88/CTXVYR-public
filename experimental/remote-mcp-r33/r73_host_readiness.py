"""R73 read-only local host inventory; no installation, secrets, or service changes."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

PATHS=("/opt/ctxvyr","/etc/ctxvyr","/var/lib/ctxvyr","/run/ctxvyr")
UNITS=("ctxvyr-mcp.service","ctxvyr-approval.service","run-ctxvyr.mount")
PORTS=(443,8765,8766,8767)
def command(args):
    try:
        p=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,text=True,
            timeout=5,check=False,env={"PATH":"/usr/sbin:/usr/bin:/sbin:/bin","LANG":"C"})
        return p.returncode,p.stdout.strip()
    except (OSError,subprocess.SubprocessError):return None,""
def present(path):
    try:
        os.lstat(path)
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return None
def main():
    linux=sys.platform=="linux"
    wsl=linux and "microsoft" in platform.release().lower()
    wsl2=wsl and "wsl2" in platform.release().lower()
    try:pid1=Path("/proc/1/comm").read_text().strip()=="systemd"
    except OSError:pid1=False
    paths={p:present(p) for p in PATHS}
    units={}
    for name in UNITS:
        rc,out=command(["systemctl","show","--property=LoadState","--value",name])
        units[name]=out if rc==0 and out in ("loaded","not-found","masked","error","bad-setting","stub","merged") else "unknown"
    # Inspect kernel socket table; never bind or connect. Unknown is a blocker.
    listeners=None
    try:
        found=set()
        for file in ("/proc/net/tcp","/proc/net/tcp6"):
            for line in Path(file).read_text().splitlines()[1:]:
                fields=line.split()
                if fields[3]=="0A":found.add(int(fields[1].rsplit(":",1)[1],16))
        listeners={str(p):p in found for p in PORTS}
    except (OSError,ValueError,IndexError):pass
    rc,_=command(["python3.12","-c","import sys; assert sys.version_info[:2]==(3,12)"])
    rc_docker,_=command(["docker","info","--format","{{.ServerVersion}}"])
    try:free=shutil.disk_usage("/var/lib").free//(1024**2)
    except OSError:free=None
    checks={"linux":linux,"wsl":wsl,"wsl2_kernel_marker":wsl2,"systemd_pid1":pid1,"python312":rc==0,
        "docker_accessible":rc_docker==0,"free_mib_var_lib":free,
        "existing_paths":paths,"unit_load_states":units,"tcp_listeners":listeners}
    blockers=[]
    for name in ("linux","wsl","wsl2_kernel_marker","systemd_pid1","python312","docker_accessible"):
        if not checks[name]:blockers.append(name)
    if free is None or free<4096:blockers.append("storage_review")
    if any(v is not False for v in paths.values()):blockers.append("existing_or_unknown_paths_review_required")
    if any(v!="not-found" for v in units.values()):blockers.append("existing_or_unknown_units_review_required")
    if listeners is None or any(listeners.values()):blockers.append("existing_or_unknown_ports_review_required")
    # Inventory cannot prove kernel noswap, filesystem durability, provider, or authorization.
    print(json.dumps({"status":"REVIEW_REQUIRED" if blockers else "INVENTORY_CLEAR_ONLY",
        "checks":checks,"blockers":blockers,"noswap_qualified":False,"provider_qualified":False,
        "installation_authorized":False,"public_deployment_authorized":False},sort_keys=True))
    return 2 if blockers else 0
if __name__=="__main__":sys.exit(main())
