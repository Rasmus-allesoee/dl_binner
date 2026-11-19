#!/usr/bin/env python3
"""Arm E038's held systemd parent and its independent exit watcher."""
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
from e024_coverage import binding
from e031_phase import service_content
from e037_oom_probe import qualify
from e038_phase import ROOT, validate


def call(*argv):
    """Use native service status, with a bounded systemd client timeout."""
    return subprocess.check_output(argv, text=True, timeout=35).strip()


def arm(path):
    """Test and pin the actual live parent without releasing scientific work."""
    c = json.loads(path.read_text())
    validate(c)
    r = Path(c['root'])
    host = json.loads((r / 'host.json').read_text())
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    user, unit = c['user'], c['service_name']
    account = pwd.getpwnam(user)
    if os.geteuid() != 0 or user != host['user'] or boot != host['boot_id']:
        raise ValueError('E038 arming requires the current admitted boot and user')
    watch = unit + '-exit'
    wd = r / 'watchdog'
    wd.mkdir()
    sources = {}
    for name in ['e009_exit_watchdog.py', 'e011_exit_watchdog.py']:
        shutil.copyfile(ROOT / 'scripts' / name, wd / name)
        sources[name] = binding(wd / name)
    qualify(ROOT, r, unit, user)
    directory = Path('/run/systemd/system')
    remaining = int(c['review_deadline_epoch'] - time.time())
    program = ROOT / 'scripts/e038_phase.py'
    exit_program = f'/usr/bin/python3 -I -B {program} --config {path} --parent-exit'
    service = service_content(r, '/usr/bin/python3', program, path, user)
    service = service.replace('E031 bounded common-version cached discovery repair', 'E038 indexed taxonomy')
    service = service.replace('[Unit]\n', '[Unit]\nRefuseManualStop=yes\n')
    service += (f'OOMPolicy=continue\nMemoryMax=52000000000\nRuntimeMaxSec={remaining}\n'
                f'ExecStopPost={exit_program}\n')
    (directory / (unit + '.service')).write_text(service)
    call('systemctl', 'daemon-reload')
    call('systemctl', 'start', unit + '.service')
    properties = call('systemctl', 'show', unit + '.service', '-p', 'OOMPolicy',
                      '-p', 'MemoryMax', '-p', 'RuntimeMaxUSec')
    if 'OOMPolicy=continue' not in properties or 'MemoryMax=52000000000' not in properties:
        raise ValueError('Actual E038 memory and OOM limits disagree')
    (r / 'logs/systemd-guard.log').write_text(properties + '\n')
    for _ in range(100):
        if (r / 'started.json').is_file():
            break
        time.sleep(.1)
    else:
        raise ValueError('E038 held parent failed to publish identity')
    pid = int(call('systemctl', 'show', unit + '.service', '-p', 'MainPID', '--value'))
    process = identity(pid)
    started = json.loads((r / 'started.json').read_text())
    if process is None or process != started['identity'] or started['boot_id'] != boot:
        raise ValueError('Started parent and current process identity differ')
    state_dir = Path('/run') / watch
    state_dir.mkdir()
    cfg = state_dir / 'current.json'
    cfg.write_text(json.dumps(dict(boot_id=boot, process=process, workflow_root=str(r),
                   exit_grace_seconds=60, exit_snapshot_uri=c['archive_prefix'] + 'watchdog-exit.json')))
    watcher = ('[Unit]\nDescription=E038 current-boot/process exit shutdown\n[Service]\nType=oneshot\n'
        f'ExecStart=/usr/bin/python3 -I -B {wd}/e011_exit_watchdog.py --base {wd}/e009_exit_watchdog.py '
        f'--config {cfg} --state /var/lib/{watch} --evidence {r}/logs\nTimeoutStartSec=60\n')
    (directory / (watch + '.service')).write_text(watcher)
    timer = ('[Unit]\nDescription=Check E038 parent every 30 seconds\n[Timer]\n'
             f'OnActiveSec=1\nOnUnitActiveSec=30\nAccuracySec=1\nUnit={watch}.service\n')
    (directory / (watch + '.timer')).write_text(timer)
    call('systemctl', 'daemon-reload')
    call('systemctl', 'start', watch + '.timer')
    call('systemctl', 'start', watch + '.service')
    live = json.loads((Path('/var/lib') / watch / 'status.json').read_text())
    if (live['decision'] != 'workflow alive' or live['expected_process'] != process
            or live['observed_process'] != process or live['boot_id'] != boot):
        raise ValueError('Native watchdog does not see the exact held parent')
    log = r / 'logs/watchdog-native-tests.log'
    with log.open('x') as f:
        subprocess.run(['/usr/bin/python3', '-I', '-B', '-m', 'unittest', 'discover',
            '-s', str(ROOT / 'tests'), '-p', 'test_e009_exit_watchdog.py', '-v'],
            cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, check=True, timeout=30)
    probe = wd / 'test-exit.py'
    probe.write_text('import json,os,sys\nfrom pathlib import Path\n'
        f'sys.path.insert(0,{str(ROOT / "scripts")!r})\nfrom e037_exit import record\n'
        'cfg, out = map(Path, sys.argv[1:])\nout.write_text(json.dumps(record(json.loads(cfg.read_text()),os.environ)))\n')
    proof = {}
    cases = [('normal', ['/bin/true']), ('killed', ['/usr/bin/python3', '-I', '-c',
              'import os,signal; os.kill(os.getpid(),signal.SIGKILL)'])]
    for label, argv in cases:
        out = r / 'logs' / ('systemd-' + label + '.json')
        post = f'/usr/bin/python3 -I -B {probe} {path} {out}'
        test = subprocess.run(['systemd-run', '--wait', '--collect', '--unit=' + unit + '-' + label,
            '--property=Type=oneshot', '--property=User=' + user, '--property=ExecStopPost=' + post,
            *argv], text=True, capture_output=True, timeout=35)
        value = json.loads(out.read_text())
        code = value['systemd']['EXIT_CODE']
        expected = code == 'exited' and value['numeric_exit_code'] == 0 and test.returncode == 0
        if (label == 'normal' and not expected) or (label == 'killed' and
                (code != 'killed' or value['numeric_exit_code'] is not None or test.returncode == 0)):
            raise ValueError('Actual systemd normal/signal exit contract failed')
        proof[label] = dict(systemd_result=test.returncode, fields=value['systemd'])
    for name, value in [('watchdog-live-before-release.json', live), ('supervision.json',
            dict(status='ARMED_AND_TESTED', boot_id=boot, process=process, watchdog=watch + '.timer',
                 parent=unit + '.service', watcher_sources=sources, native_exit_probes=proof,
                 child_OOM_proof=binding(r / 'gates/oom-containment.json'),
                 provider_stop_epoch=c['provider_deadline_epoch'], setup_expiry=c['setup_deadline_epoch']))]:
        target = r / 'logs' / name
        target.write_text(json.dumps(value, indent=2) + '\n')
        os.chown(target, account.pw_uid, account.pw_gid)
    if call('systemctl', 'is-active', unit + '.service') != 'active' or call(
            'systemctl', 'is-active', watch + '.timer') != 'active' or identity(pid) != process:
        raise ValueError('E038 supervision changed before release')
    print('E038_SUPERVISION_READY', json.dumps(dict(process=process, boot_id=boot)), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    arm(p.parse_args().config)
