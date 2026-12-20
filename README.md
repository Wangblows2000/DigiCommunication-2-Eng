# DigiCommunication Nyo: Datou! Black Gemagema Dan — English Translation

A complete English fan translation of the Game Boy Advance game *DigiCommunication Nyo: Datou! Black Gemagema Dan* (デ・ジ・キャラット でじこミュニケーション2 打倒！ブラックゲマゲマ団, Broccoli / M2).

Everything is translated from the original Japanese:
- all story dialogue;
- menus, the shop, cards, missions, results, rankings, minigames, the album and the credits;
- every piece of on-screen text drawn as graphics, including the title logo, banners, cards, signs and stage tiles.

The game also gains:
- a Latin-alphabet name entry screen;
- variable-width fonts and word wrap;
- yen and Shop Points displays formatted for English.

The dialogue stays faithful to the Japanese, including each character's verbal tic (nyo, nyu, pyo, gema).

## Patch

File: `DigiCommunication_Nyo_Datou_Black_Gemagema_Dan_English.xdelta` (in `release/`)

This patch is for **this ROM only** (the Japanese retail release, game code BDKJ, revision 0):

| | |
|---|---|
| File | DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba |
| Size | 16,777,216 bytes |
| CRC32 | 1372E829 |
| SHA-1 | 177a4d01a88a512cbc8dc5927b55999169359bbc |
| SHA-256 | 3a098b5963daf8bf38d67780f95325158fe09783980b1b74fa24ba02ecd16a5c |

After patching, the ROM is 32 MiB (33,554,432 bytes). Its checksums are:

| | |
|---|---|
| CRC32 | CE7A6269 |
| SHA-1 | 6806e90cce41d590a5964dae3035ca6b36946467 |
| SHA-256 | 9238da86bf278a91ff943e3d66b3d54ec750d1dacabe628f676050827ba762fa |

### How to apply

1. Dump your own cartridge, then check that its hash matches the SHA-256 above.
2. Apply the patch to a **copy** of the ROM with xdelta3, or with a GUI such as Delta Patcher or [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/):

   ```bash
   xdelta3 -d -s "DigiCommunication Nyo - Datou! Black Gemagema Dan (Japan).gba" DigiCommunication_Nyo_Datou_Black_Gemagema_Dan_English.xdelta "DigiCommunication Nyo (English).gba"
   ```

3. Play it in mGBA or another accurate GBA emulator, or on a flash cart that supports 32 MiB ROMs.

This repository does not contain, and never will contain, any ROM.

## Notes

- The red ゲ emblem on the gang members' costumes and the Broccoli company logo are left as they are, as part of the character and logo design.
- The win/lose battle banner only appears in link-cable play.

## Building from source

You need Python 3 with Pillow, armips 0.11 and xdelta3. Put your ROM in `rom/`, then run:

```bash
python3 tools/build.py
```

The build writes `build/nyo_en.gba`. See `docs/` for the reverse-engineering notes.

## Credits

**Translation and technical work:** this project. The English script, engine work (variable-width font, word wrap, pager, name entry, number formats), the graphics redraws and QA were all done here.

**Technical reference:**
- **TAMTAMQ**: the Korean translation project for this game (MIT-licensed tools and findings). It was used for ROM structure, compression, the script format and image tooling, never as a source for the text. Snapshot in `ref/kor_tools/`.
- **[karmic64](https://github.com/karmic64/di-gi-charat-hacktools)**: Di Gi Charat hacking tools and research.
- **[Di Gi Charat: DigiCommunication English patch](https://github.com/Wangblows2000/Di-Gi-Charat-DigiCommunication-Eng)**: the English patch for the first game, whose fonts, tools and conventions were reused here.

**Fonts used for graphics redraws** (licences in `fonts/` and `gfx/fonts/`): Bangers, Permanent Marker, Kalam and Fredoka (SIL OFL), Inter (SIL OFL), and Liberation Sans/Serif (SIL OFL).

*Di Gi Charat* © Broccoli. This is an unofficial fan translation, not affiliated with Broccoli or M2. Please support the official releases.
