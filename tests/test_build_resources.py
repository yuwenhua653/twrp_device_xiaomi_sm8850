"""Exercise live diagnostics and workflow cleanup when the scoped build dies."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BuildResourceTests(unittest.TestCase):
    def test_monitor_flushes_before_exit_and_handles_missing_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # A failed/unloaded scope must not prevent host diagnostics.
            (root / 'systemctl').write_text('#!/bin/sh\necho "Unit not found" >&2\nexit 1\n')
            (root / 'systemctl').chmod(0o755)
            process = subprocess.Popen(
                [sys.executable, '-u', str(ROOT / 'ci/monitor-build.py'), str(root)],
                env={**os.environ, 'PATH': f'{root}:{os.environ["PATH"]}'},
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                import selectors
                selector = selectors.DefaultSelector()
                selector.register(process.stdout, selectors.EVENT_READ)
                self.assertTrue(selector.select(timeout=5), 'No live snapshot received')
                line = process.stdout.readline()
                self.assertIn('[build-resources]', line)
                self.assertIn('Unit not found', line)
                self.assertIn('MemAvailable:', line)
                self.assertTrue((root / 'resources.jsonl').read_text())
                process.send_signal(signal.SIGTERM)
                process.communicate(timeout=5)
                self.assertEqual(process.returncode, 0)
                selector.close()
            finally:
                if process.poll() is None:
                    process.kill()
                    process.communicate()

    def test_workflow_preserves_build_failure_and_stops_monitor(self):
        workflow = (ROOT / '.github/workflows/build-myron-oss.yml').read_text()
        block = workflow.split('      - name: Build standard recoveryimage\n', 1)[1]
        block = block.split('      - name: Collect runner diagnostics\n', 1)[0]
        script = textwrap.dedent(block.split('        run: |\n', 1)[1])
        for code in (0, 42, 137, 143):
            with self.subTest(code=code), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / 'source').mkdir()
                (root / 'logs').mkdir()
                (root / 'device-tree').symlink_to(ROOT, target_is_directory=True)
                (root / 'bin').mkdir()
                sudo = root / 'bin/sudo'
                sudo.write_text('#!/bin/sh\nif [ "$1" = systemd-run ]; then exit '
                                + str(code) + '; fi\nexit 0\n')
                sudo.chmod(0o755)
                result = subprocess.run(['bash', '-c', script], cwd=root / 'source',
                                        env={**os.environ, 'PATH': f'{root}/bin:{os.environ["PATH"]}'},
                                        capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                self.assertEqual((root / 'logs/build-exit.txt').read_text().strip(),
                                 f'Build shell exit code: {code}')
                self.assertIn('[build-resources]', result.stdout)


if __name__ == '__main__':
    unittest.main()
