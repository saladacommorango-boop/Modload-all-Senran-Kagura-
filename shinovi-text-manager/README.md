# SENRAN KAGURA Shinovi Versus - Text Manager V1.0 Experimental

**Compatibility / validation:** Offline validation on the original PC resources. In-game glyph rendering and compatibility with other builds remain unverified. The English GXT atlas has limited free cells; separate CUF fonts and additional pages are not supported.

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
14 recognized CAT resources (text_unicode, JimakuData, tutorial, arcade voice and story CATs). Select the root containing text/text_unicode.cat. Japanese references where alignment is verified.

English Unicode font under font_unicode2/en: font_filter_data.bin, font_unicode_01.gxt (DXT5), and font_size_data.bin. Adds glyphs only to verified empty atlas cells; no page expansion. Separate CUF/GXT fonts, other languages and numeric fonts are not edited. The tested original has 115 verified blank cells. Larger alphabets may exceed capacity.

## Validation
18,867 total records, 16,740 editable English records. Russian menu CSV: 126 edits. 66 new Cyrillic glyphs in the English atlas; original mapped entries, metrics and compressed blocks preserved outside new cells. Prior PT-BR V1.2 text-only ModLoad reimported: 14,335 text edits and one font file. CSV, ModLoad differential ZIP, complete ZIP and project round trips verified. Tkinter interface checked under Linux/Xvfb; Windows and in-game glyph rendering are pending. Native rendering, language fit and exact game-version compatibility require testing. CSVs must match the original resource hashes. No game files or system fonts included.

See LICENSE and THIRD_PARTY_NOTICES.md.
