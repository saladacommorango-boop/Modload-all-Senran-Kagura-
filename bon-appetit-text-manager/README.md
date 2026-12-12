# SENRAN KAGURA Bon Appétit! — Text Manager V1.0 Beta

**Experimental compatibility.** Tested in-game on the initial PC release only. The Russian menu test was confirmed by the project creator. Other languages and current Steam versions have not been validated; the editor, ModLoad and existing translations may be incompatible.

[Português — Brasil](README.pt-BR.md)

Independent text manager for the PC game. Edit translations with game-specific filters, multiple selection, CSV import/export, and automatic glyph generation. Import compatible ModLoad ZIPs or complete modified files and export differential ZIPs or complete resources without changing the originals.

## Installation
Windows, Python 3.10+ with Tkinter. Install Python with Add Python to PATH enabled. Extract the release outside the game, run `INSTALL_DEPENDENCIES.bat` once (Pillow, fontTools and NumPy), then `START.bat`. English is the default; Português switches the interface.

## Usage
1. Read game files: select the original game folder containing the executable. Use intact originals, not the cache or a modified installation.
2. Select the target language and category. Edit text directly, or select rows with Shift+click, Ctrl+click and Ctrl+A. Export CSV exports selected rows or the current filter. Edit the translation column and import the CSV. See `AI_CSV_GUIDE.txt` for AI-assisted workflows.
3. Glyphs are generated automatically at export from installed outline fonts. Full alphabet adds the selected preset; otherwise only missing characters used in the translation are added.
4. Open ModLoad or Import modified files recovers compatible text edits, existing supported fonts and other supported assets. Differential patches require matching original hashes. View mod reviews changes.
5. Export a ModLoad ZIP or complete modified files to a separate folder or ZIP. The originals are protected. A compatible game-specific ModLoad is required only for differential ZIPs. New project clears edits and imported assets while retaining originals; save/load uses `.senproj`.

## Compatibility and limitations
- Native MRSC/MRDB databases: ScriptData_EN.bin, TextDB.bin and SignalCtrlSubtitlesDB.bin. ScriptData.bin is required for Japanese alignment. Only the recognized English `en_font00.mft/mib` pair is writable. Logical ModLoad paths use Resource; complete-file exports retain Resource or DeploymentRoot/Resource.
- 25 language presets. Installed outline coverage is required; missing characters are reported. Prefer NFC. Complex shaping, RTL, combining marks and large font expansions are experimental. Translators must check text length and visual fit.
- Offline validation used 5,701 records, recovered 3,531 historical edits, and preserved 264 original visible glyphs. A Russian menu test with 103 edits and 66 added Cyrillic glyphs was generated using V001; the project creator confirmed that the Russian text rendered in-game. The cleaned distribution changes only the window title and documentation. It has not been retested on Windows. Current Steam build compatibility and all other languages remain experimental. Non-text preservation was validated using a synthetic resource, not every texture manifest.

No original game assets, translation packs, system fonts or ModLoad executables are included. Python source is included. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Unofficial community project.
