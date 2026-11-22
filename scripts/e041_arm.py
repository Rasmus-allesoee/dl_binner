#!/usr/bin/env python3
"""Bind the held E041 systemd parent and tested exit watcher to this boot."""
import argparse
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e009_exit_watchdog import identity
from e024_coverage import binding, write
from e031_phase import service_content
from e037_oom_probe import qualify
from e039_arm import system
from e041_phase import BOOT, ROOT, read, validate


def arm(path):
    """Arm current-identity shutdown before the independently checked release."""
    c = read(path)
    root = validate(c)
    boot = BOOT.read_text().strip()
    username, name = c['user'], c['service_name']
    user = pwd.getpwnam(username)
    if (os.getuid() != 0 or read(root/'host.json')['boot_id'] != boot
            or time.time() >= c['setup_deadline_epoch']):
        raise ValueError('Fresh root arming on the admitted boot required')
    qualify(ROOT, root, name, username)
    directory = Path('/run/systemd/system')
    parent, watch = name+'.service', name+'-exit'
    program = ROOT/'scripts/e041_phase.py'
    body = service_content(root, '/usr/bin/python3', program, path, username)
    body = body.replace('E031 bounded common-version cached discovery repair', 'E041 cached cross-bin comparison')
    body += ('OOMPolicy=continue\nMemoryMax=42000000000\n'
             f'RuntimeMaxSec={int(c["review_deadline_epoch"]-time.time())}\n'
             f'ExecStopPost=/usr/bin/python3 -I -B {program} --config {path} --parent-exit\n')
    (directory/parent).write_text(body)
    system('daemon-reload')
    system('start', parent)
    for _ in range(120):
        if (root/'started.json').is_file():
            break
        time.sleep(.1)
    process = identity(int(system('show', parent, '-p', 'MainPID', '--value')))
    if not process or read(root/'started.json')['identity'] != process:
        raise ValueError('Held parent actual identity differs')
    limits = system('show', parent, '-p', 'OOMPolicy', '-p', 'MemoryMax', '-p', 'RuntimeMaxUSec')
    if 'OOMPolicy=continue' not in limits or 'MemoryMax=42000000000' not in limits:
        raise ValueError('Held parent resource controls differ')
    wd = root/'watchdog'
    wd.mkdir()
    for script in ('e009_exit_watchdog.py', 'e011_exit_watchdog.py'):
        shutil.copyfile(ROOT/'scripts'/script, wd/script)
    state = Path('/var/lib')/watch
    config = wd/'current.json'
    write(config, dict(boot_id=boot, process=process, workflow_root=str(root), exit_grace_seconds=90,
                       exit_snapshot_uri=c['archive_prefix']+'watchdog-exit.json'))
    (directory/(watch+'.service')).write_text(
        '[Unit]\nDescription=E041 current-boot process shutdown\n[Service]\nType=oneshot\n'
        f'ExecStart=/usr/bin/python3 -I -B {wd}/e011_exit_watchdog.py --base {wd}/e009_exit_watchdog.py '
        f'--config {config} --state {state} --evidence {root}/logs\nTimeoutStartSec=60\n')
    timer = watch+'.timer'
    (directory/timer).write_text(f'[Timer]\nOnActiveSec=1\nOnUnitActiveSec=30\nAccuracySec=1\nUnit={watch}.service\n')
    system('daemon-reload')
    system('start', timer)
    system('start', watch+'.service')
    live = read(state/'status.json')
    if (live['boot_id'] != boot or live['expected_process'] != process
            or live['observed_process'] != process or live['decision'] != 'workflow alive'):
        raise ValueError('Watcher does not see the actual held parent')
    with (root/'logs/watchdog-native-tests.log').open('x') as stream:
        subprocess.run(['/usr/bin/python3','-I','-B','-m','unittest','discover','-s',str(ROOT/'tests'),
                        '-p','test_e009_exit_watchdog.py','-v'], cwd=ROOT, stdout=stream,
                       stderr=subprocess.STDOUT, check=True, timeout=30)
    proof = dict(status='ARMED_AND_TESTED', boot_id=boot, process=process, parent=parent, watchdog=timer,
                 watcher_sources={p.name: binding(p) for p in wd.glob('*.py')}, systemd_limits=limits,
                 provider_deadline_epoch=c['provider_deadline_epoch'])
    for name, value in [('watchdog-live-before-release.json', live), ('supervision.json', proof)]:
        file = root/'logs'/name
        write(file, value)
        os.chown(file, user.pw_uid, user.pw_gid)
    if (any(system('is-active', unit) != 'active' for unit in (parent, timer))
            or identity(process['pid']) != process):
        raise ValueError('Held parent or watcher changed')
    print('E041_SUPERVISION_READY', json.dumps(proof), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    arm(parser.parse_args().config)
