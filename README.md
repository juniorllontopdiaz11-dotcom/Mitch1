# Mitch1

> **Switch games on Android, natively: recompiled or run straight on ARM64. The map.**

Ever wondered how people get full Nintendo Switch games running **natively** on an Android phone, at 60 fps, with no emulator in sight? This repo is the playbook.

We read the best open-source Nintendo Switch recompilation projects line by line and distilled what actually matters into one map you can follow:

- Static AArch64 recompilation vs running the NSO directly on the phone CPU, with real fps numbers
- NVN/Maxwell to Vulkan: shaders, disk caches, BC/ASTC, GPU memory
- Horizon/nnSdk HLE: where to draw the line
- Which upstream project to start from for a new port, and why

Every claim is cited to `file:line` in the upstream project, so you can check it yourself instead of trusting a blog post.

**Who is this for?** Porters, emulator devs, reverse engineers, handheld/retro fans (Retroid, AYN Odin, Ayaneo...), and anyone curious about how static recompilation really works.

Star it if it saves you a week of reading. PRs with corrections and new findings are welcome.

*ES: El mapa abierto para portar juegos de Nintendo Switch a Android ARM64 de forma nativa, sin emulador. Sin archivos de juegos ni claves: solo la lógica, citada línea por línea.*

## Contents

- [LOGICA.md](LOGICA.md): AArch64 static recompilation vs direct NSO execution, NVN/Maxwell to Vulkan, Horizon/nnSdk HLE, RomFS, Android-specific pieces.

Sister repos with open code: [PANDnV](https://github.com/juniorllontopdiaz11-dotcom/PANDnV) (PS Vita, Toukiden 2 at 60 fps), [PANDn3](https://github.com/juniorllontopdiaz11-dotcom/PANDn3) (PS3 port code), [PANDn2](https://github.com/juniorllontopdiaz11-dotcom/PANDn2) (PS2 map). Built by one person leading a crew of cheap/free AI models: [PANDnCrew](https://github.com/juniorllontopdiaz11-dotcom/PANDnCrew).

Paths like `ref/<project>/file:line` point to the upstream repositories listed below (clone them under `ref/` to follow each citation).

## Sources (credit to their authors)

- BOTWRecompAndroid: https://github.com/mamcjr/BOTWRecompAndroid
- LASRecomp: https://github.com/peiikai/LASRecomp
- dsr-native: https://github.com/kvse/dsr-native
- bayo3-recomp: https://github.com/aoxzh/bayo3-recomp

## Rules

- This repo contains **no** game binaries, assets, keys, saves or SDK files, and never will. Bring your own legally dumped copy.
- Each upstream project keeps its own license; this repo only describes and cites them.

## License

MIT (see `LICENSE`). Contributions welcome: corrections, new findings, translations.

## Code you can run today

- `tools/nxextract.py` — minimal XCI -> NCA -> ExeFS/RomFS extractor in pure Python (works with modern `prod.keys`; bring your own keys).
- `tools/nsoinfo.py` — NSO summary: segments, build id, needed libs, notable strings.
- `tools/imports.py` + `tools/unresolved.py` — group a game's imported symbols by namespace and list exactly what your HLE layer still has to provide.
- `patches/nx2android/` — our two patches for [nx2android](https://github.com/shirai91/nx2android) that took *Gundam SEED Battle Destiny Remastered* to a 58 fps combat median on a Snapdragon 865 / Adreno 650 (`git am` them on upstream 0.3.0).

Sister projects: [PANDn3](https://github.com/juniorllontopdiaz11-dotcom/PANDn3) (PS3) · [PANDn2](https://github.com/juniorllontopdiaz11-dotcom/PANDn2) (PS2) · [PANDnV](https://github.com/juniorllontopdiaz11-dotcom/PANDnV) (PS Vita, Toukiden 2 native on Android).

## Similar projects (Switch games natively on Android)

- nx2android, the base our Gundam patches apply to: https://github.com/shirai91/nx2android
- switch-recomp-kit (`nxport` CLI, Switch to Android/PC): https://github.com/EkoSaputro14/switch-recomp-kit
- Zelda: Link's Awakening on Android: https://github.com/timbo722/ZLAA
- Super Mario RPG on Android (LASRecomp): https://github.com/ElKiro1311/smrpg-recompiled-android
- Shinobi: Art of Vengeance (ARM + Android Vulkan): https://github.com/BelmanteGu/ShinobiRecomp
- Index of Switch recompilation projects: https://github.com/justjavac/switch-recomp
