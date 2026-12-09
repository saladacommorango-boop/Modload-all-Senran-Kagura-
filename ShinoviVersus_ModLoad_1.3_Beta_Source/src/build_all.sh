#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p ../dist/modload ../tools
sh build_x86.sh
cd preparer
CGO_ENABLED=0 GOOS=windows GOARCH=386 go build -trimpath -ldflags='-s -w -H=windowsgui' -o ../../dist/modload/shinovi_prepare.exe .
go test ./...
