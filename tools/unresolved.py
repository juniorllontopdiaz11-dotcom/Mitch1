# Imports of main/subsdk0 not exported by any loaded module (main, subsdk0, sdk) -> must come from host HLE.
#   python tools/unresolved.py work/base/exefs [hle_symbols.txt]
import struct, sys, collections
from nsoinfo import load
from imports import group


def syms(img):
    mod0 = struct.unpack_from('<I', img, 4)[0]
    dyn = mod0 + struct.unpack_from('<i', img, mod0 + 4)[0]
    tags = {}
    while True:
        t, v = struct.unpack_from('<qQ', img, dyn)
        dyn += 16
        if t == 0:
            break
        tags.setdefault(t, v)
    strtab, symtab = tags[5], tags[6]
    imp, exp = set(), set()
    for i in range((strtab - symtab) // 24):
        name, info, _, shndx = struct.unpack_from('<IBBH', img, symtab + i * 24)
        if name:
            n = img[strtab + name:img.index(b'\0', strtab + name)].decode()
            (exp if shndx else imp).add(n)
    return imp, exp


d = sys.argv[1]
mods = {m: syms(load(f'{d}/{m}')[3]) for m in ('main', 'subsdk0', 'sdk')}
exported = set().union(*(e for _, e in mods.values()))
hle = set(open(sys.argv[2]).read().split()) if len(sys.argv) > 2 else set()
for m, (imp, _) in mods.items():
    miss = sorted(imp - exported)
    print(m, len(imp), 'imports,', len(miss), 'unresolved,', len([s for s in miss if s in hle]), 'in hle list')
    for k, v in collections.Counter(map(group, miss)).most_common(12):
        print(f'   {v:4} {k}')
    open(f'../work/unresolved_{m}.txt', 'w').write('\n'.join(miss))
