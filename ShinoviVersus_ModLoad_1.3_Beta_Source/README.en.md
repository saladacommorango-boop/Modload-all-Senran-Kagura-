# SENRAN KAGURA SHINOVI VERSUS — ModLoad 1.3 Beta

Unofficial community resource mod loader for the PC version (Windows, x86 game). Translation packs and mods are distributed separately.

## Installation

1. Close the game. Back up any existing `dinput8.dll` and `modload/shinovi_prepare.exe` outside the game folder. Do not combine different loaders that use `dinput8.dll`.
2. Extract the installation ZIP directly into the folder containing `SKShinoviVersus.exe`. The DLL goes next to the game executable; the helper goes inside `modload/`.
3. Place compatible mods inside `modload/`. Keep mod ZIPs compressed. For the Brazilian Portuguese translation, install only one variant and set the game language to English.
4. Launch the game normally. The helper automatically builds the resource cache on the first supported resource request.

## Supported mods and priority

- Manifest-based SKD2 delta mods and complete resource replacements, including CAT, GXT, BIN, DDS, ACB and AWB, plus other accepted resource formats.
- ZIPs, wrapper folders, nested ZIPs (up to four levels), independent mod folders, game-relative paths and unambiguous loose filenames.
- The official translation is applied first. Other mods are processed alphabetically; the last wins whole-file conflicts. `modload/loose/` has final priority. No automatic merging of internal CAT entries.
- The target must exist as a loose game resource. Whole-CPK redirection is experimental; internal CPK editing is not supported. Extract RAR and 7z archives first.
- Limits: 8 GiB per whole file, 16 GiB final cache and 512 MiB per delta resource. Allow space for cache and temporary files.
- No third-party executable plugins (DLL, ASI, EXE or executable scripts). Does not replace saves, configuration files or the game executable. Compatibility with other loaders is not guaranteed.

## Troubleshooting and removal

With the game closed, run `PREPARAR_MODS.bat` to build the cache manually. Invalid optional mods are rejected individually; critical errors or incompatible official translations may disable the cache. See `modload/preparacao_sv_v001.log` and `modload/runtime_sv_v002.log`.

`DIAGNOSTICO_MODLOAD.bat` optionally isolates one Brazilian Portuguese 1.2 translation variant (options 1/2). Option 3 restores all mods. This setting persists across sessions. If upgrading from a test build, use option 3 to restore normal mode.

`COLETAR_LOGS.bat` creates `DIAGNOSTICO_SV.txt` locally. Review it before sharing: it can contain installation paths, usernames and installed mod names. Nothing is uploaded automatically.

To remove a mod, close the game and move its archive or folder outside `modload/`. To uninstall the loader, close the game, remove only this package's DLL and helper and restore the previous DLL if applicable. Keep your mods and original game files. The generated `modload/cache_sv_v001/` folder can be removed while the game is closed.

## Beta limitations

The Linux helper passed 19 automated tests, real translation resource checks (58/58 and 15/15) and Texture Manager integration (60 resources). The public binaries are PE32/x86. The rebuilt public DLL still requires Windows in-game validation. Not all third-party mods are guaranteed to work.

The in-memory FILE-to-ARQ. label adjustment requires the translation and the expected executable signature. NONE is unchanged by default. The game executable is not modified on disk. Whole-CPK redirection has only been tested on synthetic fixtures.

## Licenses

Project code uses the repository's MIT license; see `LICENSE.txt` and Go notices under `avisos/`. The custom redirector forwards DirectInput to the system DLL at runtime. No Ultimate ASI Loader or original game files are bundled.
