Senran ModLoader — Burst Re:Newal V0.2 Beta
===========================================

Unofficial ModLoader by GK. It prepares an overlay in modload/_override rather than replacing GameData or the game executable. Basic loading was reported working on Steam 1.04; not all mod types have been tested.

Requirements
============
- Windows x64, Windows PowerShell 5.1 and .NET Framework 4.x (4.8 recommended).
- Installed PC game (SKBurstReNewal.exe and GameData).
- Compatible x64 ASI Loader. The supplied dinput8.dll is the same Ultimate ASI Loader binary distributed with the Estival package; this exact DLL has not been independently tested in Burst in this revision. If you already have a working ASI loader, keep it and do not blindly overwrite it.
- Recent Chrome or Edge for the optional offline priority manager. No Python or internet connection is needed for ordinary use.

Installation
============
1. Close the game. Back up any existing ASI loader/DLL and modload settings. Extract the ZIP into the game folder. Keep the ASI, DLL and HTML next to the game executable, and preserve the modload folder structure.
2. Drop compatible mods into modload. Keep differential ZIP packages containing modload.json intact.
3. Open GERENCIADOR_MODLOAD.html if you want to change priorities, enable/disable mods or detect potential conflicts. English is the default; use the PT-BR button to switch. Choose your game folder, arrange mods and save. Lower visible rank number means higher priority. Refresh and save after adding mods; unlisted mods may otherwise take precedence.
4. Start the game. A temporary black screen may occur during initial cache preparation or after changes. If it does not finish, check the logs rather than waiting indefinitely.

Supported formats and limits
============================
- Compatible ZIP, CAT, BIN, ACB and AWB mods are recognized by the engine. Compatibility is not universal.
- RAR loading failed in a real test. RAR/7z readers are experimental and depend on the available archive tools. Manually extract conventional RAR/7z mods into a separate folder under modload, preserving their paths. Do not unpack differential ZIP mods. The HTML manager cannot inspect RAR/7z contents.
- EN.cat, AdvText.cat and Sub.cat use whole-file priority. Do not enable both translation variants. Unlike Estival, text entries are not merged.
- Some compatible texture CATs can be merged; incompatible resources may be skipped or replaced according to priority. Conflict detection is advisory.
- Only mods from trusted sources should be installed. No DLC entitlement is provided. Windows 7/8.1 and other builds have not been tested.

Troubleshooting / removal
=========================
- Check SenranBurstModLoad.log and modload/SenranBurstModLoad_Prepare.log. RECURSO_IGNORADO, MOD_IGNORADO and CAT_IGNORADO indicate rejected resources. For the RC1.8 Dual Base PT-BR translation, aceitos=11 | ignorados=3 and OK_PARCIAL are expected when the three rejected resources are exclusively the text patches for the other base (1.00 or Steam 1.04). Check which resources were skipped: other rejections may indicate incompatibility. This is not proof of visual correctness. Earlier single-base packages normally report aceitos=11 | ignorados=0.
- To disable a mod, remove it or uncheck it and save. To disable the loader, close the game and remove SenranBurstModLoad.asi. Back up mods and settings before removing modload. Do not remove a shared ASI loader without checking its dependencies.
- Reports: include game and Windows versions, archive format, steps and logs with personal paths removed.

Credits / license
=================
GK — development. GPT-6.2 — AI-assisted development. Ultimate ASI Loader by ThirteenAG (separate MIT notice). Engine C#, PowerShell and HTML source included; native ASI source is not included. Unofficial fan project; no complete game files or executables are included. See license and third-party notices.
