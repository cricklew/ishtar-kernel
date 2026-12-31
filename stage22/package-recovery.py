#!/usr/bin/env python3
"""Package supplied artifacts into an experimental Android v1 recovery image.

The inputs are supplied by the operator. This program never accesses a device.
"""
import argparse
import gzip
import hashlib
import pathlib
import struct
import subprocess
import sys
import tempfile

p = argparse.ArgumentParser(description=__doc__)
for option in ('uboot', 'uboot-dtb', 'vendor-dtb', 'dtbo', 'mkbootimg', 'output'):
    p.add_argument('--' + option, type=pathlib.Path, required=True)
p.add_argument('--ram-output', type=pathlib.Path, help='Optional RAM test image without recovery DTBO. Never flash.')
a = p.parse_args()
raw = a.dtbo.read_bytes()
if len(raw) < 32:
    sys.exit('DTBO header too short')
magic, total, header, entry_size, count, offset, page, version = struct.unpack_from('>8I', raw)
if magic != 0xd7b7ab1e or not (32 <= header <= total <= len(raw)) or entry_size < 32 or offset < header or offset + count * entry_size > total or not count:
    sys.exit('Invalid DTBO table')
for i in range(count):
    size, start = struct.unpack_from('>2I', raw, offset + i * entry_size)
    if start + size > total or size < 40 or struct.unpack_from('>2I', raw, start) != (0xd00dfeed, size):
        sys.exit(f'Invalid DTBO entry {i}')
if a.output.exists() or (a.ram_output and (a.ram_output.exists() or a.output.resolve() == a.ram_output.resolve())):
    sys.exit('Output exists')
with tempfile.TemporaryDirectory() as tmp:
    d = pathlib.Path(tmp)
    payload = gzip.compress(a.uboot.read_bytes() + a.uboot_dtb.read_bytes(), compresslevel=9, mtime=0) + a.vendor_dtb.read_bytes()
    (d / 'kernel').write_bytes(payload)
    (d / 'ramdisk').write_bytes(b'')
    (d / 'dtbo').write_bytes(raw[:total])
    cmd = [sys.executable, str(a.mkbootimg), '--header_version', '1',
           '--kernel', str(d / 'kernel'), '--ramdisk', str(d / 'ramdisk'),
           '--base', '0', '--kernel_offset', '0', '--tags_offset', '0x100',
           '--pagesize', '4096']
    subprocess.run(cmd + ['--recovery_dtbo', str(d / 'dtbo'), '-o', str(d / 'image')], check=True)
    image = (d / 'image').read_bytes()
    dtbo_size, dtbo_offset, hdr = struct.unpack_from('<IQI', image, 1632)
    if image[:8] != b'ANDROID!' or hdr != 1648 or dtbo_size != total or image[dtbo_offset:dtbo_offset + total] != raw[:total]:
        sys.exit('Image verification failed')
    if struct.unpack_from('<I', image, 40)[0] != 1 or image[4096:4096 + len(payload)] != payload:
        sys.exit('Kernel payload or header version mismatch')
    if dtbo_offset != (4096 + len(payload) + 4095) // 4096 * 4096:
        sys.exit('Unexpected DTBO offset')
    if a.ram_output:
        subprocess.run(cmd + ['-o', str(d / 'ram')], check=True)
        ram = (d / 'ram').read_bytes()
        if len(ram) != dtbo_offset or ram[4096:] != image[4096:dtbo_offset] or struct.unpack_from('<IQI', ram, 1632) != (0, 0, 1648):
            sys.exit('RAM image verification failed')
        with a.ram_output.open('xb') as out:
            out.write(ram)
        print('RAM only:', len(ram), 'SHA256:', hashlib.sha256(ram).hexdigest())
    with a.output.open('xb') as out:
        out.write(image)
    print('Size:', len(image), 'SHA256:', hashlib.sha256(image).hexdigest())
    print('Recovery DTBO offset:', dtbo_offset, 'size:', dtbo_size)
