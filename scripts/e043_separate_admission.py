#!/usr/bin/env python3
"""Separately admit fully completed E043 modes from a failed whole workflow.

Attempt 1 (phase competitive-20261125T220932Z-71fe4a2) was restarted by Ubuntu
unattended-upgrades/needrestart after both E009 modes had sealed and delivered,
so no completion.json or evidence archive exists. AGENTS.md permits a separate
explicit admission of a fully completed independent target after its own input,
source, runtime, byte and exit contracts pass, keeping global completion false.

Inputs: the launch directory (identity, provider-before/start), the provider
state recorded after the attempt's own stop, and the guest evidence recovered
read-only from the task disk (delivery receipts, logs, cache-before). The same
restore and seal checks as ``e043_inspect.receive`` are applied to each mode.
Writes ``admission.json`` with status SEPARATE_MODE_ADMISSION and the restored
mode payloads under the output directory. No provider resource is changed.
"""

import argparse
from datetime import datetime
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))

from e021_portable_cloud import Cloud
from e024_coverage import binding, write
from e038_launch import provider_stop
from e039_cached import read
from e039_inspect import metadata, small
from e043_inspect import restore
from e043_native import EXP, GUIDANCE_COMMIT, UNITS


def admit(launch, stopped_record, guest, output, modes, cause):
    """Verify stop, parent/watchdog identity, guest receipts and every member of each mode."""
    if not modes or not set(modes) <= set(UNITS):
        raise ValueError('Separate admission needs named E043 modes')
    output.mkdir()
    c, before, running = (read(launch/f'{k}.json') for k in ('identity', 'provider-before', 'provider-start'))
    stopped = read(stopped_record)
    stopped_epoch = datetime.fromisoformat(stopped['lastStopTimestamp']).timestamp()
    provider_stop(stopped, before, int(c['provider_deadline_epoch']-c['vm_start_epoch']))
    if (stopped['status'] != 'TERMINATED' or stopped['lastStartTimestamp'] != running['lastStartTimestamp']
            or not c['vm_start_epoch'] < stopped_epoch < c['provider_deadline_epoch']+120):
        raise ValueError('Recorded attempt stop does not close the exact allocation')
    cloud = Cloud(output/'control')
    token = subprocess.check_output([cloud.sdk, 'auth', 'print-access-token'], env=cloud.env, text=True).strip()
    prefix = c['archive_prefix']
    try:
        metadata(cloud, prefix+'completion.json')
        raise ValueError('A completion record exists; use e043_inspect.receive instead')
    except RuntimeError as error:
        if '404' not in str(error):
            raise
    tails = ('parent-exit.json', 'parent-exit-delivery.json', 'watchdog-exit.json')
    terminal = {name: small(cloud, token, prefix, name, output) for name in tails}
    parent, delivery, watch = (read(output/name) for name in tails)
    started, config = read(guest/'started.json'), guest/'config.json'
    if (parent['source'] != c['source_commit'] or parent['root'] != c['root']
            or parent['config'] != binding(config) or read(config)['phase'] != c['phase']
            or parent['started'] != started or binding(guest/'parent-exit.json') != binding(output/'parent-exit.json')
            or watch['expected_process'] != started['identity'] or watch['boot_id'] != parent['boot_id']
            or watch['workflow_root'] != c['root'] or not watch['shutdown']
            or watch['decision'] != 'workflow exited'
            or str(delivery['generation']) != terminal['parent-exit.json']['generation']
            or delivery['binding'] != binding(output/'parent-exit.json')):
        raise ValueError('Provider, parent, guest and watcher identities differ')
    original = read(guest/'evidence/cache-before.json')
    expected = read(EXP/'source-lock.json')['inputs_and_source']
    if original['frozen_science'] != expected or original['checkpoint'] != c['checkpoint']:
        raise ValueError('Native frozen checkpoint or source receipt differs')
    for name, want in expected.items():
        commit = GUIDANCE_COMMIT if name == 'AGENTS.md' else c['source_commit']
        data = subprocess.check_output(['git', 'show', commit+':'+name], cwd=ROOT)
        if dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest()) != want:
            raise ValueError('Expected native checkout differs: '+name)
    verified, archives = {}, {}
    for name in modes:
        item = read(guest/'delivery'/f'{name}-closed.json')
        for key, receipt in item['delivery']['files'].items():
            if read(guest/'delivery'/f'{name}-{key}.json') != receipt:
                raise ValueError('Guest upload receipt differs: '+name+' '+key)
        for stage in ('compare', 'readback'):
            if read(guest/'logs'/f'{name}-{stage}.exit.json') != item[stage]:
                raise ValueError('Guest stage exit receipt differs: '+name+' '+stage)
        archives[name] = restore(cloud, token, c, name, item['delivery'], output/name)
        work = output/name/'restored/work'
        mode = read(work/'completed.json')
        if (item['compare']['exit_code'] != 0 or item['compare']['stop_reason'] is not None
                or item['readback']['exit_code'] != 0 or item['readback']['stop_reason'] is not None
                or item['seal'] != binding(work/'completed.json') or mode['mode'] != name
                or mode['inputs'] != dict(original['inputs'][name], model=c['checkpoint'])
                or mode['axes'] != read(EXP/'input-lock.json')['modes'][name]['axis']):
            raise ValueError('Native verified science seal, dependency or expected axis differs')
        actual = {str(p.relative_to(work)): binding(p) for p in work.rglob('*')
                  if p.is_file() and p.name not in ('completed.json', 'restore-admission.json')}
        if actual != mode['files']:
            raise ValueError('Nested native output inventory differs')
        verified[name] = dict(seal=item['seal'], axes=mode['axes'], stage_seconds=mode['stage_seconds'],
                              compare=item['compare'], readback=item['readback'])
    admission = dict(status='SEPARATE_MODE_ADMISSION', phase=c['phase'], source=c['source_commit'],
                     checkpoint=c['checkpoint'], workflow_completed=False, whole_workflow_status='FAILED',
                     whole_workflow_cause=cause, completion_record='absent (HTTP 404)',
                     every_delivered_archive_verified=True, provider_status=stopped['status'],
                     start=running['lastStartTimestamp'], stop=stopped['lastStopTimestamp'],
                     stopped_record=binding(stopped_record), parent=parent, watchdog=watch,
                     terminal=terminal, mode_seals=verified, modes=list(modes),
                     guest_evidence={str(p.relative_to(guest)): binding(p)
                                     for p in sorted(guest.rglob('*')) if p.is_file()},
                     archives={k: v['objects'] for k, v in archives.items()})
    write(output/'admission.json', admission)
    print(admission['status'], admission['phase'], sorted(verified), flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('launch', type=Path)
    cli.add_argument('stopped', type=Path, help='Provider state recorded after the attempt stopped')
    cli.add_argument('guest', type=Path, help='Read-only recovered guest phase evidence')
    cli.add_argument('output', type=Path)
    cli.add_argument('--modes', nargs='+', required=True)
    cli.add_argument('--cause', required=True)
    a = cli.parse_args()
    admit(a.launch, a.stopped, a.guest, a.output, tuple(a.modes), a.cause)
