# Neptunia x SENRAN KAGURA Ninja Wars - Text Manager V1.0 Experimental

**Compatibility / validation:** Offline validation on supplied PC resources. Native TTB and BIN/LDS A8/SDF font expansion are experimental. In-game rendering, Windows and other builds have not been verified.

[Portuguese](README.pt-BR.md)

Independent, game-specific translation editor. This initial build is experimental. Validation was offline with supplied original PC resources; the new font output has not been tested in the game or on Windows. Other builds and writing systems are not guaranteed. No original game resources are bundled.

## Start
1. Install Python 3.10+ with Tkinter for Windows. Enable Add Python to PATH and the Python launcher.
2. Run `INSTALL_DEPENDENCIES.bat` once and then `START.bat`.
3. Read game files. Use intact originals, not a modified install or mod cache.
4. Select the translation language, edit texts or import a CSV. For the separate Russian test CSV select `Russo [experimental]` and enable Full alphabet.
5. Create ModLoad or export complete modified files. Test using one mod at a time. Differential ZIPs require a compatible game-specific ModLoad. Full-file exports do not require ModLoad. Never overwrite original files without a backup.

## Features
Game-specific categories, search, multi-selection (Shift+click, Ctrl+click, Ctrl+A), direct editing, CSV import/export with source hash verification, project save/load, compatible ModLoad and complete-file import/export. Automatic missing glyph generation uses installed system fonts; full alphabet also adds the selected preset. English UI default, Portuguese optional. See AI_CSV_GUIDE.txt. Compatible whole-file mods are supported; unsupported archive variants or texture patch formats may be rejected. No translation AI is built into the tool.

## Supported resources
GameData/Text/text.ttb (English enUS target and Japanese reference). All other language tables and native group/record identities are preserved. Select the game root or GameData.

English BIN/LDS font pairs 00-04, native A8/SDF. Font 05 is numeric only and never modified. Four main fonts already include the full Russian alphabet; font 04 requires 66 additional glyphs and one new atlas page. Page expansion and newly estimated metrics are experimental.

## Validation
9,462 total records, 6,042 editable English records. Russian menu CSV: 162 edits. 66 new Cyrillic glyphs in auxiliary font 04, with original 105 glyphs and metadata preserved. Four main Russian-capable pairs and numeric pair unchanged. Prior PT-BR TTB reimported: 5,435 text edits. CSV, ModLoad differential ZIP, complete ZIP and project round trips verified. Tkinter interface checked under Linux/Xvfb; Windows and in-game glyph rendering are pending. Native rendering, language fit and exact game-version compatibility require testing. CSVs must match the original resource hashes. No game files or system fonts included.

See LICENSE and THIRD_PARTY_NOTICES.md.
