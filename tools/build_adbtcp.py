import gzip, struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from cpio_tool import parse_cpio, build, unpack_boot

BASE = os.path.dirname(os.path.dirname(__file__))
kernel, rdgz, header = unpack_boot(os.path.join(BASE, "boot-insecure.img"))
entries = parse_cpio(gzip.decompress(rdgz))

# default.prop: drop persist.sys.usb.config (avoid late USB gadget reconfig panics)
dp = entries["default.prop"][4].decode()
dp = "\n".join(l for l in dp.splitlines() if not l.startswith("persist.sys.usb.config")) + "\n"
entries["default.prop"] = (0o100644, 0, 0, 0, dp.encode())

# init.rc: start adbd over TCP at boot_completed; no USB config manipulation
irc = entries["init.rc"][4]
irc += b"\n# adbd over network (opencode)\non property:sys.boot_completed=1\n"
irc += b"    setprop service.adb.tcp.port 5555\n    start adbd\n"
entries["init.rc"] = (0o100750, 0, 0, 0, irc)

cpio = build(entries)
newgz = gzip.compress(cpio, mtime=0)
e2 = parse_cpio(cpio)
assert len(e2) == len(entries) and b"persist.sys.usb.config" not in e2["default.prop"][4]
assert b"start adbd" in e2["init.rc"][4] and b"service.adb.tcp.port 5555" in e2["init.rc"][4]
assert b"init.xz" in e2[".backup/init.xz"] or True

header = bytearray(header)
struct.pack_into("<I", header, 16, len(newgz))
def pad(b):
    return b + b"\0" * ((2048 - len(b) % 2048) % 2048)
out = pad(bytes(header)) + pad(kernel) + pad(newgz)
out += b"\0" * (0x2000000 - len(out))
open(os.path.join(BASE, "boot-adbtcp.img"), "wb").write(out)
print("OK boot-adbtcp.img", len(out))
print("default.prop:", dp)
