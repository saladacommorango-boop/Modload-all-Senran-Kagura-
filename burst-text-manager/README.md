# SENRAN KAGURA Burst Re:Newal - Text Manager V1.0 Experimental

[Português — Brasil](README.pt-BR.md)

**Experimental:** Experimental standalone adaptation of the common Text Manager interface using the native Burst CAT reader and existing Burst font codec. Text-only structural validation passed on the three supplied English CATs. Original Burst fonts were not available for this test; automatic glyph generation and native Windows/in-game execution remain unverified.

Game-specific text editor with filters, multi-selection, CSV import/export, automatic glyph generation using installed fonts, project save/load, and compatible ModLoad or complete-file exports. Original game files are protected. A compatible ModLoad is only required for differential ZIPs. No game files, translations, font files or ModLoad binaries are included.

## Installation
Install Python 3.10+ with Tkinter. Extract to a separate folder, run `INSTALL_DEPENDENCIES.bat`, then `START.bat`. Select intact original game files, choose the language, edit or import CSV and export. English is the default interface; Português switches the UI.

## Native resources
English EN.cat, AdvText.cat and Sub.cat in GameData/Localize/EN/Binary, with optional Japanese references. Original English font pairs in GameData/Localize/EN/system/font or Binary/font: binary_win_00, 00a, 01, 02 and matching fontImage_win LDS files. Use the exact corresponding originals. 25 language presets; only NFC precomposed glyphs with supported installed font coverage. Complex shaping, RTL, unfamiliar CATs and legacy texture formats are not guaranteed.

## Validation
22,465 records (EN: 8,382; ADV: 4,381; SUB: 9,702), 16,699 editable. Original CAT identity and three independent test edits verified. CSV, differential ZIP, complete ZIP and project reimport passed. The interface opened under Linux/Xvfb. Four original English BIN/LDS pairs (00, 00a, 01, 02) are required for GUI mod export; missing fonts correctly block this operation. Legacy noncanonical text CATs may be rejected. Japanese references matched by native keys. Not a replacement for game testing.

See AI_CSV_GUIDE.txt, LICENSE and THIRD_PARTY_NOTICES.md.
