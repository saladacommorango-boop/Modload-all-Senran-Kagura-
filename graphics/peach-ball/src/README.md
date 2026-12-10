# Peach Ball — Source / Código-fonte

V028 RC1, rendering engine V027, Windows x64 D3D11 proxy. The installation ZIP ships the original V027 binary. No renderer source or runtime configuration has changed during this reorganization. The packaging checker now accepts the extracted installation path as an argument.

## Build (Linux with LLVM tools)

Requires `clang` with the x86_64 Windows MSVC target, `lld-link`, POSIX shell. No original game files needed to build.

```sh
cd games/peach-ball/src
sh build.sh
```

This creates `d3d11.dll` in `src/`. For local development, copy that DLL and the files in `../install/` into a separate staging directory. Do not use the automatically generated GitHub source ZIP as a drop-in mod. The prebuilt binary is available in the installation Release asset; no prebuilt DLL is tracked in the repository. Keep local backups.

## Test (Linux)

Requires native clang with AddressSanitizer and UndefinedBehaviorSanitizer, Python 3 (`python` command for `test.sh`), and standard shell tools. Run in a disposable copy of this folder; tests create temporary binaries, logs and mock outputs.

```sh
sh test.sh
python3 test_guard_math.py
python3 test_temporal_math.py
python3 test_scale_math.py
python3 test_vsm_filter_math.py
python3 test_v028_profiles.py /path/to/extracted-installation
```

The last command validates the exact published DLL hash, presets, static selector and collector; a locally rebuilt DLL may differ in its PE timestamp and is not accepted by that release check. `test.sh` includes the model-report tests. CPU mocks and mathematical tests do not run real D3D11 or compile HLSL on Windows. See [V028 validation](../docs/technical/VALIDACAO_V028.txt) and [regression output](../docs/technical/RESULTADO_TESTES_V028.txt).

## Analysis tools

The `audit_*.py` scripts accept a path to an executable supplied by its owner; `audit_vsm_filter.py` additionally accepts an optional log. These tools read the input; no original executable is bundled. `compare_model_trace.py` compares diagnostic captures, not model quality directly. Shader scanners are local development utilities; do not upload original game shader dumps.

## PT-BR

Compile com `sh build.sh` em Linux com clang/lld-link. O resultado é uma DLL Windows x64. Os arquivos de `../install/` são o modelo da instalação sem DLL; use a DLL compilada ou baixe o ZIP pronto da Release. Rode os testes em uma cópia descartável desta pasta. O teste `test_v028_profiles.py` recebe a pasta do ZIP de instalação extraído e confere o hash exato da DLL publicada. Os relatórios simulados não substituem testes reais no Windows. Não publique EXE, arquivos originais, logs pessoais ou dumps do jogo.
