#!/usr/bin/env python3
"""Host checks for product isolation, module roots and ADSP readiness."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def board(product):
    keys = ["TW_LOAD_VENDOR_MODULES", "TW_LOAD_VENDOR_BOOT_MODULES",
            "TW_LOAD_VENDOR_MODULES_EXCLUDE_GKI", "BOARD_SUPER_PARTITION_SIZE",
            "BOARD_QTI_DYNAMIC_PARTITIONS_SIZE",
            "BOARD_EXCLUDE_KERNEL_FROM_RECOVERY_IMAGE", "TARGET_SYSTEM_PROP"]
    source = f"DEVICE_PATH := {ROOT}\nTARGET_PRODUCT := {product}\n"
    source += f"include {ROOT}/BoardConfig.mk\n"
    source += "\n".join(f"$(info {k}=$({k}))" for k in keys)
    source += "\n.PHONY: all\nall:;@:\n"
    output = subprocess.check_output(["make", "--no-print-directory", "-f", "-"],
                                     input=source, text=True)
    return dict(line.split("=", 1) for line in output.splitlines() if "=" in line)


class ProductTests(unittest.TestCase):
    def test_partition_tool_capacity_matches_selected_board(self):
        for product in ("twrp_myron_oss", "twrp_sm8850"):
            config = board(product)
            capacity = []
            profile = []
            for name in config["TARGET_SYSTEM_PROP"].split():
                capacity.extend(line.split("=", 1)[1] for line in Path(name).read_text().splitlines()
                                if line.startswith("ro.dynamic.full_size="))
                profile.extend(line.split("=", 1)[1] for line in Path(name).read_text().splitlines()
                               if line.startswith("ro.twrp.myron_oss="))
            self.assertEqual(capacity, [config["BOARD_SUPER_PARTITION_SIZE"]], product)
            self.assertEqual(profile, ["true" if product == "twrp_myron_oss" else "false"])

    def test_repo_resolves_recovery_revision_without_origin(self):
        manifest = ET.parse(ROOT / "oss/twrp-source.xml").getroot()
        project = manifest.find("extend-project")
        self.assertEqual(project.attrib["name"], "android_bootable_recovery")
        self.assertEqual(project.attrib["path"], "bootable/recovery")
        self.assertEqual(project.attrib["revision"], "06dee2564f56ed0ab319686dfd3302d8ed06276d")
        workflow = (ROOT / ".github/workflows/build-myron-oss.yml").read_text()
        self.assertLess(workflow.index("cp ../device-tree/oss/twrp-source.xml"), workflow.index("repo sync -c"))
        self.assertNotIn("fetch --depth=1 origin", workflow)

    def test_oss_dependencies_and_geometry(self):
        config = board("twrp_myron_oss")
        modules = config["TW_LOAD_VENDOR_MODULES"].strip('"').split()
        self.assertEqual(len(modules), len(set(modules)))
        for name in ["focaltech_myron", "msm_drm", "smcinvoke_dlkm", "ufs-qcom",
                     "qcom_ice", "arm_smmu", "q6_dlkm", "adsp_loader_dlkm",
                     "nxp-nci", "spcom"]:
            self.assertIn(name + ".ko", modules)
        self.assertNotIn("focaltech_touch_3685g.ko", modules)
        self.assertEqual(config["TW_LOAD_VENDOR_BOOT_MODULES"], "true")
        self.assertEqual(config["TW_LOAD_VENDOR_MODULES_EXCLUDE_GKI"], "false")
        self.assertEqual(config["BOARD_SUPER_PARTITION_SIZE"], "14495514624")
        self.assertEqual(config["BOARD_QTI_DYNAMIC_PARTITIONS_SIZE"], "14491320320")
        self.assertEqual(config["BOARD_EXCLUDE_KERNEL_FROM_RECOVERY_IMAGE"], "true")

    def test_stock_product_remains_separate(self):
        config = board("twrp_sm8850")
        self.assertIn("focaltech_touch_3685g.ko", config["TW_LOAD_VENDOR_MODULES"])
        self.assertNotIn("focaltech_myron.ko", config["TW_LOAD_VENDOR_MODULES"])
        self.assertEqual(config["TW_LOAD_VENDOR_BOOT_MODULES"], "")
        self.assertEqual(config["BOARD_SUPER_PARTITION_SIZE"], "13421772800")


class AdspTests(unittest.TestCase):
    def probe(self, devices):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            props = root / "properties"
            (root / "setprop").write_text('#!/bin/sh\nprintf "%s=%s\\n" "$1" "$2" >> "$PROP_LOG"\n')
            (root / "setprop").chmod(0o755)
            for number, firmware, state in devices:
                path = root / f"remoteproc{number}"
                path.mkdir()
                (path / "firmware").write_text(firmware + "\n")
                (path / "state").write_text(state + "\n")
            result = subprocess.run(["sh", str(ROOT / "recovery/root/vendor/bin/wait-adsp-ready.sh"),
                                     str(root), "1"], capture_output=True, text=True,
                                    env={**os.environ, "PATH": f"{root}:{os.environ['PATH']}",
                                         "PROP_LOG": str(props)})
            return result.returncode, props.read_text().splitlines()[-1]

    def test_adsp_after_probe_reordering(self):
        self.assertEqual(self.probe([(1, "cdsp.mdt", "running"), (7, "adsp.mdt", "running")]),
                         (0, "twrp.adsp.ready=true"))

    def test_running_other_dsp_is_not_adsp(self):
        self.assertEqual(self.probe([(1, "cdsp.mdt", "running"), (2, "adsp.mdt", "offline")]),
                         (1, "twrp.adsp.ready=false"))

    def test_missing_adsp(self):
        self.assertEqual(self.probe([]), (1, "twrp.adsp.ready=false"))

    def test_firmware_with_directory(self):
        self.assertEqual(self.probe([(3, "qcom/canoe/adsp.mdt", "running")]),
                         (0, "twrp.adsp.ready=true"))


if __name__ == "__main__":
    unittest.main()
