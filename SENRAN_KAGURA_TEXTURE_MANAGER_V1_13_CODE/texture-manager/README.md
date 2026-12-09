# SENRAN KAGURA — Texture Manager

**V1.13 Beta | PC | English / Português (Brasil)**

[Leia em português](README.pt-BR.md)

An independent texture editing tool for SENRAN KAGURA games. Browse, extract, adapt and selectively package textures as ModLoad ZIPs or export complete modified resource files without overwriting original game files. Game assets and ModLoad executables are not included.

## Game support

| Game | Browse / extract | ModLoad export |
|---|---|---|
| Estival Versus | Supported formats | Beta profile |
| Burst Re:Newal | Supported formats | Beta profile |
| Peach Ball | Supported formats | Beta profile |
| Reflexions | Supported formats | Experimental profile |
| Bon Appétit! | Supported formats | Experimental profile |
| Shinovi Versus | Supported PC CAT/GXT layouts | Beta profile (ModLoad x86 V1.1) |
| Peach Beach Splash | Experimental generic reading only; unsupported | Not available |

Ninja Wars uses a separate tool. A profile does not imply that every texture format, container or game version is compatible. Full in-game compatibility has not been verified.

## Getting started (Windows)

1. Install Python 3.10 or newer with Tkinter and enable Add Python to PATH. Python: https://www.python.org/downloads/
2. Extract the ZIP outside the game folder. Run `INSTALL_DEPENDENCIES.bat` to install Pillow (12.x).
3. Run `START.bat`. The interface starts in English. Click **Português** to switch to Brazilian Portuguese, or **English** to switch back. Current selections and mod contents are retained. Some internal diagnostics remain in Portuguese.

## Using the manager

**Clear source** empties only the source browser. Opening another file, folder or ZIP replaces the old source catalog rather than appending to it. Textures already sent to the mod (including manual mappings) remain staged and can still be exported. Keep their backing files on disk until export completes. Peach Beach Splash is listed for experimental generic reading only; no dedicated texture support or ModLoad is planned.

- **Source:** open a game folder, selected subfolder, CAT/MIB, ordinary ZIP, or loose image. Original or modified resources are accepted. Open supported differential ModLoad ZIPs directly; their matching original files are required to reconstruct them.
- **Target (empty):** choose the destination game and drag textures into **Mod contents**. Select or remove items to control what the new mod includes. This tab is shown only when no target resources are loaded.
- **Replace target:** opening new files, folders or mods requires confirmation only when the mod contains staged textures (No is the default). Reference-only reloads do not prompt. Yes replaces the target and clears all staged textures only after a successful scan. No, a cancelled scan or a scan with no textures preserves the previous target. Search and filters reset on successful replacement.
- **Optional references:** load destination resources only when explicit mapping is needed. Drag a texture onto the desired reference. Select the fitting and output resolution, then preview the result. A shared name does not guarantee matching UVs or layout. Folder scans show the reference catalog automatically; unsupported formats are not guaranteed to be recognized. Minimum window size: 800 x 600.
- **Extract PNG / Extract original:** select textures on either side, click the corresponding button and choose an output folder. No target needed. Images are saved directly inside a new EXTRACAO_ folder; use Open output to find it. Errors are shown in the completion dialog and RELATORIO.json. **Select modified** compares against original source resources and selects only byte-level changes.
- **Build ModLoad:** choose the original destination base if requested. When a detached CAT has an ambiguous original path, the tool lists the matching paths and asks you to select the exact original in the destination game. Cancelling preserves your mod. Automatic member mappings must resolve uniquely; otherwise map manually. Only selected changes are included by default. The current loaders need matching original file hashes. Unchanged resources do not produce a patch. Install the generated ZIP using the appropriate game's ModLoad.

- **Export modified files:** export complete modified CAT/MIB/GXT/DDS/PNG or other supported resource containers for manual installation, without requiring ModLoad. Only containers actually changed by the queued edits are written, into a new `Modified_files_` folder. All untouched members of each exported container are preserved, including previous modifications in explicitly loaded target references. No unrelated CATs from a loaded directory are copied. Relative paths are preserved from the loaded folder or archive; an individual detached file keeps its filename. Manual mappings need no original game base; empty-target automatic mappings need matching originals to preserve unselected members. The “Include other reference resources” option applies only to ModLoad ZIP export. The same format and HD limitations apply to both export modes. Choose an output folder outside the game and back up files before manual installation.

