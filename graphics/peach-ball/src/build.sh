#!/bin/sh
set -eu
cd "$(dirname "$0")"
lld-link /lib /def:kernel32.def /machine:x64 /out:kernel32.lib
lld-link /lib /def:user32.def /machine:x64 /out:user32.lib
clang --target=x86_64-pc-windows-msvc -std=c11 -O2 -ffreestanding -fno-builtin -fno-stack-protector -funwind-tables -Wall -Wextra -Werror -c graphics.c -o graphics.obj
lld-link /dll /entry:DllMain /machine:x64 /nodefaultlib /dynamicbase /nxcompat /out:d3d11.dll graphics.obj kernel32.lib user32.lib
