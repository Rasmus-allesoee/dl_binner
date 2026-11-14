#!/usr/bin/env python3
"""Verify the exact official MMseqs2 Linux executable and real loader aliases."""
import argparse
import json
from pathlib import Path
import platform
import re
import subprocess
import sys

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding, write


def run(binary, output):
    """Exercise version/ELF/AVX2 and bind resolved native libraries, without tools fits."""
    from dl_binner.taxonomy.classifier import VERSION
    binary, output = Path(binary).absolute(), Path(output)
    if platform.system() != 'Linux' or platform.machine() != 'x86_64': raise ValueError('Native Linux x86_64 required')
    flags = Path('/proc/cpuinfo').read_text()
    if not re.search(r'\bavx2\b', flags): raise ValueError('Pinned official AVX2 binary requires CPU AVX2')
    version = subprocess.run([str(binary), 'version'], capture_output=True, text=True, check=True)
    if version.stdout.strip() != VERSION: raise ValueError('Pinned MMseqs2 native version differs')
    file = subprocess.check_output(['file', str(binary)], text=True)
    if 'ELF 64-bit' not in file: raise ValueError('Official Linux ELF required')
    loaded = subprocess.run(['ldd', str(binary)], capture_output=True, text=True)
    libraries = {}
    if loaded.returncode:
        if not any(x in (loaded.stdout + loaded.stderr).lower() for x in ['not a dynamic executable', 'statically linked']):
            raise ValueError('Native classifier loader failed: ' + loaded.stderr)
    else:
        for line in loaded.stdout.splitlines():
            match = re.search(r'(/\S+)\s+\(', line)
            if match:
                alias = Path(match.group(1)); target = alias.resolve(strict=True)
                if not target.is_file(): raise ValueError('Native loader target is not a regular file')
                libraries[str(alias)] = dict(resolved=str(target), **binding(target))
    write(output, dict(status='PASS_ACTUAL_LINUX_CLASSIFIER', binary=binding(binary), version=VERSION,
          architecture=platform.machine(), AVX2=True, ELF=file.strip(), loader_exit=loaded.returncode,
          raw_loader=loaded.stdout + loaded.stderr, normal_library_aliases=libraries,
          whole_process_RAM_qualified=False, full_database_qualified=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--binary', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True); a = p.parse_args(); run(a.binary, a.output)