Search, sort by column, filter by format/type and select across pages. Selections outside the visible page remain active; use Clear selection when needed. Ordinary ZIPs support up to two nested levels. Open differential ModLoads individually rather than through a nested scan. The metadata cache is stored in the user cache directory; original game data is never modified.

Loading new resources resets search and filters but retains column sorting. Invalid ordinary ZIPs are skipped and recorded in Log; valid resources in the same selection are still loaded. Search also filters the staged mod list without removing items. Extracting a manually mapped item uses the current adaptation settings and destination reference. Automatic items are extracted as-is until their destination is resolved during ModLoad generation.

## HD and limitations

Native target resolution is the default. Experimental HD output supports up to 4096 pixels per axis for recognized containers. Block-compressed DDS dimensions are aligned to four pixels. Input is limited to 8192 pixels per axis and 64 megapixels. Not all CAT/MIB variants, compression formats or game engines accept HD; BC4/5/7 encoding is not implemented. No automatic UV/model conversion. Save work by exporting a ModLoad ZIP or modified resource files; persistent editing projects are not implemented.

Automated tests use synthetic resources. Windows and full in-game validation of this release are pending. See `TEST_RESULTS.txt` and `RUN_TESTS.bat` / `RUN_UI_TESTS.bat`.

## License

Unofficial community project, not affiliated with the developers or publishers. See `LICENSE` and `THIRD_PARTY_NOTICES.txt`. Use resources you are authorized to modify and distribute.

## CAT structure recognition

Nested UI CATs matching the validated Reflexions layout now display internal member names. `Indexed` means a unique name is available for automatic matching; `Manual*` means a structurally indexed member with a repeated name (the group label distinguishes displayed entries, but automatic matching is disabled). Gray `Manual` entries still use signature scanning. The new UI layout supports fixed-length replacements; variable-length reconstruction and HD resizing are not validated and are blocked. Existing catalog cache entries are refreshed automatically.

## Large catalogs

The scanner derives verified hierarchical offsets from the CAT header and skips recognized image payloads during signature search. Search builds one normalized string per item. The metadata cache avoids rescanning unchanged resources, and only 350 catalog rows are rendered per page. First scans of very large game folders still depend on disk speed, archive decompression and format validation. The existing 100,000-texture catalog limit is unchanged.

## Shinovi Versus
Select the original game root containing `2D`, `sfx`, `script`, etc. The game uses ModLoad x86 V1.1 with exact paths relative to the executable, not GameData. The two validated CAT layouts and single-DDS GXT wrapper support native-size replacement. Internal CPK resources and variable-size/HD reconstruction of these CAT/GXT layouts are not supported. Existing differential mods can be reopened with matching originals. The ModLoad preparer was tested offline using real resources; the Windows DLL and in-game rendering were not tested.

### Direct adaptation with a loaded target
When target resources are loaded, only **Optional references** is visible. Drag one source texture onto the exact target row (different names, containers and games are allowed). The adapted destination is highlighted in green, the reference list stays open, and only mapped destinations are exported by default. Drop onto a row, not an empty part of the target list. **View mod** opens a separate live list of all queued changes, independent of catalog filters and pagination; **Remove adaptation** removes selected mappings. **Clear mod** removes all mappings but keeps the catalog. **Clear** on the target resets it to empty-target mode after confirmation if needed. Extracting mapped references uses the converted image.

Shinovi: cache revision 4 forces re-indexing. Mixed typed CSV groups (GXT conv/conv1 plus opaque non-texture groups) now have a conservative candidate parser, validated with synthetic fixtures only. The 43 available real graphics resources (2,176 textures) still index correctly; actual character CAT variants were not supplied. Unknown CAT structures remain gray and the scan log reports their counts. For additional loose CAT/GXT/DDS paths, install the matching Shinovi ModLoad x86 V1.1 (both DLL and preparer). The original loose file must exist, with its exact path and hash. Reserved directories (saves, Steam, cache, modload, CPK, etc.) and executable formats remain blocked. Extended paths were tested with synthetic character CATs; the actual character CAT layout and Windows game execution remain unverified.

The Texture Manager does not currently read CAT.TZP directly, even though the Peach Ball ModLoad can accept that container. Character CAT variants not recognized by the index remain limited to supported manual operations.
