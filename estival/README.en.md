# Gkariel ModLoad — SENRAN KAGURA Estival Versus

[Português (Brasil)](README.md) | **English**

An independent ModLoader for **SENRAN KAGURA ESTIVAL VERSUS (PC / Windows x64)**, intended for translations, textures and community mods. This publication is public version **V1**, using the internal **V5.25 Beta** engine. It is not a universal loader for the other games in the series.

[Todos os jogos / All games](../README.md)

## Download

Open the repository's [Releases](../../../releases/tag/v1.0-beta) section and download **`Senran_Estival_ModLoader_V1.zip`**. This is the player package. The Brazilian Portuguese translation is distributed separately and is not included.

`Senran_Estival_ModLoader_V5.25_Engine_Source.zip` contains the engine source; it cannot be installed as a complete standalone ModLoader. GitHub's automatically generated “Source code” archives are not substitutes for the player ZIP either.

## Requirements

- SENRAN KAGURA ESTIVAL VERSUS for PC, Steam edition, with `SKEstivalVersus.exe`.
- Windows x64, Windows PowerShell and .NET Framework; Windows 7/8.1 compatibility has not been confirmed.
- Chrome or Edge for the optional HTML mod order manager.

Python is not required. The player ZIP includes ThirteenAG's Ultimate ASI Loader x64.

## Installation

1. Close the game. Locate the installed Estival Versus files through Steam.
2. Back up any existing `dinput8.dll` and avoid conflicting loaders.
3. Extract the **contents** of the main ZIP into the directory containing `SKEstivalVersus.exe`. Do not replace `GameData`.
4. Put compatible mod ZIPs directly in `modload`, without extracting them. If a RAR/7z archive is not recognized, extract its contents into a separate subdirectory of `modload`.
5. Launch through Steam. The first launch may take longer while the cache is prepared. Check the logs if a black screen persists.
6. To enable, disable and reorder mods, open `GERENCIADOR_MODLOAD.html` in Chrome/Edge and grant access to the `modload` folder. The manager saves `modload_order.json`.

```text
Game directory/
├── SKEstivalVersus.exe         (already installed by Steam)
├── GameData/                   (keep unchanged)
├── dinput8.dll
├── SenranModLoad_V5.asi
├── GERENCIADOR_MODLOAD.html
└── modload/
    ├── ModLoadEngineV5.cs
    ├── ENGINE_SHA256.txt
    ├── MODLOAD_PREPARAR_V5.ps1
    ├── USM_PREPARAR_V5_10.ps1
    └── YourMod.zip             (example)
```

## Features and compatibility

| Resource | Behavior |
| --- | --- |
| CAT | Full replacement or supported internal resource merging. Full model CAT replacements have one winner per CAT. |
| ZIP | Packed mods and differential patches with a `modload.json` manifest. |
| RAR / 7z | Depends on Windows `tar.exe` support; manual extraction is an alternative. |
| BIN / ACB / AWB | Full-file overlays for existing game resources. |
| LDS | Differential font patches with a manifest. |
| DDS / SDP | Inside compatible CATs or manifests, not loose files. |
| USM | Special subtitle preparation for the translation's videos, not arbitrary loose USM loading. |
| EXE patches | Recognized patches only, subject to matching version/byte checks. |

The loader does not automatically install third-party ASIs from mods or execute EXE, BAT or PS1 files found inside mods. Its own preparation uses PowerShell and local C# compilation.

The topmost mod in the manager has highest priority; in JSON, the highest numeric priority wins. Text mode `changes` favors the mod with more edited records in collisions; `manual` respects the selected order. Numeric ZIP name prefixes do not determine priority.

## Brazilian Portuguese translation 1.0.8

The translation files are separate downloads. Choose only one of the first three variants; the fourth is an optional add-on for the third.

| File | Contents |
| --- | --- |
| `SENRAN_ESTIVAL_PTBR_108_01_COMPLETA_ROUPAS_GRAFICOS.zip` | Portuguese text, clothing names and UI. |
| `SENRAN_ESTIVAL_PTBR_108_02_NOMES_ORIGINAIS_GRAFICOS.zip` | Portuguese text and UI, original clothing names. |
| `SENRAN_ESTIVAL_PTBR_108_03_TEXTOS_ROUPAS_PTBR.zip` | Portuguese text and clothing names, no translated UI graphics. |
| `SENRAN_ESTIVAL_PTBR_108_04_TEXTURAS_PTBR_AVULSAS.zip` | UI textures only; optional add-on for option 3. |

Place these ZIPs directly in `modload` without extracting. Keep the exact filenames (remove any download-site suffixes), as the USM subtitle script relies on them.

## Troubleshooting and uninstalling

This is a **Beta**. Compatibility depends on the game version, mod format and resource conflicts. AspectMOD and SKEV Body Scales are external tools, not bundled. See the [full English manual](README_EN.txt) for priority details, conflicts and the optional preference for a game-side edited `plbodyscl.bin`.

Diagnostic logs in `modload/`:

- `SenranModLoad_Prepare.log`
- `SenranModLoad_USM.log`
- `SenranModLoad_NexusCompat.log`

To disable the loader, close the game and remove `SenranModLoad_V5.asi` from the game root. Back up your mods before removing the package files. Keep `dinput8.dll` if another mod needs it; otherwise remove it or restore your previous backup. **Do not delete `GameData`.**

## Source code, licenses and credits

This repository provides the C# engine, PowerShell scripts and HTML manager. The native source code for `SenranModLoad_V5.asi` **is not included**; the complete player package cannot be rebuilt from this repository alone. See [BUILD.md](BUILD.md) to compile and verify the engine only.

- [ModLoader MIT license](LICENSE.txt).
- [Ultimate ASI Loader](https://github.com/ThirteenAG/Ultimate-ASI-Loader), by ThirteenAG and contributors, with its [separate MIT license](LICENSE_Ultimate_ASI_Loader.txt). See the [third-party notices and DLL hash](THIRD_PARTY_NOTICES.txt).
- GK — Senran ModLoader development; GPT-6.2 — AI-assisted development. [Credits](CREDITS.txt).

The package does not bundle translations, third-party mods or complete original game assets. This independent project is not officially affiliated with the game's developers.
