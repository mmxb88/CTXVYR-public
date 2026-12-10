"""R73 read-only local host inventory; no installation, secrets, or service changes."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import stat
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
def executable(value):
    if value is not None and not Path(value).is_absolute():
        raise ValueError("explicit executable must be an absolute path")
    return value

def python_check(value):
    binary=executable(value) or "python3.12"
    rc,out=command([binary,"-I","-B","-c","import sys; assert sys.version_info[:2]==(3,12); print('.'.join(map(str,sys.version_info[:3])))"])
    return rc==0 and bool(out),rc,out if rc==0 and out.startswith("3.12.") and len(out)<32 else None

def docker_check(value):
    binary=executable(value) or "docker"
    client_rc,_=command([binary,"--version"])
    try:local_socket=stat.S_ISSOCK(os.stat("/var/run/docker.sock").st_mode)
    except FileNotFoundError:local_socket=False
    except OSError:local_socket=None
    # Do not silently accept an unrelated remote Docker context.
    server_rc=None
    if client_rc==0 and local_socket is True:
        server_rc,_=command([binary,"--host","unix:///var/run/docker.sock","info","--format","{{.ServerVersion}}"])
    return client_rc==0 and local_socket is True and server_rc==0,client_rc,local_socket,server_rc

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--python312",help="operator-approved absolute path to existing Python 3.12")
    p.add_argument("--docker",help="operator-approved absolute path to existing Linux Docker client")
    args=p.parse_args()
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
    python_ok,python_rc,python_version=python_check(args.python312)
    docker_ok,docker_client_rc,docker_socket,docker_server_rc=docker_check(args.docker)
    try:free=shutil.disk_usage("/var/lib").free//(1024**2)
    except OSError:free=None
    checks={"linux":linux,"wsl":wsl,"wsl2_kernel_marker":wsl2,"systemd_pid1":pid1,"python312":python_ok,
        "python312_exit":python_rc,"python312_version":python_version,
        "docker_accessible":docker_ok,"docker_client_exit":docker_client_rc,
        "docker_local_socket":docker_socket,"docker_server_exit":docker_server_rc,"free_mib_var_lib":free,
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
