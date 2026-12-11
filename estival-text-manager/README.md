# SENRAN KAGURA Estival Versus — Text Manager V1.0 Beta

[Português — Brasil](README.pt-BR.md)

Public release V1.0 Beta uses the approved V001 program unchanged; the window may still display V001. The project creator reported that V001 worked in their test. Full language coverage, all game builds and complete reconstruction of real texture CATs remain unverified.

Independent text editor for the PC release of Estival Versus. No game assets, translations, third-party mods, font files or executable binaries are included.

## Start
1. Install Python 3.10+ for Windows with Tkinter and Python on PATH.
2. Run `INSTALL_DEPENDENCIES.bat` once (Pillow and fontTools).
3. Run `START.bat` and choose **Read game files**. Select the original installation folder containing `GameData`.
4. Select the target language, edit text or import a CSV, then create a ModLoad ZIP or export complete modified resources. Select Portuguese to switch the UI language. Japanese reference files are optional.

The tool reads `TEXT_E.cat`, `AdvTextE.cat`, and `tutorialE.cat`, plus three English BIN/LDS font pairs (`binary_win_00`–`02` and `fontImage_win_00`–`02`). The original GameData is read-only. Use unmodified base files. Exports may go into a new folder outside GameData; a ModLoad ZIP may go directly in `modload`.

The CSV editor supports ranges (Shift+click), separate selections (Ctrl+click), Ctrl+A within the filter, and search. Edit only the `translation` column in an exported CSV. See `AI_CSV_GUIDE.txt`. Categories are structural and heuristic; some mixed records may be in Other / review. New project, save project and open project are independent of original game files. English is the default UI; Portuguese is optional.

## Fonts and formats
- Missing glyphs are generated from installed system fonts only. The default is to generate only characters used in modified texts; Full alphabet also requests the selected preset. There are 25 practical presets. More characters can be typed directly. Unsupported combining marks, missing local fonts and capacity overflow stop export. Prefer NFC precomposed characters.
- The native Estival atlas layout and original glyph metrics/pixels are preserved in offline tests; new atlas pages and multilingual rendering still need in-game validation. Complex scripts, shaping and direction are not guaranteed.
- Compatible differential ModLoad ZIPs and complete files can be reopened on their matching base. The known published 1.9 translation TEXT CAT uses noncanonical packing and is rebuilt from the original while retaining all recovered text IDs and values; output bytes may differ. Other unknown noncanonical CATs are rejected rather than guessed.
- Fixed-size Estival DDS SDP patches are preserved without recompression; reconstructing complete texture CATs requires the corresponding originals and matching source ranges. Missing or mismatching texture originals block complete-file export. The user may explicitly retain unverified patches in a differential ZIP. `Extras/USM_LEGENDAS.json` is preserved as an extra, not converted or automatically installed by this tool. Other unsupported manifest types are rejected.

## Offline validation
- 27,462 text records (19,749 + 7,637 + 76); all three original BIN/LDS pairs (517 glyph entries).
- Three independent engineering edits; 44 generated glyph entries; all original glyph pixels and metrics compared; verified ModLoad, complete ZIP and project roundtrip.
- Existing published translation imported for regression testing: 21,064 differing text records, six font files, 249 DDS patches in 35 CATs, one USM extra. DDS patches and USM extra compared byte-for-byte after re-export; texture originals were not provided, so full real texture reconstruction is unverified.
- Tk interface tested in English and Portuguese under Linux/Xvfb; Windows and real game rendering not yet tested for this version.
