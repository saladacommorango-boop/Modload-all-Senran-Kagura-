# SENRAN KAGURA Peach Ball — Text Manager V1.0 Beta

[Português (Brasil)](README.pt-BR.md)

An independent PC modding tool for editing game text, generating missing glyphs, importing existing translations and converting compatible ModLoad ZIPs to complete modified resources. The game installation is kept intact. This tool does not translate text automatically.

## Installation

- Windows with Python 3.10 or newer and Tkinter (standard Python installer: https://www.python.org/downloads/). Enable Add Python to PATH when installing Python.
- A compatible PC installation of SENRAN KAGURA Peach Ball with the original files.
- Pillow, NumPy and fontTools (installed by `INSTALL_DEPENDENCIES.bat`). Internet access is needed to download dependencies unless already installed.
- Compatible Peach Ball ModLoad is optional; it is needed only to run differential ModLoad ZIPs in-game.

Extract the release ZIP outside the game installation. Run `INSTALL_DEPENDENCIES.bat`, then `START.bat`. English is the default interface; click **Português** to switch to Brazilian Portuguese. The source archive can be launched in the same way.

## Features and workflow

1. Click **Read game files** and select the folder containing `SKPeachBall.exe`. The manager discovers text CATs and original font pairs together. Use a clean game base, not an already modified installation.
2. Choose a translation language. Use category filters and search to find menus, story, gameplay, tutorials, voices and other text. Matching Japanese reference text is shown when available; English is the editable translation's source reference.
3. Select a row, edit the translation, and click **Apply**. **Restore** returns the selected text to its original value.
4. Use **Import CSV** and **Export CSV** to work on batches. Shift+click selects a range, Ctrl+click toggles separate rows, Ctrl+A selects visible records and Esc clears selection. Export uses selected visible rows, or the current filter when nothing is selected. See [CSV and AI guide](AI_CSV_GUIDE.txt).
5. **View mod** lets you review and exclude individual text edits from export. CSV selection is independent from this mod selection.
6. **Create ModLoad** produces a differential ZIP that may be saved directly to the game's `modload` folder. Keep the ZIP intact; a compatible loader is required. **Export modified files** instead creates complete resources with the `GameData` structure in a new folder or ZIP. Original GameData and loader cache are protected.
7. The **Project** menu saves and opens `.senproj` files. **New project** clears edits and imported resources after confirmation while retaining the original game catalog and language preferences.

## Existing translations and conversion

Read the matching original game files first. **Open ModLoad** imports a compatible differential ZIP (including a release archive containing a single inner ModLoad ZIP). **Import modified files** accepts complete resources in a ZIP, a folder or individual files. Imported edits can be revised or exported to CSV.

Fonts and non-text resources, including texture patches, are retained. Exports preserve imported resources and selected text edits. Complete-file export requires matching originals for differential resources: missing or incompatible texture bases block reconstruction, not silently discard the textures. ModLoad export can retain unverified texture patches unchanged only after explicit confirmation. Their in-game compatibility is not guaranteed.

## Automatic multilingual glyphs

The manager provides 52 language presets and 14 additional experimental character groups. It generates missing glyphs for the six English BIN/LDS font pairs from fonts installed on the computer. Japanese fonts are inventoried, not modified. Output targets the English game locale.

- Uncheck **Full alphabet** to generate only characters used in the selected text edits. This keeps the cache smaller.
- Check it to include the selected preset as well. The limit is 3,000 distinct visible characters per export; large experimental groups can greatly increase reconstructed cache size.
- Install a suitable, legally usable system font if a character is missing. No external font or font atlas is distributed. Existing compatible optional glyph laboratory archives can still be recognized locally, but are not required.
- Font availability and glyph presence do not guarantee the engine's shaping, right-to-left layout, combining marks, spacing or clipping. Prefer precomposed Unicode (NFC). Complex scripts and sample presets are experimental, not complete language support.

## Compatibility and validation

The supported text resources are `EN.cat`, `AdvText.cat` and `Sub.cat`. The editor recognizes two verified original EN.cat variants; unfamiliar versions may lack semantic categories or fail validation. `KeyAssignSpt.cat` is not supported. Unsupported or missing English font pairs block mod export, but CSV editing remains available. Only compatible Peach Ball mods are supported; this is not a universal SENRAN KAGURA text editor.

The development build was tested in-game with multilingual menu sentences. The cleaned release was retested offline on Linux/Tk with real text/font resources and a synthetic texture CAT. Full reconstruction of all 38 texture CATs of the tested complete translation could not be verified without their originals. See [test results](TEST_RESULTS.txt). The final publication package has not itself been retested on Windows or in-game.

## License and independence

[MIT License](LICENSE) applies only to source code contributors have the right to license. No game files, game fonts, third-party mods, loader binaries or external fonts are bundled. See [third-party notices](THIRD_PARTY_NOTICES.md), including the disclosure of AI-assisted development. Game names identify compatibility only. Respect the rights of game, font and mod authors when distributing translations.
