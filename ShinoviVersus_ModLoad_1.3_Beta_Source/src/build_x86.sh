#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
lld-link /lib /def:kernel32.def /machine:x86 /out:"$tmp/kernel32.lib"
clang --target=i686-pc-windows-msvc -ffreestanding -fno-builtin -fno-stack-protector -fshort-wchar -O2 -c loader.c -o "$tmp/loader.obj"
clang --target=i686-pc-windows-msvc -c chkstk_x86.s -o "$tmp/chkstk.obj"
lld-link /dll /entry:DllMain@12 /nodefaultlib /machine:x86 /dynamicbase /nxcompat /safeseh:no /export:DirectInput8Create=_DirectInput8Create@20 /out:"$tmp/dinput8.dll" "$tmp/loader.obj" "$tmp/chkstk.obj" "$tmp/kernel32.lib" @kernel32_x86_aliases.rsp
cp "$tmp/dinput8.dll" ../dist/dinput8.dll
