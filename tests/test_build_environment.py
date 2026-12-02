"""Exercise the actual workflow lunch command's shell/export behavior."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BuildEnvironmentTests(unittest.TestCase):
    def test_lunch_exports_reach_build_shell(self):
        workflow = (ROOT / ".github/workflows/build-myron-oss.yml").read_text()
        command = next(line.strip() for line in workflow.splitlines()
                       if line.strip().startswith("lunch twrp_myron_oss "))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "source").mkdir()
            (root / "logs").mkdir()
            script = r'''
set -e -o pipefail
unset TARGET_PRODUCT TARGET_RELEASE TARGET_BUILD_VARIANT
lunch() {
    export TARGET_PRODUCT="$1" TARGET_RELEASE="$2" TARGET_BUILD_VARIANT="$3"
    echo "$TARGET_PRODUCT $TARGET_RELEASE $TARGET_BUILD_VARIANT"
}
'''
            script += command + '\n'
            script += 'test "$TARGET_PRODUCT" = twrp_myron_oss\n'
            script += 'test "$TARGET_RELEASE" = bp2a\n'
            script += 'test "$TARGET_BUILD_VARIANT" = eng\nwait\n'
            result = subprocess.run(["bash", "-c", script], cwd=root / "source",
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("twrp_myron_oss bp2a eng", (root / "logs/lunch.log").read_text())


if __name__ == "__main__":
    unittest.main()
