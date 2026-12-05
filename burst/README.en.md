# Gkariel ModLoad — SENRAN KAGURA Burst Re:Newal

[Português (Brasil)](README.md) | **English** | [All games](../README.en.md)

Unofficial ModLoader by GK for Burst Re:Newal (PC / Windows x64). Public package **V3 Beta**, engine **V0.2 Beta**. Prepares an overlay in `modload/_override` rather than replacing `GameData` or the game executable. Basic loading was reported working on Steam 1.04; not all mod types have been tested.

## Download

On the [Burst release](../../../releases/tag/burst-v3-beta), download `Senran_Burst_ModLoader_V3_Beta.zip` for playing. `Senran_Burst_ModLoader_V0.2_Engine_Source.zip` contains the available engine source only and is not an installer. The Brazilian Portuguese translation is separate.

## Requirements and installation

- Windows x64, Windows PowerShell 5.1, .NET Framework 4.x (4.8 recommended).
- Installed game with `SKBurstReNewal.exe` and `GameData`.
- Compatible x64 ASI Loader. The supplied `dinput8.dll` is the same binary as Estival's; this exact DLL has not been independently tested in Burst in this revision. Keep a working existing loader and back up DLLs before replacing them.
- Recent Chrome or Edge for the optional HTML manager. Python and internet are not required for normal use.

1. Close the game. Extract the main ZIP contents beside `SKBurstReNewal.exe` without removing or replacing `GameData`.
2. Place compatible mods in `modload`; keep differential ZIPs containing `modload.json` intact.
3. Open `GERENCIADOR_MODLOAD.html` to arrange priorities or enable/disable mods. English is the default; click PT-BR to switch. Choose the game folder, refresh after adding mods and save. Lower visible rank number means higher priority; unlisted mods may take precedence.
4. Start the game. A temporary black screen may occur during initial preparation. Check the logs if it persists.

```text
Burst game directory/
├── SKBurstReNewal.exe       (already installed)
├── GameData/                (keep unchanged)
├── dinput8.dll
├── SenranBurstModLoad.asi
├── GERENCIADOR_MODLOAD.html
└── modload/
    ├── ModLoadEngineBurst.cs
    ├── ENGINE_SHA256.txt
    ├── MODLOAD_PREPARAR_BURST.ps1
    └── YourMod.zip          (example)
```

## Features and limitations

- Compatible ZIP, CAT, BIN, ACB and AWB resources are recognized. Some texture CATs can be merged; others follow priority or may be skipped.
- **RAR loading failed in a real test**. RAR/7z support is experimental. Extract conventional mods into a separate `modload` subfolder, preserving paths; do not unpack differential ZIPs.
- `EN.cat`, `AdvText.cat` and `Sub.cat` use whole-file priority, **not text-entry merging** as in Estival. Do not enable both translation variants simultaneously.
- The loader does not provide DLC entitlement. Windows 7/8.1 and other game builds have not been tested.

## Troubleshooting and removal

Check `SenranBurstModLoad.log` and `modload/SenranBurstModLoad_Prepare.log`. For the RC1.8 Dual Base PT-BR translation, `aceitos=11 | ignorados=3` and `OK_PARCIAL` can be expected only if the three skipped resources are exclusively text patches for the other base (1.00 or Steam 1.04). Inspect rejected resources; this does not prove correct display. Earlier single-base packages normally report `aceitos=11 | ignorados=0`.

To disable a mod, uncheck and save or remove it. To disable the loader, close the game and remove `SenranBurstModLoad.asi`. Keep a shared DLL if other mods need it. Back up mods and settings before removing `modload`. Do not delete `GameData`.

[Full English manual](README_EN.txt).

## Source and licenses

[BUILD.md](BUILD.md) describes how to verify and compile **the C# engine only**. Native ASI source is not included. The source package cannot rebuild all ModLoader binaries.

[MIT license](LICENSE.txt) · [Credits](CREDITS.txt) · [Ultimate ASI Loader license](LICENSE_Ultimate_ASI_Loader.txt) · [Third-party notices](THIRD_PARTY_NOTICES.txt).

Unofficial fan project, with no complete game assets, game executable or translation included.
