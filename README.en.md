# Gkariel ModLoad — SENRAN KAGURA

[Português (Brasil)](README.md) | **English**

An independent mod loader project for SENRAN KAGURA PC games (Windows x64). Each package targets a specific game and supports compatible translations, textures and other resources.

## Choose your game

| Game | Package / engine version | Download | Documentation |
| --- | --- | --- | --- |
| SENRAN KAGURA ESTIVAL VERSUS | V1 / V5.25 Beta | [Estival release](../../releases/tag/v1.0-beta) | [Installation and source](estival/README.en.md) |
| SENRAN KAGURA Burst Re:Newal | V3 Beta / V0.2 | [Burst release](../../releases/tag/burst-v3-beta) | [Installation and source](burst/README.en.md) |

The individual links become available when their releases are published. See [all releases](../../releases) in the GitHub Releases section.

## For players

1. Download the main ZIP for **your game** from Releases. Do not use the Engine Source ZIP or GitHub's automatically generated Source code archives as installers.
2. Close the game, back up existing DLLs and loaders, and follow its game-specific installation manual.
3. Place compatible mods in `modload`. The Brazilian Portuguese translation is distributed separately. Keep differential ZIPs containing `modload.json` intact.
4. Consult the game's manual and logs when troubleshooting.

Do not mix Estival and Burst files. Both packages are Beta; universal mod compatibility is not guaranteed. Priority, text merging and supported resources vary by game.

## For developers

The available source is separated into [`estival/`](estival/) and [`burst/`](burst/). Each directory contains the C# engine, PowerShell preparer, HTML manager, manuals, engine build instructions and licensing notices. Native ASI source is not available in these packages; this repository alone cannot rebuild the entire loader.

Player binaries are provided in Releases. Check the SHA-256 hashes and third-party notices. The supplied Ultimate ASI Loader is a separate component by ThirteenAG; see each game's license and notices.

## Credits and license

GK — development; GPT-6.2 — AI-assisted development. [Ultimate ASI Loader](https://github.com/ThirteenAG/Ultimate-ASI-Loader) by ThirteenAG and contributors, under its own license. [MIT](LICENSE.txt) for the published ModLoad code. Unofficial fan project; no complete game, game executable or translation is distributed here.
