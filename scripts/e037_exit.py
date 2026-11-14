#!/usr/bin/env python3
"""Preserve systemd's actual main-process exit independently of the worker.

ExecStopPost supplies SERVICE_RESULT/EXIT_CODE/EXIT_STATUS after the scientific
parent has exited. This is separate from scientific completion and watchdog stop.
No cloud lifecycle or scientific operation is exposed.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import time

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding
from e021_control_json import publish
from e021_portable_node import storage_upload


def record(config, environment, epoch=None):
    """Retain actual systemd exit fields; absence/signal is never invented success."""
    result = {k: environment.get(k) for k in ['SERVICE_RESULT', 'EXIT_CODE', 'EXIT_STATUS']}
    status = result['EXIT_STATUS']
    numeric = int(status) if result['EXIT_CODE'] == 'exited' and status is not None and status.isdecimal() else None
    return dict(kind='systemd_main_process_actual_exit', source=config['source_commit'], root=config['root'],
                systemd=result, numeric_exit_code=numeric,
                systemd_reports_success=result['SERVICE_RESULT'] == 'success' and numeric == 0,
                scientific_success_inferred=False, epoch=time.time() if epoch is None else epoch)


def run(path):
    """Publish the actual parent exit and full closed terminal after its process exits."""
    c = json.loads(Path(path).read_text()); root = Path(c['root'])
    if not root.is_relative_to('/srv/dl_binner/experiments/e037') or not c['archive_prefix'].startswith('gs://dl-binner-archive-167650584170/e037/'):
        raise ValueError('Current E037 owned phase required')
    value = record(c, os.environ)
    value.update(boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), config=binding(path),
                 started=json.loads((root / 'started.json').read_text()) if (root / 'started.json').exists() else None)
    # Preserve the actual numeric/signal record before any transport can fail.
    publish(value, root / 'parent-exit.json')
    deliveries = dict(parent_exit=storage_upload(root / 'parent-exit.json', c['archive_prefix'] + 'parent-exit.json'))
    terminal = root / 'terminal.log'
    if terminal.exists():
        snapshot = root / 'parent-terminal-snapshot.log'
        with terminal.open('rb') as source, snapshot.open('xb') as destination: shutil.copyfileobj(source, destination)
        deliveries['closed_parent_terminal_snapshot'] = storage_upload(snapshot, c['archive_prefix'] + 'parent-terminal.log')
    publish(dict(status='PASS', deliveries=deliveries, epoch=time.time()), root / 'parent-exit-delivery.json')
    storage_upload(root / 'parent-exit-delivery.json', c['archive_prefix'] + 'parent-exit-delivery.json')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--config', type=Path, required=True); run(p.parse_args().config)
