# Group an NSO's undefined (imported) symbols by namespace -> HLE scope.
#   python tools/imports.py work/base/exefs/main [--list]
import collections, re, struct, sys
from nsoinfo import load


def imports(img):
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
    for i in range((strtab - symtab) // 24):
        name, info, _, shndx = struct.unpack_from('<IBBH', img, symtab + i * 24)
        if name and shndx == 0:
            yield img[strtab + name:img.index(b'\0', strtab + name)].decode()


def group(sym):
    m = re.match(r'_ZN(?:K)?2nn(\d+)', sym)
    if m:
        k = int(m.group(1))
        return 'nn::' + sym[m.end():m.end() + k]
    if sym.startswith('nv'):
        return 'nv*'
    return 'libc/other'


if __name__ == '__main__':
    _, _, _, img = load(sys.argv[1])
    syms = list(imports(img))
    c = collections.Counter(map(group, syms))
    print(len(syms), 'imports')
    for k, v in c.most_common():
        print(f'  {v:4} {k}')
    if '--list' in sys.argv:
        print('\n'.join(sorted(syms)))
