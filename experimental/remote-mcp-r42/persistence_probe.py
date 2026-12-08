"""Read-only systemd observations; not a restart or release authorization."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

FIELDS = ('LoadState', 'ActiveState', 'SubState', 'UnitFileState', 'InvocationID', 'MainPID', 'ExecMainStartTimestampMonotonic')
SCHEMA = 'ctxvyr-r42-persistence-v1'


def fingerprint(value):
    if not re.fullmatch(r'[0-9a-f]{32}', value) or value == '0' * 32:
        raise ValueError('invalid identifier')
    return hashlib.sha256(value.encode('ascii')).hexdigest()


def receipt(unit, scope, boot, output):
    if not re.fullmatch(r'ctxvyr(?:-[a-z0-9]+)*\.service', unit) or scope not in ('system', 'user'):
        raise ValueError('invalid CTXVYR unit or scope')
    props = {}
    for line in output.splitlines():
        key, sep, value = line.partition('=')
        if not sep or key not in FIELDS or key in props:
            raise ValueError('invalid systemd properties')
        props[key] = value
    if set(props) != set(FIELDS):
        raise ValueError('missing systemd properties')
    if (props['LoadState'], props['ActiveState'], props['SubState']) != ('loaded', 'active', 'running'):
        raise ValueError('service not running')
    if not re.fullmatch(r'[1-9][0-9]*', props['MainPID']) or not re.fullmatch(r'[1-9][0-9]*', props['ExecMainStartTimestampMonotonic']):
        raise ValueError('missing process evidence')
    return {'schema': SCHEMA, 'unit': unit, 'scope': scope,
            'boot': fingerprint(boot.strip().replace('-', '')),
            'invocation': fingerprint(props['InvocationID']),
            'start_monotonic_us': int(props['ExecMainStartTimestampMonotonic']),
            'enabled': props['UnitFileState'] == 'enabled',
            'running': True, 'production_ready': False}


def compare(before, after):
    for r in (before, after):
        if type(r) is not dict or r.get('schema') != SCHEMA or r.get('running') is not True or r.get('production_ready') is not False:
            raise ValueError('invalid receipt')
        if not re.fullmatch(r'ctxvyr(?:-[a-z0-9]+)*\.service', r.get('unit', '')) or r.get('scope') not in ('system', 'user'):
            raise ValueError('invalid service identity')
        if any(not re.fullmatch(r'[0-9a-f]{64}', r.get(k, '')) for k in ('boot', 'invocation')):
            raise ValueError('invalid fingerprint')
        if type(r.get('start_monotonic_us')) is not int or r['start_monotonic_us'] <= 0 or type(r.get('enabled')) is not bool:
            raise ValueError('invalid service state')
    if any(before[k] != after[k] for k in ('unit', 'scope')):
        raise ValueError('different service')
    changed = before['invocation'] != after['invocation']
    boot_changed = before['boot'] != after['boot']
    restarted = changed and not boot_changed and after['start_monotonic_us'] > before['start_monotonic_us']
    new_boot = changed and boot_changed
    return {'same_boot_new_invocation_observed': restarted,
            'different_boot_running_invocation_observed': new_boot,
            'enabled_in_both_observations': before['enabled'] and after['enabled'],
            'automatic_restart_proven': False, 'windows_restart_proven': False,
            'service_health_proven': False, 'production_ready': False}


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='action', required=True)
    c = sub.add_parser('capture')
    c.add_argument('--unit', default='ctxvyr.service')
    c.add_argument('--scope', choices=('system', 'user'), default='system')
    d = sub.add_parser('compare')
    d.add_argument('before', type=Path)
    d.add_argument('after', type=Path)
    a = p.parse_args()
    try:
        if a.action == 'capture':
            if not re.fullmatch(r'ctxvyr(?:-[a-z0-9]+)*\.service', a.unit):
                raise ValueError('invalid unit')
            boot = Path('/proc/sys/kernel/random/boot_id').read_text()
            cmd = ['systemctl', '--' + a.scope, '--no-pager', 'show', '--property=' + ','.join(FIELDS), '--', a.unit]
            output = subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=5).stdout
            if boot != Path('/proc/sys/kernel/random/boot_id').read_text():
                raise ValueError('boot changed during observation')
            result = receipt(a.unit, a.scope, boot, output)
        else:
            result = compare(*(json.loads(f.read_text()) for f in (a.before, a.after)))
        print(json.dumps(result, sort_keys=True, indent=2))
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        print(json.dumps({'status': 'refused', 'production_ready': False}))
        raise SystemExit(2)


if __name__ == '__main__':
    main()
