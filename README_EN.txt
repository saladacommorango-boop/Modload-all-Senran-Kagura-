SOURCE PACKAGE: contains neither dinput8.dll nor the ASI. The installation instructions below refer to the main ZIP.

SENRAN MODLOADER - ESTIVAL VERSUS PC (X64)
V5.25 BETA

INSTALL
1. Extract the main ModLoader archive's files into the Estival Versus game folder,
   alongside SKEstivalVersus.exe. Never replace the GameData directory.
2. Keep dinput8.dll and SenranModLoad_V5.asi alongside the game executable.
   The main ZIP includes ThirteenAG’s Ultimate ASI Loader x64 (MIT), required
   to load the ASI. Back up any existing DLL before replacement; avoid conflicting loaders.
   https://github.com/ThirteenAG/Ultimate-ASI-Loader
3. Put supported mods inside the modload folder. Keep compatible ZIPs
   packed. If RAR/7z extraction fails, extract them into a separate folder
   inside modload.
4. Launch the game normally through Steam. The first launch prepares a cache.
   A temporary black screen may occur during preparation; please wait.
   If it persists, check the logs.
5. Open GERENCIADOR_MODLOAD.html using Chrome/Edge and select modload.
   Drag mods to set priority; changes autosave as modload_order.json.

PRIORITY
In the manager, the TOP MOD (lower displayed number) wins full-file conflicts. In the JSON, a HIGHER
numeric priority wins. TEXT "changes" mode favors the more complete text
mod on overlapping records; "manual" mode uses your order.
No numbered-folder or ZIP-filename-prefix priority system is implemented.
The HTML manager reports potential conflicts from ZIP names and primary
manifest targets; it cannot inspect RAR/7z or every alternate target path.

SUPPORTED
.cat (full replace or supported internal resource merge)
.zip (including ModLoader differential manifest packages)
.rar/.7z (Windows tar.exe compatibility dependent)
.bin/.awb/.acb (full-file overlays)
.lds (font differential patches only)
.sdp/.dds (only inside supported mod manifests/CATs, not loose files)
.usm (special translated subtitle preparation only)
Known EXE patches are recognized when hash/version checks pass.
ASIs inside mod archives and executable scripts are not run.

PT-BR TRANSLATION v1.0.8 (FOUR SEPARATE ZIP DOWNLOADS)
1. SENRAN_ESTIVAL_PTBR_108_01_COMPLETA_ROUPAS_GRAFICOS.zip: all Portuguese + translated clothing names + UI
2. SENRAN_ESTIVAL_PTBR_108_02_NOMES_ORIGINAIS_GRAFICOS.zip: Portuguese with original clothing names + UI
3. SENRAN_ESTIVAL_PTBR_108_03_TEXTOS_ROUPAS_PTBR.zip: Portuguese text + translated clothing names, no UI
4. SENRAN_ESTIVAL_PTBR_108_04_TEXTURAS_PTBR_AVULSAS.zip: UI textures only (optional add-on for #3)
Choose only ONE from 1/2/3. Put chosen ZIP directly inside modload.
Do NOT extract the translation ZIP. #4 can complement #3.
Keep the EXACT filenames listed above (remove Nexus download suffixes);
the USM subtitle script depends on them.

AspectMOD compatibility is intended; the original AspectMOD installer is
not included. No third-party Nexus mods or complete original game archives are included.
The current package is a beta; compatibility depends on mod format and
resources. Windows 7/8.1 compatibility has not been confirmed. The required ASI
loader is bundled in the main ZIP.

The engine uses Windows PowerShell and runtime C# compilation; no BAT is
included. Nexus scanning may review executable code. MIT LICENSE.txt. C# engine, PowerShell scripts and HTML source are included; native ASI source is not included.


EXTERNAL SKEV BODY SCALES SUPPORT
The author's original SKEV Body Scales.exe modifies ONLY the game's
GameData/Binary/Param/Player/plbodyscl.bin, not SKEstivalVersus.exe.
Use the original author tool with the game closed. Back up plbodyscl.bin.
If another mod overwrites that file, enable the manager checkbox
'Give priority to the existing Body Scales file in the game'.
This writes prefer_game_body_scales=true into modload_order.json, leaving the
originally edited file visible, without modifying it or merging scale values.
This setting is opt-in.

FIRST LAUNCH PERFORMANCE
USM subtitle anchor matching tests nearby offsets with SHA-256 first;
the original wide search remains a safe fallback. Physically copying very
large video/audio files can still take time; cached subsequent launches are
faster. Windows x64, PowerShell and .NET Framework are required.
The HTML manager works offline in Chrome/Edge; Python is not required.

UNINSTALL
Close the game and remove SenranModLoad_V5.asi from the game root to disable the loader. Back up modload before removing package files; keep dinput8.dll if other mods need it; otherwise remove it or restore the previous backup. Do not delete GameData.

CREDITS
GK — Senran ModLoader development, with assistance from GPT-6.2.
ThirteenAG — Ultimate ASI Loader (separate MIT license).
See LICENSE.txt for the ModLoader license.
