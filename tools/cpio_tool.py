import gzip, os, stat

MAGIC = b"070701"


def parse_cpio(data):
    entries = {}
    off = 0
    while off < len(data):
        hdr = data[off : off + 110]
        assert hdr[:6] == MAGIC, f"bad magic at {off}"
        f = [int(hdr[6 + 8 * i : 14 + 8 * i], 16) for i in range(13)]
        mode, uid, gid, mtime, size, namesize = f[1], f[2], f[3], f[5], f[6], f[11]
        name = data[off + 110 : off + 110 + namesize].split(b"\0")[0].decode()
        p = (off + 110 + namesize + 3) & ~3
        if name == "TRAILER!!!":
            break
        entries[name] = (mode, uid, gid, mtime, data[p : p + size])
        off = (p + size + 3) & ~3
    return entries


def build(entries):
    chunks = [b""]
    for name, (mode, uid, gid, mtime, body) in sorted(entries.items()):
        nb = name.encode() + b"\0"
        npad = (4 - (110 + len(nb)) % 4) % 4
        hdr = b"070701" + b"".join(b"%08x" % v for v in (
            0, mode, 0, 0, 1, mtime, len(body), 0, 0, 0, 0, len(nb), 0))
        chunks += [hdr, nb, b"\0" * npad, body, b"\0" * ((4 - len(body) % 4) % 4)]
    tname = b"TRAILER!!!\0"
    tpad = (4 - (110 + len(tname)) % 4) % 4
    t = (b"070701" + b"".join(b"%08x" % v for v in
         (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, len(tname), 0)) + tname + b"\0" * tpad)
    return b"".join(chunks) + t


def unpack_boot(path, page=2048):
    d = open(path, "rb").read()
    assert d[:8] == b"ANDROID!"
    kernel_size, ramdisk_size = __import__("struct").unpack_from("<2I", d, 8)
    ro = (page + kernel_size + page - 1) // page * page
    return d[page : page + kernel_size], d[ro : ro + ramdisk_size], d[:page]
