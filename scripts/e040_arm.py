#!/usr/bin/env python3
"""Arm a held E040 systemd parent and independently verify exit supervision."""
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
from e040_phase import BOOT, ROOT, read, scope


def system(*args):
    """Use bounded native systemd calls and require their actual success."""
    return subprocess.check_output(['systemctl',*args],text=True,timeout=45).strip()


def arm(path):
    """Start but hold the workflow, then establish a fresh boot/process exit watcher."""
    c=read(path)
    root=scope(c)
    host=read(root/'host.json')
    boot=BOOT.read_text().strip()
    user, unit=c['user'],c['service_name']
    account=pwd.getpwnam(user)
    if os.getuid()!=0 or host['boot_id']!=boot or host['user']!=user or time.time()>=c['setup_deadline_epoch']:
        raise ValueError('Current root arming and held setup clock required')
    qualify(ROOT,root,unit,user)
    wd=root/'watchdog'
    wd.mkdir()
    for n in ['e009_exit_watchdog.py','e011_exit_watchdog.py']:
        shutil.copyfile(ROOT/'scripts'/n,wd/n)
    program=ROOT/'scripts/e040_phase.py'
    remaining=int(c['review_deadline_epoch']-time.time())
    unitdir=Path('/run/systemd/system')
    parent=unit+'.service'
    service=service_content(root,'/usr/bin/python3',program,path,user)
    service=service.replace('E031 bounded common-version cached discovery repair', 'E040 independent native references and Oral taxonomy')
    service=service.replace('[Unit]\n','[Unit]\nRefuseManualStop=yes\n')
    service+=(f'OOMPolicy=continue\nMemoryMax=57000000000\nRuntimeMaxSec={remaining}\n'
              f'ExecStopPost=/usr/bin/python3 -I -B {program} --config {path} --parent-exit\n')
    (unitdir/parent).write_text(service)
    system('daemon-reload')
    system('start',parent)
    for _ in range(120):
        if (root/'started.json').is_file():
            break
        time.sleep(.1)
    else:
        raise ValueError('Held parent never published startup')
    process=identity(int(system('show',parent,'-p','MainPID','--value')))
    if not process or read(root/'started.json')['identity']!=process:
        raise ValueError('Held parent native process differs')
    limits=system('show',parent,'-p','OOMPolicy','-p','MemoryMax','-p','RuntimeMaxUSec')
    if 'OOMPolicy=continue' not in limits or 'MemoryMax=57000000000' not in limits:
        raise ValueError('Native process service limits differ')
    watch=unit+'-exit'
    state=Path('/var/lib')/watch
    watcher_cfg=wd/'current.json'
    write(watcher_cfg,dict(boot_id=boot,process=process,workflow_root=str(root),exit_grace_seconds=60,
                          exit_snapshot_uri=c['archive_prefix']+'watchdog-exit.json'))
    (unitdir/(watch+'.service')).write_text(
        '[Unit]\nDescription=E040 current-boot process shutdown\n[Service]\nType=oneshot\n'
        f'ExecStart=/usr/bin/python3 -I -B {wd}/e011_exit_watchdog.py --base {wd}/e009_exit_watchdog.py '
        f'--config {watcher_cfg} --state {state} --evidence {root}/logs\nTimeoutStartSec=60\n')
    (unitdir/(watch+'.timer')).write_text(
        f'[Timer]\nOnActiveSec=1\nOnUnitActiveSec=30\nAccuracySec=1\nUnit={watch}.service\n')
    system('daemon-reload')
    system('start',watch+'.timer')
    system('start',watch+'.service')
    live=read(state/'status.json')
    if (live['boot_id']!=boot or live['decision']!='workflow alive'
            or live['observed_process']!=process or live['expected_process']!=process):
        raise ValueError('Live exit watcher sees a foreign parent')
    log=root/'logs/watchdog-native-tests.log'
    with log.open('x') as out:
        subprocess.run(['/usr/bin/python3','-I','-B','-m','unittest','discover','-s',str(ROOT/'tests'),
                        '-p','test_e009_exit_watchdog.py','-v'],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT,
                       check=True,timeout=30)
    for closed in ('actual-child-oom.log','watchdog-native-tests.log'):
        os.chown(root/'logs'/closed, account.pw_uid, account.pw_gid)
    s=dict(status='ARMED_AND_TESTED',boot_id=boot,process=process,parent=parent,watchdog=watch+'.timer',
           watcher_sources={p.name:binding(p) for p in wd.glob('*.py')},systemd_limits=limits,
           provider_deadline_epoch=c['provider_deadline_epoch'])
    for name, value in [('watchdog-live-before-release.json',live),('supervision.json',s)]:
        q=root/'logs'/name
        write(q,value)
        os.chown(q,account.pw_uid,account.pw_gid)
    if any(system('is-active',u)!='active' for u in [parent,watch+'.timer']) or intent_changed(process):
        raise ValueError('Held parent/watcher changed before release')
    print('E040_SUPERVISION_READY',json.dumps(s),flush=True)


def intent_changed(process):
    """Refuse process replacement between test and release."""
    return identity(process['pid'])!=process


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--config',type=Path,required=True)
    arm(cli.parse_args().config)
