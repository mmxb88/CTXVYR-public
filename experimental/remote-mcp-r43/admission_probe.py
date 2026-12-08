"""R43 read-only orchestration of pinned R40-R42 probes; not release approval."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

PINS = {
    'host': ('remote-mcp-r40/host_probe.py', '6b3468db3b6cfe0d72684d73f0fea20caef98e1a', 'ctxvyr-r40-host-inventory-v1'),
    'runtime': ('remote-mcp-r41/runtime_probe.py', 'f9434b698c6435273483f864d3ebf7b4c056f542', 'ctxvyr-r41-runtime-probe-v1'),
    'service': ('remote-mcp-r42/persistence_probe.py', '03bb992ab11fe6743461257d10811bf5372bab24', 'ctxvyr-r42-persistence-v1'),
}


def git_blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data).hexdigest()


def run_probe(root, name, args):
    path, digest, schema = PINS[name]
    try:
        data = (root / path).read_bytes()
        if git_blob(data) != digest:
            return None
        result = subprocess.run([sys.executable, '-I', '-B', '-c', data.decode('utf-8'), *args],
                                capture_output=True, timeout=15, check=False)
        if result.returncode not in (0, 2) or len(result.stdout) > 65536:
            return None
        value = json.loads(result.stdout)
        if type(value) is not dict or value.get('schema') != schema or value.get('production_ready') is not False:
            return None
        if result.returncode != 0:
            return None
        return value
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def assess(host, runtime, service):
    host, runtime, service = (x if type(x) is dict else {} for x in (host, runtime, service))
    checks = {
        'linux': host.get('linux') is True,
        'cpython_312': host.get('cpython_312') is True,
        'systemd_pid1': host.get('systemd_pid1') is True,
        'cloudflared_detected': host.get('cloudflared_on_path') is True,
        'exact_private_noswap_runtime': all(runtime.get(k) is True for k in ('private_directory', 'exact_tmpfs', 'explicit_noswap', 'local_runtime_gate_passed')),
        'service_running_and_enabled': service.get('running') is True and service.get('enabled') is True,
    }
    return {'schema': 'ctxvyr-r43-admission-v1', 'checks': checks,
            'local_observations_complete': all(checks.values()),
            'blockers': [k for k, v in checks.items() if not v],
            'service_health_proven': False, 'persistence_qualified': False,
            'oauth_qualified': False, 'public_https_qualified': False,
            'deployment_authorized': False, 'production_ready': False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('runtime')
    parser.add_argument('--unit', default='ctxvyr.service')
    parser.add_argument('--scope', choices=('system', 'user'), default='system')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    receipt = assess(run_probe(root, 'host', []), run_probe(root, 'runtime', [args.runtime]),
                     run_probe(root, 'service', ['capture', '--unit', args.unit, '--scope', args.scope]))
    print(json.dumps(receipt, sort_keys=True, indent=2))
    return 0 if receipt['local_observations_complete'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
