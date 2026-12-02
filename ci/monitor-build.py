#!/usr/bin/env python3
"""Stream bounded, read-only resource snapshots outside the build cgroup."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import signal
import subprocess
import threading


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError as error:
        return f"unavailable: {error.strerror}"


def command(args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=3)
        return (result.stdout or result.stderr).strip()[:6000]
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"unavailable: {type(error).__name__}"


def snapshot():
    info = read('/proc/meminfo').splitlines()
    data = {
        'utc': datetime.now(timezone.utc).isoformat(),
        'host_memory': [line for line in info if line.startswith(
            ('MemTotal:', 'MemAvailable:', 'SwapTotal:', 'SwapFree:'))],
        'host_pressure': read('/proc/pressure/memory'),
        'scope': command(['systemctl', 'show', 'twrp-build.scope',
                          '-p', 'ActiveState', '-p', 'Result', '-p', 'MemoryCurrent',
                          '-p', 'MemoryPeak', '-p', 'CPUUsageNSec']),
        # Names and counters only; never dump command arguments or environment.
        'soong_processes': command(['ps', '-C', 'soong_build',
                                   '-o', 'pid,stat,pcpu,rss,etime,wchan:30']),
    }
    group = command(['systemctl', 'show', 'twrp-build.scope',
                     '--property=ControlGroup', '--value'])
    if group.startswith('/') and '\n' not in group:
        root = Path('/sys/fs/cgroup') / group.lstrip('/')
        data['cgroup'] = {name: read(root / name) for name in (
            'memory.current', 'memory.peak', 'memory.events', 'memory.swap.current',
            'memory.pressure', 'cpu.stat', 'io.stat')}
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('log_dir', type=Path)
    parser.add_argument('--once', action='store_true')
    args = parser.parse_args()
    args.log_dir.mkdir(parents=True, exist_ok=True)
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    with (args.log_dir / 'resources.jsonl').open('a', buffering=1) as log:
        while not stop.is_set():
            line = json.dumps(snapshot(), ensure_ascii=True)
            log.write(line + '\n')
            print('[build-resources] ' + line, flush=True)
            if args.once or stop.wait(30):
                break


if __name__ == '__main__':
    main()
