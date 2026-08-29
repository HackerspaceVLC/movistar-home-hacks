import gzip, struct, sys, os, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from cpio_tool import parse_cpio, build, unpack_boot

BASE = os.path.dirname(os.path.dirname(__file__))
CFG = BASE + "/dropbear-cfg"
DB = BASE + "/build/dropbear-2024.86/dropbearmulti.strip"


def gen_cfg():
    # Generate the dropbear host keys and account files if missing. Never
    # version-control these: they are per-image secrets.
    os.makedirs(CFG, exist_ok=True)
    for kt, fn in (("ed25519", "dropbear_ed25519_host_key"),
                   ("rsa", "dropbear_rsa_host_key")):
        if not os.path.exists(CFG + "/" + fn):
            subprocess.run(["ssh-keygen", "-q", "-t", kt, "-N", "", "-f", CFG + "/" + fn], check=True)
    for fn, body in (("passwd", b"root:x:0:0:root:/root:/bin/sh\n"),
                     ("group", b"root:x:0:root\n")):
        if not os.path.exists(CFG + "/" + fn):
            open(CFG + "/" + fn, "wb").write(body)
    if not os.path.exists(CFG + "/shadow"):
        pw = os.environ.get("DROPBEAR_ROOT_PASSWORD")
        if not pw:
            sys.exit("dropbear-cfg/shadow missing; set DROPBEAR_ROOT_PASSWORD to create it "
                     "(see FLASHING_CUSTOM_ROM_WITH_MAGISK.en.md §9)")
        h = subprocess.run(["openssl", "passwd", "-6", pw], capture_output=True, text=True,
                           check=True).stdout.strip()
        open(CFG + "/shadow", "w").write(
            "root:%s:19000:0:99999:7:::\n" % h)

gen_cfg()

kernel, rdgz, header = unpack_boot(BASE + "/boot-adbtcp.img")
entries = parse_cpio(gzip.decompress(rdgz))

hdr = bytearray(header)
assert b"androidboot.selinux=enforcing" in hdr, "expected enforcing cmdline in base"

def add(name, mode, body):
    entries[name] = (mode, 0, 0, 0, body)

add("sbin/dropbearmulti", 0o100755, open(DB, "rb").read())
add("sbin/dropbear", 0o120777, b"dropbearmulti")
add("sbin/dropbearkey", 0o120777, b"dropbearmulti")
add("sbin/dropbearconvert", 0o120777, b"dropbearmulti")
add("sbin/passwd", 0o100644, open(CFG + "/passwd", "rb").read())
add("sbin/shadow", 0o100600, open(CFG + "/shadow", "rb").read())
add("sbin/group", 0o100644, open(CFG + "/group", "rb").read())
add("sbin/dropbear_ed25519_host_key", 0o100600, open(CFG + "/dropbear_ed25519_host_key", "rb").read())
add("sbin/dropbear_rsa_host_key", 0o100600, open(CFG + "/dropbear_rsa_host_key", "rb").read())
add("bin", 0o120777, b"/system/bin")
if "--no-bin" in sys.argv:
    del entries["bin"]

irc = entries["init.rc"][4]
assert b"    start ueventd\n" in irc, "on init anchor not found"
irc = irc.replace(b"    start ueventd\n",
    b"    start ueventd\n    start logpipe\n    start dropbear\n    start dropbear2222\n", 1)
irc += b"\n# dropbear sshd (opencode)\nservice dropbear /sbin/dropbear -F -E"
irc += b" -r /sbin/dropbear_ed25519_host_key -r /sbin/dropbear_rsa_host_key\n"
irc += b"    class late_start\n    user root\n    group root\n    seclabel u:r:shell:s0\n\n"
irc += b"# dropbear 2222 (opencode)\nservice dropbear2222 /sbin/dropbear -p 2222 -F -E"
irc += b" -r /sbin/dropbear_ed25519_host_key -r /sbin/dropbear_rsa_host_key\n"
irc += b"    class late_start\n    user root\n    group root\n    seclabel u:r:shell:s0\n\n"
irc += b"# logpipe (opencode) streams logcat to PC\n"
irc += b"service logpipe /system/bin/sh -c \"while true; do { echo LOGPIPE-ALIVE; "
irc += b"/system/bin/logcat -d -v time 2>&1; } | /system/bin/toybox nc 192.168.0.235 9001; sleep 3; done\"\n"
irc += b"    class late_start\n    user root\n    group root\n    seclabel u:r:shell:s0\n\n"
entries["init.rc"] = (0o100750, 0, 0, 0, irc)

cpio = build(entries)
newgz = gzip.compress(cpio, mtime=0)

# assertions on the repacked image
e2 = parse_cpio(cpio)
assert e2["sbin/dropbearmulti"][4] == entries["sbin/dropbearmulti"][4]
assert e2["sbin/dropbear"][4] == b"dropbearmulti"
assert b"service dropbear /sbin/dropbear -F -E" in e2["init.rc"][4]
assert b"class late_start" in e2["init.rc"][4]
assert b"seclabel u:r:shell:s0" in e2["init.rc"][4]
assert b"androidboot.selinux=enforcing" in bytes(hdr)
assert len(e2) == len(entries)

outname = BASE + "/boot-dropbear-shell.img"

struct.pack_into("<I", hdr, 16, len(newgz))
def pad(b):
    return b + b"\0" * ((2048 - len(b) % 2048) % 2048)
out = pad(bytes(hdr)) + pad(kernel) + pad(newgz)
out += b"\0" * (0x2000000 - len(out))
open(outname, "wb").write(out)
print("OK", outname, len(out))
print("cmdline:", bytes(hdr)[0x40:0x40+256].split(b"\0")[0])
