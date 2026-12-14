# NSO summary: segment sizes, build id, needed libs, imported symbol count, notable strings.
#   python tools/nsoinfo.py work/base/exefs/main [--dump out.bin]
import re, struct, sys
import lz4.block


def load(path):
    raw = open(path, 'rb').read()
    assert raw[:4] == b'NSO0', path
    flags = struct.unpack_from('<I', raw, 0xC)[0]
    segs = []
    for i in range(3):
        fo, mo, ds = struct.unpack_from('<III', raw, 0x10 + i * 0x10)
        cs = struct.unpack_from('<I', raw, 0x60 + i * 4)[0]
        d = raw[fo:fo + cs]
        if flags & (1 << i):
            d = lz4.block.decompress(d, uncompressed_size=ds)
        segs.append((mo, d))
    bss = struct.unpack_from('<I', raw, 0x3C)[0]
    img = bytearray(segs[2][0] + len(segs[2][1]) + bss)
    for mo, d in segs:
        img[mo:mo + len(d)] = d
    return raw[0x40:0x60].hex(), segs, bss, img


def dynamic(img):
    mod0 = struct.unpack_from('<I', img, 4)[0]
    assert img[mod0:mod0 + 4] == b'MOD0'
    dyn = mod0 + struct.unpack_from('<i', img, mod0 + 4)[0]
    tags = {}
    needed = []
    while True:
        t, v = struct.unpack_from('<qQ', img, dyn)
        dyn += 16
        if t == 0:
            break
        if t == 1:
            needed.append(v)
        else:
            tags[t] = v
    strtab = tags.get(5)
    s = lambda o: img[strtab + o:img.index(b'\0', strtab + o)].decode()
    nsym = (tags[5] - tags[6]) // 24 if 5 in tags and 6 in tags else 0
    imports = sum(1 for i in range(nsym) if struct.unpack_from('<IBBH', img, tags[6] + i * 24)[3] == 0
                  and struct.unpack_from('<I', img, tags[6] + i * 24)[0])
    return [s(n) for n in needed], nsym, imports


if __name__ == '__main__':
    p = sys.argv[1]
    bid, segs, bss, img = load(p)
    print(p, 'build', bid[:32])
    for name, (mo, d) in zip(('text', 'rodata', 'data'), segs):
        print(f'  {name:6} @{mo:#x} {len(d):#x}')
    print(f'  bss {bss:#x}')
    needed, nsym, imp = dynamic(img)
    print('  needed', needed, 'symbols', nsym, 'undefined(imports)', imp)
    ro = bytes(segs[1][1])
    for pat in (rb'SDK MW\+[^\0]{4,60}', rb'\+\+UE4\+[^\0]{4,40}', rb'4\.\d\d\.\d-\d+\+[^\0]{0,40}', rb'CRI [A-Za-z0-9/ ]+Ver\.[^\0]{3,30}'):
        for m in list(dict.fromkeys(re.findall(pat, ro)))[:6]:
            print('  str', m.decode(errors='replace'))
    if '--dump' in sys.argv:
        open(sys.argv[sys.argv.index('--dump') + 1], 'wb').write(img)
