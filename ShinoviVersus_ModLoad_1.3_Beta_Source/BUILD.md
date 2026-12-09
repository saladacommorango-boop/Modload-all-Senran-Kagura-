# Building ModLoad 1.3 Beta

The public source contains the native DLL, the Go resource-cache helper, synthetic unit tests and the Python delta codec. No game assets are required to compile or run the tests.

Tested toolchain: Linux, clang 17, lld-link, Go 1.23.2. Module declares Go 1.20. Run from this folder:

```sh
sh src/build_all.sh
```

Output: `dist/dinput8.dll` and `dist/modload/shinovi_prepare.exe` (PE32/x86). The script also runs the helper tests. No external Go modules are required.

For a clean package, copy those two binaries and the installation documentation, optional BAT helpers and license notices. Do not bundle game files, test fixtures, private logs or generated caches.
