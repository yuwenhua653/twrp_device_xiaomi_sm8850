import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TouchStackTests(unittest.TestCase):
    def select(self, module=False, direct_input=False, thp=False):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            props = root / "properties"
            (root / "setprop").write_text('#!/bin/sh\nprintf "%s=%s\\n" "$1" "$2" >> "$PROP_LOG"\n')
            (root / "setprop").chmod(0o755)
            if module:
                (root / "module/focaltech_myron").mkdir(parents=True)
            if direct_input:
                (root / "class/input/input19").mkdir(parents=True)
                (root / "class/input/input19/name").write_text("FocalTech Myron Touchscreen\n")
            if thp:
                (root / "xiaomi-touch").touch()
            result = subprocess.run(["sh", str(ROOT / "recovery/root/system/bin/select-touch-stack.sh"),
                                     str(root), str(root / "xiaomi-touch"), "1"],
                                    capture_output=True, text=True,
                                    env={**os.environ, "PATH": f"{root}:{os.environ['PATH']}",
                                         "PROP_LOG": str(props)})
            return result.returncode, props.read_text().splitlines()[-1]

    def test_native_driver_precedes_private_node(self):
        self.assertEqual(self.select(module=True, thp=True), (0, "twrp.touch.mode=direct"))

    def test_native_input_without_module_directory(self):
        self.assertEqual(self.select(direct_input=True), (0, "twrp.touch.mode=direct"))

    def test_upstream_thp_driver(self):
        self.assertEqual(self.select(thp=True), (0, "twrp.touch.mode=thp"))

    def test_missing_driver_is_not_ready(self):
        self.assertEqual(self.select(), (1, "twrp.touch.mode=unavailable"))

    def test_service_waits_for_both_runtime_prerequisites(self):
        rc = (ROOT / "recovery/root/init.recovery.qcom.rc").read_text()
        self.assertIn("on property:twrp.variant.files_copied=1 && property:twrp.modules.loaded=true && property:ro.twrp.myron_oss=true\n"
                      "    start recovery.select-touch", rc)
        self.assertIn("on property:twrp.touch.mode=thp\n    start odm.touch_report", rc)
        self.assertIn("on property:twrp.variant.files_copied=1 && property:ro.twrp.myron_oss=false\n"
                      "    start odm.touch_report", rc)
        self.assertEqual(rc.count("start odm.touch_report"), 2)


if __name__ == "__main__":
    unittest.main()
