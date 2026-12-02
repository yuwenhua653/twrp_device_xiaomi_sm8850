#!/usr/bin/env python3
"""Check the real standard-build output; never assemble or modify an image."""
import struct
import sys
from pathlib import Path

path = Path(sys.argv[1])
with path.open("rb") as image:
    header = image.read(4096)
assert header[:8] == b"ANDROID!", "not an Android boot/recovery image"
kernel_size, ramdisk_size = struct.unpack_from("<II", header, 8)
version = struct.unpack_from("<I", header, 40)[0]
assert version == 4, f"expected v4 header, got {version}"
assert kernel_size == 0, "kernel-less recovery unexpectedly contains a kernel"
assert ramdisk_size > 0, "empty recovery ramdisk"
assert 4096 + ramdisk_size <= path.stat().st_size <= 104857600, "invalid recovery size"
print(f"PASS: header v4, no kernel, ramdisk={ramdisk_size}, image={path.stat().st_size}")
