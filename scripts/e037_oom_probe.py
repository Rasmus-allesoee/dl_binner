#!/usr/bin/env python3
"""Test real child-OOM containment in an isolated 96 MiB native service.

The dummy parent uses the actual process supervisor and survives to retain the
child exit, memory.events and closed failure collection. It does not allocate
the research service's 52 GB, stop that service, or touch scientific inputs.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e024_coverage import write


def parent(output):
    """Run one guaranteed-overlimit dummy child and retain its negative exit."""
    from e009_owner import supervisor
    root = Path(output); root.mkdir()
    relative = next(x.split(':', 2)[2] for x in Path('/proc/self/cgroup').read_text().splitlines() if x.startswith('0::'))
    cg = Path('/sys/fs/cgroup') / relative.lstrip('/')
    def counters(): return dict((k, int(v)) for k, v in (l.split() for l in (cg / 'memory.events').read_text().splitlines()))
    before = counters(); group = (cg / 'memory.oom.group').read_text().strip()
    if group != '0': raise ValueError('Child-only kernel OOM behavior required')
    sup = supervisor(); caught = False
    try:
        sup.supervise(['/usr/bin/python3', '-I', '-B', '-c',
                       'import time;x=bytearray(384*1024**2);time.sleep(10)'],
                      root / 'child.log', 25, 1_000_000_000, sup.isolated_env(1), sample_root=os.getpid())
    except RuntimeError: caught = True
    receipt = json.loads((root / 'child.exit.json').read_text()); after = counters()
    if not caught or receipt['exit_code'] != -9 or after['oom_kill'] <= before['oom_kill']:
        raise ValueError('Actual child OOM/negative exit was not observed')
    write(root / 'collected-after-oom.json', dict(status='PASS_PARENT_SURVIVED_CHILD_OOM_AND_COLLECTED',
          parent_pid=os.getpid(), child=receipt, cgroup_before=before, cgroup_after=after,
          memory_oom_group=group, actual_science_started=False))


def qualify(repo, root, unit, user):
    """Require the real Linux service to retain collection after a child OOM."""
    repo, root = Path(repo), Path(root); target = root / 'gates/actual-child-oom'
    # Type=oneshot waits for ExecStart to finish. RemainAfterExit retains the
    # successful unit for property inspection; --wait would wait for deactivation.
    argv = ['systemd-run', '--unit=' + unit + '-oom-probe', '--property=Type=oneshot',
            '--property=RemainAfterExit=yes',
            '--property=User=' + user, '--property=OOMPolicy=continue', '--property=MemoryMax=100663296',
            '--property=RuntimeMaxSec=45', '/usr/bin/python3', '-I', '-B',
            str(repo / 'scripts/e037_oom_probe.py'), '--output', str(target)]
    r = subprocess.run(argv, capture_output=True, text=True, timeout=60)
    (root / 'logs/actual-child-oom.log').write_text(r.stdout + r.stderr)
    value = json.loads((target / 'collected-after-oom.json').read_text())
    observed = subprocess.check_output(['systemctl', 'show', unit + '-oom-probe.service',
                       '-p', 'LoadState', '-p', 'ActiveState', '-p', 'OOMPolicy', '-p', 'ExecMainStatus', '-p', 'Result'], text=True)
    if (r.returncode != 0 or value['status'] != 'PASS_PARENT_SURVIVED_CHILD_OOM_AND_COLLECTED'
            or 'LoadState=loaded' not in observed or 'ActiveState=active' not in observed
            or 'OOMPolicy=continue' not in observed or 'ExecMainStatus=0' not in observed):
        raise ValueError('Native actual OOM containment/collection failed')
    write(root / 'gates/oom-containment.json', dict(status='PASS', command=argv,
          systemd_exit=r.returncode, service_properties=observed, collected=value,
          test_memory_max_bytes=100663296, research_memory_max_bytes=52_000_000_000))
    subprocess.run(['systemctl', 'stop', unit + '-oom-probe.service'], check=True, capture_output=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--output', type=Path, required=True)
    parent(p.parse_args().output)
