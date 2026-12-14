# Minimal XCI -> NCA -> exefs/romfs extractor (replaces hactool, whose 2020 build can't parse modern prod.keys).
#   python tools/nxextract.py game/gundam.xci keys/prod.keys list
#   python tools/nxextract.py game/gundam.xci keys/prod.keys extract work/out [--romfs]
# ponytail: no BKTR/patch, no compressed/sparse sections, no titlekey (rights-id) crypto — XCI base games don't need them.
import os, struct, sys
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


def load_keys(path):
    keys = {}
    for line in open(path, encoding='utf-8', errors='ignore'):
        if '=' in line:
            k, v = line.split('=', 1)
            keys[k.strip()] = bytes.fromhex(v.strip())
    return keys


def hfs0(f, base):
    f.seek(base)
    magic, n, strsz, _ = struct.unpack('<4sIII', f.read(16))
    assert magic in (b'HFS0', b'PFS0'), magic
    esz = 0x40 if magic == b'HFS0' else 0x18
    ents = [f.read(esz) for _ in range(n)]
    strt = f.read(strsz)
    data = base + 16 + n * esz + strsz
    out = {}
    for e in ents:
        off, size, noff = struct.unpack_from('<QQI', e)
        name = strt[noff:strt.index(b'\0', noff)].decode()
        out[name] = (data + off, size)
    return out


class Section:
    """Random-access reader over one NCA section (AES-CTR or plain)."""
    def __init__(self, f, start, key, ctr_hi, enc, nca_base):
        self.f, self.start, self.key, self.ctr_hi, self.enc, self.nca_base = f, start, key, ctr_hi, enc, nca_base

    def read(self, off, size):
        a = off & ~0xF
        self.f.seek(self.start + a)
        buf = self.f.read((off + size - a + 0xF) & ~0xF)
        if self.enc == 3:
            iv = self.ctr_hi + ((self.start - self.nca_base + a) >> 4).to_bytes(8, 'big')
            buf = Cipher(algorithms.AES(self.key), modes.CTR(iv)).decryptor().update(buf)
        return buf[off - a:off - a + size]


def open_nca(f, base, keys):
    f.seek(base)
    raw = f.read(0xC00)
    hk = keys['header_key']
    hdr = b''.join(Cipher(algorithms.AES(hk), modes.XTS(i.to_bytes(16, 'big'))).decryptor().update(raw[i * 0x200:(i + 1) * 0x200])
                   for i in range(6))
    assert hdr[0x200:0x204] == b'NCA3', 'header decrypt failed'
    ctype, kg_old, kaek = hdr[0x205], hdr[0x206], hdr[0x207]
    kg = max(kg_old, hdr[0x220])
    tid = struct.unpack_from('<Q', hdr, 0x210)[0]
    rights = hdr[0x230:0x240]
    kak = keys[f'key_area_key_application_{max(kg - 1, 0):02x}']
    area = Cipher(algorithms.AES(kak), modes.ECB()).decryptor().update(hdr[0x300:0x340])
    secs = []
    for i in range(4):
        s, e = struct.unpack_from('<II', hdr, 0x240 + i * 0x10)
        if not e:
            continue
        fs = hdr[0x400 + i * 0x200:0x600 + i * 0x200]
        fstype, hashtype, enc = fs[2], fs[3], fs[4]
        ctr_hi = fs[0x140:0x148][::-1]
        sec = Section(f, base + s * 0x200, area[0x20:0x30], ctr_hi, enc, base)
        if hashtype == 2:   # hierarchical sha256 -> pfs0
            data_off = struct.unpack_from('<Q', fs, 0x8 + 0x38)[0]
        elif hashtype == 3:  # ivfc -> romfs (last level)
            data_off = struct.unpack_from('<Q', fs, 0x8 + 0x10 + 5 * 0x18)[0]
        else:
            data_off = 0
        secs.append(dict(idx=i, fstype=fstype, hashtype=hashtype, enc=enc, size=(e - s) * 0x200, sec=sec, data=data_off))
    return dict(ctype=ctype, kg=kg, tid=tid, rights=rights.hex(), secs=secs)


def pfs0_files(sec, off):
    h = sec.read(off, 16)
    _, n, strsz, _ = struct.unpack('<4sIII', h)
    body = sec.read(off + 16, n * 0x18 + strsz)
    strt = body[n * 0x18:]
    data = off + 16 + n * 0x18 + strsz
    for i in range(n):
        o, sz, no = struct.unpack_from('<QQI', body, i * 0x18)
        yield strt[no:strt.index(b'\0', no)].decode(), data + o, sz


def romfs_files(sec, off):
    h = struct.unpack('<10Q', sec.read(off, 0x50))
    dmeta = sec.read(off + h[3], h[4])
    fmeta = sec.read(off + h[7], h[8])
    data = off + h[9]

    def walk(d, prefix):
        _, _, child, fil, _, nl = struct.unpack_from('<6I', dmeta, d)
        while fil != 0xFFFFFFFF:
            _, sib, fo, fsz, _, fnl = struct.unpack_from('<IIQQII', fmeta, fil)
            yield prefix + fmeta[fil + 0x20:fil + 0x20 + fnl].decode(), data + fo, fsz
            fil = sib
        while child != 0xFFFFFFFF:
            _, sib, _, _, _, cnl = struct.unpack_from('<6I', dmeta, child)
            yield from walk(child, prefix + dmeta[child + 0x18:child + 0x18 + cnl].decode() + '/')
            child = sib
    yield from walk(0, '')


def dump(sec, files, outdir):
    for name, o, sz in files:
        p = os.path.join(outdir, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as w:
            for c in range(0, sz, 1 << 24):
                w.write(sec.read(o + c, min(1 << 24, sz - c)))


def main():
    xci, keyfile, cmd = sys.argv[1:4]
    keys = load_keys(keyfile)
    f = open(xci, 'rb')
    f.seek(0x130)
    root_off = struct.unpack('<Q', f.read(8))[0]
    root = hfs0(f, root_off)
    secure = hfs0(f, root['secure'][0])
    ncas = {n: open_nca(f, o, keys) for n, (o, sz) in secure.items() if n.endswith('.nca')}
    for n, c in ncas.items():
        print(n, 'type', c['ctype'], 'tid %016x' % c['tid'], 'kg', c['kg'], 'rights', c['rights'],
              [(s['idx'], s['fstype'], s['hashtype'], s['enc'], s['size']) for s in c['secs']])
    prog = next(c for c in ncas.values() if c['ctype'] == 0)
    if cmd == 'list':
        for s in prog['secs']:
            it = pfs0_files(s['sec'], s['data']) if s['hashtype'] == 2 else romfs_files(s['sec'], s['data'])
            for i, (name, _, sz) in enumerate(it):
                if i < 60:
                    print(f"  [{s['idx']}] {sz:>12} {name}")
    elif cmd == 'extract':
        out = sys.argv[4]
        for s in prog['secs']:
            if s['hashtype'] == 2 and s['idx'] == 0:
                dump(s['sec'], pfs0_files(s['sec'], s['data']), os.path.join(out, 'exefs'))
            elif s['hashtype'] == 3 and '--romfs' in sys.argv:
                dump(s['sec'], romfs_files(s['sec'], s['data']), os.path.join(out, 'romfs'))


if __name__ == '__main__':
    main()
