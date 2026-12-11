# SENRAN KAGURA Reflexions — Text Manager V1.0 Beta

**Experimental compatibility — early PC builds only.** Development and previous in-game tests used unofficial (pirated) copies of the initial PC releases. Current Steam builds have not been tested. The manager, compatible ModLoad and translations made for the early builds may fail on current versions; incompatibilities are likely. Use your own lawful installation and intact originals. No original game files or copies of the game are distributed.

[Português — Brasil](README.pt-BR.md)

An independent text manager for the PC version of SENRAN KAGURA Reflexions. Edit texts, create translations with automatic glyph generation, and convert compatible mods between differential ModLoad ZIPs and complete modified resource files. No game files, translation packs, system fonts or ModLoad binaries are included.

## Installation

- Windows, Python 3.10 or newer with Tkinter (https://www.python.org/downloads/). Enable Add Python to PATH when installing Python.
- Extract the release ZIP to a separate directory. Run `INSTALL_DEPENDENCIES.bat` once to install Pillow, fontTools and NumPy, then run `START.bat`.
- English is the default interface language. Select Português to switch.

## Usage

1. Read game files: select the game folder or GameData itself. An executable is not required. Use intact original files, not a ModLoad cache or a modified installation.
2. Select the target language and a category. Use the search field to find records. Original Japanese references are displayed when available.
3. Edit translations directly or export CSV. Shift+click selects a range, Ctrl+click selects individual rows, and Ctrl+A selects visible rows. Without a selection, the current filter is exported. Import CSV to recover translated text; see `AI_CSV_GUIDE.txt` for local AI workflows.
4. Glyphs are generated automatically from installed fonts when exporting. With Full alphabet disabled, only characters required by the chosen translations are added; with it enabled, the chosen preset is also included.
5. View mod reviews changes. Open ModLoad or Import modified files can recover compatible existing translations and supported non-text assets. A matching original base is required for differential patches.
6. Export a ModLoad ZIP or complete modified resource files in a separate ZIP or directory. A compatible Reflexions ModLoad is required to use differential ZIPs. Original resources are protected. New project clears edits and imported assets while retaining the originals; save/load projects use `.senproj`.

## Compatibility and limitations

- Native English CATs (EN.cat, AdvText.cat, Sub.cat) and three recognized BIN/LDS font pairs. Compatible alternative game versions are discovered structurally, without requiring an exact game version or executable hash. Unknown records may fall back to broad categories.
- ModLoad ZIPs, CSVs and projects still check original resource identities. Complete-file conversion needs matching original resources; arbitrary third-party texture manifests are not guaranteed to be supported.
- 25 language presets; automatic generation uses locally installed outline fonts. Unsupported glyphs are reported. Prefer NFC text. Complex shaping, right-to-left scripts, combining marks and engine limits for large alphabets are not guaranteed.
- Offline validation used 14,422 real original text records, three font pairs and a simulated alternate version with 15,917 records. The 1,602 original glyphs were preserved. The project creator reported that the Russian menu test worked in-game on V002, the base of this release. This does not certify every font, language, menu or Steam build. Full compatibility with the latest Steam version has not been established. The cleaned distribution itself has not been rerun on Windows.
- Texture preservation was tested with a synthetic resource, not every real texture archive. This is a beta tool, not a guarantee of universal mod compatibility.

## Source and license

Python source, game-specific codecs and category metadata are included. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for licensing scope and AI assistance disclosure. This is an unofficial community project.
